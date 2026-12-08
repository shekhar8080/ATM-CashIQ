import numpy as np
import pandas as pd
import pytest
from config.lgbm_config import FEATURE_COLUMNS, CATEGORICAL_FEATURES, DATE_COLUMN, TARGET_COLUMN
from src.forecasting.lgbm_model import date_folds, validate_frame, build_model, predict


def sample():
    df = pd.DataFrame({c: ['A','B']*8 if c in CATEGORICAL_FEATURES else np.arange(16)+1. for c in FEATURE_COLUMNS})
    df[DATE_COLUMN] = np.repeat(pd.date_range('2025-01-01', periods=8),2)
    df[TARGET_COLUMN] = np.arange(16)*100.+1000
    return df


def test_date_folds():
    df = sample()
    for a,b in date_folds(df):
        assert df.iloc[a][DATE_COLUMN].max() < df.iloc[b][DATE_COLUMN].min()
        assert len(a)%2 == len(b)%2 == 0


def test_valid():
    validate_frame(sample())


def test_duplicate():
    df = sample()
    with pytest.raises(ValueError):
        validate_frame(pd.concat([df,df]))


def test_missing():
    with pytest.raises(ValueError):
        validate_frame(sample().drop(columns=['lag_1']))


def test_fit_predict():
    df = sample()
    model = build_model({'n_estimators': 2, 'max_depth': 2})
    model.fit(df.iloc[:12][FEATURE_COLUMNS], df.iloc[:12][TARGET_COLUMN])
    val = df.iloc[12:].copy()
    val['atm_id'] = 'unknown'
    p = predict(model,val)
    assert p.shape == (4,) and np.isfinite(p).all() and (p>=0).all()


def test_native_categories():
    df = sample()
    model = build_model({'n_estimators': 2, 'max_depth': 2, 'num_leaves': 3, 'min_child_samples': 1})
    model.fit(df[FEATURE_COLUMNS], df[TARGET_COLUMN])
    val = df.copy()
    val['atm_id'] = 'unseen'
    encoded = model.named_steps['preprocessor'].transform(val)
    assert encoded['atm_id'].isna().all()
    assert str(encoded['location_type'].dtype) == 'category'

def test_joblib_roundtrip(tmp_path):
    import joblib
    df = sample()
    model = build_model({'n_estimators': 2, 'max_depth': 2, 'num_leaves': 3, 'min_child_samples': 1})
    model.fit(df[FEATURE_COLUMNS], df[TARGET_COLUMN])
    path = tmp_path / 'model.joblib'
    joblib.dump(model, path)
    np.testing.assert_allclose(predict(model, df), predict(joblib.load(path), df))
