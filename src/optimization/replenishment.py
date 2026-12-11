"""Seven-day deterministic cash planning; arrivals precede demand."""
from decimal import Decimal, ROUND_HALF_UP, ROUND_FLOOR
import math
import numpy as np
from config.logging_config import get_logger

logger = get_logger("optimization")

SCALE = 1000.0  # solver units: thousands of rupees


def cents(value):
    return int((Decimal(str(value))*100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def budget_cents(value):
    return int((Decimal(str(value))*100).to_integral_value(rounding=ROUND_FLOOR))


def solve_plan(atms, demand, budget, emergency=False):
    import pulp as p
    ids = sorted(atms)
    days = range(7)
    if not ids or set(ids) != set(demand) or not math.isfinite(budget) or budget < 0:
        raise ValueError('Invalid budget or ATM coverage')
    m = p.LpProblem('replenishment', p.LpMinimize)
    keys = [(i,d) for i in ids for d in days]
    refill = p.LpVariable.dicts('refill', keys, lowBound=0)
    visit = p.LpVariable.dicts('visit', keys, cat='Binary')
    close = p.LpVariable.dicts('close', keys, lowBound=0)
    unmet = p.LpVariable.dicts('unmet', keys, lowBound=0)
    shortage = p.LpVariable.dicts('shortage', keys, cat='Binary')
    buffer = p.LpVariable.dicts('buffer_gap', keys, lowBound=0)
    for i in ids:
        a = atms[i]
        if not all(np.isfinite([a['capacity'],a['cash'],a['target'],a['cost'],a['lead']])) or not 0 <= a['cash'] <= a['capacity'] or not 0 <= a['target'] <= a['capacity'] or a['capacity'] <= 0 or a['cost'] < 0 or a['lead'] not in range(8):
            raise ValueError(f'Invalid ATM {i}')
        if len(demand[i]) != 7 or not np.isfinite(demand[i]).all() or min(demand[i]) < 0:
            raise ValueError(f'Invalid demand {i}')
        cap = cents(a['capacity'])/100/SCALE
        target = cents(a['target'])/100/SCALE
        for d in days:
            k = (i,d)
            opening = cents(a['cash'])/100/SCALE if d == 0 else close[i,d-1]
            need = cents(demand[i][d])/100/SCALE
            m += refill[k] <= cap*visit[k]
            if d < a['lead'] and not (emergency and a['critical']):
                m += refill[k] == 0
            m += opening + refill[k] <= cap
            m += close[k] == opening + refill[k] - need + unmet[k]
            # Closing cash and unmet demand cannot both be positive.
            m += unmet[k] <= need*shortage[k]
            m += close[k] <= cap*(1-shortage[k])
            m += buffer[k] >= target-opening-refill[k]
    m += p.lpSum(refill.values()) <= budget_cents(budget)/100/SCALE
    objectives = [p.lpSum(unmet[i,d] for i,d in keys if atms[i]['critical']),
                  p.lpSum(unmet.values()),
                  p.lpSum(atms[i]['cost']*visit[i,d]+SCALE*(.0005*close[i,d]+.01*buffer[i,d]) for i,d in keys)]
    strict_solver = p.PULP_CBC_CMD(msg=True, timeLimit=120)
    cost_solver = p.PULP_CBC_CMD(msg=True, timeLimit=60, gapRel=0.01)
    if not strict_solver.available() or not cost_solver.available():
        raise RuntimeError('CBC solver unavailable')
    for j, obj in enumerate(objectives):
        if j == 0 and not any(atms[i]['critical'] for i in ids):
            continue
        logger.info('Starting optimization stage {}', j)
        m.setObjective(obj)
        status = m.solve(strict_solver if j < 2 else cost_solver)
        optimal = status == p.LpStatusOptimal and m.sol_status == p.LpSolutionOptimal
        feasible = status in (p.LpStatusOptimal, p.LpStatusNotSolved) and m.sol_status == p.LpSolutionIntegerFeasible
        logger.info('Stage {} | Status: {} | Solution status: {}', j, p.LpStatus[status], m.sol_status)
        if j < 2:
            if not optimal:
                raise RuntimeError(f'Solver stage {j}: {p.LpStatus[status]} / {m.sol_status}')
            objective_value = float(p.value(obj) or 0)

            # Allow small numerical differences between solver stages.
            objective_tolerance_rupees = 1.0
            objective_tolerance = objective_tolerance_rupees / SCALE

            m += obj <= objective_value + objective_tolerance

            logger.success(
                "Stage {} optimal | Objective: {:.6f} | Tolerance: INR {:.2f}",
                j,
                objective_value,
                objective_tolerance_rupees
            )
        elif optimal:
            logger.success('Stage {} solution accepted at configured 1% relative gap; exact optimality not guaranteed', j)
        elif feasible:
            logger.warning('Stage {} feasible solution accepted; global cost optimality not proven', j)
        else:
            raise RuntimeError(f'Solver stage {j}: {p.LpStatus[status]} / {m.sol_status}')
    # Replay the proposed arrivals in integer paise, preserving all physical constraints.
    remaining = budget_cents(budget)
    balances = {i:cents(atms[i]['cash']) for i in ids}
    rows = []
    for d in days:
        for i in sorted(ids,key=lambda i:(not atms[i]['critical'],i)):
            a = atms[i]; k = (i,d)
            raw = float(p.value(refill[k]))*SCALE
            if not math.isfinite(raw) or raw < -.1:
                raise RuntimeError(f'Invalid solver refill {k}: {raw}')
            opening = balances[i]; cap = cents(a['capacity']); need = cents(demand[i][d])
            proposed = max(0,cents(raw))
            allowed = d >= a['lead'] or (emergency and a['critical'])
            r = min(proposed, remaining, cap-opening) if allowed else 0
            if abs(r-proposed) > 100:
                raise RuntimeError(f'Material solver refill adjustment {k}')
            remaining -= r
            available = opening+r
            u = max(0,need-available); c = max(0,available-need)
            if abs(c/100-float(p.value(close[k]))*SCALE)>1 or abs(u/100-float(p.value(unmet[k]))*SCALE)>1:
                raise RuntimeError(f'Material solver balance adjustment {k}')
            balances[i] = c
            rows.append(dict(atm_id=i,horizon=d+1,opening_cash=opening/100,refill=r/100,predicted_demand=need/100,unmet_demand=u/100,closing_cash=c/100,capacity=cap/100,refill_cost=a['cost'] if r>0 else 0,lead_days=a['lead'],critical=a['critical']))
    rows.sort(key=lambda x:(x['atm_id'],x['horizon']))
    validate_plan(rows,atms,demand,budget,emergency)
    return rows


def validate_plan(rows, atms, demand, budget, emergency=False):
    if len(rows)!=7*len(atms) or {(r['atm_id'],r['horizon']) for r in rows}!={(i,d) for i in atms for d in range(1,8)}:
        raise ValueError('Plan coverage mismatch')
    total=0
    balances={i:cents(a['cash']) for i,a in atms.items()}
    for x in sorted(rows,key=lambda r:(r['atm_id'],r['horizon'])):
        i=x['atm_id']; a=atms[i]; d=x['horizon']-1
        o,r,n,u,c,cap=[cents(x[k]) for k in ('opening_cash','refill','predicted_demand','unmet_demand','closing_cash','capacity')]
        if min(o,r,n,u,c,cap)<0 or cap!=cents(a['capacity']) or o!=balances[i] or n!=cents(demand[i][d]) or o+r>cap or u!=max(0,n-o-r) or c!=max(0,o+r-n):
            raise ValueError(f'Physical cash reconciliation failed: {i}, day {d+1}')
        if r and d<a['lead'] and not (emergency and a['critical']):
            raise ValueError(f'Lead time violation: {i}, day {d+1}')
        balances[i]=c; total+=r
    if total>budget_cents(budget):
        raise ValueError('Budget exceeded')
