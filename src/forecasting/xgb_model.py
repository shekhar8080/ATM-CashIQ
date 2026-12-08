import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor
from config.xgb_config import FEATURE_COLUMNS, CATEGORICAL_FEATURES, DATE_COLUMN, ID_COLUMN, TARGET_COLUMN


def validate_frame(df):
    required = list(dict.fromkeys([ID_COLUMN, DATE_COLUMN, TARGET_COLUMN] + FEATURE_COLUMNS))
    if df.empty or not set(required).issubset(df.columns):
        raise ValueError('Empty dataset or missing required columns')
    if df[required].isna().any().any() or df.duplicated([ID_COLUMN, DATE_COLUMN]).any():
        raise ValueError('Missing values or duplicate ATM/date keys')
    numeric = [c for c in FEATURE_COLUMNS if c not in CATEGORICAL_FEATURES] + [TARGET_COLUMN]
    if not np.isfinite(df[numeric].to_numpy(dtype=float)).all() or (df[TARGET_COLUMN] < 0).any():
        raise ValueError('Invalid numeric values')
    if TARGET_COLUMN in FEATURE_COLUMNS or DATE_COLUMN in FEATURE_COLUMNS:
        raise ValueError('Invalid feature allowlist')
    return df


def date_folds(df, n_splits=3):
    dates = np.sort(df[DATE_COLUMN].unique())
    for train, valid in TimeSeriesSplit(n_splits=n_splits).split(dates):
        yield np.flatnonzero(df[DATE_COLUMN].isin(dates[train])), np.flatnonzero(df[DATE_COLUMN].isin(dates[valid]))


def build_model(params):
    numeric = [c for c in FEATURE_COLUMNS if c not in CATEGORICAL_FEATURES]
    pre = ColumnTransformer([('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_FEATURES), ('num', 'passthrough', numeric)])
    model = XGBRegressor(objective='reg:squarederror', tree_method='hist', random_state=42, n_jobs=4, subsample=.9, colsample_bytree=.9, **params)
    return Pipeline([('preprocessor', pre), ('model', model)])


def predict(model, df):
    return np.maximum(0, model.predict(df[FEATURE_COLUMNS]))
