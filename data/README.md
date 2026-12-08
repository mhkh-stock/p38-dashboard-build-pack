# Data dictionary — P38 Dashboard Build Pack (SAMPLE)

**Client (SAMPLE):** Ravi Traders, Lahore — fictional wholesale
distributor of electronics & appliances · **Period:** 1–30 Nov 2026
(30 days) · **Seed:** 38 (re-running `src/generate_data.py`
regenerates byte-identical files)

All demo data is labelled SAMPLE. Nothing here is a real client's
books: the business, the retailers, the products and the 619 sale
lines are synthetic. What is real is the shape of the data and every
number computed from it.

## Files

| File | Rows | What it is |
|---|---|---|
| `data/raw/sales_SAMPLE.csv` | 622 | Raw sales lines as landed (619 clean + 2 duplicates + 1 unknown product; 1 row has a wrong stated total) |
| `data/raw/products_SAMPLE.csv` | 16 | Product catalogue (price + cost per product) |
| `data/raw/customers_SAMPLE.csv` | 45 | Retailer pool (name, area, city, signup date) |
| `data/raw/targets_SAMPLE.csv` | 5 | Monthly revenue target per category for Nov 2026 |
| `data/raw/data_manifest.json` | — | Generation contract: seed, counts, planted defects |
| `data/schema.sql` | — | Star schema (raw + reference + load log + gold tables) |
| `data/processed/ravi.db` | — | Built SQLite database (NOT committed; rebuilds from `src/build.py`) |

## sales_SAMPLE.csv

| Column | Type | Meaning |
|---|---|---|
| sale_id | text | `RT-0001` … `RT-0620` (duplicates reuse an earlier id) |
| sale_date | date | 2026-11-01 … 2026-11-30 (weekends and the 11.11 week sell more, by design) |
| order_id | text | `ORD-YYYYMMDD-NNNN`; ~1 in 3 orders has 2 lines |
| customer_id | text | `CUST-001` … `CUST-045` |
| product_id | text | `PRD-01` … `PRD-16` (plus `PRD-99`, the planted unknown) |
| channel | text | Walk-in / Phone order / WhatsApp order |
| qty | integer | Pieces on the line (range depends on the product) |
| unit_price_pkr | number | Selling price per piece (from the catalogue) |
| unit_cost_pkr | number | Cost price per piece (from the catalogue) |
| line_amount_pkr | number | **As landed** — usually qty × price; wrong on 1 row (RT-0201) |

## products_SAMPLE.csv

| Column | Type | Meaning |
|---|---|---|
| product_id | text | `PRD-01` … `PRD-16` |
| product_name | text | e.g. Refrigerator 12 cu ft, LED TV 32 inch |
| category | text | Home Appliances / Kitchen Appliances / Mobile Accessories / Personal Care / Computing |
| unit_price_pkr | number | Selling price per piece |
| unit_cost_pkr | number | Cost price per piece |

## customers_SAMPLE.csv

| Column | Type | Meaning |
|---|---|---|
| customer_id | text | `CUST-001` … `CUST-045` |
| customer_name | text | Retailer name + shop type (two retailers can share a name — count customers by id, never by name) |
| area | text | Lahore area (Hall Road, Liberty Market, Gulberg, …) |
| city | text | Lahore |
| signup_date | date | In 2025 |

## targets_SAMPLE.csv

| Column | Type | Meaning |
|---|---|---|
| month | text | `2026-11` |
| category | text | One of the 5 categories |
| target_revenue_pkr | number | Monthly revenue target for that category (total PKR 21,550,000) |

## The planted defects (the contract the checks verify)

| Defect | Rows | What the loader must do |
|---|---|---|
| Duplicate sale_id | RT-0051, RT-0301 (repeated at the end of the file) | Keep the first, drop the repeat → `load_rejected`, reason `duplicate` |
| Wrong stated total | RT-0201 (stated PKR 15,800, correct PKR 10,800) | Recompute as qty × price, keep the row, flag `total_corrected = 1`, record in `load_corrected` |
| Unknown product | RT-0451 (product PRD-99, no catalogue row) | Quarantine → `load_rejected`, reason `unknown_product`, never into the fact |

After the load: 619 fact rows, revenue PKR 21,735,500, profit
PKR 3,454,350. The loader's rules are re-implemented independently
in `src/checks.py` and compared with the database row by row.
