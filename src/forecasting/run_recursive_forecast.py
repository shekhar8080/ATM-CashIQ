import json
import argparse
import joblib
import pandas as pd
from sqlalchemy import text
from config.settings import BASE_DIR, TOTAL_ATMS, FORECAST_HORIZON
from config.feature_config import STATIC_NUMERIC_FEATURES, CATEGORICAL_FEATURES, CALENDAR_FEATURES, TRAIN_END_DATE, VALIDATION_END_DATE, TEST_END_DATE
from config.logging_config import get_logger
from database.connection import engine
from src.forecasting.recursive_forecast import recursive_predict, backtest, calibrate, add_bounds
from src.forecasting.baseline_metrics import calculate_metrics
logger=get_logger('forecasting')


def main(write_db=True):
    with engine.connect() as conn:
        active=conn.execute(text('SELECT model_id,model_name,model_version,model_path FROM model_registry WHERE is_active=1')).mappings().all()
        if len(active)!=1 or active[0]['model_name']!='LightGBM':
            raise ValueError('Expected exactly one active LightGBM model')
        record=dict(active[0])
        raw=pd.read_sql(text('SELECT * FROM vw_atm_feature_base ORDER BY transaction_date,atm_id'),conn,parse_dates=['transaction_date'])
        calendar=pd.read_sql(text('SELECT * FROM calendar_dim ORDER BY calendar_date'),conn,parse_dates=['calendar_date']).set_index('calendar_date')
    path=(BASE_DIR / record['model_path']).resolve()
    if not path.is_relative_to(BASE_DIR.resolve()) or not path.is_file():
        raise ValueError('Invalid registered model path')
    model=joblib.load(path)
    static_cols=[c for c in CATEGORICAL_FEATURES if c!='atm_id']+STATIC_NUMERIC_FEATURES
    static=raw[['atm_id']+static_cols].drop_duplicates().set_index('atm_id')
    history=raw.pivot(index='transaction_date',columns='atm_id',values='cash_demand').sort_index().astype(float)
    static[STATIC_NUMERIC_FEATURES]=static[STATIC_NUMERIC_FEATURES].astype(float)
    if not static.index.is_unique or len(history.columns)!=TOTAL_ATMS or history.index[-1]!=pd.Timestamp(TEST_END_DATE):
        raise ValueError('Unexpected ATM coverage, static attributes or historical cutoff')
    if not calendar.index.is_unique or calendar[CALENDAR_FEATURES].isna().any().any():
        raise ValueError('Invalid calendar')
    horizon=FORECAST_HORIZON
    logger.info('Calibrating recursive intervals on validation period')
    val=backtest(model,history,static,calendar,pd.Timestamp(TRAIN_END_DATE)+pd.Timedelta(days=1),VALIDATION_END_DATE,horizon)
    offsets=calibrate(val)
    logger.info('Evaluating fixed-origin recursive forecasts on test period')
    test=add_bounds(backtest(model,history,static,calendar,pd.Timestamp(VALIDATION_END_DATE)+pd.Timedelta(days=1),TEST_END_DATE,horizon),offsets)
    test['covered']=(test.actual_demand>=test.lower_bound)&(test.actual_demand<=test.upper_bound)
    metrics=pd.DataFrame([{'forecast_horizon':int(k),'records':len(g),**calculate_metrics(g.actual_demand,g.predicted_demand),'coverage_pct':100*g.covered.mean()} for k,g in test.groupby('forecast_horizon')])
    future=add_bounds(recursive_predict(model,history,static,calendar,history.index[-1],horizon),offsets)
    future['model_id']=record['model_id']
    if len(future)!=TOTAL_ATMS*horizon or future.duplicated(['atm_id','forecast_date']).any():
        raise ValueError('Unexpected forecast output')
    reports=BASE_DIR/'reports'/'recursive_forecast'; reports.mkdir(parents=True,exist_ok=True)
    predictions=BASE_DIR/'data'/'predictions'; predictions.mkdir(parents=True,exist_ok=True)
    future.to_csv(predictions/'future_demand_forecast.csv',index=False)
    test.to_csv(predictions/'recursive_test_predictions.csv',index=False)
    metrics.to_csv(reports/'horizon_metrics.csv',index=False)
    offsets.to_csv(reports/'interval_offsets.csv')
    if write_db:
        rows=[]
        for r in future.to_dict('records'):
            for c in ('forecast_run_date','forecast_date'): r[c]=r[c].date()
            for c in ('predicted_demand','lower_bound','upper_bound'): r[c]=round(float(r[c]),2)
            rows.append(r)
        with engine.begin() as conn:
            conn.execute(text('''INSERT INTO atm_demand_forecast (atm_id,model_id,forecast_run_date,forecast_date,forecast_horizon,predicted_demand,lower_bound,upper_bound) VALUES (:atm_id,:model_id,:forecast_run_date,:forecast_date,:forecast_horizon,:predicted_demand,:lower_bound,:upper_bound) ON DUPLICATE KEY UPDATE forecast_horizon=VALUES(forecast_horizon),predicted_demand=VALUES(predicted_demand),lower_bound=VALUES(lower_bound),upper_bound=VALUES(upper_bound)'''),rows)
    summary={'model':record['model_name'],'model_id':record['model_id'],'model_version':record['model_version'],'forecast_run_date':str(history.index[-1].date()),'forecast_records':len(future),'calibration_records':len(val),'test_records':len(test),'nominal_interval_pct':90,'test_coverage_pct':float(100*test.covered.mean()),'test_metrics':calculate_metrics(test.actual_demand,test.predicted_demand),'database_status':'loaded' if write_db else 'skipped'}
    (reports/'forecast_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    logger.success('Generated {} forecasts | recursive test WAPE {:.2f}% | coverage {:.2f}%',len(future),summary['test_metrics']['wape'],summary['test_coverage_pct'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--no-db-write',action='store_true'); args=parser.parse_args()
    try: main(not args.no_db_write)
    except Exception:
        logger.exception('Recursive forecasting failed'); raise
