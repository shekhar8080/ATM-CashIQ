
import pandas as pd

from loguru import logger

from config.settings import (
    DATA_START_DATE,
    DATA_END_DATE,
    TOTAL_ATMS,
    FORECAST_HORIZON
)

from src.data_generation.validation import (
    validate_data
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def validate_all(datasets):

    locations = datasets["locations"]

    calendar = datasets["calendar_dim"]

    atms = datasets["atm_master"]

    transactions = datasets[
        "atm_daily_transactions"
    ]

    balances = datasets[
        "atm_daily_cash_balance"
    ]

    refills = datasets["atm_replenishment"]

    historical_dates = set(
        pd.date_range(
            DATA_START_DATE,
            DATA_END_DATE
        ).date
    )

    calendar_dates = set(
        pd.date_range(
            DATA_START_DATE,
            pd.Timestamp(DATA_END_DATE)
            + pd.Timedelta(
                days=FORECAST_HORIZON
            )
        ).date
    )

    # ATM count validation

    require(
        len(atms) == TOTAL_ATMS,
        "Unexpected ATM count"
    )

    # Exact calendar coverage

    require(
        set(calendar.calendar_date)
        == calendar_dates,
        "Calendar coverage mismatch"
    )

    # Validate dates for every ATM

    for df, date_column in [
        (transactions, "transaction_date"),
        (balances, "balance_date")
    ]:

        for atm_id, group in df.groupby(
            "atm_id"
        ):

            require(
                set(group[date_column])
                == historical_dates,
                f"{atm_id}: Missing or invalid dates"
            )

    # Validate transaction values

    non_negative_columns = [
        "total_transactions",
        "successful_transactions",
        "failed_transactions",
        "cash_shortage_failures",
        "total_requested_amount",
        "total_withdrawal_amount",
        "unmet_demand_amount"
    ]

    require(
        (
            transactions[non_negative_columns]
            >= 0
        ).all().all(),
        "Negative transaction values"
    )

    # Validate ATM configuration

    require(
        (atms.max_cash_capacity > 0).all(),
        "Invalid ATM capacity"
    )

    require(
        (
            atms.min_cash_threshold >= 0
        ).all()
        and (
            atms.min_cash_threshold
            <= atms.max_cash_capacity
        ).all(),
        "Invalid ATM cash threshold"
    )

    # Reuse Day 3 business validation

    validate_data(
        atms,
        locations,
        calendar,
        transactions,
        balances,
        refills,
        len(historical_dates)
    )

    logger.success(
        "All data quality checks passed"
    )
