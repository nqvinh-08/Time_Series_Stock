{{ config(
    materialized         = 'incremental',
    incremental_strategy = 'delete+insert', 
    unique_key           = ['date','symbol'],
    engine               = 'ReplacingMergeTree(ingested_at)', 
    order_by             = '(symbol,date)'
) }}

select 
    toDate(date) as date,
    upper(trim(symbol)) as symbol,
    toFloat64(open) as open,
    toFloat64(high) as high,
    toFloat64(low) as low,
    toFloat64(close) as close,
    toFloat64(adj_close) as adj_close,
    toUInt64(volume) as volume,
    loaded_at as ingested_at
from {{source('raw','raw_stocks')}}
--              ↑          ↑
--         name: raw   tables → name: raw_customers

-- Chỉ xử lý dữ liệu mới và dữ liệu có thay đổi gần đây, tránh chạy lại toàn bộ bảng. Lùi 1 ngày giúp hạn chế bỏ sót dữ liệu đến muộn
{% if is_incremental() %}
    where ingested_at > (select max(ingested_at) from {{ this }}) - interval 1 day
{% endif %} 