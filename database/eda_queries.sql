USE atm_cashiq;

CREATE OR REPLACE VIEW vw_atm_eda_dataset AS

SELECT
    t.atm_id,
    t.transaction_date,

    a.atm_name,
    a.max_cash_capacity,
    a.min_cash_threshold,
    a.refill_cost,
    a.replenishment_lead_days,

    l.city,
    l.area_name,
    l.location_type,
    l.population_density,

    c.day_of_week,
    c.day_name,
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
    c.holiday_name,
    c.festival_name,

    t.total_transactions,
    t.successful_transactions,
    t.failed_transactions,
    t.cash_shortage_failures,
    t.total_requested_amount,
    t.total_withdrawal_amount,
    t.unmet_demand_amount,

    b.opening_cash,
    b.replenished_cash,
    b.withdrawn_cash,
    b.closing_cash,
    b.is_cash_out,
    b.cash_out_minutes

FROM atm_daily_transactions t

INNER JOIN atm_master a
    ON t.atm_id = a.atm_id

INNER JOIN locations l
    ON a.location_id = l.location_id

INNER JOIN calendar_dim c
    ON t.transaction_date = c.calendar_date

INNER JOIN atm_daily_cash_balance b
    ON t.atm_id = b.atm_id
    AND t.transaction_date = b.balance_date;