
from decimal import Decimal

import pandas as pd
import pytest

from sqlalchemy import text

from database.connection import engine

from src.etl.extract import extract_all

from src.etl.transform import (
    transform_table,
    transform_all,
    parse_decimal
)

from src.etl.validate import validate_all


@pytest.fixture(scope="module")
def datasets():

    return transform_all(
        extract_all()
    )


def test_decimal_precision():

    result = (
        parse_decimal("0.1")
        + parse_decimal("0.2")
    )

    assert result == Decimal("0.3")


def test_invalid_decimal():

    with pytest.raises(ValueError):

        parse_decimal("invalid")


def test_source_file_count(datasets):

    assert len(datasets) == 6


def test_transaction_row_count(datasets):

    assert len(
        datasets["atm_daily_transactions"]
    ) == 109600


def test_duplicate_detection():

    df = extract_all()[
        "atm_daily_transactions"
    ].head(1)

    duplicate_df = pd.concat(
        [df, df],
        ignore_index=True
    )

    with pytest.raises(
        ValueError,
        match="duplicate"
    ):

        transform_table(
            "atm_daily_transactions",
            duplicate_df
        )


def test_business_validation(datasets):

    validate_all(datasets)


def test_database_transaction_count():

    with engine.connect() as connection:

        count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM atm_daily_transactions
            """)
        ).scalar()

    assert count == 109600


def test_database_cash_reconciliation():

    with engine.connect() as connection:

        count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM atm_daily_cash_balance
                WHERE closing_cash <>
                    opening_cash
                    + replenished_cash
                    - withdrawn_cash
            """)
        ).scalar()

    assert count == 0


def test_transaction_rollback():

    with engine.connect() as connection:

        transaction = connection.begin()

        try:

            original_name = connection.execute(
                text("""
                    SELECT atm_name
                    FROM atm_master
                    WHERE atm_id = 'ATM001'
                """)
            ).scalar_one()

            connection.execute(
                text("""
                    UPDATE atm_master
                    SET atm_name = 'Rollback Test'
                    WHERE atm_id = 'ATM001'
                """)
            )

        finally:

            transaction.rollback()

    with engine.connect() as connection:

        current_name = connection.execute(
            text("""
                SELECT atm_name
                FROM atm_master
                WHERE atm_id = 'ATM001'
            """)
        ).scalar_one()

    assert current_name == original_name
