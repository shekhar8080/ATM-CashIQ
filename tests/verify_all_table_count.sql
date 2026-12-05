-- Query 1 — Verify all table counts

SELECT 'locations' AS table_name,
       COUNT(*) AS total_records
FROM locations

UNION ALL

SELECT 'calendar_dim', COUNT(*)
FROM calendar_dim

UNION ALL

SELECT 'atm_master', COUNT(*)
FROM atm_master

UNION ALL

SELECT 'atm_daily_transactions', COUNT(*)
FROM atm_daily_transactions

UNION ALL

SELECT 'atm_daily_cash_balance', COUNT(*)
FROM atm_daily_cash_balance

UNION ALL

SELECT 'atm_replenishment', COUNT(*)
FROM atm_replenishment;

-- Query 2 — Verify historical coverage
SELECT
    atm_id,
    MIN(transaction_date) AS start_date,
    MAX(transaction_date) AS end_date,
    COUNT(*) AS total_days
FROM atm_daily_transactions
GROUP BY atm_id
HAVING COUNT(*) <> 1096;
-- Expected output: 0 rows.

-- Query 3 — Verify cash reconciliation

SELECT *
FROM atm_daily_cash_balance
WHERE closing_cash <>
    opening_cash
    + replenished_cash
    - withdrawn_cash;
    
    -- Expected output: 0 rows.
    
    
-- Query 4 — Verify historical balance continuity
WITH balance_data AS (

    SELECT
        atm_id,
        balance_date,
        opening_cash,
        closing_cash,

        LAG(closing_cash) OVER (
            PARTITION BY atm_id
            ORDER BY balance_date
        ) AS previous_closing

    FROM atm_daily_cash_balance

)

SELECT *
FROM balance_data
WHERE previous_closing IS NOT NULL
AND opening_cash <> previous_closing;

-- Query 5 — Verify audit logs

SELECT
    execution_id,
    pipeline_name,
    start_time,
    end_time,
    execution_status,
    records_processed,
    records_inserted,
    records_updated,
    records_unchanged,
    records_rejected,
    execution_time_seconds,
    error_message
FROM pipeline_execution_log
ORDER BY execution_id DESC;

