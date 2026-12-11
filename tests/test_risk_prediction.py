import numpy as np
import pandas as pd
import pytest
from src.optimization.risk_prediction import simulate,estimate,risk_level,residual_blocks

def test_no_shortage():
    u,_=simulate(np.ones((2,7))*10,np.zeros(7),70,100)
    assert not u.any()

def test_shortage():
    u,_=simulate(np.ones((2,7))*10,np.zeros(7),15,100)
    assert u[0].tolist()==[0,5,10,10,10,10,10]

def test_capacity():
    u,r=simulate(np.zeros((2,7)),np.ones(7)*50,90,100)
    assert r[0].tolist()==[10,0,0,0,0,0,0]

def test_refill_reduces_risk():
    b,a,_=estimate(np.ones(7)*10,np.ones(7)*10,0,100,np.zeros((3,7)),100,np.random.default_rng(42))
    assert b.sum()==7000 and a.sum()==0

def test_thresholds():
    assert [risk_level(x) for x in [0,.1,.3,.6,1]]==['Low','Medium','High','Critical','Critical']

def test_invalid():
    with pytest.raises(ValueError): simulate(np.ones((1,7)),np.zeros(7),101,100)

def test_blocks():
    f=pd.DataFrame(dict(atm_id=['A']*7,forecast_run_date=['2026-01-01']*7,forecast_horizon=range(1,8),actual_demand=range(1,8),predicted_demand=[0]*7,residual=range(1,8)))
    assert residual_blocks(f)['A'].tolist()==[[1,2,3,4,5,6,7]]
    with pytest.raises(ValueError): residual_blocks(f.iloc[:-1])
