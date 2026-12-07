
import pandas as pd

# from loguru import logger
from config.logging_config import get_logger

logger = get_logger("features")

from config.feature_config import (
    TRAIN_END_DATE,
    VALIDATION_END_DATE,
    TEST_END_DATE
)


def chronological_split(df):

    train_end = pd.Timestamp(
        TRAIN_END_DATE
    )

    validation_end = pd.Timestamp(
        VALIDATION_END_DATE
    )

    test_end = pd.Timestamp(
        TEST_END_DATE
    )

    if not (
        train_end < validation_end < test_end
    ):

        raise ValueError(
            "Invalid chronological split dates"
        )

    dates = df["transaction_date"]

    train = df.loc[
        dates <= train_end
    ].copy()

    validation = df.loc[

        (dates > train_end)

        &

        (dates <= validation_end)

    ].copy()

    test = df.loc[

        (dates > validation_end)

        &

        (dates <= test_end)

    ].copy()

    datasets = {
        "train": train,
        "validation": validation,
        "test": test
    }

    for name, dataset in datasets.items():

        if dataset.empty:

            raise ValueError(
                f"{name} dataset is empty"
            )

        logger.info(

            f"{name.upper()} | "

            f"Rows: {len(dataset):,} | "

            f"Start: "
            f"{dataset['transaction_date'].min().date()} | "

            f"End: "
            f"{dataset['transaction_date'].max().date()}"

        )

    if sum(map(len, datasets.values())) != len(df):

        raise ValueError(
            "Split does not cover complete dataset"
        )

    if not (

        train["transaction_date"].max()

        < validation["transaction_date"].min()

        and

        validation["transaction_date"].max()

        < test["transaction_date"].min()

    ):

        raise ValueError(
            "Chronological overlap detected"
        )

    return train, validation, test
