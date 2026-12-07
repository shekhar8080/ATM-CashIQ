
import numpy as np

# from loguru import logger
from config.logging_config import get_logger

logger = get_logger("features")

from config.feature_config import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    MAX_LOOKBACK
)

from .calendar_features import (
    create_calendar_features
)

from .lag_features import (
    create_lag_features,
    create_growth_features
)

from .rolling_features import (
    create_rolling_features,
    create_ewm_features
)


def build_features(df):

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).reset_index(drop=True)

    initial_rows = len(df)

    logger.info("Creating calendar features")

    df = create_calendar_features(df)

    logger.info("Creating lag features")

    df = create_lag_features(df)

    logger.info("Creating rolling features")

    df = create_rolling_features(df)

    logger.info("Creating EWM features")

    df = create_ewm_features(df)

    logger.info("Creating growth features")

    df = create_growth_features(df)

    # Remove only the initial warm-up period
    # for each ATM.

    row_number = df.groupby(
        "atm_id"
    ).cumcount()

    df = df.loc[
        row_number >= MAX_LOOKBACK
    ].copy()

    # Explicit feature allowlist

    output_columns = list(dict.fromkeys(

        ["atm_id", "transaction_date"]

        + FEATURE_COLUMNS

        + [TARGET_COLUMN]

    ))

    df = df[output_columns]

    # Do not silently remove unexpected nulls

    if df.isna().any().any():

        missing = df.isna().sum()

        raise ValueError(
            f"Unexpected missing features:\n"
            f"{missing[missing > 0]}"
        )

    numeric_data = df.select_dtypes(
        include=[np.number]
    )

    if not np.isfinite(
        numeric_data.to_numpy(dtype=float)
    ).all():

        raise ValueError(
            "Infinite feature values detected"
        )

    df = df.reset_index(drop=True)

    logger.info(
        f"Initial records: {initial_rows:,}"
    )

    logger.info(
        f"Warm-up records removed: "
        f"{initial_rows - len(df):,}"
    )

    logger.success(
        f"Feature records created: {len(df):,}"
    )

    return df
