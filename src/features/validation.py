
import numpy as np
import pandas as pd

# from loguru import logger
from config.logging_config import get_logger

logger = get_logger("features")

from config.feature_config import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    LAG_DAYS,
    ROLLING_WINDOWS,
    MAX_LOOKBACK
)


def validate_features(raw_df, feature_df):

    keys = [
        "atm_id",
        "transaction_date"
    ]

    if feature_df.duplicated(keys).any():

        raise ValueError(
            "Duplicate feature records"
        )

    missing_columns = set(
        FEATURE_COLUMNS
    ) - set(feature_df.columns)

    if missing_columns:

        raise ValueError(
            f"Missing features: {missing_columns}"
        )

    forbidden_columns = {

        TARGET_COLUMN,
        "total_requested_amount",
        "total_withdrawal_amount",
        "unmet_demand_amount",
        "closing_cash",
        "cash_out_minutes",
        "is_cash_out",
        "total_transactions"

    }

    leaked_columns = (

        set(FEATURE_COLUMNS)

        & forbidden_columns

    )

    if leaked_columns:

        raise ValueError(
            f"Forbidden features: {leaked_columns}"
        )

    expected_rows = (
        len(raw_df)
        - raw_df["atm_id"].nunique()
        * MAX_LOOKBACK
    )

    if len(feature_df) != expected_rows:

        raise ValueError(
            "Unexpected feature row count"
        )

    history = raw_df.sort_values(
        keys
    ).copy()

    grouped = history.groupby(
        "atm_id"
    )[TARGET_COLUMN]

    expected = history[keys].copy()

    expected["expected_target"] = (
        history[TARGET_COLUMN]
    )

    # Independently calculate expected lags

    for lag in LAG_DAYS:

        expected[f"expected_lag_{lag}"] = (
            grouped.shift(lag)
        )

    # Independently calculate rolling means

    for window in ROLLING_WINDOWS:

        expected[
            f"expected_rolling_mean_{window}"
        ] = grouped.transform(

            lambda x: x.shift(1)
            .rolling(window)
            .mean()

        )

    merged = feature_df.merge(
        expected,
        on=keys,
        how="left",
        validate="one_to_one",
        indicator=True
    )

    if not merged["_merge"].eq("both").all():

        raise ValueError(
            "Feature keys not found in source"
        )

    if not np.allclose(

        merged[TARGET_COLUMN],

        merged["expected_target"],

        rtol=0,
        atol=0.01

    ):

        raise ValueError(
            "Target alignment failed"
        )

    for lag in LAG_DAYS:

        if not np.allclose(

            merged[f"lag_{lag}"],

            merged[f"expected_lag_{lag}"],

            rtol=0,
            atol=0.01

        ):

            raise ValueError(
                f"Lag validation failed: {lag}"
            )

    for window in ROLLING_WINDOWS:

        if not np.allclose(

            merged[f"rolling_mean_{window}"],

            merged[
                f"expected_rolling_mean_{window}"
            ],

            rtol=0,
            atol=0.01

        ):

            raise ValueError(
                f"Rolling validation failed: {window}"
            )

    if feature_df.isna().any().any():

        raise ValueError(
            "Missing values in feature dataset"
        )

    if (feature_df[TARGET_COLUMN] < 0).any():

        raise ValueError(
            "Negative target values"
        )

    logger.success(
        "All feature validation checks passed"
    )


def validate_splits(
    train,
    validation,
    test
):

    datasets = {
        "train": train,
        "validation": validation,
        "test": test
    }

    expected_atms = set(
        train["atm_id"].unique()
    )

    for name, dataset in datasets.items():

        actual_atms = set(
            dataset["atm_id"].unique()
        )

        if actual_atms != expected_atms:

            raise ValueError(
                f"ATM coverage mismatch: {name}"
            )

    combined = pd.concat(
        datasets.values(),
        ignore_index=True
    )

    if combined.duplicated(
        ["atm_id", "transaction_date"]
    ).any():

        raise ValueError(
            "Duplicate records across splits"
        )

    if not (

        train["transaction_date"].max()

        < validation["transaction_date"].min()

        and

        validation["transaction_date"].max()

        < test["transaction_date"].min()

    ):

        raise ValueError(
            "Date overlap across datasets"
        )

    logger.success(
        "All split validation checks passed"
    )
