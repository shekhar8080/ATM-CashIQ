
from pathlib import Path

import numpy as np
import pandas as pd

from loguru import logger

from config.settings import (
    BASE_DIR,
    RANDOM_SEED,
    DATA_START_DATE,
    DATA_END_DATE
)

from .locations import generate_locations
from .calendar import generate_calendar
from .atm_master import generate_atm_master
from .simulator import simulate_operations
from .validation import validate_data


def main():

    rng = np.random.default_rng(RANDOM_SEED)

    locations = generate_locations()

    calendar = generate_calendar()

    atms = generate_atm_master(
        locations, rng
    )

    transactions, balances, refills = (
        simulate_operations(
            atms,
            locations,
            calendar,
            rng
        )
    )

    days = len(
        pd.date_range(
            DATA_START_DATE,
            DATA_END_DATE
        )
    )

    validate_data(
        atms,
        locations,
        calendar,
        transactions,
        balances,
        refills,
        days
    )

    output = Path(BASE_DIR) / "data" / "raw"

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    datasets = {
        "locations": locations,
        "calendar_dim": calendar,
        "atm_master": atms,
        "atm_daily_transactions": transactions,
        "atm_daily_cash_balance": balances,
        "atm_replenishment": refills
    }

    for name, df in datasets.items():

        df.to_csv(
            output / f"{name}.csv",
            index=False
        )

        logger.info(
            f"{name}: {len(df):,} rows"
        )

    logger.success(
        "Synthetic data generated and validated"
    )


if __name__ == "__main__":

    main()
