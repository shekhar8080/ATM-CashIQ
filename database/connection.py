
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from loguru import logger

from config.settings import (
    DB_HOST,
    DB_PORT,
    DB_USER,
    DB_PASSWORD,
    DB_NAME
)


database_url = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME,
    query={"charset": "utf8mb4"}
)


engine = create_engine(
    database_url,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
    pool_pre_ping=True
)


def test_connection():

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT DATABASE()")
            )

            database_name = result.scalar()

            logger.success(
                f"Connected to database: {database_name}"
            )

        return True

    except Exception:

        logger.exception("Database connection failed")

        return False


if __name__ == "__main__":
    raise SystemExit(0 if test_connection() else 1)
