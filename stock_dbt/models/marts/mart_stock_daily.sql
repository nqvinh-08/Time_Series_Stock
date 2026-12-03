/*
Bảng: mart_stock_daily
Công dụng: bảng phẳng cho Superset, gồm giá, volume, thông tin doanh nghiệp,
           return và các chỉ báo chính, để dashboard không phải join.
Grain: một dòng cho mỗi (symbol, date).
Đầu vào: stg_stocks, int_stock_returns, int_stock_indicators, dim_stock_info.
*/

{{ config(
    materialized='table',
    engine='MergeTree()',
    order_by='(symbol, date)',
    partition_by='toYear(date)'
) }}

with dedup_stocks as (

    select
        symbol,
        date,
        open,
        high,
        low,
        close,
        adj_close,
        volume
    from (
        select
            symbol,
            date,
            open,
            high,
            low,
            close,
            adj_close,
            volume,
            row_number() over (
                partition by symbol, date
                order by raw_loaded_at desc
            ) as rn
        from {{ ref('stg_stocks') }}
    )
    where rn = 1

)

select
    r.symbol as symbol,
    r.date as date,
    -- left join: mã chưa có trong dim_stock_info vẫn được giữ lại
    nullIf(d.company_name, '') as company_name,
    nullIf(d.sector, '') as sector,
    nullIf(d.industry, '') as industry,
    nullIf(d.exchange, '') as exchange,
    nullIf(d.currency, '') as currency,
    s.open as open,
    s.high as high,
    s.low as low,
    s.close as close,
    s.adj_close as adj_close,
    s.volume as volume,
    r.return_1d as return_1d,
    r.return_5d as return_5d,
    r.return_20d as return_20d,
    i.ma_5 as ma_5,
    i.ma_20 as ma_20,
    i.ma_50 as ma_50,
    i.rsi_14 as rsi_14,
    i.macd as macd,
    i.macd_signal as macd_signal,
    i.volatility_20d as volatility_20d,
    i.bb_upper_20 as bb_upper_20,
    i.bb_lower_20 as bb_lower_20,
    i.volume_ma_20 as volume_ma_20,
    now64(3) as computed_at
from {{ ref('int_stock_returns') }} as r
inner join dedup_stocks as s
    on s.symbol = r.symbol and s.date = r.date
inner join {{ ref('int_stock_indicators') }} as i
    on i.symbol = r.symbol and i.date = r.date
left join {{ ref('dim_stock_info') }} as d
    on d.symbol = r.symbol
