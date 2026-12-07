
import numpy as np
import pandas as pd

from sqlalchemy import text
# from loguru import logger
from config.logging_config import get_logger

logger = get_logger("features")

from database.connection import engine

from config.settings import (
    TOTAL_ATMS,
    DATA_START_DATE,
    DATA_END_DATE
)

from config.feature_config import (
    TARGET_COLUMN,
    CATEGORICAL_FEATURES,
    STATIC_NUMERIC_FEATURES,
    CALENDAR_FEATURES
)


def load_feature_data():

    logger.info(
        "Loading feature engineering dataset"
    )

    query = text("""
        SELECT *
        FROM vw_atm_feature_base
        ORDER BY atm_id, transaction_date
    """)

    with engine.connect() as connection:

        df = pd.read_sql(
            query,
            connection,
            parse_dates=["transaction_date"]
        )

    if df.empty:
        raise ValueError("Feature dataset is empty")

    numeric_columns = (
        STATIC_NUMERIC_FEATURES
        + CALENDAR_FEATURES
        + [
            "total_requested_amount",
            "total_withdrawal_amount",
            "unmet_demand_amount",
            TARGET_COLUMN
        ]
    )

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="raise"
        )

    required_columns = (
        numeric_columns
        + CATEGORICAL_FEATURES
        + ["transaction_date"]
    )

    if df[required_columns].isna().any().any():

        raise ValueError(
            "Missing mandatory feature values"
        )

    if not np.isfinite(
        df[numeric_columns].to_numpy(dtype=float)
    ).all():

        raise ValueError(
            "Infinite numeric values detected"
        )

    if df.duplicated(
        ["atm_id", "transaction_date"]
    ).any():

        raise ValueError(
            "Duplicate ATM-day records detected"
        )

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).reset_index(drop=True)

    # Validate historical date coverage

    expected_dates = pd.date_range(
        DATA_START_DATE,
        DATA_END_DATE,
        freq="D"
    )

    if df["atm_id"].nunique() != TOTAL_ATMS:

        raise ValueError(
            "Unexpected number of ATMs"
        )

    for atm_id, group in df.groupby("atm_id"):

        actual_dates = pd.DatetimeIndex(
            group["transaction_date"]
        )

        if not actual_dates.equals(expected_dates):

            raise ValueError(
                f"Missing or unexpected dates: {atm_id}"
            )

    # Validate target

    calculated_target = (
        df["total_withdrawal_amount"]
        + df["unmet_demand_amount"]
    )

    if not np.allclose(
        df[TARGET_COLUMN],
        calculated_target,
        rtol=0,
        atol=0.01
    ):

        raise ValueError(
            "Cash demand reconciliation failed"
        )

    amount_columns = [
        "total_requested_amount",
        "total_withdrawal_amount",
        "unmet_demand_amount",
        TARGET_COLUMN
    ]

    if (df[amount_columns] < 0).any().any():

        raise ValueError(
            "Negative monetary values detected"
        )

    if (
        df["total_requested_amount"]
        < df[TARGET_COLUMN]
    ).any():

        raise ValueError(
            "Requested demand below cash demand"
        )

    logger.success(
        f"Loaded {len(df):,} validated records"
    )

    return df
