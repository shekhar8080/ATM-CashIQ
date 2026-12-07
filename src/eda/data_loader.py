
import numpy as np
import pandas as pd

from sqlalchemy import text
from loguru import logger

from database.connection import engine


TARGET_COLUMN = "total_requested_amount"


def load_eda_data():

    query = text("""
        SELECT *
        FROM vw_atm_eda_dataset
        ORDER BY atm_id, transaction_date
    """)

    logger.info("Loading EDA dataset")

    with engine.connect() as connection:

        df = pd.read_sql(
            query,
            connection,
            parse_dates=["transaction_date"]
        )

    if df.empty:
        raise ValueError("EDA dataset is empty")

    if df.duplicated(
        ["atm_id", "transaction_date"]
    ).any():

        raise ValueError(
            "Duplicate ATM-day records found"
        )

    numeric_columns = [
        "max_cash_capacity",
        "min_cash_threshold",
        "total_requested_amount",
        "total_withdrawal_amount",
        "unmet_demand_amount",
        "opening_cash",
        "replenished_cash",
        "withdrawn_cash",
        "closing_cash",
        "total_transactions",
        "successful_transactions",
        "failed_transactions",
        "cash_shortage_failures",
        "cash_out_minutes",
        "is_cash_out",
        "is_weekend",
        "is_holiday",
        "is_festival",
        "is_salary_day",
        "is_month_start",
        "is_month_end"
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="raise"
        )

    if df[numeric_columns].isna().any().any():

        raise ValueError(
            "Missing mandatory numeric values"
        )

    if not np.isfinite(
        df[numeric_columns].to_numpy(dtype=float)
    ).all():

        raise ValueError(
            "Non-finite numeric values found"
        )

    # Additional analytical columns

    df["month"] = (
        df["transaction_date"]
        .dt.to_period("M")
        .astype(str)
    )

    df["available_cash"] = (
        df["opening_cash"]
        + df["replenished_cash"]
    )

    df["demand_fulfillment_pct"] = (
        df["total_withdrawal_amount"]
        / df[TARGET_COLUMN].replace(0, np.nan)
    ) * 100

    df["cash_utilization_pct"] = (
        df["total_withdrawal_amount"]
        / df["available_cash"].replace(0, np.nan)
    ) * 100

    df["closing_capacity_pct"] = (
        df["closing_cash"]
        / df["max_cash_capacity"].replace(0, np.nan)
    ) * 100

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).reset_index(drop=True)

    logger.success(
        f"Loaded {len(df):,} ATM-day records"
    )

    return df
