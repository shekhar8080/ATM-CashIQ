from time import perf_counter


def check(results, name, expected, action):
    start = perf_counter()
    try:
        actual = action()
        status = 'PASS' if actual == expected else 'FAIL'
    except Exception as exc:
        actual, status = type(exc).__name__, 'ERROR'
    results.append(dict(name=name, expected=expected, actual=actual, status=status,
                        elapsed_ms=round((perf_counter()-start)*1000, 2)))


def database_checks(read, p, n, h, results):
    f = 'model_id=:m AND forecast_run_date=:d'
    s = 'model_id=:m AND plan_date=:d AND budget=:b AND emergency_enabled=:e'
    r = 'r JOIN atm_demand_forecast f ON f.forecast_id=r.forecast_id WHERE f.model_id=:m AND f.forecast_run_date=:d AND r.recommendation_date=:d AND f.forecast_horizon=1'
    queries = [
        ('active model', 1, 'SELECT COUNT(*) FROM model_registry WHERE is_active=1'),
        ('active LightGBM', 1, "SELECT COUNT(*) FROM model_registry WHERE is_active=1 AND model_name='LightGBM'"),
        ('active ATMs', n, "SELECT COUNT(*) FROM atm_master WHERE atm_status='Active'"),
        ('historical transactions',109600,'SELECT COUNT(*) FROM atm_daily_transactions'),
        ('historical balances',109600,'SELECT COUNT(*) FROM atm_daily_cash_balance'),
        ('history cutoff',str(p['d']),'SELECT CAST(MAX(transaction_date) AS CHAR) FROM atm_daily_transactions'),
        ('cash balance equation',0,'SELECT COUNT(*) FROM atm_daily_cash_balance WHERE opening_cash+replenished_cash-withdrawn_cash<>closing_cash OR LEAST(opening_cash,replenished_cash,withdrawn_cash,closing_cash)<0'),
        ('transaction reconciliation',0,'SELECT COUNT(*) FROM atm_daily_transactions t LEFT JOIN atm_daily_cash_balance b ON b.atm_id=t.atm_id AND b.balance_date=t.transaction_date WHERE b.atm_id IS NULL OR t.total_withdrawal_amount<>b.withdrawn_cash OR t.total_transactions<>t.successful_transactions+t.failed_transactions'),
        ('forecast count',n*h,'SELECT COUNT(*) FROM atm_demand_forecast WHERE '+f),
        ('forecast ATM coverage',n,'SELECT COUNT(DISTINCT atm_id) FROM atm_demand_forecast WHERE '+f),
        ('forecast bounds and dates',0,'SELECT COUNT(*) FROM atm_demand_forecast WHERE '+f+' AND (lower_bound<0 OR lower_bound>predicted_demand OR upper_bound<predicted_demand OR forecast_horizon NOT BETWEEN 1 AND 7 OR DATEDIFF(forecast_date,forecast_run_date)<>forecast_horizon)'),
        ('forecast duplicate horizons',0,'SELECT COUNT(*) FROM (SELECT atm_id,forecast_horizon FROM atm_demand_forecast WHERE '+f+' GROUP BY atm_id,forecast_horizon HAVING COUNT(*)<>1) q'),
        ('recommendation count',n,'SELECT COUNT(*) FROM atm_cash_recommendations '+r),
        ('recommendation capacity',0,'SELECT COUNT(*) FROM atm_cash_recommendations r JOIN atm_demand_forecast f ON f.forecast_id=r.forecast_id JOIN atm_master a ON a.atm_id=f.atm_id WHERE f.model_id=:m AND f.forecast_run_date=:d AND r.recommendation_date=:d AND (r.recommended_cash>a.max_cash_capacity OR r.recommended_refill<0 OR r.safety_stock<0)'),
        ('plan count',n*h,'SELECT COUNT(*) FROM atm_replenishment_plan WHERE '+s),
        ('plan budget',0,'SELECT CASE WHEN COALESCE(SUM(refill),0)>:b THEN 1 ELSE 0 END FROM atm_replenishment_plan WHERE '+s),
        ('plan cash constraints',0,'SELECT COUNT(*) FROM atm_replenishment_plan WHERE '+s+' AND (LEAST(opening_cash,refill,predicted_demand,unmet_demand,closing_cash)<0 OR opening_cash+refill>capacity OR unmet_demand>predicted_demand OR ABS(opening_cash+refill-predicted_demand+unmet_demand-closing_cash)>0.01 OR (unmet_demand>0 AND closing_cash>0) OR DATEDIFF(arrival_date,plan_date)<>horizon OR horizon NOT BETWEEN 1 AND 7 OR (refill>0 AND horizon<=lead_days AND NOT (:e=1 AND critical=1)))'),
        ('plan continuity',0,'SELECT COUNT(*) FROM atm_replenishment_plan p LEFT JOIN atm_replenishment_plan q ON q.atm_id=p.atm_id AND q.model_id=p.model_id AND q.plan_date=p.plan_date AND q.budget=p.budget AND q.emergency_enabled=p.emergency_enabled AND q.horizon=p.horizon-1 WHERE p.model_id=:m AND p.plan_date=:d AND p.budget=:b AND p.emergency_enabled=:e AND p.horizon>1 AND (q.atm_id IS NULL OR p.opening_cash<>q.closing_cash)'),
        ('risk count',n,'SELECT COUNT(*) FROM atm_stockout_risk WHERE '+s),
        ('daily risk count',n*h,'SELECT COUNT(*) FROM atm_daily_stockout_risk WHERE '+s),
        ('risk probability',0,'SELECT COUNT(*) FROM atm_stockout_risk WHERE '+s+' AND (probability_before NOT BETWEEN 0 AND 1 OR probability_after NOT BETWEEN 0 AND 1 OR expected_unmet<0 OR simulations<=0)'),
        ('daily risk probability',0,'SELECT COUNT(*) FROM atm_daily_stockout_risk WHERE '+s+' AND (probability_before NOT BETWEEN 0 AND 1 OR probability_after NOT BETWEEN 0 AND 1 OR expected_unmet<0 OR DATEDIFF(arrival_date,plan_date)<>horizon)'),
        ('latest pipeline status','Success','SELECT status FROM master_pipeline_run WHERE forecast_origin=:d AND budget=:b AND emergency_enabled=:e ORDER BY started_at DESC LIMIT 1'),
    ]
    for name, expected, sql in queries:
        check(results,name,expected,lambda sql=sql:read(sql,p))


