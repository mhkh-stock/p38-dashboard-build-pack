# P38 — Build Guide: Ravi Traders decision dashboard in Power BI

**Client (SAMPLE):** Ravi Traders, Lahore — wholesale electronics &
appliances · **Period:** 1–30 Nov 2026 · **Build time:** ~20 minutes
once the files are ready · **Skill needed:** Power BI Desktop basics
(Get Data, Model view, writing a measure)

## 0. Read this first — what is and is not in the box

This pack ships the **model, the DAX and this guide** — not a
`.pbix` file. Power BI Desktop is not installed on the machine this
pack was built on, so no `.pbix` could be produced and verified
here. Shipping an unverified `.pbix` would be faking the delivery.
What *is* verified: the same warehouse model in SQLite, the same
measures computed in the Excel twin
(`outputs/dashboard_workbook_SAMPLE.xlsx`, formulas recalculated in
LibreOffice with zero errors), and every number in this guide
recomputed from the loaded data. Follow the steps below and you get
the same dashboard, with the same numbers — the sign-off sheet
(`outputs/signoff_SAMPLE.md`) is the checklist that proves it.

SAMPLE data throughout: Ravi Traders, the retailers, the products
and the 619 sale lines are fictional. The method, the model and
every number are real.

## 1. Get the data in (5 minutes)

1. Open Power BI Desktop → **Get Data → Text/CSV** → pick
   `data/raw/sales_SAMPLE.csv`. In the preview, check the row count:
   **622 rows** (619 clean + 2 duplicates + 1 unknown product — the
   loader drops those, Power BI must not silently keep them; see
   step 2).
2. Repeat for `data/raw/products_SAMPLE.csv` (16 rows),
   `data/raw/customers_SAMPLE.csv` (45 rows) and
   `data/raw/targets_SAMPLE.csv` (5 rows).
3. In Power Query, on the sales query only:
   - **Remove duplicates on sale_id** — keep the first. Two rows go
     (RT-0051, RT-0301). Expected row count after this step: 620.
   - **Merge with products on product_id, keep only matching rows**
     (inner join) — one row goes (RT-0451, product PRD-99, no
     catalogue row). Expected row count: **619**.
   - **Add a custom column** `line_amount_pkr =
     [qty] * [unit_price_pkr]` and replace the landed column with it
     — one row changes (RT-0201: PKR 15,800 → PKR 10,800).
   - **Add custom columns** `line_cost_pkr = [qty] *
     [unit_cost_pkr]` and `line_profit_pkr = [line_amount_pkr] -
     [line_cost_pkr]`.
   - Close & Apply. The fact table must now hold **619 rows** and
     **Total Revenue must read PKR 21,735,500** (check it in step 4 —
     if it does not, stop: the load is wrong, not the measures).
4. Rename the queries to the model names: `sales_SAMPLE` →
   `fact_sales`, `products_SAMPLE` → `dim_product`,
   `customers_SAMPLE` → `dim_customer`, `targets_SAMPLE` →
   `dim_target`. Build `dim_date` (one row per day, 1–30 Nov 2026)
   with **New Table → CALENDAR ( DATE ( 2026, 11, 1 ), DATE ( 2026,
   11, 30 ) )**, rename its `Date` column to `date_key` (the DAX
   measures use that name), mark `dim_date` as the date table
   (**Table tools → Mark as date table**, on `date_key`, so
   Previous Day Revenue works), then add `day_name`, `day`, `month`,
   `year` and `is_weekend` columns. In `fact_sales`, rename
   `customer_id` to `customer_key` and `sale_date` to `date_key`,
   and in `dim_customer` rename `customer_id` to `customer_key` —
   the DAX measures and relationships below use the schema names.
   Build `dim_channel` as a one-column table of the three channels
   (Enter Data, or a DAX table).

## 2. Build the model (3 minutes)

1. Go to **Model view**. Drag to create these relationships — all
   **one-to-many, single filter direction** (dimension → fact):
   - `dim_date[date_key]` → `fact_sales[date_key]`
   - `dim_product[product_id]` → `fact_sales[product_id]`
   - `dim_customer[customer_key]` → `fact_sales[customer_key]`
   - `dim_channel[channel]` → `fact_sales[channel]`
2. **Do NOT create a relationship for dim_target.** Targets are by
   month + category, not by sale — there is no key to join on. The
   `Target Revenue` measure reads dim_target directly (see
   powerbi/dax_measures.dax measure 11 and powerbi/model.md §4).
3. Check: no relationship line should be double-headed. If Power BI
   made one bidirectional, set it back to single — a bidirectional
   filter lets a product slicer filter the date table and silently
   changes the daily measures.

