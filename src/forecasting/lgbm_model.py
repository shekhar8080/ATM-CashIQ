import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from lightgbm import LGBMRegressor
from config.lgbm_config import FEATURE_COLUMNS, CATEGORICAL_FEATURES
from src.forecasting.xgb_model import validate_frame, date_folds


class NativeCategories(BaseEstimator, TransformerMixin):
    """Fit category vocabularies on training data only; unseen values become missing."""
    def fit(self, X, y=None):
        self.categories_ = {c: pd.Index(X[c].dropna().unique()) for c in CATEGORICAL_FEATURES}
        return self

    def transform(self, X):
        out = X[FEATURE_COLUMNS].copy()
        for c, categories in self.categories_.items():
            values = out[c].where(out[c].isin(categories))

            out[c] = pd.Categorical(
                values,
                categories=categories
            )
        return out


def build_model(params):
    return Pipeline([('preprocessor', NativeCategories()), ('model', LGBMRegressor(
        objective='regression', random_state=42, n_jobs=4, verbosity=-1,
        subsample=.9, subsample_freq=1, colsample_bytree=.9,
        importance_type='gain', **params))])


def predict(model, df):
    return np.maximum(0, model.predict(df[FEATURE_COLUMNS]))
