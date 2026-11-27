/*
Bảng: mart_stock_features
Công dụng: dataset cho mô hình, gồm feature tại phiên t và target là return của
           phiên giao dịch kế tiếp. Dùng cho cả train và inference.
Grain: một dòng cho mỗi (feature_version, symbol, date).
Đầu vào: int_stock_features, dim_symbol, dim_trading_calendar.
Lưu ý: target_return_t1 là NULL khi chưa có hoặc thiếu dữ liệu phiên kế tiếp.
       Loại các dòng này khi train. Không đưa target_date, target_return_t1
       vào danh sách feature.
*/

{{ config(
    materialized='table',
    engine='MergeTree()',
    order_by='(feature_version, symbol, date)',
    partition_by='toYear(date)'
) }}

with features as (

    select * from {{ ref('int_stock_features') }}

),

targets as (

    select
        symbol,
        date,
        feature_version,
        -- toNullable: join không khớp sẽ ra NULL thay vì 0
        toNullable(return_1d) as next_return
    from features

)

select
    f.symbol as symbol,
    f.date as date,
    f.feature_version as feature_version,
    f.return_1d as return_1d,
    f.return_lag_1 as return_lag_1,
    f.return_lag_2 as return_lag_2,
    f.return_lag_3 as return_lag_3,
    f.return_lag_5 as return_lag_5,
    f.return_5d as return_5d,
    f.close_to_ma_5 as close_to_ma_5,
    f.close_to_ma_20 as close_to_ma_20,
    f.close_to_ma_50 as close_to_ma_50,
    f.rsi_14 as rsi_14,
    f.macd_hist_pct as macd_hist_pct,
    f.volatility_20d as volatility_20d,
    f.volume_ratio_20d as volume_ratio_20d,
    f.day_of_week as day_of_week,
    t.next_return as target_return_t1,
    now64(3) as computed_at
from features as f
left join targets as t
    on t.symbol = f.symbol
    and t.feature_version = f.feature_version
