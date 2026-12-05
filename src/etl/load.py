
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd

from sqlalchemy import text
from loguru import logger

from config.settings import ETL_BATCH_SIZE
from .table_config import TABLE_CONFIG


@dataclass
class LoadStats:

    processed: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0


def normalize_value(value):

    if value is None or pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if isinstance(value, np.generic):
        return value.item()

    return value


def get_key(record, keys):

    return tuple(
        record[column]
        for column in keys
    )


def get_existing_records(connection,table_name,columns,keys):

    selected_columns = ", ".join(f"`{col}`" for col in columns)

    query = text(f"SELECT {selected_columns} " f"FROM `{table_name}`")

    existing = {}

    result = connection.execute(query).mappings()

    for row in result:

        record = {
            col: normalize_value(row[col])
            for col in columns
        }

        key = get_key(record, keys)

        existing[key] = record

    return existing



def build_upsert_query(table_name,columns,keys):

    column_sql = ", ".join(
        f"`{col}`" for col in columns
    )

    placeholders = ", ".join(
        f":{col}" for col in columns
    )

    update_columns = [
        col for col in columns
        if col not in keys
    ]

    update_sql = ", ".join(
        f"`{col}` = VALUES(`{col}`)"
        for col in update_columns
    )

    query = f"""
        INSERT INTO `{table_name}`
        ({column_sql})
        VALUES ({placeholders})
        ON DUPLICATE KEY UPDATE
        {update_sql}
    """

    return text(query)



def load_table(
    connection,
    table_name,
    df
):

    if ETL_BATCH_SIZE <= 0:

        raise ValueError(
            "ETL_BATCH_SIZE must be positive"
        )

    config = TABLE_CONFIG[table_name]

    columns = config["columns"]
    keys = config["keys"]

    stats = LoadStats(
        processed=len(df)
    )

    existing = get_existing_records(
        connection,
        table_name,
        columns,
        keys
    )

    query = build_upsert_query(
        table_name,
        columns,
        keys
    )

    batch = []

    for values in df[columns].itertuples(
        index=False,
        name=None
    ):

        record = {
            col: normalize_value(value)
            for col, value in zip(
                columns, values
            )
        }

        key = get_key(record, keys)

        old_record = existing.get(key)

        if old_record is None:

            stats.inserted += 1

        elif old_record == record:

            stats.unchanged += 1

            continue

        else:

            stats.updated += 1

        batch.append(record)

        if len(batch) >= ETL_BATCH_SIZE:

            connection.execute(
                query, batch
            )

            batch.clear()

    # Load remaining records

    if batch:

        connection.execute(
            query, batch
        )

    logger.info(
        f"{table_name} | "
        f"Processed={stats.processed:,} | "
        f"Inserted={stats.inserted:,} | "
        f"Updated={stats.updated:,} | "
        f"Unchanged={stats.unchanged:,}"
    )

    return stats


def load_all(connection, datasets):

    total = LoadStats()

    for table_name in TABLE_CONFIG:

        stats = load_table(
            connection,
            table_name,
            datasets[table_name]
        )

        total.processed += stats.processed
        total.inserted += stats.inserted
        total.updated += stats.updated
        total.unchanged += stats.unchanged

    return total
