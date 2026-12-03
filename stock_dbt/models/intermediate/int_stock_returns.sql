/*
Bảng: int_stock_returns
Công dụng: tính tỷ suất sinh lời của mỗi mã qua 1, 5, 20 phiên và log return,
           chỉ tính trên các phiên giao dịch hợp lệ theo dim_trading_calendars
           và trả về NULL nếu bị thiếu phiên giao dịch ở giữa (tránh gán nhầm
           lợi suất nhiều ngày thành 1 ngày cho target t+1).
           Là đầu vào cho chỉ báo, feature, mart_stock_daily và đánh giá dự đoán.
Grain: một dòng cho mỗi (symbol, date).
Đầu vào: stg_stocks, dim_trading_calendars.
*/

{{ config(
    engine='MergeTree()',
    order_by='(symbol, date)',
    partition_by='toYear(date)'
) }}

with dedup_stocks as (

    select
        symbol,
        date,
        adj_close
    from (
        select
            symbol,
            date,
            adj_close,
            row_number() over (
                partition by symbol, date
                order by raw_loaded_at desc
            ) as rn
        from {{ ref('stg_stocks') }}
    )
    where rn = 1

),

calendar_stocks as (

    select
        s.symbol as symbol,
        s.date as date,
        s.adj_close as adj_close,
        assumeNotNull(c.trading_day_seq) as trading_day_seq,
        c.prev_trading_date as expected_prev_trading_date
    from dedup_stocks as s
    inner join {{ ref('dim_trading_calendars') }} as c
        on s.date = c.calendar_date
    where c.is_trading_day = 1
      and c.trading_day_seq is not null

),

lagged as (

    select
        symbol,
        date,
        adj_close,
        trading_day_seq,
        expected_prev_trading_date,
        -- toNullable: để phiên đầu tiên trả về NULL thay vì 0 hoặc 1970-01-01
        lagInFrame(toNullable(date), 1) over w                as prev_date,
        lagInFrame(toNullable(adj_close), 1) over w           as prev_adj_close_raw,
        lagInFrame(toNullable(adj_close), 5) over w           as adj_close_5_raw,
        lagInFrame(toNullable(adj_close), 20) over w          as adj_close_20_raw,
        lagInFrame(toNullable(trading_day_seq), 5) over w     as seq_5,
        lagInFrame(toNullable(trading_day_seq), 20) over w    as seq_20
    from calendar_stocks
    window w as (
        partition by symbol order by date
        rows between unbounded preceding and current row
    )

)

select
    date,
    symbol,
    trading_day_seq,
    prev_date,
    adj_close,
    -- Chỉ giữ prev_adj_close và tính return_1d khi prev_date đúng là phiên giao dịch liền trước
    if(prev_date = expected_prev_trading_date, prev_adj_close_raw, null) as prev_adj_close,
    if(
        prev_date = expected_prev_trading_date,
        adj_close / nullIf(prev_adj_close_raw, 0) - 1,
        null
    ) as return_1d,
    if(
        prev_date = expected_prev_trading_date and adj_close > 0 and prev_adj_close_raw > 0,
        log(adj_close / prev_adj_close_raw),
        null
    ) as log_return_1d,
    if(
        trading_day_seq - seq_5 = 5,
        adj_close / nullIf(adj_close_5_raw, 0) - 1,
        null
    ) as return_5d,
    if(
        trading_day_seq - seq_20 = 20,
        adj_close / nullIf(adj_close_20_raw, 0) - 1,
        null
    ) as return_20d,
    now64(3) as computed_at
from lagged
