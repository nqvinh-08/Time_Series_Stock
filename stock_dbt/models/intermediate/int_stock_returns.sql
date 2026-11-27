/*
Bảng: int_stock_returns
Công dụng: tính tỷ suất sinh lời của mỗi mã qua 1, 5, 20 phiên và log return.
           Là đầu vào cho chỉ báo, feature, mart_stock_daily và đánh giá dự đoán.
Grain: một dòng cho mỗi (symbol, date).
Đầu vào: stg_stocks.
*/

{{ config(
    engine='MergeTree()',
    order_by='(symbol, date)',
    partition_by='toYear(date)'
) }}

with lagged as (

    select
        symbol,
        date,
        adj_close,
        -- toNullable: để phiên đầu tiên trả về NULL thay vì 0 hoặc 1970-01-01
        lagInFrame(toNullable(date), 1) over w as prev_date,
        lagInFrame(toNullable(adj_close), 1) over w as prev_adj_close,
        lagInFrame(toNullable(adj_close), 5) over w as adj_close_5,
        lagInFrame(toNullable(adj_close), 20) over w as adj_close_20
    from {{ ref('stg_stocks') }}
    window w as (
        partition by symbol order by date
        rows between unbounded preceding and current row
    )

)

select
    date,
    symbol,
    prev_date,
    adj_close,
    prev_adj_close,
    adj_close / nullIf(prev_adj_close, 0) - 1       as return_1d,
    log(adj_close / nullIf(prev_adj_close, 0))      as log_return_1d,
    adj_close / nullIf(adj_close_5, 0) - 1          as return_5d,
    adj_close / nullIf(adj_close_20, 0) - 1         as return_20d,
    now64(3)                                        as ingested_at
from lagged