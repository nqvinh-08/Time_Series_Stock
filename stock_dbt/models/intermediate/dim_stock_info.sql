/*
Bảng: dim_stock_info
Công dụng: lưu thông tin cơ bản mới nhất của mỗi mã cổ phiếu (1 dòng / symbol).
Grain: một dòng cho mỗi symbol.
Đầu vào: stg_stocks_info.
*/

{{ config(
    engine='MergeTree()',
    order_by='symbol'
) }}

select
    symbol,
    company_name,
    sector,
    industry,
    country,
    exchange,
    currency,
    website,
    market_cap,
    description,
    now64(3) as computed_at
from (
    select
        symbol,
        company_name,
        sector,
        industry,
        country,
        exchange,
        currency,
        website,
        market_cap,
        description,
        row_number() over (
            partition by symbol
            order by raw_loaded_at desc
        ) as rn
    from {{ ref('stg_stocks_info') }}
)
where rn = 1
