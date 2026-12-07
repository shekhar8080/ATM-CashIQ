
from config.feature_config import (
    TARGET_COLUMN,
    ROLLING_WINDOWS,
    EWM_SPANS
)


def create_rolling_features(df):

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).copy()

    grouped = df.groupby(
        "atm_id",
        sort=False
    )[TARGET_COLUMN]

    for window in ROLLING_WINDOWS:

        df[f"rolling_mean_{window}"] = (
            grouped.transform(
                lambda x: x.shift(1)
                .rolling(
                    window=window,
                    min_periods=window
                ).mean()
            )
        )

        df[f"rolling_std_{window}"] = (
            grouped.transform(
                lambda x: x.shift(1)
                .rolling(
                    window=window,
                    min_periods=window
                ).std()
            )
        )

        df[f"rolling_min_{window}"] = (
            grouped.transform(
                lambda x: x.shift(1)
                .rolling(
                    window=window,
                    min_periods=window
                ).min()
            )
        )

        df[f"rolling_max_{window}"] = (
            grouped.transform(
                lambda x: x.shift(1)
                .rolling(
                    window=window,
                    min_periods=window
                ).max()
            )
        )

    return df


def create_ewm_features(df):

    df = df.sort_values(
        ["atm_id", "transaction_date"]
    ).copy()

    grouped = df.groupby(
        "atm_id",
        sort=False
    )[TARGET_COLUMN]

    for span in EWM_SPANS:

        df[f"ewm_{span}"] = (
            grouped.transform(
                lambda x: x.shift(1)
                .ewm(
                    span=span,
                    adjust=False,
                    min_periods=span
                ).mean()
            )
        )

    return df
