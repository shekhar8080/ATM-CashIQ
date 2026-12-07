
import numpy as np
import pandas as pd

from .data_loader import TARGET_COLUMN


def safe_divide(numerator, denominator):

    if denominator == 0:
        return np.nan

    return numerator / denominator


def calculate_kpis(df):

    total_demand = df[TARGET_COLUMN].sum()

    total_withdrawal = (
        df["total_withdrawal_amount"].sum()
    )

    return {
        "total_atms": int(
            df["atm_id"].nunique()
        ),

        "total_atm_days": int(len(df)),

        "total_transactions": int(
            df["total_transactions"].sum()
        ),

        "total_demand": float(total_demand),

        "total_withdrawal": float(
            total_withdrawal
        ),

        "total_unmet_demand": float(
            df["unmet_demand_amount"].sum()
        ),

        "avg_daily_demand_per_atm": float(
            df[TARGET_COLUMN].mean()
        ),

        "demand_fulfillment_pct": float(
            safe_divide(
                total_withdrawal,
                total_demand
            ) * 100
        ),

        "cash_out_days": int(
            df["is_cash_out"].sum()
        ),

        "cash_out_rate_pct": float(
            df["is_cash_out"].mean() * 100
        ),

        "avg_closing_cash": float(
            df["closing_cash"].mean()
        ),

        "cash_utilization_pct": float(
            safe_divide(
                total_withdrawal,
                df["available_cash"].sum()
            ) * 100
        )
    }


def descriptive_statistics(df):

    demand = df[TARGET_COLUMN]

    mean = demand.mean()

    std = demand.std()

    return pd.Series({

        "count": demand.count(),
        "mean": mean,
        "median": demand.median(),
        "std": std,
        "variance": demand.var(),
        "minimum": demand.min(),
        "maximum": demand.max(),

        "p10": demand.quantile(0.10),
        "p25": demand.quantile(0.25),
        "p50": demand.quantile(0.50),
        "p75": demand.quantile(0.75),
        "p90": demand.quantile(0.90),
        "p95": demand.quantile(0.95),
        "p99": demand.quantile(0.99),

        "skewness": demand.skew(),
        "excess_kurtosis": demand.kurt(),

        "coefficient_of_variation_pct":
            safe_divide(std, mean) * 100

    }, name="value")


def atm_analysis(df):

    result = df.groupby(
        ["atm_id", "atm_name",
         "area_name", "location_type"]
    ).agg(

        observations=(
            TARGET_COLUMN, "size"
        ),

        total_demand=(
            TARGET_COLUMN, "sum"
        ),

        avg_daily_demand=(
            TARGET_COLUMN, "mean"
        ),

        demand_std=(
            TARGET_COLUMN, "std"
        ),

        p95_demand=(
            TARGET_COLUMN,
            lambda x: x.quantile(0.95)
        ),

        total_withdrawal=(
            "total_withdrawal_amount", "sum"
        ),

        total_unmet_demand=(
            "unmet_demand_amount", "sum"
        ),

        total_available_cash=(
            "available_cash", "sum"
        ),

        avg_closing_cash=(
            "closing_cash", "mean"
        ),

        cash_out_days=(
            "is_cash_out", "sum"
        ),

        cash_out_rate=(
            "is_cash_out", "mean"
        )

    ).reset_index()

    result["cash_out_rate_pct"] = (
        result["cash_out_rate"] * 100
    )

    result["demand_cv_pct"] = (
        result["demand_std"]
        / result["avg_daily_demand"]
        .replace(0, np.nan)
    ) * 100

    result["cash_utilization_pct"] = (
        result["total_withdrawal"]
        / result["total_available_cash"]
        .replace(0, np.nan)
    ) * 100

    return result.sort_values(
        "avg_daily_demand",
        ascending=False
    )


def group_analysis(df, column):

    result = df.groupby(column).agg(

        total_atms=("atm_id", "nunique"),

        observations=(TARGET_COLUMN, "size"),

        avg_demand=(TARGET_COLUMN, "mean"),

        median_demand=(TARGET_COLUMN, "median"),

        total_demand=(TARGET_COLUMN, "sum"),

        cash_out_rate=("is_cash_out", "mean")

    ).reset_index()

    result["cash_out_rate_pct"] = (
        result["cash_out_rate"] * 100
    )

    return result


def monthly_analysis(df):

    result = df.groupby("month").agg(

        total_demand=(
            TARGET_COLUMN, "sum"
        ),

        avg_atm_day_demand=(
            TARGET_COLUMN, "mean"
        ),

        total_withdrawal=(
            "total_withdrawal_amount", "sum"
        ),

        total_unmet_demand=(
            "unmet_demand_amount", "sum"
        ),

        cash_out_days=(
            "is_cash_out", "sum"
        )

    ).reset_index()

    result = result.sort_values("month")

    result["mom_growth_pct"] = (
        result["total_demand"]
        .pct_change(fill_method=None) * 100
    )

    return result



def segment_atms(atm_summary):

    result = atm_summary.copy()

    demand_threshold = (
        result["avg_daily_demand"].median()
    )

    utilization_threshold = (
        result["cash_utilization_pct"].median()
    )

    conditions = [

        (
            (result["avg_daily_demand"]
             >= demand_threshold)

            &

            (result["cash_utilization_pct"]
             >= utilization_threshold)
        ),

        (
            (result["avg_daily_demand"]
             < demand_threshold)

            &

            (result["cash_utilization_pct"]
             < utilization_threshold)
        ),

        (
            (result["avg_daily_demand"]
             >= demand_threshold)

            &

            (result["cash_utilization_pct"]
             < utilization_threshold)
        ),

        (
            (result["avg_daily_demand"]
             < demand_threshold)

            &

            (result["cash_utilization_pct"]
             >= utilization_threshold)
        )
    ]

    labels = [
        "High Demand - High Utilization",
        "Low Demand - Low Utilization",
        "High Demand - Low Utilization",
        "Low Demand - High Utilization"
    ]

    result["atm_segment"] = np.select(
        conditions,
        labels,
        default="Unclassified"
    )

    return result
