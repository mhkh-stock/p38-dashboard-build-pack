-- P38 — star schema for Ravi Traders (SAMPLE), Lahore.
-- The warehouse model behind the decision dashboard: one fact
-- table, four dimensions, one target table. Power BI imports these
-- tables as-is (see powerbi/model.md for the relationships); the
-- Excel twin reads the same fact table.
--
-- GRAIN: one row of fact_sales = one clean sale line (one order, one
-- product, one day, one channel). The grain is stated here and never
-- changes. line_amount_pkr is always qty * unit_price_pkr and
-- line_cost_pkr is always qty * unit_cost_pkr; the loader enforces
-- both and logs any row it had to fix.
--
-- The .db file is built by src/build.py and is NEVER committed
-- (see .gitignore); it rebuilds from the scripts.

-- ---- raw landing (exactly as the CSV arrived) ----
CREATE TABLE IF NOT EXISTS raw_sales (
    sale_id         TEXT NOT NULL,
    sale_date       TEXT NOT NULL,
    order_id        TEXT NOT NULL,
    customer_id     TEXT NOT NULL,
    product_id      TEXT NOT NULL,
    channel         TEXT NOT NULL,
    qty             INTEGER NOT NULL,
    unit_price_pkr  REAL NOT NULL,
    unit_cost_pkr   REAL NOT NULL,
    line_amount_pkr REAL NOT NULL,  -- AS LANDED (may be wrong; loader recomputes)
    file_row        INTEGER NOT NULL  -- row number in the raw CSV (1-based, data rows)
);
CREATE INDEX IF NOT EXISTS idx_raw_sale_id ON raw_sales (sale_id);

-- Reference data loaded from data/raw/
CREATE TABLE IF NOT EXISTS ref_product (
    product_id      TEXT PRIMARY KEY,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    unit_price_pkr  REAL NOT NULL,
    unit_cost_pkr   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS ref_customer (
    customer_id   TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    area          TEXT NOT NULL,
    city          TEXT NOT NULL,
    signup_date   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ref_target (
    month              TEXT NOT NULL,  -- YYYY-MM
    category           TEXT NOT NULL,
    target_revenue_pkr REAL NOT NULL,
    PRIMARY KEY (month, category)
);

-- ---- load log: every raw row the loader refused, with the reason ----
-- 'duplicate' = sale_id already loaded (first-seen wins).
-- 'unknown_product' = product_id has no catalogue row.
CREATE TABLE IF NOT EXISTS load_rejected (
    sale_id    TEXT NOT NULL,
    file_row   INTEGER NOT NULL,
    reason     TEXT NOT NULL,
    detail     TEXT,
    product_id TEXT,
    PRIMARY KEY (sale_id, file_row, reason)
);

-- Rows whose stated total was wrong and was recomputed (kept, flagged).
CREATE TABLE IF NOT EXISTS load_corrected (
    sale_id         TEXT PRIMARY KEY,
    stated_pkr      REAL NOT NULL,
    correct_pkr     REAL NOT NULL
);

-- ---- GOLD: star schema ----
CREATE TABLE IF NOT EXISTS dim_product (
    product_key    INTEGER PRIMARY KEY,  -- surrogate key
    product_id     TEXT NOT NULL UNIQUE,
    product_name   TEXT NOT NULL,
    category       TEXT NOT NULL,
    unit_price_pkr REAL NOT NULL,
    unit_cost_pkr  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    customer_id   TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    area          TEXT NOT NULL,
    city          TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_channel (
    channel_key INTEGER PRIMARY KEY,
    channel     TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dim_date (
    date_key  TEXT PRIMARY KEY,  -- ISO date
    day_name  TEXT NOT NULL,
    day       INTEGER NOT NULL,
    month     INTEGER NOT NULL,
    year      INTEGER NOT NULL,
    is_weekend INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_target (
    month              TEXT NOT NULL,
    category           TEXT NOT NULL,
    target_revenue_pkr REAL NOT NULL,
    PRIMARY KEY (month, category)
);
CREATE TABLE IF NOT EXISTS fact_sales (
    sale_key        INTEGER PRIMARY KEY,
    sale_id         TEXT NOT NULL UNIQUE,
    date_key        TEXT NOT NULL REFERENCES dim_date (date_key),
    product_key     INTEGER NOT NULL REFERENCES dim_product (product_key),
    customer_key    INTEGER NOT NULL REFERENCES dim_customer (customer_key),
    channel_key     INTEGER NOT NULL REFERENCES dim_channel (channel_key),
    order_id        TEXT NOT NULL,
    qty             INTEGER NOT NULL,
    unit_price_pkr  REAL NOT NULL,
    unit_cost_pkr   REAL NOT NULL,
    line_amount_pkr REAL NOT NULL,
    line_cost_pkr   REAL NOT NULL,
    line_profit_pkr REAL NOT NULL,
    total_corrected INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_sales (date_key);
CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_sales (product_key);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_sales (customer_key);
CREATE INDEX IF NOT EXISTS idx_fact_channel ON fact_sales (channel_key);
