from src.qa.checks import check, database_checks, api_checks

def test_pass():
    r=[]; check(r,'x',1,lambda:1); assert r[0]['status']=='PASS'

def test_fail():
    r=[]; check(r,'x',1,lambda:2); assert r[0]['status']=='FAIL'

def test_error():
    r=[]; check(r,'x',1,lambda:1/0); assert r[0]['status']=='ERROR'

def test_db_checks_continue():
    r=[]; database_checks(lambda sql,p:0,{'d':'2026-11-30'},100,7,r); assert len(r)==23 and any(x['status']=='FAIL' for x in r)

def test_api_errors_continue():
    def fail(*args): raise ConnectionError()
    r=[]; api_checks(fail,dict(m=1,d='2026-11-30',b=30000000,e=1),100,7,r); assert len(r)==12 and all(x['status']=='ERROR' for x in r)
