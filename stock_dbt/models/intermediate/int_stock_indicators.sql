/*=========================================================
-- Mục đích:
-- Tạo bảng chứa các chỉ báo kỹ thuật của cổ phiếu theo từng ngày.
-- Dữ liệu dùng để phân tích xu hướng giá
-- và làm đầu vào cho mô hình dự báo giá cổ phiếu.
--
-- Mỗi dòng dữ liệu tương ứng với 1 mã cổ phiếu trong 1 ngày giao dịch.
--
-- Quy trình xử lý:
-- 1. base:
--    Kết hợp giá cổ phiếu và khối lượng giao dịch.
--    Tính mức tăng/giảm giá để phục vụ tính RSI.
--
-- 2. windowed:
--    Tính các chỉ số theo cửa sổ giao dịch 5, 20, 50 và 250 phiên.
--    Chuẩn bị dữ liệu lịch sử để tính EMA và RSI.
--
-- 3. smoothed:
--    Tính EMA12, EMA26, MACD và trung bình tăng/giảm của RSI.
--
-- 4. signal:
--    Tính MACD Signal từ chuỗi giá trị MACD.
--
-- 5. Final SELECT:
--    Tổng hợp các chỉ báo kỹ thuật và ghi thời điểm tính toán.
--
-- Các nhóm chỉ báo:
-- - Trend: MA5, MA20, MA50, EMA12, EMA26.
-- - Momentum: RSI14, MACD, MACD Signal.
-- - Volatility: Độ biến động giá và Bollinger Bands.
-- - Volume: Khối lượng giao dịch trung bình 20 phiên.
-- ========================================================= */

{{ config(
    engine='MergeTree()',
    order_by='(symbol, date)',
    partition_by='toYear(date)'
) }}

-- Số phiên lịch sử dùng để tính EMA/RSI. 250 phiên là đủ để hội tụ.
{% set ema_lookback = 250 %}

with dedup_stocks as (

    select
        symbol,
        date,
        volume
    from (
        select
            symbol,
            date,
            volume,
            row_number() over (
                partition by symbol, date
                order by raw_loaded_at desc
            ) as rn
        from {{ ref('stg_stocks') }}
    )
    where rn = 1

),

base as (

    select
        r.symbol as symbol,
        r.date as date,
        r.adj_close as adj_close,
        r.return_1d as return_1d,
        s.volume as volume,
        -- NULL ở phiên đầu hoặc phiên thiếu ngày liền trước; groupArray tự bỏ qua NULL
        greatest(r.adj_close - r.prev_adj_close, 0) as gain_raw,
        greatest(r.prev_adj_close - r.adj_close, 0) as loss_raw,
        if(r.prev_adj_close is null, null, gain_raw) as gain,
        if(r.prev_adj_close is null, null, loss_raw) as loss
    from {{ ref('int_stock_returns') }} as r
    inner join dedup_stocks as s
        on s.symbol = r.symbol and s.date = r.date

),

windowed as (

    select
        symbol,
        date,
        adj_close,
        row_number() over (partition by symbol order by date) as rn,
        -- trung bình động của giá cổ phiếu
        avg(adj_close) over w5          as avg_5,
        avg(adj_close) over w20         as avg_20,
        avg(adj_close) over w50         as avg_50,
        -- stddevPop: tính độ lệch chuẩn của toàn bộ population 
        -- stddevSamp: tính độ lệch chuẩn của sample
        stddevPop(adj_close) over w20   as std_price_20,
        stddevSamp(return_1d) over w20  as std_return_20,
        count(return_1d) over w20       as n_return_20,
        avg(volume) over w20            as avg_volume_20,
        -- gom các giá trị trong 1 cửa sổ để tính EMA, RSI, MACD
        -- groupArray: bỏ qua NULL, nhưng vẫn giữ nguyên thứ tự
        groupArray(adj_close) over wl   as prices,
        groupArray(gain) over wl        as gains,
        groupArray(loss) over wl        as losses
    from base
    window
        w5 as (partition by symbol order by date rows between 4 preceding and current row),
        w20 as (partition by symbol order by date rows between 19 preceding and current row),
        w50 as (partition by symbol order by date rows between 49 preceding and current row),
        wl as (partition by symbol order by date rows between {{ ema_lookback - 1 }} preceding and current row)

),

smoothed as (

    select
        *,
        -- Exponential Moving Average – đường trung bình động hàm mũ.
        {{ ema('prices', '2 / 13') }} as ema_12_raw,
        {{ ema('prices', '2 / 27') }} as ema_26_raw,
        -- RSI dùng Wilder smoothing (alpha = 1/14)
        if(length(gains) >= 14, {{ ema('gains', '1 / 14') }}, null)  as avg_gain,
        if(length(losses) >= 14, {{ ema('losses', '1 / 14') }}, null) as avg_loss,
        ema_12_raw - ema_26_raw as macd_raw
    from windowed

),

signal as (

    select
        *,
        -- chỉ đưa MACD vào mảng từ phiên 26, khi EMA26 đã đủ dữ liệu
        groupArray(if(rn >= 26, toNullable(macd_raw), null)) over (
            partition by symbol order by date
            rows between {{ ema_lookback - 1 }} preceding and current row
        ) as macd_values
    from smoothed

)

select
    symbol,
    date,
    if(rn >= 5, avg_5, null)                    as ma_5,
    if(rn >= 20, avg_20, null)                  as ma_20,
    if(rn >= 50, avg_50, null)                  as ma_50,
    if(rn >= 12, ema_12_raw, null)              as ema_12,
    if(rn >= 26, ema_26_raw, null)              as ema_26,
    if(rn >= 26, macd_raw, null)                as macd,
    if(rn >= 34, {{ ema('macd_values', '2 / 10') }}, null) as macd_signal,
    100 * avg_gain / nullIf(avg_gain + avg_loss, 0) as rsi_14,
    if(n_return_20 = 20, std_return_20, null)   as volatility_20d,
    if(rn >= 20, avg_20 + 2 * std_price_20, null) as bb_upper_20,
    if(rn >= 20, avg_20 - 2 * std_price_20, null) as bb_lower_20,
    if(rn >= 20, avg_volume_20, null)           as volume_ma_20,
    now64(3)                                    as computed_at
from signal