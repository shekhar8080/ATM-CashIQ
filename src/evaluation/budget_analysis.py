import pandas as pd
from src.evaluation.cash_simulator import replay_day

def run_scenario(forecasts, master, initial, budget, offsets, solver, emergency=True):
    cash=dict(initial); rows=[]
    for origin,g in forecasts.groupby('forecast_run_date',sort=True):
        demand={a:h.sort_values('forecast_horizon').predicted_demand.tolist() for a,h in g.groupby('atm_id')}
        atms={}
        for a,p in demand.items():
            m=master[a]; lead=int(m['lead']); horizon=max(1,lead)
            atms[a]=dict(capacity=m['capacity'],lead=lead,cost=m['cost'],cash=cash[a],target=min(m['capacity'],max(m['minimum'],sum(p[:horizon])+offsets[horizon])),critical=cash[a]<p[0])
        plan=solver(atms,demand,budget,emergency)
        lookup={(r['atm_id'],r['horizon']):r for r in plan}
        if len(plan)!=len(lookup) or set(lookup)!={(a,h) for a in demand for h in range(1,8)}: raise ValueError('Plan coverage mismatch')
        if sum(r['refill'] for r in plan)>budget+.01: raise ValueError('Budget exceeded')
        for r in g.sort_values(['forecast_horizon','atm_id']).itertuples():
            a=r.atm_id; h=r.forecast_horizon; m=master[a]; planned=lookup[a,h]['refill']
            early=h-1<m['lead']
            if planned>0 and early and not (emergency and atms[a]['critical']): raise ValueError('Lead violation')
            x=replay_day(cash[a],planned,r.actual_demand,m['capacity']); cash[a]=x['closing_cash']
            visit=int(x['refill']>0); urgent=int(visit and early)
            rows.append(dict(atm_id=a,date=r.forecast_date,origin=origin,**x,visits=visit,emergency_visits=urgent,refill_cost=visit*m['cost']*(1.5 if urgent else 1)))
    return pd.DataFrame(rows)
