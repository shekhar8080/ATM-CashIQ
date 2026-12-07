-- Query 1 — Target reconciliation
SELECT
    SUM(total_requested_amount)
        AS requested_demand,

    SUM(total_withdrawal_amount)
        AS fulfilled_demand,

    SUM(unmet_demand_amount)
        AS shortage_demand,

    SUM(
        total_withdrawal_amount
        + unmet_demand_amount
    ) AS cash_demand,

    SUM(
        total_requested_amount
        - total_withdrawal_amount
        - unmet_demand_amount
    ) AS technical_failure_amount

FROM vw_atm_eda_dataset;

-- Query 2 — Validate target reconciliation
SELECT
    atm_id,
    transaction_date,
    total_requested_amount,
    total_withdrawal_amount,
    unmet_demand_amount

FROM vw_atm_eda_dataset

WHERE
    total_requested_amount <
    (
        total_withdrawal_amount
        + unmet_demand_amount
    )

    OR total_withdrawal_amount < 0

    OR unmet_demand_amount < 0;

-- Query 3 — Create feature base view
CREATE OR REPLACE VIEW vw_atm_feature_base AS

SELECT
    atm_id,
    transaction_date,

    location_type,
    population_density,

    max_cash_capacity,
    min_cash_threshold,
    refill_cost,
    replenishment_lead_days,

    day_of_week,
    day_of_month,
    week_of_year,
    month_number,
    quarter_number,
    year_number,

    is_weekend,
    is_holiday,
    is_festival,
    is_salary_day,
    is_month_start,
    is_month_end,

    total_requested_amount,
    total_withdrawal_amount,
    unmet_demand_amount,

    (
        total_withdrawal_amount
        + unmet_demand_amount
    ) AS cash_demand

FROM vw_atm_eda_dataset;

-- Query 4 — Lag features using SQL
SELECT
    atm_id,
    transaction_date,
    cash_demand,

    LAG(cash_demand, 1) OVER (
        PARTITION BY atm_id
        ORDER BY transaction_date
    ) AS lag_1,

    LAG(cash_demand, 7) OVER (
        PARTITION BY atm_id
        ORDER BY transaction_date
    ) AS lag_7,

    LAG(cash_demand, 30) OVER (
        PARTITION BY atm_id
        ORDER BY transaction_date
    ) AS lag_30

FROM vw_atm_feature_base

ORDER BY atm_id, transaction_date;

-- Query 5 — Rolling features using SQL
SELECT
    atm_id,
    transaction_date,
    cash_demand,

    AVG(cash_demand) OVER (
        PARTITION BY atm_id
        ORDER BY transaction_date
        ROWS BETWEEN 7 PRECEDING
        AND 1 PRECEDING
    ) AS rolling_mean_7,

    AVG(cash_demand) OVER (
        PARTITION BY atm_id
        ORDER BY transaction_date
        ROWS BETWEEN 30 PRECEDING
        AND 1 PRECEDING
    ) AS rolling_mean_30

FROM vw_atm_feature_base

ORDER BY atm_id, transaction_date;

