import json
import joblib
import numpy as np
import pandas as pd
from config.settings import BASE_DIR
from config.feature_config import FEATURE_COLUMNS, ID_COLUMN, DATE_COLUMN, TARGET_COLUMN
from config.logging_config import get_logger
from src.forecasting.baseline_metrics import calculate_metrics
from src.forecasting.xgb_model import validate_frame, predict as xpredict
from src.forecasting.lgbm_model import predict as lpredict

logger = get_logger('evaluation')
MODE = 'one_day_ahead_with_observed_history'
REPORT = BASE_DIR / 'reports' / 'evaluation'
KEYS = [ID_COLUMN, DATE_COLUMN]

def read_summary(folder, name):
    return json.loads((BASE_DIR / 'reports' / folder / name).read_text(encoding='utf-8'))

def select_model(metrics):
    return min(metrics, key=lambda name: (metrics[name]['wape'], metrics[name]['mae'], name))

def score(frame):
    y, p = frame[TARGET_COLUMN], frame['predicted_demand']
    return {**calculate_metrics(y, p), 'records': len(frame), 'underforecast_pct': float((p < y).mean()*100), 'mean_shortfall': float((y-p).clip(lower=0).mean())}

def segmented(frame, column):
    return pd.DataFrame([{'model': m, column: k, **score(g)} for (m,k),g in frame.groupby(['model',column], observed=True)])

def load_split(name, start, end, count):
    df = pd.read_csv(BASE_DIR/'data'/'processed'/f'{name}.csv', parse_dates=[DATE_COLUMN])
    validate_frame(df)
    dates = pd.date_range(start,end)
    if len(df)!=count or df[ID_COLUMN].nunique()!=100 or not all(pd.DatetimeIndex(g[DATE_COLUMN].sort_values()).equals(dates) for _,g in df.groupby(ID_COLUMN)):
        raise ValueError(f'Unexpected {name} coverage')
    return df.sort_values(KEYS).reset_index(drop=True)

def main():
    b = read_summary('baseline','baseline_summary.json')
    x = read_summary('xgboost','xgboost_summary.json')
    l = read_summary('lightgbm','lightgbm_summary.json')
    for s in (b,x,l):
        if s['forecast_mode'] != MODE or s['validation_records'] != 9200:
            raise ValueError('Summary contract mismatch')
    for s in (x,l):
        if s['features'] != FEATURE_COLUMNS or s['train_records'] != 88300:
            raise ValueError('Feature or training contract mismatch')
    val = load_split('validation','2026-06-01','2026-08-31',9200)
    models = {'XGBoost': joblib.load(BASE_DIR/'models'/'xgboost_v1.joblib'), 'LightGBM': joblib.load(BASE_DIR/'models'/'lightgbm_v1.joblib')}
    def predictions(df):
        return {'EMA 7': df[b['selected_feature']].to_numpy(), 'XGBoost': xpredict(models['XGBoost'],df), 'LightGBM': lpredict(models['LightGBM'],df)}
    if b['selected_feature'] != 'ewm_7':
        raise ValueError('Unexpected baseline selection')
    vm = {n: calculate_metrics(val[TARGET_COLUMN],p) for n,p in predictions(val).items()}
    for n,s in zip(['EMA 7','XGBoost','LightGBM'],[b,x,l]):
        if not np.isclose(vm[n]['wape'],s['validation_metrics']['wape'],rtol=1e-6):
            raise ValueError(f'Saved model validation mismatch: {n}')
    winner = select_model(vm)
    logger.info('Validation-selected model: {}',winner)
    test = load_split('test','2026-09-01','2026-11-30',9100)
    if set(test[ID_COLUMN]) != set(val[ID_COLUMN]):
        raise ValueError('ATM coverage mismatch')
    parts=[]
    for n,p in predictions(test).items():
        f=test[KEYS+[TARGET_COLUMN,'location_type','is_salary_day','is_festival']].copy()
        f['model']=n; f['predicted_demand']=p; f['residual']=f[TARGET_COLUMN]-p
        f['month']=f[DATE_COLUMN].dt.strftime('%Y-%m')
        f['event']=np.select([f.is_salary_day.eq(1)&f.is_festival.eq(1),f.is_salary_day.eq(1),f.is_festival.eq(1)],['Both','Salary','Festival'],default='Normal')
        parts.append(f)
    out=pd.concat(parts,ignore_index=True)
    tm={n:score(g) for n,g in out.groupby('model')}
    REPORT.mkdir(parents=True,exist_ok=True)
    pred_dir=BASE_DIR/'data'/'predictions'; pred_dir.mkdir(parents=True,exist_ok=True)
    out.to_csv(pred_dir/'test_predictions.csv',index=False)
    pd.DataFrame([{'model':n,**m} for n,m in vm.items()]).to_csv(REPORT/'validation_metrics.csv',index=False)
    pd.DataFrame([{'model':n,**m} for n,m in tm.items()]).to_csv(REPORT/'test_metrics.csv',index=False)
    for col,name in [(ID_COLUMN,'atm'),(DATE_COLUMN,'daily'),('month','monthly'),('location_type','location'),('event','event')]:
        segmented(out,col).to_csv(REPORT/f'{name}_metrics.csv',index=False)
    summary={'selected_model':winner,'selection_basis':'validation_wape_then_mae','forecast_mode':MODE,'test_records':len(test),'validation_metrics':vm,'test_metrics':tm,'test_evaluated':True,'test_start':'2026-09-01','test_end':'2026-11-30','test_best_model':select_model(tm),'registry_status':'pending'}
    (REPORT/'evaluation_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    logger.success('Selected {} | test WAPE {:.2f}%',winner,tm[winner]['wape'])

if __name__=='__main__':
    try: main()
    except Exception:
        logger.exception('Evaluation failed'); raise
