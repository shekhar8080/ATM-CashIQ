import pytest
import pandas as pd
from src.optimization.cash_policy import recommend,calibrate_cumulative

def test_refill():
    r=recommend([350,400],500,1500,100,2,{2:150}); assert r['recommended_refill']==400

def test_excess():
    assert recommend([100],500,1000,50,1,{1:50})['potential_excess_cash']==350

def test_capacity():
    r=recommend([800,800],500,1000,100,2,{2:100}); assert r['capacity_shortfall']==700 and r['recommended_cash']==1000

def test_emergency():
    assert recommend([500],100,1000,50,1,{1:100})['recommended_action']=='Emergency Refill'

def test_invalid():
    with pytest.raises(ValueError): recommend([100],100,1000,50,0,{1:10})

def test_calibration():
    v=pd.DataFrame(dict(atm_id=['A','A','B','B'],forecast_run_date=['x']*4,forecast_horizon=[1,2,1,2],residual=[10,20,30,40])); assert calibrate_cumulative(v,.5)=={1:20,2:50}
