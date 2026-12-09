import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from business_data.forecasting.config import MAX_ABS_PRED_RETURN


class ARIMAReturnModel:
    """
    Mô hình ARIMA huấn luyện trên chuỗi lợi suất return_1d (d=0 do chuỗi lợi suất đã dừng).
    Sử dụng append(..., refit=False) để dự báo 1-step-ahead theo đúng trục thời gian.
    """

    name = "arima"

    def __init__(self, order: tuple[int, int, int] = (2, 0, 1)):
        self.order = order
        self.params = {"order": list(order)}
        self._fitted = None
        self._fallback_mean = 0.0

    def fit(self, train_df: pd.DataFrame) -> "ARIMAReturnModel":
        series = train_df["return_1d"].astype(float).values
        self._fallback_mean = float(np.mean(series)) if len(series) > 0 else 0.0

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for candidate_order in (self.order, (1, 0, 0)):
                try:
                    model = ARIMA(series, order=candidate_order)
                    self._fitted = model.fit()
                    return self
                except Exception:
                    continue

        self._fitted = None
        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        if self._fitted is None or len(test_df) == 0:
            return np.full(len(test_df), self._fallback_mean, dtype=np.float64)

        preds = []
        state = self._fitted
        test_returns = test_df["return_1d"].astype(float).values

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for obs in test_returns:
                try:
                    state = state.append([obs], refit=False)
                    fc = float(state.forecast(steps=1)[0])
                    if not np.isfinite(fc):
                        fc = self._fallback_mean
                except Exception:
                    fc = self._fallback_mean
                preds.append(np.clip(fc, -MAX_ABS_PRED_RETURN, MAX_ABS_PRED_RETURN))

        return np.asarray(preds, dtype=np.float64)
