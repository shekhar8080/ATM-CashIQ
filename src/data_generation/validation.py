
import pandas as pd


def validate_data(
    atms,
    locations,
    calendar,
    transactions,
    balances,
    refills,
    expected_days
):

    def require(condition, message):

        if not condition:
            raise ValueError(message)

    # Master key validation

    require(
        atms.atm_id.is_unique
        and locations.location_id.is_unique
        and calendar.calendar_date.is_unique,
        "Duplicate master keys"
    )

    require(
        atms.location_id.isin(
            locations.location_id
        ).all(),
        "Invalid location"
    )

    # Daily record and foreign key validation

    for df, date in [
        (transactions, "transaction_date"),
        (balances, "balance_date")
    ]:

        require(
            len(df) == len(atms) * expected_days,
            "Unexpected row count"
        )

        require(
            not df.duplicated(
                ["atm_id", date]
            ).any(),
            "Duplicate ATM-day"
        )

        require(
            df.atm_id.isin(atms.atm_id).all()
            and df[date].isin(
                calendar.calendar_date
            ).all(),
            "Invalid foreign key"
        )

    t = transactions
    b = balances

    # Transaction reconciliation

    require(
        (
            t.total_transactions
            == t.successful_transactions
            + t.failed_transactions
        ).all(),
        "Transaction count mismatch"
    )

    require(
        (
            t.cash_shortage_failures
            <= t.failed_transactions
        ).all(),
        "Invalid failure count"
    )

    require(
        (
            t.total_requested_amount
            >= t.total_withdrawal_amount
            + t.unmet_demand_amount
        ).all(),
        "Demand mismatch"
    )

    # Cash balance reconciliation

    require(
        (
            b.closing_cash
            == b.opening_cash
            + b.replenished_cash
            - b.withdrawn_cash
        ).all(),
        "Cash reconciliation failed"
    )

    require(
        (
            b[[
                "opening_cash",
                "closing_cash",
                "replenished_cash",
                "withdrawn_cash"
            ]] >= 0
        ).all().all(),
        "Negative cash"
    )

    # ATM capacity validation

    cap = b.atm_id.map(
        atms.set_index(
            "atm_id"
        ).max_cash_capacity
    )

    require(
        (
            b.opening_cash
            + b.replenished_cash <= cap
        ).all(),
        "Capacity exceeded"
    )

    # Previous closing = current opening

    ordered = b.sort_values(
        ["atm_id", "balance_date"]
    )

    previous = ordered.groupby(
        "atm_id"
    ).closing_cash.shift()

    mask = previous.notna()

    require(
        (
            ordered.loc[mask, "opening_cash"]
            == previous[mask]
        ).all(),
        "Balance continuity failed"
    )

    # Cross-table withdrawal validation

    joined = t.merge(
        b,
        left_on=["atm_id", "transaction_date"],
        right_on=["atm_id", "balance_date"],
        validate="one_to_one"
    )

    require(
        len(joined) == len(t)
        and (
            joined.total_withdrawal_amount
            == joined.withdrawn_cash
        ).all(),
        "Withdrawal mismatch"
    )

    require(
        b.cash_out_minutes.between(
            0, 1440
        ).all(),
        "Invalid cash-out duration"
    )

    # Replenishment reconciliation

    if not refills.empty:

        require(
            refills.atm_id.isin(atms.atm_id).all(),
            "Invalid refill ATM"
        )

        require(
            (
                refills.cash_after_refill
                == refills.cash_before_refill
                + refills.refill_amount
            ).all(),
            "Refill mismatch"
        )

        r = refills.assign(
            balance_date=pd.to_datetime(
                refills.replenishment_datetime
            ).dt.date
        ).groupby(
            ["atm_id", "balance_date"]
        ).refill_amount.sum()

        expected = b.set_index(
            ["atm_id", "balance_date"]
        ).replenished_cash

        require(
            r.index.isin(expected.index).all()
            and (
                r.reindex(
                    expected.index,
                    fill_value=0
                ) == expected
            ).all(),
            "Daily refill mismatch"
        )

    else:

        require(
            (b.replenished_cash == 0).all(),
            "Missing refill records"
        )
