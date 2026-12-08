import json
import time
import joblib
import pandas as pd
import numpy as np
import sklearn
import lightgbm
from config.lgbm_config import *
from config.logging_config import get_logger
from src.forecasting.baseline_metrics import calculate_metrics
from src.forecasting.lgbm_model import validate_frame, date_folds, build_model, predict

logger = get_logger('forecasting')


def load(name):
    df = pd.read_csv(DATA_DIR / f'{name}.csv', parse_dates=[DATE_COLUMN])
    validate_frame(df)
    logger.info('{}: {} rows', name, len(df))
    return df.sort_values([DATE_COLUMN, ID_COLUMN]).reset_index(drop=True)


def main():
    start = time.perf_counter()
    train, val = load('train'), load('validation')
    if train[DATE_COLUMN].max() >= val[DATE_COLUMN].min() or set(train[ID_COLUMN]) != set(val[ID_COLUMN]):
        raise ValueError('Invalid split chronology or ATM coverage')
    baseline = json.loads((BASELINE_DIR / 'baseline_summary.json').read_text(encoding='utf-8'))
    if baseline['forecast_mode'] != 'one_day_ahead_with_observed_history' or baseline['validation_records'] != len(val):
        raise ValueError('Baseline evaluation contract mismatch')
    base = calculate_metrics(val[TARGET_COLUMN], val[baseline['selected_feature']])
    if not np.isclose(base['wape'], baseline['validation_metrics']['wape']):
        raise ValueError('Baseline report differs from current validation dataset')
    xgb = json.loads((BASE_DIR / 'reports' / 'xgboost' / 'xgboost_summary.json').read_text(encoding='utf-8'))
    xp = pd.read_csv(PREDICTION_DIR / 'xgboost_validation_predictions.csv', parse_dates=[DATE_COLUMN])
    keys = [ID_COLUMN, DATE_COLUMN]
    aligned = val[keys + [TARGET_COLUMN]].merge(xp[keys + [TARGET_COLUMN, 'predicted_demand']], on=keys, validate='one_to_one', suffixes=('', '_xgb'))
    if len(aligned) != len(val) or len(xp) != len(val) or not np.allclose(aligned[TARGET_COLUMN], aligned[TARGET_COLUMN + '_xgb'], rtol=0, atol=.01):
        raise ValueError('XGBoost validation keys or targets differ')
    xmetrics = calculate_metrics(aligned[TARGET_COLUMN], aligned['predicted_demand'])
    if xgb['forecast_mode'] != baseline['forecast_mode'] or not np.isclose(xmetrics['wape'], xgb['validation_metrics']['wape']):
        raise ValueError('XGBoost report mismatch')
    for directory in [REPORT_DIR, MODEL_PATH.parent, PREDICTION_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, params in enumerate(PARAM_GRID):
        for fold, (a,b) in enumerate(date_folds(train), 1):
            model = build_model(params)
            model.fit(train.iloc[a][FEATURE_COLUMNS], train.iloc[a][TARGET_COLUMN])
            metrics = calculate_metrics(train.iloc[b][TARGET_COLUMN], predict(model, train.iloc[b]))
            rows.append({'candidate': i, 'fold': fold, **params, **metrics})
            logger.info('Candidate {} fold {} WAPE {:.2f}%', i, fold, metrics['wape'])
    cv = pd.DataFrame(rows)
    ranking = cv.groupby('candidate')[['wape','mae']].mean().sort_values(['wape','mae'])
    winner = int(ranking.index[0])
    model = build_model(PARAM_GRID[winner])
    model.fit(train[FEATURE_COLUMNS], train[TARGET_COLUMN])
    pred = predict(model, val)
    metrics = calculate_metrics(val[TARGET_COLUMN], pred)
    output = val[[ID_COLUMN, DATE_COLUMN, TARGET_COLUMN]].copy()
    output['predicted_demand'] = pred
    output['baseline_prediction'] = val[baseline['selected_feature']]
    output['xgboost_prediction'] = aligned['predicted_demand'].to_numpy()
    output.to_csv(PREDICTION_DIR / 'lightgbm_validation_predictions.csv', index=False)
    cv.to_csv(REPORT_DIR / 'cv_metrics.csv', index=False)
    ranking.to_csv(REPORT_DIR / 'cv_ranking.csv')
    pd.DataFrame([{'model': baseline['selected_model'], **base}, {'model': 'XGBoost', **xmetrics}, {'model': 'LightGBM', **metrics}]).to_csv(REPORT_DIR / 'validation_metrics.csv', index=False)
    pd.DataFrame([{ID_COLUMN: atm, **calculate_metrics(g[TARGET_COLUMN], g.predicted_demand)} for atm,g in output.groupby(ID_COLUMN)]).to_csv(REPORT_DIR / 'atm_validation_metrics.csv', index=False)
    names = FEATURE_COLUMNS
    pd.DataFrame({'feature': names, 'importance': model.named_steps['model'].feature_importances_}).sort_values('importance', ascending=False).to_csv(REPORT_DIR / 'feature_importance.csv', index=False)
    joblib.dump(model, MODEL_PATH)
    summary = {'model': 'LightGBM', 'version': '1.0.0', 'params': PARAM_GRID[winner], 'features': FEATURE_COLUMNS, 'train_records': len(train), 'validation_records': len(val), 'forecast_mode': 'one_day_ahead_with_observed_history', 'test_evaluated': False, 'validation_metrics': metrics, 'baseline_metrics': base, 'xgboost_metrics': xmetrics, 'relative_xgboost_wape_improvement_pct': 100*(xmetrics['wape']-metrics['wape'])/xmetrics['wape'] if xmetrics['wape'] else None, 'relative_wape_improvement_pct': 100*(base['wape']-metrics['wape'])/base['wape'] if base['wape'] else None, 'lightgbm_version': lightgbm.__version__, 'sklearn_version': sklearn.__version__, 'execution_seconds': round(time.perf_counter()-start, 2)}
    (REPORT_DIR / 'lightgbm_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    logger.success('LightGBM WAPE {:.2f}% | Baseline {:.2f}%', metrics['wape'], base['wape'])
    logger.success('Model saved: {}', MODEL_PATH)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        logger.exception('LightGBM pipeline failed')
        raise
