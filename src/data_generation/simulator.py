
import numpy as np
import pandas as pd

from config.settings import (
    DATA_START_DATE,
    DATA_END_DATE
)


LOCATION_FACTORS = {
    "Residential": 1.0,
    "Commercial": 1.25,
    "Railway Station": 1.5,
    "Shopping Mall": 1.15,
    "Hospital": 0.85,
    "Industrial": 0.95,
    "Airport": 1.6,
    "Rural": 0.65
}


def simulate_operations(
    atms, locations, calendar, rng
):

    transactions = []
    balances = []
    refills = []

    history = calendar.loc[
        calendar["calendar_date"]
        .astype(str)
        .between(DATA_START_DATE, DATA_END_DATE)
    ]

    location_types = locations.set_index(
        "location_id"
    )["location_type"].to_dict()

    for atm in atms.itertuples(index=False):

        capacity = int(atm.max_cash_capacity)

        cash = int(capacity * 0.7 // 100 * 100)

        location = location_types[atm.location_id]

        base = (
            rng.uniform(35, 95)
            * LOCATION_FACTORS[location]
        )

        trend = rng.uniform(-0.03, 0.12)

        phase = int(rng.integers(0, 3))

        for day_index, day in enumerate(
            history.itertuples(index=False)
        ):

            date = day.calendar_date
            opening = cash
            refill = 0

            # ---------------------------
            # 1. Replenishment simulation
            # ---------------------------

            scheduled = (
                (day_index + phase) % 3 == 0
            )

            emergency = (
                cash < atm.min_cash_threshold
                and rng.random() < 0.75
            )

            if scheduled or emergency:

                refill = max(0, capacity - cash)

                if refill:

                    refills.append({
                        "atm_id": atm.atm_id,
                        "replenishment_datetime":
                            f"{date} 00:00:00",
                        "cash_before_refill": cash,
                        "refill_amount": refill,
                        "cash_after_refill":
                            cash + refill,
                        "replenishment_cost": int(
                            atm.refill_cost
                            * (1 if scheduled else 1.5)
                        ),
                        "replenishment_type": (
                            "Scheduled"
                            if scheduled
                            else "Emergency"
                        )
                    })

                    cash += refill

            # ---------------------------
            # 2. Demand factors
            # ---------------------------

            weekend = (
                (
                    0.75 if location in (
                        "Commercial", "Industrial"
                    ) else 1.2
                )
                if day.is_weekend else 1.0
            )

            salary = (
                1.4 if day.is_salary_day else 1.0
            )

            festival = (
                1.35 if day.is_festival else 1.0
            )

            season = 1 + 0.12 * np.cos(
                2 * np.pi
                * (day.month_number - 11) / 12
            )

            growth = (
                (1 + trend) ** (day_index / 365.25)
            )

            noise = rng.lognormal(
                -0.5 * 0.18 ** 2, 0.18
            )

            spike = (
                1.7 if rng.random() < 0.02 else 1.0
            )

            # ---------------------------
            # 3. Generate transactions
            # ---------------------------

            attempts = int(
                rng.poisson(
                    base
                    * weekend
                    * salary
                    * festival
                    * season
                    * growth
                    * noise
                    * spike
                )
            )

            amounts = np.clip(
                np.rint(
                    rng.lognormal(
                        np.log(3000),
                        0.65,
                        attempts
                    ) / 100
                ) * 100,
                100,
                20000
            ).astype(int)

            minutes = np.sort(
                rng.integers(360, 1380, attempts)
            )

            technical = (
                rng.random(attempts) < 0.015
            )

            requested = int(amounts.sum())

            withdrawn = 0
            successful = 0
            shortage = 0
            unmet = 0

            empty_since = (
                0 if cash == 0 else None
            )

            # ---------------------------
            # 4. Process each transaction
            # ---------------------------

            for amount, minute, failed in zip(
                amounts, minutes, technical
            ):

                amount = int(amount)

                if failed:
                    continue

                if amount > cash:

                    shortage += 1
                    unmet += amount

                    continue

                cash -= amount
                withdrawn += amount
                successful += 1

                if cash == 0 and empty_since is None:

                    empty_since = int(minute)

            # ---------------------------
            # 5. Save daily transactions
            # ---------------------------

            transactions.append({
                "atm_id": atm.atm_id,
                "transaction_date": date,
                "total_transactions": attempts,
                "successful_transactions": successful,
                "failed_transactions":
                    attempts - successful,
                "cash_shortage_failures": shortage,
                "total_requested_amount": requested,
                "total_withdrawal_amount": withdrawn,
                "unmet_demand_amount": unmet
            })

            # ---------------------------
            # 6. Save daily cash balance
            # ---------------------------

            balances.append({
                "atm_id": atm.atm_id,
                "balance_date": date,
                "opening_cash": opening,
                "replenished_cash": refill,
                "withdrawn_cash": withdrawn,
                "closing_cash": cash,
                "is_cash_out": int(
                    empty_since is not None
                ),
                "cash_out_minutes": (
                    1440 - empty_since
                    if empty_since is not None
                    else 0
                )
            })

    return (
        pd.DataFrame(transactions),
        pd.DataFrame(balances),
        pd.DataFrame(refills)
    )
