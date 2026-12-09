/*
Bảng: ml_model_runs
Công dụng: ánh xạ model_run_id (UUID) sang tên mô hình (baseline_zero, arima, xgboost, rnn, lstm),
           phiên bản feature và siêu tham số để phục vụ API và Apache Superset.
*/
CREATE TABLE IF NOT EXISTS stock.ml_model_runs
(
    model_run_id     UUID,
    model_name       LowCardinality(String),
    feature_version  LowCardinality(String),
    hyperparams_json String,
    created_at       DateTime64(3) DEFAULT now64(3)
)
ENGINE = MergeTree()
ORDER BY (model_name, created_at, model_run_id);
