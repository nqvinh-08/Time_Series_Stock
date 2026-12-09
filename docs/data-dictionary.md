# Data Dictionary

## Raw Tables (`stock.*`)
- `stock.raw_stocks`: Lịch sử giá OHLCV nạp từ `yfinance` (`ReplacingMergeTree(ingested_at)`).
- `stock.raw_stocks_info`: Thông tin doanh nghiệp và ngành (`sector`, `industry`, `market_cap`).
- `stock.users`: Tài khoản người dùng (mật khẩu hash Argon2 hoặc `google_id`).

## dbt Models (`stock_dbt/`)
- `stg_stocks`, `stg_stock_info`: Chuẩn hóa dữ liệu thô, lọc giá trị lỗi.
- `int_stock_returns`: Tính `prev_date` và lợi suất ngày `return_1d`.
- `int_stock_features`: Tạo 14 chỉ báo kỹ thuật (`return_lag_*`, `close_to_ma_*`, `rsi_14`, `macd_hist_pct`, `volatility_20d`, `volume_ratio_20d`, `day_of_week`).
- `mart_stock_features`: Dataset chuẩn cho ML/DL với `target_date` và `target_return_t1`.
- `mart_prediction_evaluation`: So sánh dự báo từ `stock.mart_stock_predictions` với thực tế `int_stock_returns`.
- `mart_model_comparison`: Bảng tổng hợp MAE, RMSE, MAPE, R² và Directional Accuracy theo mô hình.

## ML Output Tables
- `stock.ml_model_runs`: Lưu `model_run_id`, tên mô hình, `feature_version`, siêu tham số JSON.
- `stock.mart_stock_predictions`: Kết quả dự báo `backtest` và `live` cho phiên $t+1$.
