
import numpy as np
from config.logging_config import get_logger

logger = get_logger("features")
from config.feature_config import (
    TARGET_COLUMN,
    LAG_DAYS
)


def create_lag_features(df):

    logger.info("Lag feature generation started")

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).copy()

    grouped = df.groupby(
        "atm_id"
    )["cash_demand"]

    for lag in LAG_DAYS:

        df[f"lag_{lag}"] = grouped.shift(lag)

        logger.debug(
            f"lag_{lag} feature created"
        )

    logger.success(
        "Lag feature generation completed"
    )

    return df


def create_growth_features(df):
    
    logger.info("Growth feature generation started")

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).copy()

    grouped = df.groupby(
        "atm_id",
        sort=False
    )[TARGET_COLUMN]

    previous_day = grouped.shift(1)

    two_days_ago = grouped.shift(2)

    eight_days_ago = grouped.shift(8)

    # Yesterday vs day before yesterday

    df["demand_growth_1"] = (

        (previous_day - two_days_ago)

        / two_days_ago.replace(0, np.nan)

    )

    # Yesterday vs the same weekday last week

    df["demand_growth_7"] = (

        (previous_day - eight_days_ago)

        / eight_days_ago.replace(0, np.nan)

    )

    # Zero historical denominator:
    # represent undefined growth as zero by convention.
    # Preserve initial missing history as NaN.

    df.loc[
        (two_days_ago == 0)
        & previous_day.notna(),
        "demand_growth_1"
    ] = 0.0

    df.loc[
        (eight_days_ago == 0)
        & previous_day.notna(),
        "demand_growth_7"
    ] = 0.0

    return df
