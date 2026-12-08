from config.settings import BASE_DIR
from config.feature_config import FEATURE_COLUMNS, CATEGORICAL_FEATURES, TARGET_COLUMN, DATE_COLUMN, ID_COLUMN

DATA_DIR = BASE_DIR / 'data' / 'processed'
REPORT_DIR = BASE_DIR / 'reports' / 'lightgbm'
MODEL_PATH = BASE_DIR / 'models' / 'lightgbm_v1.joblib'
PREDICTION_DIR = BASE_DIR / 'data' / 'predictions'
BASELINE_DIR = BASE_DIR / 'reports' / 'baseline'
PARAM_GRID = [
    {'max_depth': 3, 'num_leaves': 7, 'n_estimators': 250, 'learning_rate': .05},
    {'max_depth': 5, 'num_leaves': 31, 'n_estimators': 350, 'learning_rate': .05},
    {'max_depth': 7, 'num_leaves': 63, 'n_estimators': 350, 'learning_rate': .05},
    {'max_depth': 5, 'num_leaves': 31, 'n_estimators': 500, 'learning_rate': .03},
]
