# P38 — Power BI Model: Ravi Traders decision dashboard (SAMPLE)

**Client (SAMPLE):** Ravi Traders, Lahore — wholesale distributor of
electronics & appliances to 45 retailers · **Period:** 1–30 Nov 2026
· **Status: SAMPLE delivery on synthetic data**

This document is the model the dashboard is built on. It is written
so the client's own Power BI person can rebuild the model from
scratch and get the same numbers — every table, every relationship,
every measure, and the order to build them in.

## 1. The business question

> "Did we hit the month, where did the money come from, and what
> needs a decision this week?"

The owner does not want a chart pasted on top of a spreadsheet. He
wants a dashboard built properly from his warehouse: one fact table,
clean dimensions, measures that mean the same thing on every page,
and a target to judge the month against. That is what this model is.

## 2. The model (star schema)

One fact table, four dimensions, one target table. The grain of the
fact is stated in `data/schema.sql` and never changes: **one row of
fact_sales = one clean sale line (one order, one product, one day,
one channel)**.

```
dim_date ──────┐
dim_product ───┤
dim_customer ──┼──▶ fact_sales (619 rows, SAMPLE)
dim_channel ───┤
dim_target ────┘  (by month + category — see §4, it does NOT join
                    to fact_sales directly)
```

| Table | Rows | Source | Grain |
|---|---|---|---|
| fact_sales | 619 | `data/processed/ravi.db` (built by `src/build.py` from `data/raw/sales_SAMPLE.csv`) | one clean sale line |
| dim_product | 16 | `data/raw/products_SAMPLE.csv` | one product |
| dim_customer | 45 | `data/raw/customers_SAMPLE.csv` | one retailer |
| dim_channel | 3 | Walk-in / Phone order / WhatsApp order | one sales channel |
| dim_date | 30 | 1–30 Nov 2026, built by `src/build.py` | one day |
| dim_target | 5 | `data/raw/targets_SAMPLE.csv` | one category target for Nov 2026 |

### Relationships (all single-direction, one-to-many)

| From | To | On | Filter direction | Why |
|---|---|---|---|---|
| dim_date[date_key] | fact_sales[date_key] | date | single (date → fact) | time slicers, MTD / previous-day measures |
| dim_product[product_key] | fact_sales[product_key] | product_key | single (product → fact) | category / product breakdowns |
| dim_customer[customer_key] | fact_sales[customer_key] | customer_key | single (customer → fact) | top-customer table, per-retailer views |
| dim_channel[channel_key] | fact_sales[channel_key] | channel_key | single (channel → fact) | channel mix |
| dim_target[category] | dim_product[category] | category | **none — see §4** | targets are by category, not by sale |

No relationship is bidirectional: a bidirectional filter would let a
product slicer filter the date table and silently change the MTD
measures. Every measure below is written to work with single
direction only.

### Columns that matter (fact_sales)

| Column | Type | Rule |
|---|---|---|
| line_amount_pkr | money | always qty × unit_price_pkr (the loader recomputes it) |
| line_cost_pkr | money | always qty × unit_cost_pkr |
| line_profit_pkr | money | always line_amount_pkr − line_cost_pkr |
| total_corrected | 0 / 1 | 1 when the stated total was wrong and recomputed (1 row: RT-0201) |
| qty | whole number | > 0 on every row (checked) |

### What the loader already proved (so the model does not have to)

622 raw rows → 619 fact rows: 2 duplicates dropped (RT-0051,
RT-0301, first-seen wins), 1 unknown product quarantined (RT-0451,
PRD-99, no catalogue row), 1 total corrected (RT-0201: stated
PKR 15,800 → recomputed PKR 10,800). The rejected rows sit in
`load_rejected` in the database with their reasons — the dashboard
shows the count, never the rows. `src/checks.py` re-proves all of
it from the raw files.

## 3. Measures — the full list (18)

The DAX is in `powerbi/dax_measures.dax`, in build order. Build them
in that order: the base measures first, then the ones that reference
them. The table below is the contract — if a measure's value in
Power BI disagrees with the value in `outputs/dashboard_summary.json`,
the model is wrong, not the summary.

