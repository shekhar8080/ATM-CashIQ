import argparse
import csv
import json
from decimal import Decimal
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from .checks import check, database_checks, api_checks

class Response:
    def __init__(self, status, body): self.status_code, self.body = status, body
    def json(self): return json.loads(self.body)
    def raise_for_status(self):
        if self.status_code != 200: raise ValueError('HTTP failure')

def main():
    from config.settings import BASE_DIR, TOTAL_ATMS, FORECAST_HORIZON
    from config.feature_config import TEST_END_DATE
    from config.logging_config import get_logger
    from config.api_config import API_PREFIX
    from database.connection import engine
    from sqlalchemy import text
    logger = get_logger('qa')
    parser = argparse.ArgumentParser()
    parser.add_argument('--budget', type=Decimal, default=Decimal('30000000'))
    parser.add_argument('--allow-emergency', action='store_true')
    parser.add_argument('--api-url', default='http://127.0.0.1:8000'+API_PREFIX)
    args = parser.parse_args()
    if not args.budget.is_finite() or args.budget < 0 or FORECAST_HORIZON != 7:
        parser.error('Expected nonnegative finite budget and seven-day horizon')
    results=[]
    p=dict(d=TEST_END_DATE,b=args.budget,e=int(args.allow_emergency))
    def read(sql, params):
        with engine.connect() as c: return c.execute(text(sql),params).scalar()
    try:
        p['m']=read('SELECT model_id FROM model_registry WHERE is_active=1',{})
        if p['m'] is None: raise ValueError('No active model')
    except Exception as exc:
        results.append(dict(name='model discovery',expected='active model',actual=type(exc).__name__,status='ERROR',elapsed_ms=0))
    else:
        database_checks(read,p,TOTAL_ATMS,FORECAST_HORIZON,results)
        def get(path,params):
            url=args.api_url.rstrip('/')+path+'?'+urlencode(params)
            try:
                with urlopen(url,timeout=30) as r: return Response(r.status,r.read())
            except HTTPError as e: return Response(e.code,e.read())
        api_checks(get,p,TOTAL_ATMS,FORECAST_HORIZON,results)
    out=BASE_DIR/'reports'/'qa'; out.mkdir(parents=True,exist_ok=True)
    summary=dict(timestamp=datetime.now(timezone.utc).isoformat(),scenario=p,checks=len(results),passed=sum(r['status']=='PASS' for r in results),failed=sum(r['status']!='PASS' for r in results),results=results)
    (out/'qa_summary.json').write_text(json.dumps(summary,default=str,indent=2),encoding='utf-8')
    for filename, rows in [('integration_results.csv',results),('defect_tracker.csv',[r for r in results if r['status']!='PASS'])]:
        with (out/filename).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=['name','expected','actual','status','elapsed_ms']); w.writeheader(); w.writerows(rows)
    for r in results: logger.info('{} | {} | {} ms',r['status'],r['name'],r['elapsed_ms'])
    logger.info('QA: {}/{} passed',summary['passed'],summary['checks'])
    return int(summary['failed']>0)

if __name__=='__main__': raise SystemExit(main())
