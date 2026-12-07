
import numpy as np
import pandas as pd

from scipy import stats

from statsmodels.tsa.stattools import (
    acf,
    adfuller
)

from statsmodels.tsa.seasonal import STL

from .data_loader import TARGET_COLUMN


def detect_outliers(df):

    result = df.copy()

    grouped = result.groupby(
        "atm_id"
    )[TARGET_COLUMN]

    result["q1"] = grouped.transform(
        lambda x: x.quantile(0.25)
    )

    result["q3"] = grouped.transform(
        lambda x: x.quantile(0.75)
    )

    result["iqr"] = (
        result["q3"] - result["q1"]
    )

    result["lower_bound"] = (
        result["q1"] - 1.5 * result["iqr"]
    )

    result["upper_bound"] = (
        result["q3"] + 1.5 * result["iqr"]
    )

    result["is_outlier"] = (

        (result[TARGET_COLUMN]
         < result["lower_bound"])

        |

        (result[TARGET_COLUMN]
         > result["upper_bound"])

    ).astype(int)

    return result


def correlation_analysis(df):

    columns = [
        TARGET_COLUMN,
        "max_cash_capacity",
        "total_transactions",
        "total_withdrawal_amount",
        "unmet_demand_amount",
        "opening_cash",
        "closing_cash",
        "replenished_cash",
        "is_cash_out",
        "is_weekend",
        "is_salary_day",
        "is_festival",
        "is_holiday"
    ]

    pearson = df[columns].corr(
        method="pearson"
    )

    spearman = df[columns].corr(
        method="spearman"
    )

    return pearson, spearman


def event_impact_analysis(df, flag):

    # Compare each ATM against itself

    paired = df.groupby(
        ["atm_id", flag]
    )[TARGET_COLUMN].mean().unstack()

    if 0 not in paired or 1 not in paired:

        return {
            "event": flag,
            "status": "Insufficient groups"
        }

    paired = paired[[0, 1]].dropna()

    paired.columns = [
        "normal_demand",
        "event_demand"
    ]

    if len(paired) < 2:

        return {
            "event": flag,
            "status": "Insufficient ATM pairs"
        }

    normal_mean = paired[
        "normal_demand"
    ].mean()

    event_mean = paired[
        "event_demand"
    ].mean()

    differences = (
        paired["event_demand"]
        - paired["normal_demand"]
    )

    if np.allclose(differences, 0):

        statistic = 0.0
        p_value = 1.0

    else:

        statistic, p_value = stats.ttest_rel(
            paired["event_demand"],
            paired["normal_demand"]
        )

    uplift = (
        (event_mean - normal_mean)
        / normal_mean * 100
        if normal_mean != 0
        else np.nan
    )

    return {

        "event": flag,

        "status": "Completed",

        "paired_atms": int(len(paired)),

        "normal_avg_demand": float(
            normal_mean
        ),

        "event_avg_demand": float(
            event_mean
        ),

        "demand_uplift_pct": float(
            uplift
        ),

        "mean_difference": float(
            differences.mean()
        ),

        "t_statistic": float(statistic),

        "p_value": float(p_value),

        "significant_at_5_pct_unadjusted":
            bool(p_value < 0.05)

    }


def get_daily_series(df):

    daily = df.groupby(
        "transaction_date"
    )[TARGET_COLUMN].sum()

    daily = daily.sort_index().asfreq("D")

    if daily.isna().any():

        raise ValueError(
            "Missing dates in daily time series"
        )

    return daily


def autocorrelation_analysis(df):

    daily = get_daily_series(df)

    values = acf(
        daily,
        nlags=60,
        fft=True
    )

    return pd.DataFrame({

        "lag": range(len(values)),

        "autocorrelation": values

    })


def stationarity_test(df):

    daily = get_daily_series(df)

    statistic, p_value, used_lags, nobs, \
        critical_values, icbest = adfuller(
            daily,
            autolag="AIC"
        )

    return {

        "adf_statistic": float(statistic),

        "p_value": float(p_value),

        "used_lags": int(used_lags),

        "observations": int(nobs),

        "critical_values": {
            k: float(v)
            for k, v in critical_values.items()
        },

        "reject_unit_root_at_5_pct":
            bool(p_value < 0.05)

    }


def seasonal_decomposition(df):

    daily = get_daily_series(df)

    model = STL(
        daily,
        period=7,
        robust=True
    )

    return model.fit()
