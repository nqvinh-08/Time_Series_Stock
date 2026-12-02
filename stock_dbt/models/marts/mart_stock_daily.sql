/*
Bảng: mart_stock_daily
Công dụng: bảng phẳng cho Superset, gồm giá, volume, thông tin doanh nghiệp,
           return và các chỉ báo chính, để dashboard không phải join.
Grain: một dòng cho mỗi (symbol,date).
Đầu vào: stg_stocks, int_stock_returns, int_stock_indicators, dim_symbol.
*/

{{ config(
    materialized='table',
    engine='MergeTree()',
    order_by='(symbol, date)',
    partition_by='toYear(date)'
) }}

select
    s.symbol as symbol,
    s.date as date,
    -- left join: mã chưa có trong dim_symbol vẫn được giữ lại
    s.open as open,
    s.high as high,
    s.low as low,
    s.close as close,
    s.adj_close as adj_close,
    s.volume as volume,
    r.return_1d as return_1d,
    i.ma_20 as ma_20,
    i.ma_50 as ma_50,
    i.rsi_14 as rsi_14,
    i.volatility_20d as volatility_20d,
    now64(3) as computed_at
from {{ ref('stg_stocks') }} as s
inner join {{ ref('int_stock_returns') }} as r
    on r.symbol = s.symbol and r.date = s.date
inner join {{ ref('int_stock_indicators') }} as i
    on i.symbol = s.symbol and i.date = s.date
