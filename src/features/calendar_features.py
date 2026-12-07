
import numpy as np


def create_calendar_features(df):

    df = df.copy()

    # Day of week: Monday=1, Sunday=7

    df["day_of_week_sin"] = np.sin(
        2 * np.pi
        * (df["day_of_week"] - 1)
        / 7
    )

    df["day_of_week_cos"] = np.cos(
        2 * np.pi
        * (df["day_of_week"] - 1)
        / 7
    )

    # Month: January=1, December=12

    df["month_sin"] = np.sin(
        2 * np.pi
        * (df["month_number"] - 1)
        / 12
    )

    df["month_cos"] = np.cos(
        2 * np.pi
        * (df["month_number"] - 1)
        / 12
    )

    # Interaction features

    df["salary_weekend"] = (
        df["is_salary_day"]
        * df["is_weekend"]
    )

    df["festival_weekend"] = (
        df["is_festival"]
        * df["is_weekend"]
    )

    df["salary_festival"] = (
        df["is_salary_day"]
        * df["is_festival"]
    )

    return df
