CREATE VIEW IF NOT EXISTS stock.v_latest_stock_prices AS
SELECT
    symbol,
    date,
    open,
    high,
    low,
    close,
    adj_close,
    volume
FROM stock.raw_stocks FINAL
ORDER BY symbol, date DESC
LIMIT 1 BY symbol;
