import numpy as np
import pandas as pd
from src.forecasting.recursive_forecast import recursive_predict, build_day, calibrate, add_bounds
from config.feature_config import CALENDAR_FEATURES, STATIC_NUMERIC_FEATURES

class Dummy:
    def predict(self,x): return x.lag_1.to_numpy()+10

def fixture():
    dates=pd.date_range('2026-01-01',periods=50)
    h=pd.DataFrame({'ATM001':np.arange(50)*100+100},index=dates)
    s=pd.DataFrame({'location_type':['Commercial'],'population_density':['High'],**{c:[100] for c in STATIC_NUMERIC_FEATURES}},index=['ATM001'])
    cal=pd.DataFrame(1,index=pd.date_range('2026-01-01',periods=60),columns=CALENDAR_FEATURES)
    return h,s,cal

def test_recursive():
    h,s,c=fixture(); p=recursive_predict(Dummy(),h,s,c,h.index[-1]); assert p.predicted_demand.tolist()==[5010,5020,5030,5040,5050,5060,5070]

def test_no_future_leakage():
    h,s,c=fixture(); origin=h.index[39]; p=recursive_predict(Dummy(),h,s,c,origin); h.loc[h.index>origin]=999999; q=recursive_predict(Dummy(),h,s,c,origin); pd.testing.assert_frame_equal(p,q)

def test_features():
    h,s,c=fixture(); x=build_day(h,s,c.iloc[-1]); assert x.lag_7.iloc[0]==4400; assert x.rolling_mean_7.iloc[0]==4700; assert x.rolling_std_7.iloc[0]==h.tail(7).std().iloc[0]

def test_bounds():
    r=pd.DataFrame({'forecast_horizon':[1]*3,'residual':[-20,0,30]}); p=pd.DataFrame({'forecast_horizon':[1],'predicted_demand':[5]}); q=add_bounds(p,calibrate(r)); assert q.lower_bound.iloc[0]==0; assert q.upper_bound.iloc[0]>5
