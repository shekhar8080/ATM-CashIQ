
from sqlalchemy import inspect, text
from database.connection import engine


EXPECTED_TABLES = {
    "locations",
    "atm_master",
    "calendar_dim",
    "atm_daily_transactions",
    "atm_daily_cash_balance",
    "atm_replenishment",
    "model_registry",
    "atm_demand_forecast",
    "atm_cash_recommendations",
    "pipeline_execution_log"
}


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        )

        assert result.scalar() == 1


def test_required_tables():

    inspector = inspect(engine)

    actual_tables = set(inspector.get_table_names())

    missing_tables = EXPECTED_TABLES - actual_tables

    assert not missing_tables, (f"Missing tables: {missing_tables}")


def test_transaction_unique_constraint():

    inspector = inspect(engine)

    constraints = inspector.get_unique_constraints("atm_daily_transactions")

    assert any(
        item["column_names"] ==
        ["atm_id", "transaction_date"]
        for item in constraints
    )
