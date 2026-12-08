import argparse,json
import pandas as pd
from sqlalchemy import text
from config.settings import BASE_DIR,TOTAL_ATMS
from config.feature_config import TEST_END_DATE
from config.logging_config import get_logger
from database.connection import engine
from src.optimization.replenishment import solve_plan, validate_plan, cents
logger=get_logger('optimization')

def main(budget, emergency=False, write_db=False):
    origin=pd.Timestamp(TEST_END_DATE); params={'d':origin.date()}
    with engine.connect() as c:
        ids=c.execute(text('SELECT model_id FROM model_registry WHERE is_active=1')).scalars().all()
        if len(ids)!=1: raise ValueError('Expected one active model')
        params['m']=int(ids[0])
        f=pd.read_sql(text('SELECT atm_id,forecast_horizon,forecast_date,predicted_demand FROM atm_demand_forecast WHERE model_id=:m AND forecast_run_date=:d'),c,params=params)
        a=pd.read_sql(text('''SELECT a.atm_id,a.max_cash_capacity AS capacity,a.replenishment_lead_days AS lead,a.refill_cost AS cost,b.closing_cash AS cash,r.recommended_cash AS target,r.risk_level FROM atm_master a JOIN atm_daily_cash_balance b ON b.atm_id=a.atm_id JOIN atm_demand_forecast f ON f.atm_id=a.atm_id JOIN atm_cash_recommendations r ON r.forecast_id=f.forecast_id WHERE a.atm_status='Active' AND b.balance_date=:d AND f.forecast_run_date=:d AND f.model_id=:m AND f.forecast_horizon=1 AND r.recommendation_date=:d'''),c,params=params)
    if len(a)!=TOTAL_ATMS or a.atm_id.nunique()!=TOTAL_ATMS or set(a.atm_id)!=set(f.atm_id): raise ValueError('ATM coverage mismatch')
    atms={r.atm_id:dict(capacity=float(r.capacity),lead=int(r.lead),cost=float(r.cost),cash=float(r.cash),target=float(r.target),critical=r.risk_level=='Critical') for r in a.itertuples()}
    demand={}
    for i,g in f.groupby('atm_id'):
        g=g.sort_values('forecast_horizon')
        if list(g.forecast_horizon)!=list(range(1,8)) or list(pd.to_datetime(g.forecast_date))!=list(pd.date_range(origin+pd.Timedelta(days=1),periods=7)): raise ValueError(f'Invalid forecast grid {i}')
        demand[i]=g.predicted_demand.astype(float).to_numpy()
    logger.info('Solving replenishment scenario: budget={} emergency={}',budget,emergency)
    out=pd.DataFrame(solve_plan(atms,demand,budget,emergency)); out['plan_date']=origin.date(); out['arrival_date']=(origin+pd.to_timedelta(out.horizon,unit='D')).dt.date; out['model_id']=params['m']; out['budget']=budget; out['emergency_enabled']=int(emergency)
    validate_plan(out.to_dict('records'), atms, demand, budget, emergency)
    logger.info('Total allocated refill: {:.2f}', sum(cents(x) for x in out.refill)/100)
    logger.info('Total predicted unmet demand: {:.2f}', sum(cents(x) for x in out.unmet_demand)/100)
    logger.success('All plan validations passed (integer paise)')
    path=BASE_DIR/'reports'/'replenishment'; path.mkdir(parents=True,exist_ok=True)
    if write_db:
        cols=list(out.columns); sql='INSERT INTO atm_replenishment_plan ('+','.join(cols)+') VALUES ('+','.join(':'+x for x in cols)+') ON DUPLICATE KEY UPDATE '+','.join(x+'=VALUES('+x+')' for x in cols if x not in ['atm_id','arrival_date','plan_date','model_id','budget','emergency_enabled'])
        with engine.begin() as c: c.execute(text(sql),out.to_dict('records'))
    out.to_csv(path/'replenishment_plan.csv',index=False)
    out.groupby('arrival_date')[['refill','unmet_demand','refill_cost','closing_cash']].sum().to_csv(path/'daily_summary.csv')
    summary=dict(records=len(out),budget=budget,emergency_enabled=emergency,database_status='loaded' if write_db else 'skipped',total_refill=float(out.refill.sum()),predicted_unmet=float(out.unmet_demand.sum()),refill_cost=float(out.refill_cost.sum()),visits=int((out.refill>.01).sum()))
    (path/'replenishment_summary.json').write_text(json.dumps(summary,indent=2)); logger.success('Generated {} plan rows',len(out))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--budget',type=float,required=True); p.add_argument('--allow-emergency',action='store_true'); p.add_argument('--write-db',action='store_true'); a=p.parse_args()
    try: main(a.budget,a.allow_emergency,a.write_db)
    except Exception: logger.exception('Replenishment failed'); raise
