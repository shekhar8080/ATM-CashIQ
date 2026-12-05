
TABLE_CONFIG = {

    "locations": {
        "keys": ["location_id"],
        "dates": [],
        "datetimes": [],
        "integers": ["location_id"],
        "numbers": ["latitude", "longitude"],
        "nullable": [
            "pin_code", "latitude", "longitude"
        ],
        "columns": [
            "location_id", "city", "state",
            "area_name", "pin_code",
            "location_type", "latitude",
            "longitude", "population_density"
        ]
    },

    "calendar_dim": {
        "keys": ["calendar_date"],
        "dates": ["calendar_date"],
        "datetimes": [],
        "integers": [
            "day_of_week", "day_of_month",
            "week_of_year", "month_number",
            "quarter_number", "year_number",
            "is_weekend", "is_holiday",
            "is_festival", "is_salary_day",
            "is_month_start", "is_month_end"
        ],
        "numbers": [],
        "nullable": [
            "holiday_name", "festival_name"
        ],
        "columns": [
            "calendar_date", "day_of_week",
            "day_name", "day_of_month",
            "week_of_year", "month_number",
            "quarter_number", "year_number",
            "is_weekend", "is_holiday",
            "is_festival", "is_salary_day",
            "is_month_start", "is_month_end",
            "holiday_name", "festival_name"
        ]
    },

    "atm_master": {
        "keys": ["atm_id"],
        "dates": ["installation_date"],
        "datetimes": [],
        "integers": [
            "location_id",
            "replenishment_lead_days"
        ],
        "numbers": [
            "max_cash_capacity",
            "min_cash_threshold",
            "refill_cost"
        ],
        "nullable": [],
        "columns": [
            "atm_id", "atm_name", "location_id",
            "installation_date",
            "max_cash_capacity",
            "min_cash_threshold",
            "refill_cost",
            "replenishment_lead_days",
            "atm_status"
        ]
    },

    "atm_daily_transactions": {
        "keys": ["atm_id", "transaction_date"],
        "dates": ["transaction_date"],
        "datetimes": [],
        "integers": [
            "total_transactions",
            "successful_transactions",
            "failed_transactions",
            "cash_shortage_failures"
        ],
        "numbers": [
            "total_requested_amount",
            "total_withdrawal_amount",
            "unmet_demand_amount"
        ],
        "nullable": [],
        "columns": [
            "atm_id", "transaction_date",
            "total_transactions",
            "successful_transactions",
            "failed_transactions",
            "cash_shortage_failures",
            "total_requested_amount",
            "total_withdrawal_amount",
            "unmet_demand_amount"
        ]
    },

    "atm_daily_cash_balance": {
        "keys": ["atm_id", "balance_date"],
        "dates": ["balance_date"],
        "datetimes": [],
        "integers": [
            "is_cash_out", "cash_out_minutes"
        ],
        "numbers": [
            "opening_cash",
            "replenished_cash",
            "withdrawn_cash",
            "closing_cash"
        ],
        "nullable": [],
        "columns": [
            "atm_id", "balance_date",
            "opening_cash", "replenished_cash",
            "withdrawn_cash", "closing_cash",
            "is_cash_out", "cash_out_minutes"
        ]
    },

    "atm_replenishment": {
        "keys": [
            "atm_id",
            "replenishment_datetime"
        ],
        "dates": [],
        "datetimes": [
            "replenishment_datetime"
        ],
        "integers": [],
        "numbers": [
            "cash_before_refill",
            "refill_amount",
            "cash_after_refill",
            "replenishment_cost"
        ],
        "nullable": [],
        "columns": [
            "atm_id",
            "replenishment_datetime",
            "cash_before_refill",
            "refill_amount",
            "cash_after_refill",
            "replenishment_cost",
            "replenishment_type"
        ]
    }
}
