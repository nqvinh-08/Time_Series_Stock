/*
Bảng: int_stock_features
Công dụng: ghép return, chỉ báo và volume thành bộ feature tại thời điểm đóng cửa
           phiên t. Không chứa target, để tránh data leakage.
           Là đầu vào của mart_stock_features.
Grain: một dòng cho mỗi (symbol, date, feature_version).
Đầu vào: int_stock_returns, int_stock_indicators, stg_stocks.
*/

{{ config(
    engine='MergeTree()',
    order_by='(symbol, date, feature_version)',
    partition_by='toYear(date)'
) }}

with joined as (

    select
        r.symbol as symbol,
        r.date as date,
        r.adj_close as adj_close,
        r.return_1d as return_1d,
        r.return_5d as return_5d,
        i.ma_5 as ma_5,
        i.ma_20 as ma_20,
        i.ma_50 as ma_50,
        i.rsi_14 as rsi_14,
        i.macd as macd,
        i.macd_signal as macd_signal,
        i.volatility_20d as volatility_20d,
        i.volume_ma_20 as volume_ma_20,
        s.volume as volume
    from {{ ref('int_stock_returns') }} as r
    inner join {{ ref('int_stock_indicators') }} as i
        on i.symbol = r.symbol and i.date = r.date
    inner join {{ ref('stg_stocks') }} as s
        on s.symbol = r.symbol and s.date = r.date

)

select
    symbol,
    date,
    toLowCardinality('{{ var("feature_version", "v1") }}') as feature_version,
    return_1d,
    -- chỉ nhìn về quá khứ, không dùng lead để tránh data leakage
    lagInFrame(return_1d, 1) over w             as return_lag_1,
    lagInFrame(return_1d, 2) over w             as return_lag_2,
    lagInFrame(return_1d, 3) over w             as return_lag_3,
    lagInFrame(return_1d, 5) over w             as return_lag_5,
    return_5d,
    adj_close / nullIf(ma_5, 0) - 1             as close_to_ma_5,
    adj_close / nullIf(ma_20, 0) - 1            as close_to_ma_20,
    adj_close / nullIf(ma_50, 0) - 1            as close_to_ma_50,
    rsi_14,
    (macd - macd_signal) / nullIf(adj_close, 0) as macd_hist_pct,
    volatility_20d,
    volume / nullIf(volume_ma_20, 0)            as volume_ratio_20d,
    toDayOfWeek(date)                     as day_of_week,
    now64(3)                                    as computed_at
from joined
window w as (
    partition by symbol order by date
    rows between unbounded preceding and current row
)
