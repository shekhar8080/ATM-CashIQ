
import json
from time import perf_counter

import numpy as np
import pandas as pd

from loguru import logger

from config.settings import BASE_DIR

from .data_loader import load_eda_data

from .descriptive_analysis import (
    calculate_kpis,
    descriptive_statistics,
    atm_analysis,
    group_analysis,
    monthly_analysis,
    segment_atms
)

from .statistical_analysis import (
    detect_outliers,
    correlation_analysis,
    event_impact_analysis,
    autocorrelation_analysis,
    stationarity_test
)

from .visualizations import (
    generate_visualizations
)


REPORT_DIR = BASE_DIR / "reports" / "eda"

CHART_DIR = REPORT_DIR / "charts"

TABLE_DIR = REPORT_DIR / "tables"


def clean_json(value):

    if isinstance(value, dict):

        return {
            k: clean_json(v)
            for k, v in value.items()
        }

    if isinstance(value, list):

        return [
            clean_json(v)
            for v in value
        ]

    if isinstance(value, np.generic):

        value = value.item()

    if isinstance(value, float):

        if not np.isfinite(value):
            return None

    return value


def main():

    start_time = perf_counter()

    CHART_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    logger.info(
        "ATM-CashIQ EDA started"
    )

    # 1. Load analytical dataset

    df = load_eda_data()

    # 2. Data quality profile

    profile = pd.DataFrame({

        "column": df.columns,

        "dtype": df.dtypes.astype(str).values,

        "missing_count":
            df.isna().sum().values,

        "missing_pct":
            df.isna().mean().values * 100,

        "unique_values":
            df.nunique().values

    })

    profile.to_csv(
        TABLE_DIR / "data_profile.csv",
        index=False
    )

    # 3. Business KPIs

    kpis = calculate_kpis(df)

    pd.DataFrame([kpis]).to_csv(
        TABLE_DIR / "business_kpis.csv",
        index=False
    )

    # 4. Descriptive statistics

    descriptive_statistics(df).to_csv(
        TABLE_DIR / "descriptive_statistics.csv"
    )

    # 5. ATM analysis and segmentation

    atm_summary = atm_analysis(df)

    atm_summary = segment_atms(
        atm_summary
    )

    atm_summary.to_csv(
        TABLE_DIR / "atm_summary.csv",
        index=False
    )

    # 6. Group-level analysis

    group_columns = [
        "location_type",
        "area_name",
        "day_name",
        "is_salary_day",
        "is_festival",
        "is_weekend",
        "is_holiday"
    ]

    for column in group_columns:

        result = group_analysis(
            df, column
        )

        result.to_csv(
            TABLE_DIR / f"{column}_analysis.csv",
            index=False
        )

    # 7. Monthly analysis

    monthly_analysis(df).to_csv(
        TABLE_DIR / "monthly_analysis.csv",
        index=False
    )

    # 8. Outlier detection

    outlier_data = detect_outliers(df)

    outliers = outlier_data[
        outlier_data["is_outlier"] == 1
    ]

    outliers.to_csv(
        TABLE_DIR / "demand_outliers.csv",
        index=False
    )

    # 9. Correlation analysis

    pearson, spearman = correlation_analysis(df)

    pearson.to_csv(
        TABLE_DIR / "pearson_correlation.csv"
    )

    spearman.to_csv(
        TABLE_DIR / "spearman_correlation.csv"
    )

    # 10. Calendar event analysis

    event_results = []

    for flag in [
        "is_salary_day",
        "is_festival",
        "is_weekend",
        "is_holiday"
    ]:

        result = event_impact_analysis(
            df, flag
        )

        event_results.append(result)

    pd.DataFrame(event_results).to_csv(
        TABLE_DIR / "event_impact_analysis.csv",
        index=False
    )

    # 11. Autocorrelation

    autocorrelation_analysis(df).to_csv(
        TABLE_DIR / "autocorrelation.csv",
        index=False
    )

    # 12. Stationarity test

    adf_result = stationarity_test(df)

    # 13. Generate visualizations

    generate_visualizations(
        df,
        atm_summary,
        pearson,
        CHART_DIR
    )

    # 14. Generate summary report

    summary = {

        "project": "ATM-CashIQ",

        "analysis_start_date": str(
            df["transaction_date"].min().date()
        ),

        "analysis_end_date": str(
            df["transaction_date"].max().date()
        ),

        "business_kpis": kpis,

        "outlier_count": int(len(outliers)),

        "outlier_pct": float(
            len(outliers) / len(df) * 100
        ),

        "event_impact": event_results,

        "stationarity_test": adf_result,

        "atm_segments": {
            str(k): int(v)
            for k, v in atm_summary[
                "atm_segment"
            ].value_counts().items()
        },

        "execution_time_seconds": round(
            perf_counter() - start_time, 2
        )
    }

    with open(
        REPORT_DIR / "eda_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            clean_json(summary),
            file,
            indent=4,
            allow_nan=False
        )

    logger.success(
        "EDA analysis completed successfully"
    )

    logger.info(
        f"Reports saved at: {REPORT_DIR}"
    )

    print(
        json.dumps(
            clean_json(summary),
            indent=4,
            allow_nan=False
        )
    )

    return summary


if __name__ == "__main__":

    main()
