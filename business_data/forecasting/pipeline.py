import argparse
import logging
import uuid
import joblib
import pandas as pd

from business_data.forecasting.config import ARTIFACTS_DIR, DEFAULT_FEATURE_VERSION
from business_data.forecasting.dataset import load_feature_dataset, split_train_and_live
from business_data.forecasting.evaluation.backtest import run_walk_forward_for_symbol
from business_data.forecasting.models.baseline import NaiveBaselineModel, MovingAverageBaselineModel
from business_data.forecasting.models.statistical import ARIMAReturnModel
from business_data.forecasting.models.ml_models import XGBoostReturnModel, RandomForestReturnModel
from business_data.forecasting.models.dl_models import RNNReturnModel, LSTMReturnModel
from business_data.forecasting.repository import register_model_run, insert_predictions

logger = logging.getLogger(__name__)

MODEL_REGISTRY = {
    "baseline_zero": NaiveBaselineModel,
    "baseline_ma5": MovingAverageBaselineModel,
    "arima": ARIMAReturnModel,
    "xgboost": XGBoostReturnModel,
    "random_forest": RandomForestReturnModel,
    "rnn": RNNReturnModel,
    "lstm": LSTMReturnModel,
}

DEFAULT_MODELS = ["baseline_zero", "arima", "xgboost", "rnn", "lstm"]


def run_forecasting_pipeline(
    symbols: list[str] | None = None,
    model_names: list[str] | None = None,
    feature_version: str = DEFAULT_FEATURE_VERSION,
) -> dict[str, str]:
    """
    Chạy walk-forward backtest và dự báo live T+1 cho các mô hình được chọn,
    lưu model artifact và ghi kết quả vào ClickHouse (stock.mart_stock_predictions).
    """
    print("Bat đầu pipeline dự báo với feature_version:", feature_version)
    
    df = load_feature_dataset(symbols=symbols, feature_version=feature_version)
    if df.empty:
        raise ValueError("Không có dữ liệu trong stock.mart_stock_features để huấn luyện.")

    selected_models = model_names or DEFAULT_MODELS
    run_ids: dict[str, str] = {}

    for model_name in selected_models:
        if model_name not in MODEL_REGISTRY:
            raise ValueError(f"Mô hình không hợp lệ: {model_name}. Hỗ trợ: {list(MODEL_REGISTRY.keys())}")

        model_cls = MODEL_REGISTRY[model_name]
        model_run_id = uuid.uuid4()
        sample_instance = model_cls()

        register_model_run(
            model_run_id=model_run_id,
            model_name=model_name,
            feature_version=feature_version,
            hyperparams=sample_instance.params,
        )

        all_frames: list[pd.DataFrame] = []

        for symbol, symbol_df in df.groupby("symbol"):
            train_df, live_df = split_train_and_live(symbol_df)
            if len(train_df) < 60:
                logger.warning("Bỏ qua %s: số phiên huấn luyện quá ít (%d).", symbol, len(train_df))
                continue

            # 1. Walk-forward backtest
            bt_df = run_walk_forward_for_symbol(
                train_df=train_df,
                model_factory=model_cls,
                model_run_id=model_run_id,
            )
            if not bt_df.empty:
                all_frames.append(bt_df)

            # 2. Huấn luyện trên toàn bộ dữ liệu lịch sử & dự báo live phiên t+1
            if not live_df.empty:
                full_model = model_cls().fit(train_df)
                pred_ret = float(full_model.predict(live_df, history_df=train_df)[0])
                row = live_df.iloc[0]
                base_close = float(row["base_close"])

                live_record = pd.DataFrame(
                    [
                        {
                            "model_run_id": model_run_id,
                            "symbol": symbol,
                            "as_of_date": row["as_of_date"],
                            "target_date": row["target_date"],
                            "prediction_type": "live",
                            "base_close": base_close,
                            "predicted_return": pred_ret,
                            "predicted_close": base_close * (1.0 + pred_ret),
                        }
                    ]
                )
                all_frames.append(live_record)

                if model_name in ("xgboost", "random_forest", "baseline_zero", "baseline_ma5", "arima"):
                    joblib.dump(full_model, ARTIFACTS_DIR / f"{model_name}_{symbol}.joblib")
                elif model_name in ("rnn", "lstm") and getattr(full_model, "net", None) is not None:
                    import torch

                    torch.save(
                        {
                            "state_dict": full_model.net.state_dict(),
                            "scaler": full_model.scaler,
                            "params": full_model.params,
                        },
                        ARTIFACTS_DIR / f"{model_name}_{symbol}.pt",
                    )

        if all_frames:
            combined_df = pd.concat(all_frames, ignore_index=True)
            inserted = insert_predictions(combined_df)
            logger.info(
                "[%s] model_run_id=%s -> đã ghi %d dòng dự báo vào ClickHouse.",
                model_name,
                model_run_id,
                inserted,
            )
            run_ids[model_name] = str(model_run_id)

    return run_ids


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Chạy pipeline dự báo giá cổ phiếu T+1.")
    parser.add_argument("--symbols", nargs="*", default=None, help="Danh sách mã cổ phiếu (vd: AAPL MSFT)")
    parser.add_argument("--models", nargs="*", default=None, help="Danh sách mô hình (vd: arima xgboost rnn lstm)")
    parser.add_argument("--feature-version", default=DEFAULT_FEATURE_VERSION)
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    args = _parse_args()
    result = run_forecasting_pipeline(
        symbols=args.symbols,
        model_names=args.models,
        feature_version=args.feature_version,
    )
    print("Hoàn tất pipeline dự báo:", result)