def api_checks(get, p, n, h, results):
    f=dict(model_id=p['m'],forecast_run_date=str(p['d']),limit=1000)
    s=dict(model_id=p['m'],plan_date=str(p['d']),budget=str(p['b']),emergency_enabled=bool(p['e']),limit=1000)
    def count(path, params):
        response=get(path,params); response.raise_for_status(); body=response.json()
        assert body['returned']==len(body['items'])
        return len(body['items'])
    check(results,'API health', 'connected',lambda:get('/health',{}).json()['database'])
    for path,params,expected in [('/atms',dict(status='Active',limit=1000),n),('/models',dict(is_active=True),1),('/forecasts',f,n*h),('/recommendations',f,n),('/replenishment',s,n*h),('/risk',s,n),('/risk/daily',s,n*h)]:
        check(results,'API '+path,expected,lambda path=path,params=params:count(path,params))
    check(results,'API invalid limit',422,lambda:get('/atms',{'limit':0}).status_code)
    check(results,'API missing scenario',422,lambda:get('/risk',{}).status_code)
    check(results,'API missing ATM',404,lambda:get('/atms/__qa_nonexistent__',{}).status_code)
    check(results,'API dashboard count',n,lambda:int(get('/dashboard/summary',s).json()['risk']['atm_count']))
