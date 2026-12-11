import argparse
import json
import joblib
import numpy as np
import pandas as pd
from sqlalchemy import text
from config.settings import BASE_DIR,TOTAL_ATMS
from config.feature_config import (STATIC_NUMERIC_FEATURES,CATEGORICAL_FEATURES,TRAIN_END_DATE,VALIDATION_END_DATE,TEST_END_DATE)
from config.logging_config import get_logger
from config.risk_config import SIMULATIONS,RISK_SEED
from database.connection import engine
from src.forecasting.recursive_forecast import backtest
from src.optimization.risk_prediction import residual_blocks,estimate,risk_level
logger=get_logger('optimization')


def main(budget, emergency=False, write_db=False, n=SIMULATIONS):
    if not np.isfinite(budget) or budget<0 or n<=0: raise ValueError('Invalid scenario')
    origin=pd.Timestamp(TEST_END_DATE)
    with engine.connect() as c:
        models=c.execute(text('SELECT model_id,model_name,model_path FROM model_registry WHERE is_active=1')).mappings().all()
        if len(models)!=1 or models[0]['model_name']!='LightGBM': raise ValueError('Expected active LightGBM')
        model=models[0]; params=dict(m=int(model['model_id']),d=origin.date(),b=budget,e=int(emergency))
        plan=pd.read_sql(text('SELECT * FROM atm_replenishment_plan WHERE model_id=:m AND plan_date=:d AND budget=:b AND emergency_enabled=:e'),c,params=params)
        raw=pd.read_sql(text('SELECT * FROM vw_atm_feature_base ORDER BY transaction_date,atm_id'),c,parse_dates=['transaction_date'])
        calendar=pd.read_sql(text('SELECT * FROM calendar_dim'),c,parse_dates=['calendar_date']).set_index('calendar_date')
    if len(plan)!=TOTAL_ATMS*7 or plan.atm_id.nunique()!=TOTAL_ATMS or plan.duplicated(['atm_id','horizon']).any(): raise ValueError('Missing or duplicate replenishment plan')
    path=(BASE_DIR/model['model_path']).resolve()
    if not path.is_relative_to(BASE_DIR.resolve()): raise ValueError('Invalid model path')
    static=raw[['atm_id']+[x for x in CATEGORICAL_FEATURES if x!='atm_id']+STATIC_NUMERIC_FEATURES].drop_duplicates().set_index('atm_id')
    static[STATIC_NUMERIC_FEATURES]=static[STATIC_NUMERIC_FEATURES].astype(float)
    history=raw.pivot(index='transaction_date',columns='atm_id',values='cash_demand').sort_index().astype(float)
    logger.info('Regenerating validation residual blocks')
    val=backtest(joblib.load(path),history,static,calendar,pd.Timestamp(TRAIN_END_DATE)+pd.Timedelta(days=1),VALIDATION_END_DATE,7)
    blocks=residual_blocks(val)
    rng=np.random.default_rng(RISK_SEED)
    daily=[]; summary=[]
    for a,g in plan.groupby('atm_id',sort=True):
        g=g.sort_values('horizon')
        if list(g.horizon)!=list(range(1,8)) or g.capacity.nunique()!=1 or list(pd.to_datetime(g.arrival_date))!=list(pd.date_range(origin+pd.Timedelta(days=1),periods=7)): raise ValueError(f'Invalid plan grid {a}')
        before,after,delivered=estimate(g.predicted_demand.to_numpy(float),g.refill.to_numpy(float),float(g.opening_cash.iloc[0]),float(g.capacity.iloc[0]),blocks[a],n,rng)
        base=dict(atm_id=a,model_id=params['m'],plan_date=origin.date(),budget=budget,emergency_enabled=int(emergency),simulations=n)
        for j in range(7):
            p=float((after[:,j]>0).mean())
            daily.append(dict(**base,horizon=j+1,arrival_date=g.arrival_date.iloc[j],probability_before=float((before[:,j]>0).mean()),probability_after=p,expected_unmet=float(after[:,j].mean()),expected_refill=float(delivered[:,j].mean()),risk_level=risk_level(p)))
        p=float((after>0).any(axis=1).mean()); q=float((before>0).any(axis=1).mean())
        summary.append(dict(**base,probability_before=q,probability_after=p,risk_score=100*p,risk_level=risk_level(p),expected_unmet_before=float(before.sum(axis=1).mean()),expected_unmet=float(after.sum(axis=1).mean())))
    d=pd.DataFrame(daily); s=pd.DataFrame(summary)
    if write_db:
        with engine.begin() as c:
            for table,frame in [('atm_daily_stockout_risk',d),('atm_stockout_risk',s)]:
                cols=list(frame.columns); keys={'atm_id','model_id','plan_date','budget','emergency_enabled','horizon'}
                sql=f'INSERT INTO {table} ('+','.join(cols)+') VALUES ('+','.join(':'+x for x in cols)+') ON DUPLICATE KEY UPDATE '+','.join(x+'=VALUES('+x+')' for x in cols if x not in keys)
                c.execute(text(sql),frame.to_dict('records'))
    out=BASE_DIR/'reports'/'risk_prediction'; out.mkdir(parents=True,exist_ok=True)
    d.to_csv(out/'daily_risk_predictions.csv',index=False); s.to_csv(out/'atm_risk_summary.csv',index=False)
    s[s.risk_level.isin(['High','Critical'])].sort_values('probability_after',ascending=False).to_csv(out/'risk_alerts.csv',index=False)
    val.to_csv(out/'validation_residuals.csv',index=False)
    report=dict(atms=len(s),daily_records=len(d),simulations=n,calibration_records=len(val),mean_probability_before=float(s.probability_before.mean()),mean_probability_after=float(s.probability_after.mean()),expected_unmet_before=float(s.expected_unmet_before.sum()),expected_unmet_after=float(s.expected_unmet.sum()),risk_counts=s.risk_level.value_counts().to_dict(),budget=budget,emergency_enabled=emergency,database_status='loaded' if write_db else 'skipped',calibration='ATM-specific validation seven-day blocks',independent_risk_evaluation='pending')
    (out/'risk_summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    logger.success('Generated {} ATM risk summaries and {} daily predictions',len(s),len(d))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--budget',type=float,required=True); p.add_argument('--allow-emergency',action='store_true'); p.add_argument('--write-db',action='store_true'); p.add_argument('--simulations',type=int,default=SIMULATIONS); a=p.parse_args()
    try: main(a.budget,a.allow_emergency,a.write_db,a.simulations)
    except Exception: logger.exception('Risk prediction failed'); raise
