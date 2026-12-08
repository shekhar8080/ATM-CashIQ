import numpy as np
import pandas as pd


def calibrate_cumulative(val, service_level=.95):
    if not 0 < service_level < 1:
        raise ValueError('Invalid service level')
    keys=['atm_id','forecast_run_date']
    v=val.sort_values(keys+['forecast_horizon']).copy()
    if v.duplicated(keys+['forecast_horizon']).any() or not np.isfinite(v.residual).all():
        raise ValueError('Invalid calibration residuals')
    if not v.groupby(keys).forecast_horizon.apply(lambda s: list(s)==list(range(1,len(s)+1))).all():
        raise ValueError('Incomplete calibration windows')
    v['cumulative_error']=v.groupby(keys).residual.cumsum()
    return v.groupby('forecast_horizon').cumulative_error.quantile(service_level).clip(lower=0).to_dict()


def recommend(daily, current, capacity, minimum, lead, offsets):
    daily=np.asarray(daily,dtype=float)
    if not np.isfinite([current,capacity,minimum]).all() or not 0<=current<=capacity or not 0<=minimum<=capacity or capacity<=0:
        raise ValueError('Invalid cash constraints')
    if int(lead)!=lead or not 1<=lead<=len(daily) or lead not in offsets:
        raise ValueError('Unsupported lead time')
    if not np.isfinite(daily).all() or (daily<0).any():
        raise ValueError('Invalid demand')
    demand=float(daily[:int(lead)].sum()); safety=float(offsets[lead])
    if not np.isfinite(safety) or safety<0: raise ValueError('Invalid safety stock')
    required=max(minimum,demand+safety); target=min(capacity,required)
    refill=max(0,target-current); excess=max(0,current-target)
    risk='Critical' if current<daily[0] else 'High' if current<demand or required>capacity else 'Medium' if current<target else 'Low'
    action='Emergency Refill' if current<daily[0] else 'Refill' if refill>.005 else 'Reduce Next Refill' if excess>.005 else 'Maintain'
    return dict(current_cash=current,predicted_demand=demand,safety_stock=safety,recommended_cash=target,recommended_refill=refill,potential_excess_cash=excess,capacity_shortfall=max(0,required-capacity),risk_level=risk,recommended_action=action,stockout_probability=None)
