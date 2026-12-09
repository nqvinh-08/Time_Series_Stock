CREATE DATABASE IF NOT EXISTS stock;

CREATE TABLE IF NOT EXISTS stock.raw_stocks
(
    symbol      LowCardinality(String),
    date        Date,
    open        Float64,
    high        Float64,
    low         Float64,
    close       Float64,
    adj_close   Float64,
    volume      UInt64,
    ingested_at DateTime64(3) DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYear(date)
ORDER BY (symbol, date);

CREATE TABLE IF NOT EXISTS stock.raw_stocks_info
(
    symbol       LowCardinality(String),
    company_name String,
    sector       String,
    industry     String,
    country      String,
    currency     LowCardinality(String),
    market_cap   Float64,
    updated_at   DateTime64(3) DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (symbol);

CREATE TABLE IF NOT EXISTS stock.users
(
    username      String,
    password_hash String,
    google_id     String DEFAULT '',
    created_at    DateTime64(3) DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(created_at)
ORDER BY (username);
