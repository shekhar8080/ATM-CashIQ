
import pandas as pd

from loguru import logger

from config.settings import BASE_DIR
from .table_config import TABLE_CONFIG


RAW_DIR = BASE_DIR / "data" / "raw"


def extract_table(table_name):

    file_path = RAW_DIR / f"{table_name}.csv"

    if not file_path.is_file():

        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    logger.info(
        f"Extracting: {file_path.name}"
    )

    df = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8"
    )

    expected_columns = TABLE_CONFIG[
        table_name
    ]["columns"]

    missing_columns = (
        set(expected_columns) - set(df.columns)
    )

    extra_columns = (
        set(df.columns) - set(expected_columns)
    )

    if missing_columns or extra_columns:

        raise ValueError(
            f"{table_name}: "
            f"Missing columns={missing_columns}, "
            f"Unexpected columns={extra_columns}"
        )

    if df.empty and table_name != "atm_replenishment":

        raise ValueError(
            f"Empty source file: {table_name}"
        )

    df = df[expected_columns].copy()

    logger.success(
        f"{table_name}: {len(df):,} rows extracted"
    )

    return df


def extract_all():

    datasets = {}

    for table_name in TABLE_CONFIG:

        datasets[table_name] = extract_table(
            table_name
        )

    return datasets
