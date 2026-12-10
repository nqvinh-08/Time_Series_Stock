/*
Bảng: stock.mart_stock_predictions
Công dụng: lưu dự báo lợi suất và giá đóng cửa phiên đích do Python forecasting pipeline ghi;
           dbt chỉ đọc bảng này qua source('ml', 'mart_stock_predictions').
Grain logic: một dự báo cho mỗi (symbol, target_date, model_run_id, prediction_type).
ReplacingMergeTree có thể chứa nhiều phiên bản vật lý; đọc FINAL để áp dụng created_at mới nhất.
*/
CREATE TABLE IF NOT EXISTS stock.mart_stock_predictions
(
    model_run_id      UUID,                                  -- UUID định danh lần chạy mô hình tạo dự báo.
    symbol            LowCardinality(String),                -- Mã chứng khoán được dự báo.
    as_of_date        Date,                                  -- Ngày cuối cùng có dữ liệu đầu vào (t).
    target_date       Date,                                  -- Ngày giao dịch tương lai được dự báo (t+1).
    prediction_type   Enum8('backtest' = 1, 'live' = 2),     -- Phân biệt dự báo backtest và dự báo live.
    base_close        Float64,                               -- adj_close thực tế tại as_of_date, làm mốc quy đổi giá.
    predicted_return  Float64,                               -- Đầu ra model cho target_date, tính từ feature tại as_of_date; dạng tỷ lệ thập phân, công thức phụ thuộc model.
    predicted_close   Float64,                               -- Công thức: base_close * (1 + predicted_return).
    created_at        DateTime64(3) DEFAULT now64(3)         -- Thời điểm ghi bản dự báo (mặc định giờ hiện tại, độ chính xác mili giây); version cho ReplacingMergeTree.
)
ENGINE = ReplacingMergeTree(created_at)
PARTITION BY toYear(target_date)
ORDER BY (symbol, target_date, model_run_id, prediction_type);