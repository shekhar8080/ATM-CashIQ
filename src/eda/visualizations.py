
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from statsmodels.graphics.tsaplots import plot_acf

from .data_loader import TARGET_COLUMN

from .statistical_analysis import (
    get_daily_series,
    seasonal_decomposition
)


sns.set_theme(style="whitegrid")


WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


def save_chart(fig, output_dir, filename):

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.tight_layout()

    fig.savefig(
        output_dir / filename,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)


def generate_visualizations(
    df,
    atm_summary,
    pearson,
    output_dir
):

    # 1. Daily network demand

    daily = get_daily_series(df)

    fig, ax = plt.subplots(figsize=(14, 5))

    ax.plot(
        daily.index,
        daily / 1e7,
        alpha=0.35,
        label="Daily demand"
    )

    ax.plot(
        daily.index,
        daily.rolling(30).mean() / 1e7,
        label="30-day moving average"
    )

    ax.set_title("Daily ATM Network Demand")
    ax.set_ylabel("Demand (INR crore)")
    ax.legend()

    save_chart(
        fig, output_dir,
        "01_daily_demand.png"
    )

    # 2. Monthly demand

    monthly = df.groupby(
        "month"
    )[TARGET_COLUMN].sum() / 1e7

    fig, ax = plt.subplots(figsize=(15, 5))

    monthly.plot(kind="bar", ax=ax)

    ax.set_title("Monthly Network Demand")
    ax.set_ylabel("Demand (INR crore)")
    ax.tick_params(axis="x", rotation=90)

    save_chart(
        fig, output_dir,
        "02_monthly_demand.png"
    )

    # 3. Demand distribution

    fig, ax = plt.subplots(figsize=(10, 5))

    sns.histplot(
        df[TARGET_COLUMN] / 1e5,
        bins=60,
        kde=True,
        ax=ax
    )

    ax.set_title("ATM Daily Demand Distribution")
    ax.set_xlabel("Demand (INR lakh)")

    save_chart(
        fig, output_dir,
        "03_demand_distribution.png"
    )

    # 4. Top 10 ATMs

    top_atms = atm_summary.nlargest(
        10, "avg_daily_demand"
    ).copy()

    top_atms["demand_lakh"] = (
        top_atms["avg_daily_demand"] / 1e5
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    sns.barplot(
        data=top_atms,
        x="demand_lakh",
        y="atm_id",
        ax=ax
    )

    ax.set_title("Top 10 ATMs by Average Demand")
    ax.set_xlabel("Average daily demand (INR lakh)")

    save_chart(
        fig, output_dir,
        "04_top_atms.png"
    )

    # 5. Weekday demand

    fig, ax = plt.subplots(figsize=(11, 5))

    weekday = df.groupby(
        "day_name"
    )[TARGET_COLUMN].mean()

    weekday = weekday.reindex(
        WEEKDAY_ORDER
    ) / 1e5

    weekday.plot(kind="bar", ax=ax)

    ax.set_title("Average Demand by Weekday")
    ax.set_ylabel("Demand (INR lakh)")
    ax.tick_params(axis="x", rotation=30)

    save_chart(
        fig, output_dir,
        "05_weekday_demand.png"
    )

    # 6. Location-wise demand

    fig, ax = plt.subplots(figsize=(11, 6))

    plot_df = df.assign(
        demand_lakh=df[TARGET_COLUMN] / 1e5
    )

    sns.boxplot(
        data=plot_df,
        x="demand_lakh",
        y="location_type",
        showfliers=False,
        ax=ax
    )

    ax.set_title("Demand by Location Type")
    ax.set_xlabel("Daily demand (INR lakh)")

    save_chart(
        fig, output_dir,
        "06_location_demand.png"
    )

    # 7. Salary-day impact

    fig, ax = plt.subplots(figsize=(8, 5))

    salary = df.groupby(
        "is_salary_day"
    )[TARGET_COLUMN].mean().reindex([0, 1])

    salary.index = [
        "Normal day",
        "Salary day"
    ]

    (salary / 1e5).plot(
        kind="bar", ax=ax
    )

    ax.set_title("Salary-Day Demand Impact")
    ax.set_ylabel("Average demand (INR lakh)")
    ax.tick_params(axis="x", rotation=0)

    save_chart(
        fig, output_dir,
        "07_salary_impact.png"
    )

    # 8. Festival impact

    fig, ax = plt.subplots(figsize=(8, 5))

    festival = df.groupby(
        "is_festival"
    )[TARGET_COLUMN].mean().reindex([0, 1])

    festival.index = [
        "Normal day",
        "Festival day"
    ]

    (festival / 1e5).plot(
        kind="bar", ax=ax
    )

    ax.set_title("Festival Demand Impact")
    ax.set_ylabel("Average demand (INR lakh)")
    ax.tick_params(axis="x", rotation=0)

    save_chart(
        fig, output_dir,
        "08_festival_impact.png"
    )

    # 9. High-risk ATMs

    high_risk = atm_summary.nlargest(
        15, "cash_out_rate_pct"
    )

    fig, ax = plt.subplots(figsize=(10, 7))

    sns.barplot(
        data=high_risk,
        x="cash_out_rate_pct",
        y="atm_id",
        ax=ax
    )

    ax.set_title("Top 15 ATMs by Cash-Out Rate")
    ax.set_xlabel("Cash-out rate (%)")

    save_chart(
        fig, output_dir,
        "09_high_risk_atms.png"
    )

    # 10. Cash-out heatmap

    risk_pivot = df.pivot_table(

        index="atm_id",
        columns="month",
        values="is_cash_out",
        aggfunc="mean"

    ) * 100

    risk_order = atm_summary.sort_values(
        "cash_out_rate_pct",
        ascending=False
    )["atm_id"]

    risk_pivot = risk_pivot.reindex(
        risk_order
    )

    fig, ax = plt.subplots(figsize=(17, 16))

    sns.heatmap(
        risk_pivot,
        cmap="Reds",
        vmin=0,
        vmax=100,
        ax=ax,
        cbar_kws={
            "label": "Cash-out rate (%)"
        }
    )

    ax.set_title("Monthly ATM Cash-Out Heatmap")

    save_chart(
        fig, output_dir,
        "10_cash_out_heatmap.png"
    )

    # 11. Demand vs cash utilization

    fig, ax = plt.subplots(figsize=(10, 6))

    scatter_df = atm_summary.assign(

        demand_lakh=(
            atm_summary["avg_daily_demand"]
            / 1e5
        )

    )

    sns.scatterplot(
        data=scatter_df,
        x="demand_lakh",
        y="cash_utilization_pct",
        hue="location_type",
        size="cash_out_rate_pct",
        sizes=(30, 200),
        ax=ax
    )

    ax.axvline(
        scatter_df["demand_lakh"].median(),
        linestyle="--"
    )

    ax.axhline(
        scatter_df["cash_utilization_pct"].median(),
        linestyle="--"
    )

    ax.set_title("Demand vs Cash Utilization")
    ax.set_xlabel("Average demand (INR lakh)")
    ax.set_ylabel("Cash utilization (%)")

    save_chart(
        fig, output_dir,
        "11_demand_utilization.png"
    )

    # 12. Correlation heatmap

    fig, ax = plt.subplots(figsize=(14, 11))

    sns.heatmap(
        pearson,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        center=0,
        vmin=-1,
        vmax=1,
        ax=ax
    )

    ax.set_title("Pearson Correlation Matrix")

    save_chart(
        fig, output_dir,
        "12_correlation_heatmap.png"
    )

    # 13. Autocorrelation

    fig, ax = plt.subplots(figsize=(12, 5))

    plot_acf(
        daily,
        lags=60,
        zero=False,
        ax=ax
    )

    ax.set_title("Network Demand Autocorrelation")

    save_chart(
        fig, output_dir,
        "13_autocorrelation.png"
    )

    # 14. Seasonal decomposition

    decomposition = seasonal_decomposition(df)

    fig = decomposition.plot()

    fig.set_size_inches(14, 10)

    save_chart(
        fig, output_dir,
        "14_seasonal_decomposition.png"
    )
