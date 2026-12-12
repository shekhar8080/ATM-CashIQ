import argparse
import json
from uuid import uuid4
from .orchestrator import plan, execute


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--budget', default='30000000')
    p.add_argument('--allow-emergency', action='store_true')
    p.add_argument('--skip-etl', action='store_true')
    p.add_argument('--dry-run', action='store_true')
    a=p.parse_args()
    tasks=plan(a.budget,a.allow_emergency,a.skip_etl)
    if a.dry_run:
        print(json.dumps(tasks,indent=2)); return
    from sqlalchemy import text
    from config.settings import BASE_DIR,TOTAL_ATMS,FORECAST_HORIZON
    from config.feature_config import TEST_END_DATE
    from config.logging_config import get_logger
    from database.connection import engine
    from datetime import date,timedelta
    logger=get_logger('pipeline')
    if FORECAST_HORIZON != 7: raise ValueError('Existing optimization requires seven days')
    run=str(uuid4()); origin=date.fromisoformat(TEST_END_DATE)
    params=dict(r=run,d=origin,b=a.budget,e=int(a.allow_emergency),s=int(a.skip_etl))
    def write(sql, **kw):
        with engine.begin() as c: c.execute(text(sql),dict(params,**kw))
    def read(sql):
        with engine.connect() as c: return c.execute(text(sql),params).scalar()
    class Audit:
        def start(self,name):
            write("INSERT INTO master_pipeline_task(run_id,task_name,status,started_at) VALUES(:r,:n,'Running',UTC_TIMESTAMP(3))",n=name)
        def finish(self,name,status,error):
            write('UPDATE master_pipeline_task SET status=:st,ended_at=UTC_TIMESTAMP(3),error_message=:err WHERE run_id=:r AND task_name=:n',n=name,st=status,err=error)
    def validate(name):
        if name in ('etl','features'):
            if read('SELECT MAX(transaction_date) FROM atm_daily_transactions') != origin: raise ValueError('Historical cutoff mismatch')
            if read('SELECT COUNT(*) FROM calendar_dim WHERE calendar_date > :d AND calendar_date <= DATE_ADD(:d, INTERVAL 7 DAY)') != 7: raise ValueError('Missing future calendar')
            return
        if read('SELECT COUNT(*) FROM model_registry WHERE is_active=1') != 1: raise ValueError('Active model changed')
        if read('SELECT model_id FROM model_registry WHERE is_active=1') != params['m']: raise ValueError('Active model changed')
        queries={
            'forecast': [('SELECT COUNT(*) FROM atm_demand_forecast WHERE model_id=:m AND forecast_run_date=:d',TOTAL_ATMS*7)],
            'cash': [('SELECT COUNT(*) FROM atm_cash_recommendations r JOIN atm_demand_forecast f ON f.forecast_id=r.forecast_id WHERE f.model_id=:m AND f.forecast_run_date=:d AND r.recommendation_date=:d AND f.forecast_horizon=1',TOTAL_ATMS)],
            'replenishment': [('SELECT COUNT(*) FROM atm_replenishment_plan WHERE model_id=:m AND plan_date=:d AND budget=:b AND emergency_enabled=:e',TOTAL_ATMS*7)],
            'risk': [('SELECT COUNT(*) FROM '+t+' WHERE model_id=:m AND plan_date=:d AND budget=:b AND emergency_enabled=:e',n) for t,n in [('atm_stockout_risk',TOTAL_ATMS),('atm_daily_stockout_risk',TOTAL_ATMS*7)]]}
        for sql,expected in queries[name]:
            if read(sql)!=expected: raise ValueError(f'{name}: unexpected row count')
    with engine.connect() as lock:
        if lock.execute(text("SELECT GET_LOCK('atm_cashiq_master_pipeline',0)")).scalar()!=1: raise RuntimeError('Pipeline already running')
        try:
            write("INSERT INTO master_pipeline_run(run_id,forecast_origin,budget,emergency_enabled,skip_etl,status,started_at) VALUES(:r,:d,:b,:e,:s,'Running',UTC_TIMESTAMP(3))")
            try:
                if read("SELECT COUNT(*) FROM model_registry WHERE is_active=1 AND model_name='LightGBM'")!=1 or read('SELECT COUNT(*) FROM model_registry WHERE is_active=1')!=1: raise ValueError('Expected one active LightGBM')
                params['m']=read('SELECT model_id FROM model_registry WHERE is_active=1')
                if a.skip_etl: validate('etl')
                execute(tasks,Audit(),validate,BASE_DIR,logger)
            except BaseException as exc:
                write("UPDATE master_pipeline_run SET status='Failed',ended_at=UTC_TIMESTAMP(3),error_message=:err WHERE run_id=:r",err=type(exc).__name__)
                raise
            write("UPDATE master_pipeline_run SET status='Success',ended_at=UTC_TIMESTAMP(3) WHERE run_id=:r")
            logger.success('Pipeline completed: {}',run)
        finally:
            lock.execute(text("SELECT RELEASE_LOCK('atm_cashiq_master_pipeline')"))

if __name__=='__main__': main()
