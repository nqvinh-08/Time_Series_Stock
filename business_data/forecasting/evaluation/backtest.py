from typing import Callable
import pandas as pd
from business_data.forecasting.config import (
    WF_MIN_TRAIN_SIZE,
    WF_STEP_SIZE,
    WF_MAX_FOLDS,
)
from business_data.forecasting.split import generate_walk_forward_splits


def run_walk_forward_for_symbol(
    train_df: pd.DataFrame,
    model_factory: Callable,
    model_run_id,
    min_train_size: int = WF_MIN_TRAIN_SIZE,
    step_size: int = WF_STEP_SIZE,
    max_folds: int = WF_MAX_FOLDS,
) -> pd.DataFrame:
    """
    Chạy walk-forward backtest cho 1 mã cổ phiếu và 1 loại mô hình.
    Trả về DataFrame khớp đúng schema bảng stock.mart_stock_predictions.
    """
    splits = generate_walk_forward_splits(
        len(train_df),
        min_train_size=min_train_size,
        step_size=step_size,
        max_folds=max_folds,
    )
    if not splits:
        return pd.DataFrame()

    records = []
    for train_end, test_end in splits:
        fold_train = train_df.iloc[:train_end].copy()
        fold_test = train_df.iloc[train_end:test_end].copy()

        model = model_factory()
        model.fit(fold_train)
        pred_returns = model.predict(fold_test, history_df=fold_train)

        for row, pred_ret in zip(fold_test.itertuples(index=False), pred_returns):
            base_close = float(row.base_close)
            pred_ret = float(pred_ret)
            records.append(
                {
                    "model_run_id": model_run_id,
                    "symbol": row.symbol,
                    "as_of_date": row.as_of_date,
                    "target_date": row.target_date,
                    "prediction_type": "backtest",
                    "base_close": base_close,
                    "predicted_return": pred_ret,
                    "predicted_close": base_close * (1.0 + pred_ret),
                }
            )

    return pd.DataFrame(records)
