CREATE DATABASE IF NOT EXISTS stock;

-- Giá OHLCV thô do ETL nạp, grain dự kiến một dòng cho mỗi (symbol, date).
-- ReplacingMergeTree khử phiên bản cũ cùng khóa theo ingested_at khi merge hoặc đọc FINAL.
CREATE TABLE IF NOT EXISTS stock.raw_stocks
(
    symbol      LowCardinality(String),       -- Mã chứng khoán, ví dụ AAPL.
    date        Date,                         -- Ngày giao dịch của bản ghi.
    open        Float64,                      -- Giá mở cửa chưa điều chỉnh trong phiên.
    high        Float64,                      -- Giá cao nhất chưa điều chỉnh trong phiên.
    low         Float64,                      -- Giá thấp nhất chưa điều chỉnh trong phiên.
    close       Float64,                      -- Giá đóng cửa chưa điều chỉnh trong phiên.
    adj_close   Float64,                      -- Giá đóng cửa đã điều chỉnh cổ tức và chia tách; dùng tính return/chỉ báo.
    volume      UInt64,                       -- Tổng khối lượng giao dịch trong phiên.
    ingested_at DateTime64(3) DEFAULT now64(3) -- Thời điểm ghi vào RAW; dùng chọn phiên bản mới và kiểm tra freshness.
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYear(date)
ORDER BY (symbol, date);

-- Thông tin doanh nghiệp theo từng mã; các lần nạp mới thay thế phiên bản cũ
-- theo updated_at khi merge hoặc đọc FINAL. Grain logic sau khi chọn bản mới nhất là một dòng/symbol.
CREATE TABLE IF NOT EXISTS stock.raw_stocks_info
(
    symbol       LowCardinality(String),      -- Mã chứng khoán đại diện cho doanh nghiệp.
    company_name String,                      -- Tên doanh nghiệp phát hành chứng khoán.
    sector       String,                      -- Lĩnh vực kinh doanh cấp cao.
    industry     String,                      -- Ngành nghề kinh doanh cụ thể.
    country      String,                      -- Quốc gia doanh nghiệp hoạt động chính.
    exchange     String,                      -- Sàn giao dịch niêm yết chứng khoán.
    currency     LowCardinality(String),      -- Mã tiền tệ giao dịch, ví dụ USD.
    website      String,                      -- Địa chỉ website chính thức của doanh nghiệp.
    market_cap   Float64,                     -- Vốn hóa thị trường theo đơn vị do nguồn cung cấp.
    description  String,                      -- Mô tả hoạt động kinh doanh do nguồn dữ liệu cung cấp.
    updated_at   DateTime64(3) DEFAULT now64(3) -- Thời điểm cập nhật thông tin; dùng chọn phiên bản mới nhất.
)
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (symbol);

-- Tài khoản ứng dụng; username là khóa sắp xếp và created_at chọn phiên bản mới
-- khi thay đổi thông tin tài khoản. password_hash lưu hash, không lưu mật khẩu rõ.
CREATE TABLE IF NOT EXISTS stock.users
(
    username      String,                       -- Tên đăng nhập duy nhất của người dùng.
    password_hash String,                       -- Hash mật khẩu đã mã hóa một chiều; có thể trống với tài khoản OAuth.
    google_id     String DEFAULT '',            -- ID tài khoản Google; chuỗi rỗng nếu không liên kết Google.
    created_at    DateTime64(3) DEFAULT now64(3) -- Thời điểm tạo/cập nhật bản ghi người dùng.
)
ENGINE = ReplacingMergeTree(created_at)
ORDER BY (username);