| # | Measure | What it answers | SAMPLE value (Nov 2026) |
|---|---|---|---|
| 1 | Total Revenue | How much did we sell? | PKR 21,735,500 |
| 2 | Total Cost | What did it cost us? | PKR 18,281,150 |
| 3 | Gross Profit | What did we keep? | PKR 3,454,350 |
| 4 | Gross Margin % | What share did we keep? | 15.9% |
| 5 | Units Sold | How many pieces moved? | 2,400 |
| 6 | Orders | How many orders? | 478 |
| 7 | Avg Order Value | How big is a typical order? | PKR 45,472 |
| 8 | Avg Basket Size | How many pieces per order? | 5.0 |
| 9 | Active Customers | How many retailers bought? | 45 |
| 10 | Revenue per Customer | What is a retailer worth this month? | PKR 483,011 |
| 11 | Target Revenue | What was the month's target? | PKR 21,550,000 |
| 12 | Target Variance | How far above / below target? | PKR 185,500 |
| 13 | Target Attainment % | What share of target did we hit? | 100.9% |
| 14 | Best Day Revenue | Best single day's revenue? | PKR 1,505,300 (14 Nov) |
| 15 | Previous Day Revenue | Yesterday's revenue (for the daily change)? | depends on the selected day |
| 16 | Daily Change % | Day-on-day change? | depends on the selected day |
| 17 | Revenue Share % | What share of all revenue is this slice? | depends on the slice |
| 18 | Margin vs Target Flag | Is this category at/above target? | "On target" / "Below target" |

Measures 15–18 are context-dependent by design: they answer "this
slice, right now", so their value changes with the slicer. Measures
1–14 have the fixed month values above — those are the ones the
sign-off sheet checks.

## 4. The target join — the one subtle piece

Targets live by **month + category**, not by sale, so dim_target
cannot join to fact_sales on a key. The correct pattern, used here:

1. Do **not** create a relationship between dim_target and
   fact_sales.
2. `Target Revenue` reads dim_target directly:
   `SUM ( dim_target[target_revenue_pkr] )`.
3. In a visual sliced by category, Power BI filters dim_target by
   its own category column — but dim_product and dim_target are
   separate tables, so a product-category slicer does **not** filter
   the target. The fix used in this pack: the category slicer on the
   dashboard page is built on **dim_target[category]** for the
   target visuals, and the revenue visuals use dim_product[category]
   with a `TREATAS` bridge inside the attainment measure is **not**
   needed at this size — instead the guide (docs/build_guide.md §5)
   has the dashboard use one category slicer on dim_product and a
   separate target card that reads the month total, with per-category
   attainment shown in the category table where both columns come
   from the same grain (the table in the workbook's Category Summary
   sheet does exactly this, and the Power BI category table visual
   does the same: category from dim_product, revenue from the
   measures, target from a `LOOKUPVALUE` on dim_target by category).

The honest version: at 5 categories and one month, a lookup is
clearer and less error-prone than a bridge table. If the client
later adds months and regions, the guide says to replace the lookup
with a proper bridge (month + category key on both sides) — the
section is marked in docs/build_guide.md §5.

## 5. Page layout (what the dashboard looks like)

One page, "November 2026 — Decision Dashboard", built exactly as
docs/build_guide.md §6 describes:

- **Top row — KPI cards:** Total Revenue, Gross Profit, Gross Margin
  %, Target Attainment % (with the variance underneath).
- **Left — Daily revenue:** clustered column chart, date on the axis,
  revenue as columns, a line for the running total. Best day
  (14 Nov, PKR 1,505,300) is visible at a glance.
- **Middle — Revenue by category:** horizontal bar chart, with the
  target as a second series so the gap is visible, not guessed.
- **Right — Channel mix:** donut, Walk-in 36.1% / WhatsApp 32.5% /
  Phone 31.4%.
- **Bottom — Top 5 products table:** product, category, lines,
  revenue, profit. Refrigerator 12 cu ft leads at PKR 5,355,000.
- **Slicers (top):** Category, Channel, Date range. One slicer each,
  single-direction, no cross-filter surprises.

## 6. Refresh

The model is a one-month snapshot. To refresh for December: drop the
new month's sales file into `data/raw/` (do NOT re-run
`src/generate_data.py` — it regenerates the SAMPLE data and would
overwrite the real file), then re-run `src/build.py`, then refresh
in Power BI (Home → Refresh). The
measures, the relationships and the page do not change — only the
rows do. The checks (`src/checks.py`) run before every refresh so a
bad file never reaches the dashboard.

## 7. Honest limits

- This is a **sample delivery on synthetic data**: Ravi Traders, the
  retailers, the products and the 619 sale lines are fictional. What
  is real is the model, the measures, the build guide and every
  number — all recomputed from the loaded data, never typed.
- Power BI Desktop is not installed on this build machine, so the
  `.pbix` itself is **not** in this repo: the model doc, the DAX
  file and the build guide are the deliverable, and the Excel twin
  (`outputs/dashboard_workbook_SAMPLE.xlsx`) is the working proof
  that the same measures compute to the same numbers. The guide
  (docs/build_guide.md §1) states this plainly and gives the exact
  20-minute build sequence.
- One month only: there is no year-over-year measure in this pack
  (there is no prior year in the data). The DAX file says so where a
  YoY measure would normally sit, instead of inventing one.
- Targets are monthly and by category only — no per-retailer or
  per-product targets exist in the data, so none are claimed.
