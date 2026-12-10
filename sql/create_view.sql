-- View tiện ích trả về bản ghi giá mới nhất của mỗi mã chứng khoán.
-- FINAL khử các phiên bản trùng trong ReplacingMergeTree; ORDER BY/LIMIT BY
-- sau đó chọn ngày giao dịch mới nhất, không nhất thiết là ngày hiện tại.
CREATE VIEW IF NOT EXISTS stock.v_latest_stock_prices AS
SELECT
    symbol,     -- Mã chứng khoán.
    date,       -- Ngày giao dịch của bản ghi giá mới nhất.
    open,       -- Giá mở cửa chưa điều chỉnh trong phiên.
    high,       -- Giá cao nhất chưa điều chỉnh trong phiên.
    low,        -- Giá thấp nhất chưa điều chỉnh trong phiên.
    close,      -- Giá đóng cửa chưa điều chỉnh trong phiên.
    adj_close,  -- Giá đóng cửa đã điều chỉnh cổ tức và sự kiện chia tách.
    volume      -- Khối lượng giao dịch trong phiên.
FROM stock.raw_stocks FINAL
ORDER BY symbol, date DESC
LIMIT 1 BY symbol;
