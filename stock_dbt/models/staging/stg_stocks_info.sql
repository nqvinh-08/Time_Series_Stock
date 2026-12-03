select 
    upper(trim(symbol)) as symbol, -- Mã chứng khoán (ticker) đại diện cho cổ phiếu được phân tích, ví dụ AAPL, MSFT, NVDA.
    company_name, -- Tên công ty phát hành cổ phiếu
    sector, -- Ngành kinh doanh của công ty
    industry, -- Ngành nghề cụ thể của công ty
    country, -- Quốc gia nơi công ty được thành lập hoặc hoạt động chính
    exchange, -- Sàn giao dịch nơi cổ phiếu được niêm yết
    currency, -- Loại tiền tệ mà cổ phiếu được giao dịch
    website, -- Trang web chính thức của công ty
    market_cap, -- Vốn hóa thị trường của công ty (tính bằng USD)
    description, -- Mô tả ngắn gọn về công ty và hoạt động kinh doanh của nó
    ingested_at as raw_loaded_at, -- Thời điểm dữ liệu được tải vào hệ thống
    now() as stg_processed_at -- Thời điểm dữ liệu được xử lý trong giai đoạn staging
from {{ source('raw', 'raw_stocks_info') }}