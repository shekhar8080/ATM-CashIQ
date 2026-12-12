import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine,text
from sqlalchemy.exc import OperationalError
from src.api.main import app
from src.api.repository import Repository,get_repository

@pytest.fixture
def client():
    class Fake:
        def rows(self,sql,params=None):
            if 'SELECT 1' in sql: return [{'ok':1}]
            return []
        def page(self,sql,filters,order,limit,offset):
            return dict(items=[filters],limit=limit,offset=offset,returned=1)
    app.dependency_overrides[get_repository]=lambda:Fake()
    with TestClient(app) as c: yield c
    app.dependency_overrides.clear()

def test_health(client): assert client.get('/api/v1/health').json()['database']=='connected'
def test_pagination(client): assert client.get('/api/v1/atms?limit=0').status_code==422
def test_atm_missing(client): assert client.get('/api/v1/atms/unknown').status_code==404
def test_forecast_filter(client): assert client.get('/api/v1/forecasts/ATM001?model_id=1').json()['items'][0]['atm_id']=='ATM001'
def test_risk_requires_scenario(client): assert client.get('/api/v1/risk').status_code==422
def test_risk_filter(client):
    r=client.get('/api/v1/risk?model_id=1&plan_date=2026-11-30&budget=30000000&risk_level=Critical')
    assert r.status_code==200 and r.json()['items'][0]['risk_level']=='Critical'
def test_bad_dates(client): assert client.get('/api/v1/atms/A/history?start_date=2026-12-01&end_date=2026-01-01').status_code==422
def test_openapi(client): assert '/api/v1/dashboard/summary' in client.get('/openapi.json').json()['paths']
def test_repository_bound_parameters():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE sample (id TEXT)'))
        c.execute(text("INSERT INTO sample VALUES ('A'),('B')"))
    repo=Repository(engine)
    assert repo.page('SELECT * FROM sample',{'id':'A'},'id',10,0)['items']==[{'id':'A'}]
    assert repo.page('SELECT * FROM sample',{'id':"A' OR 1=1 --"},'id',10,0)['returned']==0
