import os
from config.settings import DATA_END_DATE
API_URL = os.getenv('ATM_API_URL', 'http://127.0.0.1:8000/api/v1').rstrip('/')
DEFAULT_DATE = DATA_END_DATE
DEFAULT_BUDGET = 30000000
