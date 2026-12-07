import json
import pandas as pd
import numpy as np
from config.baseline_config import MODELS, DATA_DIR, REPORT_DIR, PREDICTION_DIR
from config.logging_config import get_logger
from src.forecasting.baseline_metrics import calculate_metrics

logger = get_logger('forecasting')
KEYS = ['atm_id', 'transaction_date']
TARGET = 'cash_demand'


def load_split(name):
    cols = KEYS + [TARGET] + list(MODELS.values())
    df = pd.read_csv(DATA_DIR / f'{name}.csv', usecols=cols, parse_dates=['transaction_date'])
    if df.empty or df.isna().any().any() or df.duplicated(KEYS).any():
        raise ValueError(f'Invalid {name} dataset')
    numeric = df[[TARGET] + list(MODELS.values())].to_numpy(dtype=float)
    if not np.isfinite(numeric).all() or (numeric < 0).any():
        raise ValueError(f'Invalid numeric values in {name}')
    logger.info('{}: {} rows', name, len(df))
    return df.sort_values(KEYS).reset_index(drop=True)


def evaluate(df, model_id):
    return {'model_id': model_id, 'feature': MODELS[model_id],
            **calculate_metrics(df[TARGET], df[MODELS[model_id]])}


def select_model(results):
    valid = results.dropna(subset=['wape'])
    if valid.empty:
        raise ValueError('WAPE undefined for all models')
    return valid.sort_values(['wape', 'mae', 'model_id']).iloc[0]['model_id']


def main():
    logger.info('Baseline evaluation started')
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)
    train = load_split('train')
    val = load_split('validation')
    if train.transaction_date.max() >= val.transaction_date.min():
        raise ValueError('Overlapping training and validation periods')
    if set(train.atm_id) != set(val.atm_id):
        raise ValueError('ATM coverage mismatch')
    results = pd.DataFrame([evaluate(val, m) for m in MODELS])
    results = results.sort_values(['wape', 'mae', 'model_id'])
    winner = select_model(results)
    results.to_csv(REPORT_DIR / 'validation_metrics.csv', index=False)
    predictions = val[KEYS + [TARGET]].copy()
    for m, feature in MODELS.items():
        predictions[m] = val[feature]
    predictions.to_csv(PREDICTION_DIR / 'baseline_validation_predictions.csv', index=False)
    atm_metrics = pd.DataFrame([{'atm_id': atm, **evaluate(group, m)}
        for atm, group in val.groupby('atm_id') for m in MODELS])
    atm_metrics.to_csv(REPORT_DIR / 'atm_validation_metrics.csv', index=False)
    summary = {'selected_model': winner, 'selected_feature': MODELS[winner],
        'selection_metric': 'wape', 'forecast_mode': 'one_day_ahead_with_observed_history',
        'validation_records': len(val), 'test_evaluated': False,
        'validation_metrics': evaluate(val, winner)}
    (REPORT_DIR / 'baseline_summary.json').write_text(json.dumps(summary, indent=4), encoding='utf-8')
    logger.success('Selected baseline: {} | WAPE: {:.2f}%', winner, summary['validation_metrics']['wape'])
    logger.success('Baseline evaluation completed; test reserved for final comparison')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        logger.exception('Baseline evaluation failed')
        raise
