from config.settings import BASE_DIR

MODELS = {
    'B01': 'lag_1', 'B02': 'lag_7',
    'B03': 'rolling_mean_7', 'B04': 'rolling_mean_14',
    'B05': 'rolling_mean_30', 'B06': 'ewm_7',
    'B07': 'ewm_14', 'B08': 'ewm_30',
}
DATA_DIR = BASE_DIR / 'data' / 'processed'
REPORT_DIR = BASE_DIR / 'reports' / 'baseline'
PREDICTION_DIR = BASE_DIR / 'data' / 'predictions'
