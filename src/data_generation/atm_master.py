
import numpy as np
import pandas as pd

from config.settings import (
    TOTAL_ATMS,
    DATA_START_DATE
)


def generate_atm_master(locations, rng):

    records = []

    location_ids = locations["location_id"].to_numpy()

    assigned_locations = np.resize(location_ids,TOTAL_ATMS).copy()

    rng.shuffle(assigned_locations)

    for i, location_id in enumerate(assigned_locations, start=1):

        location = locations.loc[locations["location_id"] == location_id].iloc[0]

        capacity = int(
            rng.choice([
                800000,
                1000000,
                1200000,
                1500000,
                1800000,
                2000000
            ])
        )

        threshold = int(capacity * 0.15)

        installation_date = (pd.Timestamp(DATA_START_DATE) - pd.Timedelta(days=int(rng.integers(30, 1500)))).date()

        records.append({
            "atm_id": f"ATM{i:03d}",
            "atm_name": (
                f"{location['area_name']} ATM {i:03d}"
            ),
            "location_id": int(location_id),
            "installation_date": installation_date,
            "max_cash_capacity": capacity,
            "min_cash_threshold": threshold,
            "refill_cost": int(
                rng.integers(1500, 3501)
            ),
            "replenishment_lead_days": int(
                rng.choice([1, 2])
            ),
            "atm_status": "Active"
        })

    return pd.DataFrame(records)
