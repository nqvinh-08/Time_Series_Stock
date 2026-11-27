/*
Bảng: mart_stock_predictions
Công dụng: lưu kết quả dự đoán return và giá phiên t+1 (backtest và live),
           do script Python ghi. dbt chỉ đọc qua source('ml', ...).
Grain: một dòng cho mỗi (symbol, target_date, model_run_id, prediction_type)
       sau khi khử trùng bằng FINAL.
*/
CREATE TABLE stock.mart_stock_predictions
(
    model_run_id      UUID,
    symbol            LowCardinality(String),
    as_of_date        Date,
    target_date       Date,
    prediction_type   Enum8('backtest' = 1, 'live' = 2),
    base_close        Float64,
    predicted_return  Float64,
    predicted_close   Float64,
    created_at        DateTime64(3) DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(created_at)
PARTITION BY toYear(target_date)
ORDER BY (symbol, target_date, model_run_id, prediction_type);