from datetime import date
from decimal import Decimal
from time import perf_counter
from typing import Annotated, Literal
import json
from fastapi import FastAPI, Depends, Query, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from config.api_config import API_PREFIX, DEFAULT_LIMIT, MAX_LIMIT
from config.logging_config import get_logger
from src.api.repository import Repository, get_repository
from src.api.schemas import Page

logger = get_logger('api')
app = FastAPI(title='ATM-CashIQ API', version='1.0.0')
Repo = Annotated[Repository, Depends(get_repository)]
Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]
Offset = Annotated[int, Query(ge=0)]
Risk = Literal['Low','Medium','High','Critical']

@app.middleware('http')
async def log_request(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    logger.info('{} {} {} {:.1f}ms', request.method, request.url.path, response.status_code, (perf_counter()-start)*1000)
    return response

@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    logger.error('Database query failed: {}', type(exc).__name__)
    return JSONResponse(status_code=503, content={'detail':'Database unavailable or query failed'})

def clean(**kwargs):
    return {k:v for k,v in kwargs.items() if v is not None}

@app.get(API_PREFIX+'/health', tags=['Health'])
def health(repo: Repo):
    repo.rows('SELECT 1 AS ok')
    return {'status':'ok','database':'connected'}

ATM_SQL = 'SELECT a.*, l.city,l.state,l.area_name,l.location_type,l.latitude,l.longitude,l.population_density FROM atm_master a JOIN locations l ON l.location_id=a.location_id'
@app.get(API_PREFIX+'/atms', response_model=Page, tags=['ATMs'])
def atms(repo: Repo, status: Literal['Active','Inactive','Maintenance']|None=None, location_type: str|None=None, limit: Limit=DEFAULT_LIMIT, offset: Offset=0):
    return repo.page(ATM_SQL,clean(**{'a.atm_status':status,'l.location_type':location_type}),'a.atm_id',limit,offset)

@app.get(API_PREFIX+'/atms/{atm_id}', tags=['ATMs'])
def atm(atm_id: str, repo: Repo):
    rows=repo.rows(ATM_SQL+' WHERE a.atm_id=:id',{'id':atm_id})
    if not rows: raise HTTPException(404,'ATM not found')
    return rows[0]

@app.get(API_PREFIX+'/atms/{atm_id}/history', response_model=Page, tags=['ATMs'])
def history(atm_id: str, repo: Repo, start_date: date|None=None,end_date: date|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    if start_date and end_date and start_date>end_date: raise HTTPException(422,'Invalid date range')
    sql='SELECT t.*, t.total_withdrawal_amount+t.unmet_demand_amount AS cash_demand,b.opening_cash,b.closing_cash,b.replenished_cash FROM atm_daily_transactions t LEFT JOIN atm_daily_cash_balance b ON b.atm_id=t.atm_id AND b.balance_date=t.transaction_date WHERE t.atm_id=:id AND (:start IS NULL OR t.transaction_date>=:start) AND (:end IS NULL OR t.transaction_date<=:end) ORDER BY t.transaction_date LIMIT :limit OFFSET :offset'
    rows=repo.rows(sql,dict(id=atm_id,start=start_date,end=end_date,limit=limit,offset=offset))
    return dict(items=rows,limit=limit,offset=offset,returned=len(rows))

@app.get(API_PREFIX+'/models', response_model=Page,tags=['Models'])
def models(repo: Repo, is_active: bool|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return repo.page('SELECT model_id,model_name,model_version,training_start_date,training_end_date,evaluation_start_date,evaluation_end_date,mae,rmse,wape,is_active,trained_at FROM model_registry',clean(is_active=is_active),'model_id DESC',limit,offset)

def forecast_page(repo,atm_id,model_id,forecast_run_date,limit,offset):
    return repo.page('SELECT * FROM atm_demand_forecast',clean(atm_id=atm_id,model_id=model_id,forecast_run_date=forecast_run_date),'forecast_run_date DESC,model_id,atm_id,forecast_date',limit,offset)

@app.get(API_PREFIX+'/forecasts',response_model=Page,tags=['Forecasts'])
def forecasts(repo: Repo,atm_id: str|None=None,model_id: int|None=None,forecast_run_date: date|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return forecast_page(repo,atm_id,model_id,forecast_run_date,limit,offset)

@app.get(API_PREFIX+'/forecasts/{atm_id}',response_model=Page,tags=['Forecasts'])
def forecast_atm(atm_id: str,repo: Repo,model_id: int|None=None,forecast_run_date: date|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return forecast_page(repo,atm_id,model_id,forecast_run_date,limit,offset)

@app.get(API_PREFIX+'/recommendations',response_model=Page,tags=['Optimization'])
def recommendations(repo: Repo,atm_id: str|None=None,model_id: int|None=None,forecast_run_date: date|None=None,risk_level: Risk|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return repo.page('SELECT r.*,f.atm_id,f.model_id,f.forecast_run_date FROM atm_cash_recommendations r JOIN atm_demand_forecast f ON f.forecast_id=r.forecast_id',clean(**{'f.atm_id':atm_id,'f.model_id':model_id,'f.forecast_run_date':forecast_run_date,'r.risk_level':risk_level}),'r.recommendation_date DESC,r.recommendation_id',limit,offset)

# Explicit scenario keys avoid accidentally mixing budgets or model runs.
@app.get(API_PREFIX+'/replenishment',response_model=Page,tags=['Optimization'])
def replenishment(repo: Repo,model_id: int,plan_date: date,budget: Annotated[Decimal,Query(ge=0)],emergency_enabled: bool=True,atm_id: str|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return repo.page('SELECT * FROM atm_replenishment_plan',clean(model_id=model_id,plan_date=plan_date,budget=budget,emergency_enabled=emergency_enabled,atm_id=atm_id),'atm_id,horizon',limit,offset)

def risk_page(repo,table,model_id,plan_date,budget,emergency_enabled,atm_id,risk_level,limit,offset):
    return repo.page('SELECT * FROM '+table,clean(model_id=model_id,plan_date=plan_date,budget=budget,emergency_enabled=emergency_enabled,atm_id=atm_id,risk_level=risk_level),'atm_id'+(',horizon' if table=='atm_daily_stockout_risk' else ''),limit,offset)

@app.get(API_PREFIX+'/risk',response_model=Page,tags=['Risk'])
def risk(repo: Repo,model_id: int,plan_date: date,budget: Annotated[Decimal,Query(ge=0)],emergency_enabled: bool=True,atm_id: str|None=None,risk_level: Risk|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return risk_page(repo,'atm_stockout_risk',model_id,plan_date,budget,emergency_enabled,atm_id,risk_level,limit,offset)

@app.get(API_PREFIX+'/risk/daily',response_model=Page,tags=['Risk'])
def daily_risk(repo: Repo,model_id: int,plan_date: date,budget: Annotated[Decimal,Query(ge=0)],emergency_enabled: bool=True,atm_id: str|None=None,risk_level: Risk|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    return risk_page(repo,'atm_daily_stockout_risk',model_id,plan_date,budget,emergency_enabled,atm_id,risk_level,limit,offset)

@app.get(API_PREFIX+'/simulation',response_model=Page,tags=['Simulation'])
def simulation(repo: Repo,start_date: date|None=None,end_date: date|None=None,budget: Annotated[Decimal,Query(ge=0)]|None=None,scenario: Literal['historical','optimized']|None=None,limit: Limit=DEFAULT_LIMIT,offset: Offset=0):
    page=repo.page('SELECT * FROM atm_simulation_results',clean(start_date=start_date,end_date=end_date,budget=budget,scenario=scenario),'start_date DESC,end_date DESC,scenario,budget',limit,offset)
    for row in page['items']:
        if isinstance(row['metrics_json'],(str,bytes)): row['metrics_json']=json.loads(row['metrics_json'])
    return page

@app.get(API_PREFIX+'/dashboard/summary',tags=['Dashboard'])
def dashboard(repo: Repo,model_id: int,plan_date: date,budget: Annotated[Decimal,Query(ge=0)],emergency_enabled: bool=True):
    params=dict(model_id=model_id,plan_date=plan_date,budget=budget,emergency_enabled=emergency_enabled)
    risk=repo.rows('SELECT COUNT(*) AS atm_count, AVG(probability_before) AS mean_probability_before, AVG(probability_after) AS mean_probability_after, SUM(expected_unmet) AS expected_unmet, SUM(expected_unmet_before) AS expected_unmet_before, SUM(CASE WHEN risk_level=\'Critical\' THEN 1 ELSE 0 END) AS critical_atms FROM atm_stockout_risk WHERE model_id=:model_id AND plan_date=:plan_date AND budget=:budget AND emergency_enabled=:emergency_enabled',params)[0]
    forecast=repo.rows('SELECT COUNT(*) AS forecast_records,SUM(predicted_demand) AS predicted_demand FROM atm_demand_forecast WHERE model_id=:model_id AND forecast_run_date=:plan_date',params)[0]
    return {'scenario':params,'risk':risk,'forecast':forecast}
