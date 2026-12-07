import numpy as np
import pandas as pd
import pytest

from src.features.lag_features import (
    create_lag_features,
    create_growth_features
)

from src.features.rolling_features import (
    create_rolling_features,
    create_ewm_features
)

from src.features.data_split import (
    chronological_split
)


@pytest.fixture
def sample_data():

    dates = pd.date_range(
        "2026-01-01",
        periods=40,
        freq="D"
    )

    atm_a = pd.DataFrame({

        "atm_id": "ATM001",

        "transaction_date": dates,

        "cash_demand": np.arange(
            100, 140
        ) * 1000

    })

    atm_b = pd.DataFrame({

        "atm_id": "ATM002",

        "transaction_date": dates,

        "cash_demand": np.arange(
            200, 240
        ) * 1000

    })

    return pd.concat(
        [atm_a, atm_b],
        ignore_index=True
    )


def test_lag_one(sample_data):

    result = create_lag_features(
        sample_data
    )

    atm_a = result[
        result["atm_id"] == "ATM001"
    ]

    assert atm_a.iloc[1]["lag_1"] == 100000


def test_lag_seven(sample_data):

    result = create_lag_features(
        sample_data
    )

    atm_a = result[
        result["atm_id"] == "ATM001"
    ]

    assert atm_a.iloc[7]["lag_7"] == 100000


def test_atm_boundary(sample_data):

    result = create_lag_features(
        sample_data
    )

    atm_b = result[
        result["atm_id"] == "ATM002"
    ]

    assert pd.isna(
        atm_b.iloc[0]["lag_1"]
    )


def test_rolling_mean(sample_data):

    result = create_rolling_features(
        sample_data
    )

    atm_a = result[
        result["atm_id"] == "ATM001"
    ]

    expected = np.mean(
        np.arange(100, 107) * 1000
    )

    assert np.isclose(

        atm_a.iloc[7]["rolling_mean_7"],

        expected

    )


def test_rolling_warmup(sample_data):

    result = create_rolling_features(
        sample_data
    )

    atm_a = result[
        result["atm_id"] == "ATM001"
    ]

    assert atm_a.iloc[:30][
        "rolling_mean_30"
    ].isna().all()


def test_growth_feature(sample_data):

    result = create_growth_features(
        sample_data
    )

    atm_a = result[
        result["atm_id"] == "ATM001"
    ]

    expected = (
        (101000 - 100000)
        / 100000
    )

    assert np.isclose(

        atm_a.iloc[2]["demand_growth_1"],

        expected

    )


def test_current_target_leakage(sample_data):

    def generate(df):

        df = create_lag_features(df)

        df = create_rolling_features(df)

        df = create_ewm_features(df)

        df = create_growth_features(df)

        return df

    original = generate(
        sample_data.copy()
    )

    modified = sample_data.copy()

    target_date = pd.Timestamp(
        "2026-02-05"
    )

    mask = (

        (modified["atm_id"] == "ATM001")

        &

        (modified["transaction_date"] == target_date)

    )

    # Modify current-day target

    modified.loc[
        mask,
        "cash_demand"
    ] = 999999999

    changed = generate(modified)

    feature_columns = [

        column

        for column in original.columns

        if column.startswith(

            (
                "lag_",
                "rolling_",
                "ewm_",
                "demand_growth_"
            )

        )

    ]

    original_row = original.loc[
        mask,
        feature_columns
    ]

    changed_row = changed.loc[
        mask,
        feature_columns
    ]

    pd.testing.assert_frame_equal(

        original_row.reset_index(drop=True),

        changed_row.reset_index(drop=True)

    )


def test_chronological_split():

    df = pd.DataFrame({

        "atm_id": ["ATM001"] * 3,

        "transaction_date": pd.to_datetime([

            "2026-05-31",

            "2026-08-31",

            "2026-11-30"

        ])

    })

    train, validation, test = (
        chronological_split(df)
    )

    assert len(train) == 1

    assert len(validation) == 1

    assert len(test) == 1

    assert (

        train["transaction_date"].max()

        < validation["transaction_date"].min()

        < test["transaction_date"].min()

    )
