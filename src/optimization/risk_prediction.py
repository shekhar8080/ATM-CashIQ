import numpy as np
import pandas as pd


def residual_blocks(frame):
    keys = ['atm_id', 'forecast_run_date', 'forecast_horizon']
    if frame.duplicated(keys).any():
        raise ValueError('Duplicate residual keys')
    if not np.allclose(frame.residual, frame.actual_demand-frame.predicted_demand, atol=.01, rtol=0):
        raise ValueError('Residual mismatch')
    p = frame.pivot(index=keys[:2], columns=keys[2], values='residual')
    if list(p.columns) != list(range(1,8)) or not np.isfinite(p.to_numpy()).all():
        raise ValueError('Incomplete residual blocks')
    return {a: g.to_numpy(dtype=float) for a,g in p.groupby(level=0)}


def simulate(demand, refill, cash, capacity):
    demand = np.asarray(demand, dtype=float)
    refill = np.asarray(refill, dtype=float)
    if demand.ndim != 2 or demand.shape[1] != 7 or not len(demand) or refill.shape != (7,):
        raise ValueError('Expected scenarios by seven days')
    if not np.isfinite(demand).all() or not np.isfinite(refill).all() or not np.isfinite([cash,capacity]).all() or (demand<0).any() or (refill<0).any() or not 0<=cash<=capacity or capacity<=0:
        raise ValueError('Invalid cash inputs')
    balance = np.full(len(demand), cash, dtype=float)
    shortage = np.zeros_like(demand)
    delivered = np.zeros_like(demand)
    for d in range(7):
        delivered[:,d] = np.minimum(refill[d], np.maximum(0,capacity-balance))
        available = balance + delivered[:,d]
        shortage[:,d] = np.maximum(0,demand[:,d]-available)
        balance = np.maximum(0,available-demand[:,d])
    return shortage, delivered


def risk_level(p):
    if not 0<=p<=1: raise ValueError('Invalid probability')
    return 'Low' if p<.1 else 'Medium' if p<.3 else 'High' if p<.6 else 'Critical'


def estimate(pred, refill, cash, capacity, blocks, n, rng):
    if n<=0 or len(blocks)==0: raise ValueError('Missing simulations or blocks')
    scenarios = np.maximum(0,np.asarray(pred)+blocks[rng.integers(len(blocks),size=n)])
    before,_ = simulate(scenarios,np.zeros(7),cash,capacity)
    after,delivered = simulate(scenarios,refill,cash,capacity)
    return before,after,delivered
