import numpy as np
import pandas as pd
from config.feature_config import (FEATURE_COLUMNS, LAG_DAYS, ROLLING_WINDOWS, ROLLING_STATS, EWM_SPANS, STATIC_NUMERIC_FEATURES, CATEGORICAL_FEATURES, CALENDAR_FEATURES)


def build_day(history, static, calendar):
    """History: date-indexed demand, columns ATM IDs; calendar: one future day."""
    if len(history) < max(LAG_DAYS + ROLLING_WINDOWS + EWM_SPANS):
        raise ValueError('Insufficient demand history')
    out = static.loc[history.columns].copy()
    out['atm_id'] = out.index
    for c in CALENDAR_FEATURES:
        out[c] = calendar[c]
    for name, value, period in [('day_of_week', calendar['day_of_week'], 7), ('month', calendar['month_number'], 12)]:
        out[name+'_sin'] = np.sin(2*np.pi*(value-1)/period)
        out[name+'_cos'] = np.cos(2*np.pi*(value-1)/period)
    for name, a, b in [('salary_weekend','is_salary_day','is_weekend'),('festival_weekend','is_festival','is_weekend'),('salary_festival','is_salary_day','is_festival')]:
        out[name] = calendar[a]*calendar[b]
    for lag in LAG_DAYS:
        out[f'lag_{lag}'] = history.iloc[-lag]
    for window in ROLLING_WINDOWS:
        for stat in ROLLING_STATS:
            out[f'rolling_{stat}_{window}'] = getattr(history.tail(window), stat)()
    for span in EWM_SPANS:
        out[f'ewm_{span}'] = history.ewm(span=span, adjust=False, min_periods=span).mean().iloc[-1]
    for n in (1,7):
        prior = history.iloc[-1-n]
        out[f'demand_growth_{n}'] = ((history.iloc[-1]-prior)/prior.replace(0,np.nan)).fillna(0)
    out = out[FEATURE_COLUMNS]
    if out.isna().any().any() or not np.isfinite(out.select_dtypes(include='number')).all().all():
        raise ValueError('Invalid future features')
    return out


def recursive_predict(model, history, static, calendar, origin, horizon=7):
    origin = pd.Timestamp(origin)
    h = history.loc[:origin].copy()
    if h.empty or h.index[-1] != origin or h.isna().any().any() or not np.isfinite(h).all().all() or (h<0).any().any():
        raise ValueError('Invalid history at forecast origin')
    if not h.index.equals(pd.date_range(h.index[0], origin)):
        raise ValueError('History must be daily and contiguous')
    rows = []
    for step in range(1,horizon+1):
        day = origin + pd.Timedelta(days=step)
        features = build_day(h, static, calendar.loc[day])
        pred = np.maximum(0, np.asarray(model.predict(features), dtype=float))
        if pred.shape != (len(h.columns),) or not np.isfinite(pred).all():
            raise ValueError('Invalid model predictions')
        rows.append(pd.DataFrame({'atm_id':h.columns,'forecast_run_date':origin,'forecast_date':day,'forecast_horizon':step,'predicted_demand':pred}))
        h.loc[day] = pred
    return pd.concat(rows, ignore_index=True)


def backtest(model, history, static, calendar, start, end, horizon=7):
    rows=[]
    for origin in pd.date_range(pd.Timestamp(start)-pd.Timedelta(days=1), pd.Timestamp(end)-pd.Timedelta(days=horizon), freq=f'{horizon}D'):
        p=recursive_predict(model,history,static,calendar,origin,horizon)
        p['actual_demand']=[history.at[d,a] for d,a in zip(p.forecast_date,p.atm_id)]
        p['residual']=p.actual_demand-p.predicted_demand
        rows.append(p)
    if not rows:
        raise ValueError('No complete backtest windows')
    return pd.concat(rows,ignore_index=True)


def calibrate(residuals):
    return residuals.groupby('forecast_horizon').residual.quantile([.05,.95]).unstack().rename(columns={.05:'lower_offset',.95:'upper_offset'})


def add_bounds(predictions, offsets):
    p=predictions.merge(offsets,left_on='forecast_horizon',right_index=True,validate='many_to_one',how='left')
    if p[['lower_offset','upper_offset']].isna().any().any():
        raise ValueError('Missing interval calibration')
    p['lower_bound']=np.maximum(0,p.predicted_demand+np.minimum(0,p.lower_offset))
    p['upper_bound']=p.predicted_demand+np.maximum(0,p.upper_offset)
    return p.drop(columns=['lower_offset','upper_offset'])
