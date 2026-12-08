import pandas as pd
import pytest
from src.evaluation.run_evaluation import select_model, score, segmented

def test_selection():
    assert select_model({'a':{'wape':20,'mae':1},'b':{'wape':19,'mae':2}})=='b'

def test_tie():
    assert select_model({'a':{'wape':20,'mae':2},'b':{'wape':20,'mae':1}})=='b'

def test_score():
    f=pd.DataFrame({'cash_demand':[100,100],'predicted_demand':[80,110]})
    m=score(f)
    assert m['wape']==15 and m['bias_pct']==-5 and m['underforecast_pct']==50 and m['mean_shortfall']==10

def test_segments():
    f=pd.DataFrame({'model':['a','a'],'event':['Normal','Salary'],'cash_demand':[100,100],'predicted_demand':[80,110]})
    assert len(segmented(f,'event'))==2
