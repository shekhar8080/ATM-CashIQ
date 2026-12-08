import pytest
pytest.importorskip('pulp')
from src.optimization.replenishment import solve_plan

def fixture():
    return {'A':dict(capacity=100,cash=20,target=50,lead=1,cost=1,critical=True)}, {'A':[30]*7}

def test_budget():
    a,d=fixture(); r=solve_plan(a,d,80); assert sum(x['refill'] for x in r)<=80.1

def test_lead():
    a,d=fixture(); r=solve_plan(a,d,100); assert r[0]['refill']==0; assert r[0]['unmet_demand']==pytest.approx(10)

def test_emergency():
    a,d=fixture(); r=solve_plan(a,d,200,True); assert r[0]['unmet_demand']<.02

def test_capacity_balance():
    a,d=fixture(); r=solve_plan(a,d,200,True)
    for x in r:
        assert x['opening_cash']+x['refill']<=100.01
        assert x['closing_cash']==pytest.approx(x['opening_cash']+x['refill']-x['predicted_demand']+x['unmet_demand'],abs=.01)


def test_cash_must_be_consumed():
    a={'ATM075':dict(capacity=1200000,cash=1118814.90,target=1200000,lead=2,cost=2000,critical=True)}
    d={'ATM075':[556745.85,567950.75,300000,300000,300000,300000,300000]}
    r=solve_plan(a,d,0,True)
    assert r[0]['unmet_demand']==0
    assert r[0]['closing_cash']==562069.05
    assert r[1]['opening_cash']==r[0]['closing_cash']
    assert r[1]['unmet_demand']==5881.70


def test_large_budget_exact():
    from src.optimization.replenishment import cents
    a={str(i):dict(capacity=1200000,cash=500000,target=800000,lead=1,cost=2000,critical=True) for i in range(3)}
    d={i:[556745.85]*7 for i in a}
    r=solve_plan(a,d,3000000.04,True)
    assert sum(cents(x['refill']) for x in r)<=300000004


def test_reject_artificial_shortage():
    from src.optimization.replenishment import validate_plan
    a,d=fixture()
    r=solve_plan(a,d,200,True)
    r[0]['unmet_demand']=30
    r[0]['closing_cash']=r[0]['opening_cash']+r[0]['refill']
    with pytest.raises(ValueError):
        validate_plan(r,a,d,200,True)
