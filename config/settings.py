
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)
# load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "atm_cashiq")

RANDOM_SEED = int(os.getenv("RANDOM_SEED", "42"))
TOTAL_ATMS = int(os.getenv("TOTAL_ATMS", "100"))

DATA_START_DATE = os.getenv("DATA_START_DATE", "2023-12-01")

DATA_END_DATE = os.getenv("DATA_END_DATE", "2026-11-30")

FORECAST_HORIZON = int(os.getenv("FORECAST_HORIZON", "7"))

ETL_BATCH_SIZE = int(os.getenv("ETL_BATCH_SIZE", "5000"))

ETL_PIPELINE_NAME = os.getenv("ETL_PIPELINE_NAME","atm_historical_data_etl")
