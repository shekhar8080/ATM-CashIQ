import pandas as pd
import pytest
from src.evaluation.cash_simulator import replay_day
from src.evaluation.business_metrics import metrics
from src.evaluation.budget_analysis import run_scenario

def test_shortage():
    x=replay_day(10,5,20,30); assert x['unmet']==5 and x['closing_cash']==0

def test_capacity():
    x=replay_day(20,20,5,30); assert x['refill']==10 and x['closing_cash']==25

def test_invalid():
    with pytest.raises(ValueError): replay_day(31,0,1,30)

def test_metrics():
    x=pd.DataFrame([dict(**replay_day(10,0,20,30),date='2026-09-01',visits=0,emergency_visits=0,refill_cost=0)])
    assert metrics(x)['fulfillment_pct']==50

def test_continuity_and_no_actual_in_solver():
    dates=pd.date_range('2026-09-01',periods=14)
    f=pd.DataFrame(dict(atm_id='A',forecast_date=dates,forecast_run_date=[dates[0]-pd.Timedelta(days=1)]*7+[dates[6]]*7,forecast_horizon=list(range(1,8))*2,predicted_demand=1,actual_demand=2))
    calls=[]
    def solver(atms,demand,budget,emergency):
        calls.append(atms['A']['cash']); assert demand['A']==[1]*7
        return [dict(atm_id='A',horizon=h,refill=0) for h in range(1,8)]
    x=run_scenario(f,{'A':dict(capacity=100,minimum=0,lead=1,cost=1)},{'A':20},0,{1:0},solver)
    assert calls==[20,6] and x.closing_cash.iloc[-1]==0
