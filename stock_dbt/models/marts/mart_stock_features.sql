/*
Bảng: mart_stock_features
Công dụng: Dataset phục vụ huấn luyện và inference mô hình dự báo lợi suất phiên giao dịch tiếp theo (t+1).
           Mỗi dòng tương ứng một symbol tại một ngày giao dịch và một feature_version.
           Bao gồm các đặc trưng kỹ thuật tại phiên t, ngày mục tiêu target_date (t+1)
           và target_return_t1 là lợi suất phiên kế tiếp.
           Các dòng có target_return_t1 NULL được giữ lại phục vụ inference nhưng cần loại bỏ khi training.
Grain: một dòng cho mỗi (feature_version, symbol, date).
Đầu vào: int_stock_features, dim_stock_info, dim_trading_calendars.
Lưu ý: target_return_t1 là NULL khi chưa có hoặc thiếu dữ liệu phiên kế tiếp
       (next_row_date != target_date). Loại các dòng này khi train.
       Không đưa target_date, target_return_t1 vào danh sách feature.
*/

{{ config(
    materialized='table',
    engine='MergeTree()',
    order_by='(feature_version, symbol, date)',
    partition_by='toYear(date)'
) }}

with features as (

    select
        f.symbol as symbol,
        f.date as date,
        f.feature_version as feature_version,
        nullIf(d.sector, '') as sector,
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
        c.next_trading_date as target_date
    from {{ ref('int_stock_features') }} as f
    inner join {{ ref('dim_trading_calendars') }} as c
        on f.date = c.calendar_date
    -- left join: mã chưa có trong dim_stock_info vẫn được giữ lại
    left join {{ ref('dim_stock_info') }} as d
        on d.symbol = f.symbol
    where c.is_trading_day = 1

),

targets as (

    select
        *,
        leadInFrame(
            toNullable(date),
            1,
            CAST(NULL AS Nullable(Date))
        ) over w as next_row_date,
        leadInFrame(
            toNullable(return_1d),
            1,
            CAST(NULL AS Nullable(Float64))
        ) over w as next_row_return_1d
    from features
    window w as (
        partition by symbol, feature_version
        order by date
        rows between unbounded preceding and unbounded following
    )

)

select
    symbol,
    date,
    feature_version,
    sector,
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
    target_date,
    -- chỉ lấy target khi dòng kế tiếp đúng là ngày giao dịch t+1 theo lịch
    if(
        next_row_date is not null and next_row_date = target_date,
        next_row_return_1d,
        CAST(NULL AS Nullable(Float64))
    ) as target_return_t1,
    now64(3) as computed_at
from targets
