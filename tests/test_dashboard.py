import pytest
from src.dashboard.api_client import Client, APIError
from src.dashboard.utils import frame, inr, percent, simulation_frame

def test_currency():
    assert inr(10000000)=='₹1.00 Cr'
    assert inr(None)=='N/A'

def test_probability():
    assert percent(.25)=='25.00%'

def test_decimal_strings():
    assert frame([{'cash':'10.25'}],['cash']).cash.sum()==10.25

def test_pagination(monkeypatch):
    c=Client('http://localhost'); calls=[]
    def get(path,**p):
        calls.append(p); items=[{'id':i} for i in range(p['offset'], min(1100,p['offset']+1000))]; return dict(items=items,returned=len(items),offset=p['offset'])
    monkeypatch.setattr(c,'get',get)
    assert len(c.all('/forecasts',model_id=1))==1100
    assert calls[1]['offset']==1000 and calls[1]['model_id']==1

def test_invalid_page(monkeypatch):
    c=Client('http://localhost'); monkeypatch.setattr(c,'get',lambda *a,**k:dict(items=[],returned=1,offset=0))
    with pytest.raises(APIError): c.all('/atms')

def test_simulation():
    f=simulation_frame([dict(metrics_json={'unmet':5},scenario='optimized',budget='30000000',start_date='2026-09-01',end_date='2026-11-30')]); assert f.unmet.iloc[0]==5 and f.budget.iloc[0]==30000000
