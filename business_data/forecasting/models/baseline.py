import numpy as np
import pandas as pd


class NaiveBaselineModel:
    """Baseline Last Value: dự báo lợi suất t+1 = 0 (giá t+1 = giá t)."""

    name = "baseline_zero"

    def __init__(self):
        self.params = {"strategy": "last_value_zero_return"}

    def fit(self, train_df: pd.DataFrame) -> "NaiveBaselineModel":
        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        return np.zeros(len(test_df), dtype=np.float64)


class MovingAverageBaselineModel:
    """Baseline Moving Average: dự báo lợi suất bằng trung bình lợi suất N phiên gần nhất."""

    name = "baseline_ma5"

    def __init__(self, window: int = 5):
        self.window = window
        self.params = {"strategy": "moving_average_return", "window": window}
        self._fallback = 0.0

    def fit(self, train_df: pd.DataFrame) -> "MovingAverageBaselineModel":
        if len(train_df) > 0:
            self._fallback = float(train_df["return_1d"].tail(self.window).mean())
        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        if len(test_df) == 0:
            return np.asarray([], dtype=np.float64)
        hist = history_df["return_1d"].tail(self.window) if history_df is not None else pd.Series(dtype=float)
        combined = pd.concat([hist, test_df["return_1d"]], ignore_index=True)
        rolling = combined.rolling(self.window, min_periods=1).mean().tail(len(test_df)).values
        return np.nan_to_num(rolling, nan=self._fallback).astype(np.float64)
