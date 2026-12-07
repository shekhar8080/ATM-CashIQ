
import json

from time import perf_counter

import pandas as pd

# from loguru import logger
from config.logging_config import get_logger

logger = get_logger("features")

from config.feature_config import (
    TARGET_COLUMN,
    FEATURE_COLUMNS,
    CATEGORICAL_FEATURES,
    LAG_DAYS,
    ROLLING_WINDOWS,
    EWM_SPANS,
    MAX_LOOKBACK,
    PROCESSED_DIR,
    FEATURE_REPORT_DIR
)

from .data_loader import (
    load_feature_data
)

from .feature_builder import (
    build_features
)

from .data_split import (
    chronological_split
)

from .validation import (
    validate_features,
    validate_splits
)


def dataset_summary(df):

    return {

        "records": int(len(df)),

        "total_atms": int(
            df["atm_id"].nunique()
        ),

        "start_date": str(
            df["transaction_date"].min().date()
        ),

        "end_date": str(
            df["transaction_date"].max().date()
        ),

        "avg_daily_demand": float(
            df[TARGET_COLUMN].mean()
        )
    }


def main():

    start_time = perf_counter()

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    FEATURE_REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    logger.info(
        "ATM-CashIQ Feature Engineering started"
    )

    # Step 1: Load source data

    raw_df = load_feature_data()

    # Step 2: Create features

    feature_df = build_features(raw_df)

    # Step 3: Validate features

    validate_features(
        raw_df,
        feature_df
    )

    # Step 4: Chronological split

    train, validation, test = (
        chronological_split(feature_df)
    )

    # Step 5: Validate splits

    validate_splits(
        train,
        validation,
        test
    )

    # Step 6: Save datasets

    datasets = {

        "atm_features": feature_df,

        "train": train,

        "validation": validation,

        "test": test

    }

    for name, dataset in datasets.items():

        output_path = (
            PROCESSED_DIR / f"{name}.csv"
        )

        dataset.to_csv(
            output_path,
            index=False
        )

        logger.info(
            f"Saved {output_path.name}"
        )

    # Step 7: Training-only statistics

    numeric_features = [

        column

        for column in FEATURE_COLUMNS

        if column not in CATEGORICAL_FEATURES

    ]

    train[numeric_features].describe().T.to_csv(

        FEATURE_REPORT_DIR
        / "feature_statistics.csv"

    )

    correlations = train[

        numeric_features
        + [TARGET_COLUMN]

    ].corr()[TARGET_COLUMN]

    correlations = correlations.drop(
        TARGET_COLUMN
    ).sort_values(
        key=lambda x: x.abs(),
        ascending=False
    )

    correlations.rename(
        "target_correlation"
    ).to_csv(

        FEATURE_REPORT_DIR
        / "feature_correlations.csv"

    )

    # Step 8: Feature metadata

    metadata = {

        "project": "ATM-CashIQ",

        "feature_version": "1.0.0",

        "target_column": TARGET_COLUMN,

        "target_definition":
            "total_withdrawal_amount "
            "+ unmet_demand_amount",

        "date_column": "transaction_date",

        "feature_count": len(FEATURE_COLUMNS),

        "feature_columns": FEATURE_COLUMNS,

        "categorical_features":
            CATEGORICAL_FEATURES,

        "numeric_features": numeric_features,

        "lag_days": LAG_DAYS,

        "rolling_windows": ROLLING_WINDOWS,

        "ewm_spans": EWM_SPANS,

        "max_lookback": MAX_LOOKBACK,

        "forecast_mode":
            "one_day_ahead_with_observed_history",

        "multi_day_strategy":
            "recursive_forecasting_planned",

        "split_strategy": "chronological",

        "preprocessing_fitted": False

    }

    with open(

        FEATURE_REPORT_DIR
        / "feature_metadata.json",

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(
            metadata,
            file,
            indent=4,
            allow_nan=False
        )

    # Step 9: Execution summary

    summary = {

        "project": "ATM-CashIQ",

        "status": "Success",

        "raw_records": int(len(raw_df)),

        "feature_records": int(len(feature_df)),

        "removed_warmup_records": int(
            len(raw_df) - len(feature_df)
        ),

        "feature_count": len(FEATURE_COLUMNS),

        "missing_values": int(
            feature_df.isna().sum().sum()
        ),

        "duplicate_records": int(
            feature_df.duplicated(
                ["atm_id", "transaction_date"]
            ).sum()
        ),

        "train": dataset_summary(train),

        "validation": dataset_summary(
            validation
        ),

        "test": dataset_summary(test),

        "execution_time_seconds": round(
            perf_counter() - start_time,
            2
        )

    }

    with open(

        FEATURE_REPORT_DIR
        / "feature_summary.json",

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False
        )

    print(
        json.dumps(
            summary,
            indent=4
        )
    )

    logger.success(
        "Feature Engineering completed"
    )

    return summary


if __name__ == "__main__":

    main()
