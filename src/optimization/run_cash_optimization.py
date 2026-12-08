import argparse
import json
import joblib
import pandas as pd
from sqlalchemy import text
from config.settings import BASE_DIR, TOTAL_ATMS, FORECAST_HORIZON
from config.feature_config import STATIC_NUMERIC_FEATURES,CATEGORICAL_FEATURES,TRAIN_END_DATE,VALIDATION_END_DATE,TEST_END_DATE
from config.logging_config import get_logger
from database.connection import engine
from src.forecasting.recursive_forecast import backtest
from src.optimization.cash_policy import calibrate_cumulative,recommend
logger=get_logger('optimization')


def main(write_db=True, service_level=.95):
    origin=pd.Timestamp(TEST_END_DATE)
    with engine.connect() as conn:
        active=conn.execute(text('SELECT * FROM model_registry WHERE is_active=1')).mappings().all()
        if len(active)!=1 or active[0]['model_name']!='LightGBM': raise ValueError('Expected one active LightGBM model')
        model=dict(active[0]); mid=model['model_id']
        raw=pd.read_sql(text('SELECT * FROM vw_atm_feature_base ORDER BY transaction_date,atm_id'),conn,parse_dates=['transaction_date'])
        calendar=pd.read_sql(text('SELECT * FROM calendar_dim'),conn,parse_dates=['calendar_date']).set_index('calendar_date')
        f=pd.read_sql(text('SELECT * FROM atm_demand_forecast WHERE model_id=:m AND forecast_run_date=:d ORDER BY atm_id,forecast_horizon'),conn,params={'m':mid,'d':origin.date()},parse_dates=['forecast_date'])
        balances=pd.read_sql(text('SELECT a.atm_id,a.max_cash_capacity,a.min_cash_threshold,a.replenishment_lead_days,b.closing_cash FROM atm_master a JOIN atm_daily_cash_balance b ON a.atm_id=b.atm_id WHERE b.balance_date=:d AND a.atm_status=\'Active\''),conn,params={'d':origin.date()}).set_index('atm_id')
    path=(BASE_DIR/model['model_path']).resolve()
    if not path.is_relative_to(BASE_DIR.resolve()) or not path.is_file(): raise ValueError('Invalid model path')
    history=raw.pivot(index='transaction_date',columns='atm_id',values='cash_demand').sort_index().astype(float)
    static=raw[['atm_id']+[c for c in CATEGORICAL_FEATURES if c!='atm_id']+STATIC_NUMERIC_FEATURES].drop_duplicates().set_index('atm_id')
    static[STATIC_NUMERIC_FEATURES]=static[STATIC_NUMERIC_FEATURES].astype(float)
    if not static.index.is_unique or not balances.index.is_unique or len(balances)!=TOTAL_ATMS or set(balances.index)!=set(history.columns) or set(f.atm_id)!=set(balances.index) or history.index[-1]!=origin: raise ValueError('Invalid ATM coverage or cutoff')
    logger.info('Calibrating cumulative validation errors')
    val=backtest(joblib.load(path),history,static,calendar,pd.Timestamp(TRAIN_END_DATE)+pd.Timedelta(days=1),VALIDATION_END_DATE,FORECAST_HORIZON)
    offsets=calibrate_cumulative(val,service_level)
    rows=[]
    for atm,g in f.groupby('atm_id'):
        g=g.sort_values('forecast_horizon'); b=balances.loc[atm]
        if list(g.forecast_horizon)!=list(range(1,FORECAST_HORIZON+1)) or list(g.forecast_date)!=list(pd.date_range(origin+pd.Timedelta(days=1),periods=FORECAST_HORIZON)): raise ValueError(f'Incomplete forecasts: {atm}')
        lead=int(b.replenishment_lead_days)
        r=recommend(g.predicted_demand,float(b.closing_cash),float(b.max_cash_capacity),float(b.min_cash_threshold),lead,offsets)
        rows.append(dict(atm_id=atm,forecast_id=int(g.iloc[0].forecast_id),recommendation_date=origin.date(),lead_days=lead,**r))
    out=pd.DataFrame(rows)
    reports=BASE_DIR/'reports'/'cash_optimization'; reports.mkdir(parents=True,exist_ok=True)
    out.to_csv(reports/'cash_recommendations.csv',index=False)
    pd.DataFrame(list(offsets.items()),columns=['lead_days','safety_stock']).to_csv(reports/'safety_stock.csv',index=False)
    if write_db:
        cols=['forecast_id','recommendation_date','current_cash','predicted_demand','safety_stock','recommended_cash','recommended_refill','potential_excess_cash','stockout_probability','risk_level','recommended_action']
        amounts=cols[2:8]
        payload=[{c:round(float(r[c]),2) if c in amounts else r[c] for c in cols} for r in rows]
        sql='INSERT INTO atm_cash_recommendations ('+','.join(cols)+') VALUES ('+','.join(':'+c for c in cols)+') ON DUPLICATE KEY UPDATE '+','.join(c+'=VALUES('+c+')' for c in cols[2:])
        with engine.begin() as conn: conn.execute(text(sql),payload)
    summary=dict(model_id=int(mid),recommendation_date=str(origin.date()),records=len(out),target_service_level=service_level,calibration_records=len(val),database_status='loaded' if write_db else 'skipped',actions=out.recommended_action.value_counts().to_dict(),totals={c:float(out[c].sum()) for c in ['current_cash','predicted_demand','safety_stock','recommended_cash','recommended_refill','potential_excess_cash','capacity_shortfall']})
    (reports/'optimization_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    logger.success('Generated {} cash recommendations',len(out))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--no-db-write',action='store_true'); p.add_argument('--service-level',type=float,default=.95); a=p.parse_args()
    try: main(not a.no_db_write,a.service_level)
    except Exception: logger.exception('Cash optimization failed'); raise