## 3. Paste the measures (5 minutes)

1. In **Model view**, select `fact_sales` → **New measure** → paste
   measures 1–10 from `powerbi/dax_measures.dax` **in order** (each
   one is numbered; 3 uses 1 and 2, 4 uses 3, 7 uses 1 and 6, 10
   uses 1 and 9 — pasting out of order gives "measure not found").
2. Select `dim_target` → **New measure** → paste 11–13.
3. Select `fact_sales` again → paste 14–18.
4. Set the formats: 1, 2, 3, 7, 10, 11, 12, 14, 15 as Currency (PKR,
   0 decimals); 4, 13, 16, 17 as Percentage (1 decimal); 5, 6, 8, 9
   as Whole number (8 with 1 decimal).
5. Sanity check against the table in powerbi/model.md §3 — all 14
   fixed measures must match exactly. If one does not, the load in
   step 1 is wrong, not the DAX.

## 4. Build the page (7 minutes)

One page: **"November 2026 — Decision Dashboard"**. Canvas 16:9.

1. **Top row — KPI cards** (4 cards, left to right): Total Revenue
   (PKR 21,735,500), Gross Profit (PKR 3,454,350), Gross Margin %
   (15.9%), Target Attainment % (100.9%, with Target Variance
   PKR 185,500 underneath as a second value).
2. **Left — Daily revenue:** clustered column chart. Axis:
   `dim_date[date_key]`; Values: Total Revenue. Add a line for the
   running total (Analytics pane → Trend line is not a running
   total; use a second measure or the built-in "running total" quick
   measure on Total Revenue). Best day 14 Nov (PKR 1,505,300) should
   stand out.
3. **Middle — Revenue by category:** horizontal bar chart. Y-axis:
   `dim_product[category]`; Values: Total Revenue. Add Target
   Revenue as a second series **via a table, not on the same axis**:
   build a small table visual next to the chart with Category,
   Total Revenue, Target Revenue (LOOKUPVALUE on dim_target by
   category — see §5), Target Attainment % per category. The bar
   chart shows the size; the table shows the judgement.
4. **Right — Channel mix:** donut. Legend: `dim_channel[channel]`;
   Values: Total Revenue. Expected: Walk-in 36.1%, WhatsApp 32.5%,
   Phone 31.4%.
5. **Bottom — Top 5 products table:** Product, Category, Lines
   (COUNTROWS of fact_sales in context), Total Revenue, Gross
   Profit. Sort by revenue descending. Refrigerator 12 cu ft leads
   at PKR 5,355,000.
6. **Slicers (top, above the KPI cards):** Category
   (`dim_product[category]`), Channel (`dim_channel[channel]`), Date
   range (`dim_date[date_key]`). Set each slicer to single-select
   off (multi-select on) and turn off "show items with no data".

## 5. The target lookup (the one subtle piece)

Per-category attainment needs the target for *that* category, and
dim_target has no relationship to the fact. In the category table
visual, add a measure (paste into `fact_sales`):

```
Category Target =
LOOKUPVALUE (
    dim_target[target_revenue_pkr],
    dim_target[category],
    SELECTEDVALUE ( dim_product[category] )
)
```

and a second one:

```
Category Attainment % =
DIVIDE ( [Total Revenue], [Category Target], 0 )
```

This is the honest small-scale solution: 5 categories, 1 month. It
is written in the model doc as a lookup on purpose, not hidden.
**When to replace it:** the moment the client adds a second month
or a region dimension, replace the lookup with a bridge table keyed
on (month, category) joined to both dim_target and a month-category
key in the fact — the lookup will silently return the wrong target
if two months share a category name. The check for this is in
`src/checks.py` (the "one month only" guard).

## 6. Publish & hand over

1. **File → Publish → to the client's workspace.** Share with the
   owner and the accountant only — the retailer names are in the
   model.
2. **Set a scheduled refresh** only after the client points the
   queries at their real files (the SAMPLE CSVs refresh to the same
   numbers every time — that is the point of the sample).
3. Walk the sign-off sheet (`outputs/signoff_SAMPLE.md`) with the
   owner: every KPI on it must match the dashboard exactly, or the
   dashboard does not ship. Both sign, the date is recorded, and the
   open-issues lines are filled in — an empty issues box with a
   known issue is a failed sign-off.

## 7. Refresh for December

Drop December's sales file into `data/raw/` — do NOT re-run
`src/generate_data.py`, it regenerates the SAMPLE data and would
overwrite the real file — then re-run `src/build.py`, then
`src/checks.py`. In Power BI: **Home →
Refresh**. The measures, the relationships and the page do not
change — only the rows do. Run the checks before every refresh so a
bad file never reaches the dashboard.
