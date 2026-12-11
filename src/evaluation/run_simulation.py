import argparse,json
import numpy as np
import pandas as pd
from config.settings import BASE_DIR,TOTAL_ATMS
from config.logging_config import get_logger
from config.simulation_config import BUDGETS,ANNUAL_RATE
from database.connection import engine
from sqlalchemy import text
from src.optimization.replenishment import solve_plan
from src.optimization.cash_policy import calibrate_cumulative
from src.evaluation.budget_analysis import run_scenario
from src.evaluation.business_metrics import metrics
logger=get_logger('evaluation')
START='2026-09-01'; END='2026-11-30'

def main(budgets,write_db=False):
    if not budgets or len(set(budgets))!=len(budgets) or any(not np.isfinite(b) or b<0 for b in budgets): raise ValueError('Invalid budgets')
    f=pd.read_csv(BASE_DIR/'data/predictions/recursive_test_predictions.csv',parse_dates=['forecast_run_date','forecast_date'])
    val=pd.read_csv(BASE_DIR/'reports/risk_prediction/validation_residuals.csv',parse_dates=['forecast_run_date','forecast_date'])
    if val.forecast_date.max()>=pd.Timestamp(START): raise ValueError('Calibration overlaps test')
    offsets=calibrate_cumulative(val,.95)
    with engine.connect() as c:
        m=pd.read_sql(text("SELECT atm_id,max_cash_capacity capacity,min_cash_threshold minimum,refill_cost cost,replenishment_lead_days lead FROM atm_master WHERE atm_status='Active'"),c)
        initial=pd.read_sql(text("SELECT atm_id,closing_cash FROM atm_daily_cash_balance WHERE balance_date='2026-08-31'"),c)
        base=pd.read_sql(text('''SELECT t.atm_id,t.transaction_date date,t.total_withdrawal_amount+t.unmet_demand_amount demand,t.total_withdrawal_amount served,t.unmet_demand_amount unmet,b.opening_cash,b.replenished_cash refill,b.closing_cash FROM atm_daily_transactions t JOIN atm_daily_cash_balance b ON b.atm_id=t.atm_id AND b.balance_date=t.transaction_date WHERE t.transaction_date BETWEEN :s AND :e'''),c,params=dict(s=START,e=END),parse_dates=['date'])
        visits=pd.read_sql(text('''SELECT atm_id,DATE(replenishment_datetime) date,COUNT(*) visits,SUM(replenishment_type='Emergency') emergency_visits,SUM(replenishment_cost) refill_cost,SUM(refill_amount) event_refill FROM atm_replenishment WHERE replenishment_datetime>=:s AND replenishment_datetime<DATE_ADD(:e,INTERVAL 1 DAY) GROUP BY atm_id,DATE(replenishment_datetime)'''),c,params=dict(s=START,e=END),parse_dates=['date'])
    master=m.set_index('atm_id').to_dict('index'); cash=initial.set_index('atm_id').closing_cash.to_dict(); ids=set(master)
    dates=pd.date_range(START,END); expected={(a,d) for a in ids for d in dates}
    if len(ids)!=TOTAL_ATMS or set(cash)!=ids or len(initial)!=len(ids): raise ValueError('ATM coverage mismatch')
    base=base[base.atm_id.isin(ids)].copy()
    for frame,col in [(base,'date'),(f,'forecast_date')]:
        if frame.duplicated(['atm_id',col]).any() or set(zip(frame.atm_id,frame[col]))!=expected: raise ValueError('Incomplete historical grid')
    if not np.isfinite(f[['actual_demand','predicted_demand']]).all().all() or (f[['actual_demand','predicted_demand']]<0).any().any(): raise ValueError('Invalid forecast values')
    if not (f.forecast_date-f.forecast_run_date).dt.days.eq(f.forecast_horizon).all() or f.forecast_run_date.nunique()!=13 or not f.groupby(['atm_id','forecast_run_date']).forecast_horizon.apply(lambda x:sorted(x)==list(range(1,8))).all(): raise ValueError('Invalid forecast windows')
    check=f.merge(base,left_on=['atm_id','forecast_date'],right_on=['atm_id','date'],validate='one_to_one')
    if not np.allclose(check.actual_demand,check.demand,atol=.01,rtol=0): raise ValueError('Forecast actuals mismatch DB')
    base=base.merge(visits,on=['atm_id','date'],how='left',validate='one_to_one'); cols=['visits','emergency_visits','refill_cost','event_refill']; base[cols]=base[cols].fillna(0)
    if not np.allclose(base.refill,base.event_refill,atol=.01,rtol=0) or not np.allclose(base.opening_cash+base.refill-base.served,base.closing_cash,atol=.01,rtol=0): raise ValueError('Historical cash reconciliation failed')
    base=base.sort_values(['atm_id','date']); prev=base.groupby('atm_id').closing_cash.shift(); prev=prev.fillna(base.atm_id.map(cash))
    if not np.allclose(prev,base.opening_cash,atol=.01,rtol=0): raise ValueError('Historical cash continuity failed')
    base['planned_refill']=base.refill; base['scenario']='historical'; base['budget']=0
    frames=[base]; results=[dict(scenario='historical',budget=0,**metrics(base,ANNUAL_RATE))]
    for b in budgets:
        logger.info('Backtesting budget {} across 13 windows',b)
        x=run_scenario(f,master,cash,b,offsets,solve_plan); x['scenario']='optimized'; x['budget']=b; frames.append(x); results.append(dict(scenario='optimized',budget=b,**metrics(x,ANNUAL_RATE)))
    daily=pd.concat(frames,ignore_index=True); summary=pd.DataFrame(results)
    out=BASE_DIR/'reports/simulation'; out.mkdir(parents=True,exist_ok=True)
    summary.to_csv(out/'budget_comparison.csv',index=False); summary.iloc[:1].to_csv(out/'baseline_metrics.csv',index=False); summary.iloc[1:].to_csv(out/'optimized_metrics.csv',index=False); daily.to_csv(out/'daily_simulation.csv',index=False)
    daily.groupby(['scenario','budget','atm_id'])[['demand','served','unmet','refill','refill_cost','visits']].sum().reset_index().to_csv(out/'atm_business_impact.csv',index=False)
    if write_db:
        with engine.begin() as c:
            for r in results:
                c.execute(text('INSERT INTO atm_simulation_results (start_date,end_date,scenario,budget,metrics_json) VALUES (:s,:e,:scenario,:budget,:j) ON DUPLICATE KEY UPDATE metrics_json=VALUES(metrics_json)'),dict(s=START,e=END,scenario=r['scenario'],budget=r['budget'],j=json.dumps(r,allow_nan=False)))
    (out/'simulation_summary.json').write_text(json.dumps(dict(start=START,end=END,annual_rate=ANNUAL_RATE,database_status='loaded' if write_db else 'skipped',results=results),indent=2,allow_nan=False),encoding='utf-8')
    logger.success('Completed {} scenarios',len(results))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--budgets',type=float,nargs='+',default=BUDGETS); p.add_argument('--write-db',action='store_true'); a=p.parse_args()
    try: main(a.budgets,a.write_db)
    except Exception: logger.exception('Simulation failed'); raise
