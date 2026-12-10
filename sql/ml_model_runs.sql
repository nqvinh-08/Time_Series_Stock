/*
Bảng: stock.ml_model_runs
Công dụng: metadata cho mỗi lần chạy mô hình, dùng tra cứu tên model, phiên bản feature
           và cấu hình huấn luyện qua API hoặc Apache Superset.
Grain: một dòng cho mỗi model_run_id; MergeTree không tự khử trùng model_run_id.
*/
CREATE TABLE IF NOT EXISTS stock.ml_model_runs
(
    model_run_id     UUID,                         -- UUID định danh duy nhất lần chạy mô hình.
    model_name       LowCardinality(String),       -- Tên model, ví dụ baseline_zero, arima, xgboost, rnn hoặc lstm.
    feature_version  LowCardinality(String),       -- Phiên bản bộ feature dùng cho lần chạy.
    hyperparams_json String,                       -- Siêu tham số/cấu hình của model được lưu dưới dạng JSON.
    created_at       DateTime64(3) DEFAULT now64(3) -- Thời điểm metadata của lần chạy được ghi vào bảng.
)
ENGINE = MergeTree()
ORDER BY (model_name, created_at, model_run_id);
