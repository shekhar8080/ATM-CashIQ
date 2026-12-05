
from decimal import Decimal, InvalidOperation

import numpy as np
import pandas as pd

from loguru import logger

from .table_config import TABLE_CONFIG


def parse_decimal(value):

    if pd.isna(value):
        return None

    try:

        result = Decimal(str(value))

        if not result.is_finite():
            raise ValueError("Non-finite number")

        return result

    except (InvalidOperation, ValueError):

        raise ValueError(
            f"Invalid decimal value: {value}"
        )


def transform_table(table_name, df):

    config = TABLE_CONFIG[table_name]

    df = df.copy()

    # 1. Remove leading and trailing spaces

    for column in df.columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # 2. Standardize ATM IDs

    if "atm_id" in df.columns:

        df["atm_id"] = (
            df["atm_id"].str.upper()
        )

    # 3. Validate mandatory columns

    required_columns = [
        col for col in config["columns"]
        if col not in config["nullable"]
    ]

    for column in required_columns:

        if df[column].isna().any():

            raise ValueError(
                f"{table_name}.{column}: "
                "Mandatory value is missing"
            )

    # 4. Convert date columns

    for column in config["dates"]:

        df[column] = pd.to_datetime(
            df[column],
            format="%Y-%m-%d",
            errors="raise"
        ).dt.date

    # 5. Convert datetime columns

    for column in config["datetimes"]:

        df[column] = pd.to_datetime(
            df[column],
            format="%Y-%m-%d %H:%M:%S",
            errors="raise"
        )

    # 6. Convert integer columns

    for column in config["integers"]:

        values = pd.to_numeric(
            df[column],
            errors="raise"
        )

        if (
            not np.isfinite(
                values.to_numpy(dtype=float)
            ).all()
            or (values % 1 != 0).any()
        ):

            raise ValueError(
                f"{table_name}.{column}: "
                "Invalid integer value"
            )

        df[column] = values.astype("Int64")

    # 7. Convert monetary/numeric columns

    for column in config["numbers"]:

        df[column] = df[column].map(
            parse_decimal
        )

    # 8. Detect duplicate business keys

    duplicate_mask = df.duplicated(
        subset=config["keys"],
        keep=False
    )

    if duplicate_mask.any():

        raise ValueError(
            f"{table_name}: "
            f"{duplicate_mask.sum()} rows "
            "have duplicate business keys"
        )

    # 9. Convert Pandas missing values to None

    df = df.astype(object).where(
        pd.notna(df),
        None
    )

    logger.success(
        f"{table_name}: Transformation completed"
    )

    return df


def transform_all(datasets):

    return {
        table_name: transform_table(
            table_name, df
        )
        for table_name, df in datasets.items()
    }
