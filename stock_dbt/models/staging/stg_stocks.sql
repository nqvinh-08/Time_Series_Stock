/*
 ===============================================================================
 Model: stg_stocks
 Layer: Staging
 Materialization: View
 
 Mục đích:
 - Đọc dữ liệu giá cổ phiếu từ bảng raw_stocks.
 - Chuẩn hóa mã chứng khoán (symbol).
 - Chuẩn hóa kiểu dữ liệu OHLCV.
 - Giữ lại thời điểm dữ liệu được load vào RAW.
 - Ghi nhận thời điểm dữ liệu được xử lý tại STG.
 
 Grain:
 1 dòng = 1 mã chứng khoán tại 1 ngày giao dịch.
 
 Timestamp:
 date             : Ngày giao dịch của cổ phiếu.
 raw_loaded_at    : Thời điểm dữ liệu được nạp vào RAW.
 stg_processed_at : Thời điểm model STG được thực thi.
 
 Nguồn:
 raw.raw_stocks
 ===============================================================================
 */
SELECT toDate(date) AS date,
    upper(trim(symbol)) AS symbol,
    toFloat64(open) AS open,
    toFloat64(high) AS high,
    toFloat64(low) AS low,
    toFloat64(close) AS close,
    toFloat64(adj_close) AS adj_close,
    toUInt64(volume) AS volume,
    -- Thời điểm dữ liệu được load vào RAW
    ingested_at AS raw_loaded_at,
    now() as stg_processed_at
FROM {{ source('raw', 'raw_stocks') }} FINAL
