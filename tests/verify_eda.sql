USE atm_cashiq;
-- Verify view:
SELECT COUNT(*)
FROM atm_cashiq.vw_atm_eda_dataset;

-- verify uniqueness:
-- Expected: 0 rows.
SELECT
    atm_id,
    transaction_date,
    COUNT(*) AS total_rows
FROM vw_atm_eda_dataset
GROUP BY atm_id, transaction_date
HAVING COUNT(*) > 1;


-- Query 2 — Overall business KPIs

SELECT
    COUNT(DISTINCT atm_id) AS total_atms,

    COUNT(*) AS total_atm_days,

    SUM(total_transactions) AS total_transactions,

    SUM(total_requested_amount) AS total_demand,

    SUM(total_withdrawal_amount) AS total_withdrawal,

    SUM(unmet_demand_amount) AS total_unmet_demand,

    ROUND(
        SUM(total_withdrawal_amount) /
        NULLIF(SUM(total_requested_amount), 0) * 100,
        2
    ) AS demand_fulfillment_pct,

    SUM(is_cash_out) AS total_cash_out_days,

    ROUND(
        AVG(is_cash_out) * 100,
        2
    ) AS cash_out_rate_pct,

    ROUND(AVG(closing_cash), 2)
        AS avg_closing_cash_per_atm_day

FROM vw_atm_eda_dataset;


-- Query 4 — Location-wise demand analysis
SELECT
    location_type,

    COUNT(DISTINCT atm_id) AS total_atms,

    ROUND(
        AVG(total_requested_amount), 2
    ) AS avg_daily_demand_per_atm,

    ROUND(
        SUM(total_requested_amount), 2
    ) AS total_demand,

    ROUND(
        AVG(is_cash_out) * 100, 2
    ) AS cash_out_rate_pct

FROM vw_atm_eda_dataset

GROUP BY location_type

ORDER BY avg_daily_demand_per_atm DESC;

-- Query 5 — Weekday demand analysis

SELECT
    day_name,

    ROUND(
        AVG(total_requested_amount), 2
    ) AS avg_daily_demand,

    ROUND(
        AVG(total_transactions), 2
    ) AS avg_daily_transactions,

    ROUND(
        AVG(is_cash_out) * 100, 2
    ) AS cash_out_rate_pct

FROM vw_atm_eda_dataset

GROUP BY day_name

ORDER BY FIELD(
    day_name,
    'Monday',
    'Tuesday',
    'Wednesday',
    'Thursday',
    'Friday',
    'Saturday',
    'Sunday'
);


-- Query 6 — Salary-day impact
SELECT
    CASE
        WHEN is_salary_day = 1
        THEN 'Salary Day'
        ELSE 'Non-Salary Day'
    END AS day_type,

    COUNT(*) AS observations,

    ROUND(
        AVG(total_requested_amount), 2
    ) AS avg_demand,

    ROUND(
        AVG(is_cash_out) * 100, 2
    ) AS cash_out_rate_pct

FROM vw_atm_eda_dataset

GROUP BY is_salary_day;


-- Query 7 — Festival impact
SELECT
    festival_name,

    COUNT(DISTINCT transaction_date)
        AS festival_days,

    ROUND(
        AVG(total_requested_amount), 2
    ) AS avg_daily_demand,

    ROUND(
        AVG(is_cash_out) * 100, 2
    ) AS cash_out_rate_pct

FROM vw_atm_eda_dataset

WHERE is_festival = 1

GROUP BY festival_name

ORDER BY avg_daily_demand DESC;


-- Query 8 — Monthly demand and growth

WITH monthly_demand AS (

    SELECT
        DATE_FORMAT(
            transaction_date, '%Y-%m-01'
        ) AS month_start,

        SUM(total_requested_amount)
            AS total_demand,

        AVG(total_requested_amount)
            AS avg_atm_day_demand

    FROM vw_atm_eda_dataset

    GROUP BY
        DATE_FORMAT(
            transaction_date, '%Y-%m-01'
        )
),

previous_month AS (

    SELECT
        *,

        LAG(total_demand) OVER (
            ORDER BY month_start
        ) AS previous_month_demand

    FROM monthly_demand
)

SELECT
    *,

    ROUND(
        (
            total_demand -
            previous_month_demand
        ) / NULLIF(
            previous_month_demand, 0
        ) * 100,
        2
    ) AS mom_growth_pct

FROM previous_month

ORDER BY month_start;


-- Query 9 — Identify high-risk ATMs

SELECT
    atm_id,
    atm_name,
    area_name,

    SUM(is_cash_out) AS cash_out_days,

    ROUND(
        AVG(is_cash_out) * 100, 2
    ) AS cash_out_rate_pct,

    SUM(cash_out_minutes)
        AS total_cash_out_minutes,

    SUM(unmet_demand_amount)
        AS total_unmet_demand,

    SUM(cash_shortage_failures)
        AS shortage_failures

FROM vw_atm_eda_dataset

GROUP BY
    atm_id,
    atm_name,
    area_name

ORDER BY cash_out_rate_pct DESC

LIMIT 10;

-- Query 10 — Cash utilization analysis

SELECT
    atm_id,

    ROUND(
        AVG(max_cash_capacity), 2
    ) AS atm_capacity,

    ROUND(
        AVG(total_withdrawal_amount), 2
    ) AS avg_daily_withdrawal,

    ROUND(
        AVG(closing_cash), 2
    ) AS avg_closing_cash,

    ROUND(
        SUM(total_withdrawal_amount) /
        NULLIF(
            SUM(opening_cash + replenished_cash),
            0
        ) * 100,
        2
    ) AS cash_utilization_pct

FROM vw_atm_eda_dataset

GROUP BY atm_id

ORDER BY cash_utilization_pct ASC;


