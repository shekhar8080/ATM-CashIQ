USE atm_cashiq;

CREATE OR REPLACE VIEW vw_atm_feature_base AS

SELECT
    t.atm_id,
    t.transaction_date,

    -- Location features
    l.location_type,
    l.population_density,

    -- ATM static features
    a.max_cash_capacity,
    a.min_cash_threshold,
    a.refill_cost,
    a.replenishment_lead_days,

    -- Calendar features
    c.day_of_week,
    c.day_of_month,
    c.week_of_year,
    c.month_number,
    c.quarter_number,
    c.year_number,
    c.is_weekend,
    c.is_holiday,
    c.is_festival,
    c.is_salary_day,
    c.is_month_start,
    c.is_month_end,

    -- Transaction amounts
    t.total_requested_amount,
    t.total_withdrawal_amount,
    t.unmet_demand_amount,

    -- ML target variable
    (
        t.total_withdrawal_amount
        + t.unmet_demand_amount
    ) AS cash_demand

FROM atm_daily_transactions t

INNER JOIN atm_master a
    ON t.atm_id = a.atm_id

INNER JOIN locations l
    ON a.location_id = l.location_id

INNER JOIN calendar_dim c
    ON t.transaction_date = c.calendar_date;