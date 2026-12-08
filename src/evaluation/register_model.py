import json
from sqlalchemy import text
from config.settings import BASE_DIR
from config.logging_config import get_logger
from database.connection import engine

logger = get_logger('evaluation')

def main():
    report = BASE_DIR / 'reports/evaluation/evaluation_summary.json'
    evaluation = json.loads(report.read_text(encoding='utf-8'))
    name = evaluation['selected_model']
    folders = {'LightGBM': ('lightgbm', 'lightgbm_v1.joblib'), 'XGBoost': ('xgboost', 'xgboost_v1.joblib')}
    folder, filename = folders[name]
    summary = json.loads((BASE_DIR / 'reports' / folder / f'{folder}_summary.json').read_text(encoding='utf-8'))
    path = BASE_DIR / 'models' / filename
    if not path.is_file() or not evaluation['test_evaluated'] or summary['model'] != name:
        raise ValueError('Missing model or inconsistent evaluation')
    metrics = evaluation['test_metrics'][name]
    params = dict(name=name, version=summary['version'], path=path.relative_to(BASE_DIR).as_posix(), train_start='2023-12-31', train_end='2026-05-31', eval_start=evaluation['test_start'], eval_end=evaluation['test_end'], mae=metrics['mae'], rmse=metrics['rmse'], wape=metrics['wape'], hyper=json.dumps(summary['params'], allow_nan=False))
    with engine.begin() as conn:
        conn.execute(text('UPDATE model_registry SET is_active=0 WHERE is_active=1'))
        conn.execute(text('''INSERT INTO model_registry (model_name,model_version,model_path,training_start_date,training_end_date,evaluation_start_date,evaluation_end_date,mae,rmse,wape,hyperparameters,is_active)
        VALUES (:name,:version,:path,:train_start,:train_end,:eval_start,:eval_end,:mae,:rmse,:wape,:hyper,1)
        ON DUPLICATE KEY UPDATE model_path=VALUES(model_path),training_start_date=VALUES(training_start_date),training_end_date=VALUES(training_end_date),evaluation_start_date=VALUES(evaluation_start_date),evaluation_end_date=VALUES(evaluation_end_date),mae=VALUES(mae),rmse=VALUES(rmse),wape=VALUES(wape),hyperparameters=VALUES(hyperparameters),is_active=1'''), params)
        row = conn.execute(text('SELECT model_id, model_name, model_version FROM model_registry WHERE is_active=1')).mappings().all()
        if len(row)!=1 or row[0]['model_name']!=name or row[0]['model_version']!=summary['version']:
            raise RuntimeError('Active model verification failed')
        model_id = row[0]['model_id']
    evaluation.update(registry_status='registered', model_id=model_id)
    tmp = report.with_suffix('.tmp')
    tmp.write_text(json.dumps(evaluation, indent=2), encoding='utf-8')
    tmp.replace(report)
    logger.success('Registered {} v{} | model_id={} | test WAPE {:.2f}%', name, summary['version'], model_id, metrics['wape'])

if __name__ == '__main__':
    try:
        main()
    except Exception:
        logger.exception('Model registration failed')
        raise
