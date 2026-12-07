
from config.settings import BASE_DIR


TARGET_COLUMN = "cash_demand"

ID_COLUMN = "atm_id"

DATE_COLUMN = "transaction_date"

# Salary day configuration
SALARY_START_DAY = 28
SALARY_END_DAY = 5
LAG_DAYS = [
    1, 2, 3, 7, 14, 21, 28, 30
]

# Festival demand configuration
PRE_FESTIVAL_DAYS = 3
POST_FESTIVAL_DAYS = 2
ROLLING_WINDOWS = [
    7, 14, 30
]


ROLLING_STATS = [
    "mean",
    "std",
    "min",
    "max"
]

EWM_SPANS = [
    7, 14, 30
]


TRAIN_END_DATE = "2026-05-31"

VALIDATION_END_DATE = "2026-08-31"

TEST_END_DATE = "2026-11-30"


PROCESSED_DIR = (
    BASE_DIR / "data" / "processed"
)

FEATURE_REPORT_DIR = (
    BASE_DIR / "reports" / "features"
)


CATEGORICAL_FEATURES = [
    "atm_id",
    "location_type",
    "population_density"
]


STATIC_NUMERIC_FEATURES = [
    "max_cash_capacity",
    "min_cash_threshold",
    "refill_cost",
    "replenishment_lead_days"
]


CALENDAR_FEATURES = [
    "day_of_week",
    "day_of_month",
    "week_of_year",
    "month_number",
    "quarter_number",
    "year_number",
    "is_weekend",
    "is_holiday",
    "is_festival",
    "is_salary_day",
    "is_month_start",
    "is_month_end"
]


CYCLICAL_FEATURES = [
    "day_of_week_sin",
    "day_of_week_cos",
    "month_sin",
    "month_cos"
]


INTERACTION_FEATURES = [
    "salary_weekend",
    "festival_weekend",
    "salary_festival"
]


LAG_FEATURES = [
    f"lag_{lag}"
    for lag in LAG_DAYS
]


ROLLING_FEATURES = [
    f"rolling_{stat}_{window}"
    for window in ROLLING_WINDOWS
    for stat in ROLLING_STATS
]


EWM_FEATURES = [
    f"ewm_{span}"
    for span in EWM_SPANS
]


GROWTH_FEATURES = [
    "demand_growth_1",
    "demand_growth_7"
]


FEATURE_COLUMNS = (
    CATEGORICAL_FEATURES
    + STATIC_NUMERIC_FEATURES
    + CALENDAR_FEATURES
    + CYCLICAL_FEATURES
    + INTERACTION_FEATURES
    + LAG_FEATURES
    + ROLLING_FEATURES
    + EWM_FEATURES
    + GROWTH_FEATURES
)


MAX_LOOKBACK = max(
    max(LAG_DAYS),
    max(ROLLING_WINDOWS),
    max(EWM_SPANS),
    8
)


# Compatibility alias for older modules; use MAX_LOOKBACK in new code.
MIN_HISTORY_DAYS = MAX_LOOKBACK
