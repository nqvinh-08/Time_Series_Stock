/*
 Bảng: mart_stock_features
 Công dụng: Dataset phục vụ huấn luyện và inference mô hình dự báo lợi suất phiên giao dịch tiếp theo (t+1).
             Mỗi dòng tương ứng một symbol tại một ngày giao dịch và một feature_version. 
             Bao gồm các đặc trưng kỹ thuật tại phiên t và target_return_t1 là lợi suất phiên kế tiếp. 
             Các dòng có target_return_t1 NULL được giữ lại phục vụ inference nhưng cần loại bỏ khi training.
 Grain: một dòng cho mỗi (feature_version, symbol, date).
 Đầu vào: int_stock_features, dim_symbol, dim_trading_calendar.
 Lưu ý: target_return_t1 là NULL khi chưa có hoặc thiếu dữ liệu phiên kế tiếp.
 Loại các dòng này khi train. Không đưa target_date, target_return_t1
 vào danh sách feature.
 */
{{
    config(
    materialized = 'table',
    engine = 'MergeTree()',
    order_by = '(feature_version, symbol, date)',
    partition_by = 'toYear(date)'
    )
}} 
with features as (
    select *
    from {{ref('int_stock_features')}}
),
targets as (
    select *,
        symbol,
        leadInFrame(
            toNullable(return_1d),
            1,
            CAST(NULL AS Nullable(Float64))
        ) over(
            partition by symbol,
            feature_version
            order by date rows between unbounded preceding and unbounded following
        ) as target_return_t1
    from features
)
select 
    symbol,
    date,
    feature_version,
    return_1d,
    return_lag_1,
    return_lag_2,
    return_lag_3,
    return_lag_5,
    return_5d,
    close_to_ma_5,
    close_to_ma_20,
    close_to_ma_50,
    rsi_14,
    macd_hist_pct,
    volatility_20d,
    volume_ratio_20d,
    day_of_week,
    target_return_t1,
    now64(3) AS computed_at
from targets