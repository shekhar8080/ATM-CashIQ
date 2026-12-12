import pytest
from src.pipeline.orchestrator import plan,execute
from unittest.mock import Mock,patch

def test_plan():
    p=plan(30000000,True)
    assert len(p)==6 and p[1][1][2]=='src.features.run_features'
    assert '--write-db' in p[-1][1] and '--allow-emergency' in p[-1][1]

def test_skip(): assert len(plan(0,skip_etl=True))==5
@pytest.mark.parametrize('b',[-1,'NaN','1.001'])
def test_invalid(b):
    with pytest.raises(ValueError): plan(b)

def test_failure():
    audit=Mock()
    with patch('src.pipeline.orchestrator.subprocess.run',side_effect=RuntimeError):
        with pytest.raises(RuntimeError): execute(plan(0),audit,Mock(),'.',Mock())
    assert audit.start.call_count==1
    audit.finish.assert_called_once_with('etl','Failed','RuntimeError')

def test_success():
    audit=Mock(); validate=Mock()
    with patch('src.pipeline.orchestrator.subprocess.run') as run:
        execute(plan(0),audit,validate,'.',Mock())
    assert run.call_count==validate.call_count==audit.finish.call_count==6
