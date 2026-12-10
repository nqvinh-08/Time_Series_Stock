select 
    upper(trim(symbol)) as symbol, -- Mã chứng khoán (ticker) đại diện cho cổ phiếu được phân tích, ví dụ AAPL, MSFT, NVDA.
    coalesce(company_name, '') as company_name, -- Tên công ty phát hành cổ phiếu
    coalesce(sector, '') as sector, -- Ngành kinh doanh của công ty
    coalesce(industry, '') as industry, -- Ngành nghề cụ thể của công ty
    coalesce(country, '') as country, -- Quốc gia nơi công ty được thành lập hoặc hoạt động chính
    coalesce(exchange, '') as exchange, -- Sàn giao dịch nơi cổ phiếu được niêm yết
    coalesce(currency, '') as currency, -- Loại tiền tệ mà cổ phiếu được giao dịch
    coalesce(website, '') as website, -- Trang web chính thức của công ty
    toFloat64(coalesce(market_cap, 0)) as market_cap, -- Vốn hóa thị trường của công ty (tính bằng USD)
    coalesce(description, '') as description, -- Mô tả ngắn gọn về công ty và hoạt động kinh doanh của nó
    updated_at as raw_loaded_at, -- Thời điểm dữ liệu được tải vào hệ thống
    now() as stg_processed_at -- Thời điểm dữ liệu được xử lý trong giai đoạn staging
from {{ source('raw', 'raw_stocks_info') }}