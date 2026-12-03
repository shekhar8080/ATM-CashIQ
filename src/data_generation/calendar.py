
import pandas as pd
import holidays

from config.settings import (
    DATA_START_DATE,
    DATA_END_DATE,
    FORECAST_HORIZON
)


def generate_calendar():

    start = pd.Timestamp(DATA_START_DATE)

    end = (pd.Timestamp(DATA_END_DATE) + pd.Timedelta(days=FORECAST_HORIZON))

    dates = pd.date_range(start=start,end=end,freq="D")

    india_holidays = holidays.country_holidays(
        "IN",
        subdiv="MH",
        years=range(start.year, end.year + 1)
    )

    festival_keywords = [
        "diwali", "deepavali", "holi",
        "ganesh", "dussehra", "dasara",
        "eid", "christmas", "raksha",
        "janmashtami", "gudi padwa",
        "navratri", "ramzan", "dipavali",
        "vijayadashami"
    ]

    records = []

    for date in dates:

        holiday_name = india_holidays.get(date.date())

        is_festival = bool(
            holiday_name and any(
                keyword in holiday_name.lower()
                for keyword in festival_keywords
            )
        )

        records.append({
            "calendar_date": date.date(),
            "day_of_week": date.dayofweek + 1,
            "day_name": date.day_name(),
            "day_of_month": date.day,
            "week_of_year": int(
                date.isocalendar().week
            ),
            "month_number": date.month,
            "quarter_number": date.quarter,
            "year_number": date.year,
            "is_weekend": int(date.dayofweek >= 5),
            "is_holiday": int(
                holiday_name is not None
            ),
            "is_festival": int(is_festival),
            "is_salary_day": int(
                date.day <= 5 or date.day >= 28
            ),
            "is_month_start": int(
                date.is_month_start
            ),
            "is_month_end": int(
                date.is_month_end
            ),
            "holiday_name": holiday_name,
            "festival_name": (
                holiday_name if is_festival else None
            )
        })

    return pd.DataFrame(records)
