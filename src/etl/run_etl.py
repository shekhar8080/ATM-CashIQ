
from time import perf_counter

from loguru import logger

from config.settings import (
    BASE_DIR,
    ETL_PIPELINE_NAME
)

from database.connection import engine

from .extract import extract_all
from .transform import transform_all
from .validate import validate_all
from .load import load_all
from .audit import (
    start_execution,
    finish_execution
)


LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(
    parents=True,
    exist_ok=True
)

logger.add(
    LOG_DIR / "etl_pipeline.log",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    level="INFO",
    backtrace=False,
    diagnose=False
)


def main():

    execution_id = None

    processed = 0

    start_time = perf_counter()

    try:

        logger.info(
            "ATM-CashIQ ETL pipeline started"
        )

        execution_id = start_execution(
            ETL_PIPELINE_NAME
        )

        logger.info(
            f"Execution ID: {execution_id}"
        )

        # --------------------
        # Extract
        # --------------------

        raw_datasets = extract_all()

        processed = sum(
            len(df)
            for df in raw_datasets.values()
        )

        # --------------------
        # Transform
        # --------------------

        clean_datasets = transform_all(
            raw_datasets
        )

        # --------------------
        # Validate
        # --------------------

        validate_all(clean_datasets)

        # --------------------
        # Load and audit
        # --------------------

        with engine.begin() as connection:

            stats = load_all(
                connection,
                clean_datasets
            )

            duration = (
                perf_counter() - start_time
            )

            finish_execution(
                connection=connection,
                execution_id=execution_id,
                status="Success",
                duration=duration,
                processed=stats.processed,
                inserted=stats.inserted,
                updated=stats.updated,
                unchanged=stats.unchanged
            )

        # Success is logged only after commit

        logger.success(
            f"ETL completed | "
            f"Execution ID={execution_id} | "
            f"Inserted={stats.inserted:,} | "
            f"Updated={stats.updated:,} | "
            f"Unchanged={stats.unchanged:,} | "
            f"Duration={duration:.2f}s"
        )

        return stats

    except Exception as exc:

        duration = (
            perf_counter() - start_time
        )

        logger.exception(
            "ETL pipeline failed"
        )

        if execution_id is not None:

            try:

                with engine.begin() as connection:

                    finish_execution(
                        connection=connection,
                        execution_id=execution_id,
                        status="Failed",
                        duration=duration,
                        processed=processed,
                        error_message=str(exc)
                    )

            except Exception:

                logger.exception(
                    "Failed to update audit log"
                )

        raise


if __name__ == "__main__":

    main()
