import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from business_data.forecasting.config import (
    FEATURE_COLS,
    TARGET_COL,
    RANDOM_SEED,
    MAX_ABS_PRED_RETURN,
)


class XGBoostReturnModel:
    name = "xgboost"

    def __init__(self, **kwargs):
        from xgboost import XGBRegressor

        self.params = {
            "n_estimators": 250,
            "max_depth": 4,
            "learning_rate": 0.03,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "random_state": RANDOM_SEED,
            "n_jobs": 4,
            **kwargs,
        }
        self.model = XGBRegressor(**self.params)

    def fit(self, train_df: pd.DataFrame) -> "XGBoostReturnModel":
        X = train_df[FEATURE_COLS].values
        y = train_df[TARGET_COL].values
        self.model.fit(X, y)
        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        preds = self.model.predict(test_df[FEATURE_COLS].values)
        return np.clip(np.asarray(preds, dtype=np.float64), -MAX_ABS_PRED_RETURN, MAX_ABS_PRED_RETURN)


class RandomForestReturnModel:
    name = "random_forest"

    def __init__(self, **kwargs):
        self.params = {
            "n_estimators": 200,
            "max_depth": 6,
            "min_samples_leaf": 5,
            "random_state": RANDOM_SEED,
            "n_jobs": 4,
            **kwargs,
        }
        self.model = RandomForestRegressor(**self.params)

    def fit(self, train_df: pd.DataFrame) -> "RandomForestReturnModel":
        X = train_df[FEATURE_COLS].values
        y = train_df[TARGET_COL].values
        self.model.fit(X, y)
        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        preds = self.model.predict(test_df[FEATURE_COLS].values)
        return np.clip(np.asarray(preds, dtype=np.float64), -MAX_ABS_PRED_RETURN, MAX_ABS_PRED_RETURN)
