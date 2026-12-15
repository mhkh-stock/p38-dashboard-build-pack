# P38 — Dashboard Build Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer distributors and wholesalers: build the
decision dashboard properly from a warehouse model, instead of pasting charts on top of a spreadsheet.

This document explains the whole project in order. It covers the problem, the data, the star schema, the load rules, the DAX
measures, the Excel twin, the outputs, the checks, and the limits. Every number in this document comes from the code or the data
in this repo. I checked each number before writing it.

One warning first, because it matters. Ravi Traders is not a real business. The retailers, the products, and the 619 clean sale
lines are synthetic SAMPLE data. I generated them in this repo with a fixed seed, 38. The files carry the `_SAMPLE` label for
that reason. The method is the real product here. The same star schema, load rules, measures, and sign-off discipline run on a
client's real files. The 2 duplicates, 1 wrong total, and 1 unknown product in the sample were set on purpose. They exist so the
load rules can be proven against them, row by row.

A second warning. There is no `.pbix` file in this repo. Power BI Desktop was not on the machine I built this on, so I could not
build or verify one. I ship the model document, the 18 DAX measures, and a step-by-step build guide instead. The Excel workbook
is the working proof that the same measures compute to the same numbers. I state this plainly wherever it matters below,
including where the guide and the DAX do not fully line up.

## 1. Overview

This project turns one month of wholesale sales into a decision dashboard with a warehouse underneath it.

The input is four files: sales lines, a product catalogue, a retailer pool, and monthly revenue targets per category. The
outputs are:

- A SQLite star schema: one fact table, `fact_sales`, four dimensions (product, customer, channel, date), and one target table,
  `dim_target`.
- A Power BI model document, `powerbi/model.md`. It states every table, every relationship, and all 18 measures with their
  SAMPLE values.
- The 18 DAX measures in `powerbi/dax_measures.dax`, in paste order.
- A build guide, `docs/build_guide.md` plus a PDF rendering. It builds the dashboard page in Power BI step by step.
- An Excel workbook with 5 sheets. The Dashboard KPIs are live formulas over the fact rows. It is the twin of the Power BI page.
- A 2-page PDF report for the owner.
- Two charts: daily revenue, and revenue vs target by category.
- A stakeholder sign-off sheet with six acceptance checks.
- A machine-readable JSON summary. The charts, workbook, and report all read it.

The sample covers 1–30 Nov 2026 for a fictional electronics and appliances wholesaler in Lahore. It holds 619 clean sale lines,
478 orders, and 45 retailers who all bought. Revenue is PKR 21,735,500 against a PKR 21,550,000 target.

Two design choices carry the whole pack. The first is warehouse first. The dashboard never reads the raw file. A loader cleans
the rows, enforces the grain, and recomputes every amount before any measure sees the data. The second is one definition per
measure. The same 18 measures are written once in DAX, mirrored as Excel formulas, and checked against the database. If the
three disagree, the build is wrong, not the reader.

The tools are plain on purpose:

- SQL on SQLite, through Python's built-in `sqlite3` module. No database server.
- Python 3.12 for generation, loading, charts, workbook, report, guide PDF, and checks. No pandas.
- DAX and a model document for Power BI. No `.pbix` is shipped, for the reason stated above.
- Excel formulas, including MAXIFS, MINIFS, and AGGREGATE, recalculated in LibreOffice so the values are proven, not assumed.

## 2. Business problem

The question is simple. A wholesaler asks it every month:

> "Did we hit the month, where did the money come from, and what
> needs a decision this week?"

The owner I had in mind runs the business from a spreadsheet. He does not want another chart pasted on top of it. He wants a
dashboard built properly from his warehouse. One fact table. Clean dimensions. Measures that mean the same thing on every page.
A target to judge the month against.

That question breaks into smaller ones. Each one has a measure or a visual behind it:

- Did we hit the target? Target Revenue, Target Variance, and Target Attainment % answer it for the month and per category.
- Where did the money come from? Revenue by category, by channel, by product, and by retailer answer it.
- What did we keep? Gross Profit and Gross Margin % answer it. A category can win on revenue and lose on margin. In this sample,
  one does exactly that.
- How big is a typical order? Orders, Avg Order Value, and Avg Basket Size answer it. Orders must count distinct orders, not
  lines, because one order can hold two lines.
- Which days carried the month? Best Day Revenue, Previous Day Revenue, Daily Change %, and the daily chart answer it.
- What needs a decision? The categories below target, named with their attainment, answer it. That list is the point of the
  pack.

There is also a trust problem. A dashboard the owner cannot check is a dashboard he will not use. So the pack ends with a
sign-off sheet. Six checks compare the dashboard against numbers recomputed from the loaded data. The owner and the accountant
sign only when every check reads PASS. A dashboard that fails a check does not ship.

## 3. What it delivers

For the SAMPLE month, November 2026, the pack delivers these verified headline numbers:

- Revenue PKR 21,735,500. Cost PKR 18,281,150. Gross profit PKR 3,454,350, a 15.9% margin.
- Target PKR 21,550,000. Attainment 100.9%. Variance PKR 185,500 above target. The month was hit, barely.
- 619 clean sale lines from 622 raw rows. 478 orders: 337 orders with 1 line and 141 orders with 2 lines. 2,400 units sold.
- Average order value PKR 45,472 (exactly PKR 45,471.76). Average basket size 5.0 units per order (exactly 5.02). Average sale
  line PKR 35,113.89.
- All 45 retailers in the pool bought. Revenue per retailer is PKR 483,011 for the month.
- Home Appliances is PKR 13,893,500, 63.9% of revenue, at the thinnest margin, 13.5%. Mobile Accessories keeps the most per
  rupee sold, 22.1%.
- Three of the five categories are below target: Personal Care at 84.8%, Computing at 92.7%, and Mobile Accessories at 97.0%.
  That is the decision list for the week.
- Best day 14 Nov, PKR 1,505,300 on 31 lines. Worst day 1 Nov, PKR 244,800 on 11 lines. Average day PKR 724,517.
- The 11.11 sale week, 9–13 Nov, did PKR 4,470,600 on 125 lines. That is 20.6% of the month in 5 days.
- A weekend day earns 1.28 times a weekday. There are 9 weekend days and 21 weekdays in the sample month.
- The load handled 4 planted defects: 2 duplicates dropped, 1 unknown product quarantined, 1 wrong total corrected. Each one is
  named in section 7 and in the report.

The deliverables a client keeps are the model document, the DAX file, the build guide, the workbook, the report, the charts, and
the sign-off sheet. The database file is not a deliverable. It rebuilds from the scripts, and `.gitignore` keeps it out of the
repo.

## 4. Data

All demo data is labelled SAMPLE. Nothing here is a real client's books. The business, the retailers, the products, and the sale
lines are synthetic. What is real is the shape of the data and every number computed from it.

`src/generate_data.py` generates the data with seed 38. Re-running it regenerates byte-identical files. I verified that in a
clean copy: all four CSVs and the manifest came back identical to the delivered ones. The generator also writes
`data/raw/data_manifest.json`, the generation contract with the planted-defect list.

The raw files are:

| File | Rows | Grain |
|---|---|---|
| `data/raw/sales_SAMPLE.csv` | 622 | one landed sale line |
| `data/raw/products_SAMPLE.csv` | 16 | one catalogue product |
| `data/raw/customers_SAMPLE.csv` | 45 | one retailer |
| `data/raw/targets_SAMPLE.csv` | 5 | one category target for Nov 2026 |
| `data/raw/data_manifest.json` | — | seed, counts, planted defects |

The sales file has 10 columns: `sale_id`, `sale_date`, `order_id`, `customer_id`, `product_id`, `channel`, `qty`,
`unit_price_pkr`, `unit_cost_pkr`, and `line_amount_pkr` as landed. Sale IDs run from RT-0001 to RT-0620, with two IDs repeated
at the end of the file. Dates run 2026-11-01 to 2026-11-30. Order IDs carry the date, for example `ORD-20261102-0001`. About 1
order in 3 is generated with 2 lines. In the clean data, 141 of 478 orders have 2 lines and the rest have 1. Quantity per line
runs from 1 to 12, with the range set per product.

The catalogue has 16 products in 5 categories: 5 Home Appliances, 3 Kitchen Appliances, 5 Mobile Accessories, 1 Personal Care,
and 2 Computing. Each product has one price and one cost for the whole month. There is no price history in this pack. The
refrigerator is the dearest item at PKR 85,000. The LED bulb pack is the cheapest at PKR 1,200.

The retailer pool has 45 retailers, CUST-001 to CUST-045. Each has a name, an area, the city Lahore, and a signup date in 2025.
Two retailers share the name "Ahmed Sheikh — Super Store", so customers must be counted by ID, never by name. The workbook and
the DAX both do that. Some area values, such as Sheikhupura, Kasur, and Gujranwala, are towns outside Lahore, yet the city
column says Lahore for every row. That is a sample-data inconsistency. No measure uses area or city, so no number is affected.

The targets file holds one row per category for month `2026-11`. The five targets sum to PKR 21,550,000. There are no
per-retailer or per-product targets, so none are claimed anywhere.

The generator builds in two patterns on purpose. Weekend days carry a higher weight than weekdays, and the 11.11 week, 9–13 Nov,
carries a 1.5 times weight on top. So the weekend and sale-week findings in section 11 are partly designed into the sample. They
prove the measures work. They do not prove anything about a real market.

Four defects are planted in the 622 raw rows:

| Defect | Rows | What the loader must do |
|---|---|---|
| Duplicate sale_id | RT-0051, RT-0301, repeated at file rows 621 and 622 | keep the first, drop the repeat |
| Wrong stated total | RT-0201, stated PKR 15,800, correct PKR 10,800 | recompute, keep, flag |
| Unknown product | RT-0451, product PRD-99, file row 451 | quarantine, never into the fact |

One detail matters for reading the manifest. The generator creates 620 normal rows, then turns one of them into the unknown
product in place, then appends the 2 duplicates. So the manifest field `clean_rows_expected` says 620, but the clean fact holds
619 rows. The generator docstring also says "620 clean sale lines". Both are wrong by one. The README, the loader, and the
checks all use the correct 619. I use 619 in this document.

## 5. Architecture / pipeline

The pipeline has six stages. Each stage is one script. Each script reads only what the stage before it wrote.

1. Generate. `src/generate_data.py` writes the four SAMPLE CSVs and the manifest into `data/raw/`. Standard library only. This
   stage exists for the sample. A client run replaces `data/raw/` with real files and skips it.
2. Load. `src/build.py` reads the CSVs, applies the load rules, builds the SQLite star schema in `data/processed/ravi.db`, and
   writes `outputs/dashboard_summary.json`. The summary is the single source of truth every later stage reads.
3. Chart. `src/build_charts.py` reads the summary JSON and renders the two PNG charts with matplotlib.
4. Workbook. `src/build_workbook.py` reads the summary and the database and builds the 5-sheet Excel twin with openpyxl.
5. Recalculate and report. `src/recalc.py` opens the workbook in LibreOffice headless, so every formula gets a calculated value,
   and saves the copy under `outputs/.recalc/`. `src/build_report.py` builds the 2-page PDF from the summary plus one fresh
   query for the top retailers. `src/build_guide.py` renders the build guide markdown as a PDF.
6. Check. `src/checks.py` re-proves the pack from the raw files. It re-implements the load rules from scratch in Python and
   compares the result with the database, the summary, the DAX file, and the recalculated workbook.

The Power BI side sits beside this pipeline, not inside it. Nothing in the pipeline opens Power BI. The model document and DAX
file describe the same star schema for a person to build in Power BI Desktop, following the guide. That split is honest but it
has a cost, covered in section 12: the DAX has never run in Power BI.

There is no scheduler and no live connection. A refresh means dropping in a new month's files and re-running the build, then
refreshing in Power BI. Section 10 gives the exact steps, and section 12 names the two places where the written refresh
instructions would destroy the new file if followed literally.

## 6. Database design

The schema is `data/schema.sql`. It creates 11 tables in three groups: raw landing, reference and load log, and the gold star
schema. The grain is stated at the top of the file and never changes: one row of `fact_sales` is one clean sale line — one
order, one product, one day, one channel.

### Raw landing and reference

`raw_sales` holds all 622 landed rows exactly as the CSV arrived, plus `file_row`, the 1-based row number in the file. The
stated `line_amount_pkr` is kept as landed, wrong total and all. An index on `sale_id` supports the duplicate rule. There is no
primary key, because duplicates must be allowed to land before they are judged.

`ref_product` (16 rows), `ref_customer` (45 rows), and `ref_target` (5 rows) hold the catalogue, the retailer pool, and the
targets as loaded. Products and customers are keyed by their business IDs. Targets are keyed by month plus category.

### Load log

`load_rejected` holds every refused row with its sale ID, file row, reason, detail, and product ID. In the sample it holds 3
rows: 2 with reason `duplicate` and 1 with reason `unknown_product`. The loader can also write `unknown_customer` and
`invalid_value`. The sample has neither, but the checks test the unknown-customer path on a variant input. The dashboard shows
the rejected count, never the rows.

`load_corrected` holds rows whose stated total was wrong. In the sample it holds 1 row: RT-0201, stated PKR 15,800, correct PKR
10,800. The row itself stays in the fact, flagged.

### Gold star schema

`fact_sales` holds 619 rows. Its columns are a surrogate `sale_key`, the unique `sale_id`, four foreign keys (`date_key`,
`product_key`, `customer_key`, `channel_key`), the `order_id`, and the measures: `qty`, `unit_price_pkr`, `unit_cost_pkr`,
`line_amount_pkr`, `line_cost_pkr`, `line_profit_pkr`, and the `total_corrected` flag. Four indexes support the dimension joins.
The loader turns on `PRAGMA foreign_keys`, so the declared relationships are enforced during the load. I also ran
`foreign_key_check` on the delivered database. It returns no rows.

The dimensions are small and clean:

- `dim_product`: 16 rows, surrogate key plus unique `product_id`, name, category, price, and cost.
- `dim_customer`: 45 rows, surrogate key plus unique `customer_id`, name, area, and city. The signup date is not carried into
  the dimension. No measure needs it.
- `dim_channel`: 3 rows — Phone order, Walk-in, and WhatsApp order, inserted in sorted order. Only channels present in kept
  sales get a row.
- `dim_date`: 30 rows, one per day present in kept sales, with day name, day, month, year, and an `is_weekend` flag. The key is
  the ISO date text. A day with no sales would get no row. In this sample every November day has sales, so the table is
  complete.
- `dim_target`: 5 rows, month plus category plus target amount. It has no foreign key to the fact, on purpose. Targets live by
  month and category, not by sale. Section 7 explains how attainment is computed despite that.

There are no CHECK constraints in the schema. Rules such as qty above zero live in the loader and the checks, not in the
database. That is a deliberate trade for a small pack, but it means the database alone does not protect itself from a bad manual
insert.

## 7. Transformation & analysis logic

### Load rules

`src/build.py` walks the raw sales in file order and applies four rules, in this order:

1. Duplicate. If the `sale_id` was already seen, the row goes to `load_rejected` with reason `duplicate`. First seen wins. In
   the sample, RT-0051 at file row 621 and RT-0301 at file row 622 are dropped this way. Matching is by file row when the fact
   is built, not by sale ID, so the original row is never dropped with its copy.
2. Unknown product. If the `product_id` has no catalogue row, the row is quarantined with reason `unknown_product`. RT-0451 with
   PRD-99 is quarantined this way. Its order, ORD-20261121-0347, still counts, because its other line, RT-0452, is clean.
3. Unknown customer and invalid values. A customer with no pool row is quarantined as `unknown_customer`. A row with a non-ISO
   date, qty at or below zero, a non-positive price, a negative cost or amount, an empty channel, or an empty sale ID is
   quarantined as `invalid_value`. The sample triggers neither rule.
4. Wrong total. The amount is always recomputed as qty times unit price. If the stated amount differs by more than half a paisa,
   the row is kept, flagged `total_corrected = 1`, and recorded in `load_corrected`. RT-0201 is corrected from PKR 15,800 to PKR
   10,800 this way.

Two properties follow. Every fact amount equals qty times price, every cost equals qty times cost, and every profit equals
amount minus cost. The checks prove all three on all 619 rows. And the arithmetic is exact in this sample, because prices and
costs are whole rupees.

One trust decision to know about. The loader takes price and cost from the sales row, not from the catalogue. The catalogue
supplies the product name and category. In the sample the two agree on every kept row — I checked — but if a client file carried
a different price on the sale line, the fact would use the sale-line price and nothing would flag the difference.

### Summary logic

After the load, `build.py` queries the star schema and writes the summary JSON: counts, headline, categories, top 5 products,
channels, daily rows, best and worst day, weekend and weekday revenue with their day counts, top retailer, the 11.11 week, and
the rejected and corrected lists. Category targets are summed over all months in the targets file. A category with a target but
no sales still appears, with zero revenue and 0% attainment. The 11.11 week is fixed in code as 2026-11-09 to 2026-11-13. It is
a sample-month concept, not a general one.

### The 18 DAX measures

`powerbi/dax_measures.dax` holds 18 measures in paste order. Base measures come first, so no measure references a later one. The
checks verify the count, the order, and the references.

Measures 1 to 14 have fixed SAMPLE values for the month: Total Revenue PKR 21,735,500; Total Cost PKR 18,281,150; Gross Profit
PKR 3,454,350; Gross Margin % 15.9%; Units Sold 2,400; Orders 478; Avg Order Value PKR 45,472; Avg Basket Size 5.0; Active
Customers 45; Revenue per Customer PKR 483,011; Target Revenue PKR 21,550,000; Target Variance PKR 185,500; Target Attainment %
100.9%; Best Day Revenue PKR 1,505,300.

The formulas are standard. Revenue, cost, and units are sums over the fact. Profit is revenue minus cost. Margin, average order
value, basket size, revenue per customer, and attainment use DIVIDE, so a zero denominator returns a set value instead of an
error. Orders is DISTINCTCOUNT on `order_id`. Active Customers is DISTINCTCOUNT on `customer_key`, so the two retailers who
share a name still count as two. Best Day Revenue is MAXX over the dates in the current filter context.

Measures 15 to 18 are context-dependent by design. Previous Day Revenue uses PREVIOUSDAY on `dim_date[date_key]`. Daily Change %
is the day-on-day change. Revenue Share % divides by revenue with the product filter removed, so it gives a category or product
share. It does not give a channel share: in a channel visual the channel filter stays in the denominator, so every channel would
read 100%. Margin vs Target Flag reads the month-level attainment and returns "On target" or "Below target". Despite its name
and comment, it is not a per-category flag. In a category visual, Target Revenue is not filtered by category, because
`dim_target` has no relationship to the fact. So category revenue would be judged against the whole month target, and every
category would read "Below target".

Per-category attainment is handled outside the 18 measures. The build guide section 5 adds two more measures in the category
table visual: Category Target, a LOOKUPVALUE on `dim_target` by category, and Category Attainment %, revenue divided by that
lookup. That is the honest small-scale pattern for 5 categories and 1 month. It also means the working dashboard needs 20
measures, not 18, and the extra two live only in the guide.

### Excel twin logic

The workbook mirrors the measures as formulas. Dashboard rows 5 to 22 hold 18 KPIs. Revenue, cost, and units are SUM over the
Sales sheet. Orders and Active Customers are distinct counts built from SUMPRODUCT and COUNTIF, over order ID and customer ID.
Target Revenue sums the Category Summary targets. Category Summary uses COUNTIF and SUMIF by category. Daily uses COUNTIF and
SUMIF by date. Best and worst day use MAXIFS and MINIFS. Average daily revenue uses AGGREGATE. The post-2007 functions carry the
`_xlfn.` prefix, because openpyxl writes formulas verbatim and LibreOffice shows `#NAME?` without it.

One formula range is wrong, and I will not hide it. The Daily sheet holds its header in row 3 and its 30 day rows in rows 4 to
33. The Dashboard best-day, worst-day, and average-daily formulas read `Daily!C2:C31`. That range misses the last two days, 29
and 30 Nov. In this sample the best and worst days fall inside the range, so those two KPIs still read correctly. The average
does not. The workbook shows Average Daily Revenue as PKR 738,800, the average of the first 28 days. The true average is PKR
724,517 over 30 days. The README headline uses the true value. The checks do not test the average-daily KPI, which is why the
error survived. Section 12 lists it again as a known defect. I have not fixed it in this documentation pass.

## 8. Outputs

Every output below exists in the repo and was rebuilt in my clean copy. Numbers in the outputs come from the summary JSON or the
database, with the exceptions noted.

- `outputs/dashboard_report_SAMPLE.pdf` — the owner report, 2 pages A4. Page 1: the business question, the headline, the month
  in six numbers, revenue vs target by category, top 5 products, and channel mix. Page 2: the 11.11 week and the weekend, top 3
  retailers, the model and what was fixed row by row, sign-off, and honest limits. Every number is read from the summary, except
  the top retailers, which come from a fresh database query. The text names Ravi Traders and November 2026 directly, so a client
  run needs those labels edited.
- `outputs/dashboard_workbook_SAMPLE.xlsx` — the Excel twin, 5 sheets. Dashboard: 18 live KPI formulas in rows 5 to 22. Sales:
  the 619 fact rows in rows 2 to 620, 14 columns, with a TOTAL row of SUM formulas in row 621. The fact rows themselves are
  values, not formulas. Category Summary: 5 category rows with COUNTIF and SUMIF formulas, target values, attainment and margin
  formulas, a TOTAL row, and a top-5 products block. Daily: 30 day rows with COUNTIF and SUMIF formulas and a TOTAL row.
  Sign-off: the six acceptance checks as live formulas printing PASS or CHECK, plus signature lines. All six read PASS after
  recalculation. The one wrong KPI is Average Daily Revenue, explained in section 7.
- `outputs/signoff_SAMPLE.md` — the sign-off sheet. Six checks with expected values, where to check each one, what was checked
  before sign-off, signature lines for owner, accountant, and builder, and an open-issues box. No script generates this file. It
  is written by hand for the sample, so a client run must rewrite it. The checks only confirm the six expected values appear in
  the text.
- `outputs/daily_revenue.png` — revenue per day, 1–30 Nov, best day highlighted and labelled. `outputs/category_revenue.png` —
  revenue by category with the target as an outline bar and the attainment labelled. Both titles name Ravi Traders, SAMPLE, and
  Nov 2026.
- `outputs/dashboard_summary.json` — the machine-readable headline numbers. Counts, headline, categories, top products,
  channels, daily rows, best and worst day, weekend split, top retailer, 11.11 week, rejected rows, and corrected rows.
- `powerbi/model.md` — the model document. Star schema, four single-direction relationships, the target-join explanation, all 18
  measures with SAMPLE values, page layout, refresh, and honest limits. Two statements in it need care. Its section 6 refresh
  steps say to re-run `generate_data.py`, which would overwrite a real December file with sample data. Its section 4 target-join
  text is tangled, though it lands on the same lookup the guide gives cleanly.
- `powerbi/dax_measures.dax` — the 18 measures in paste order, each with its SAMPLE value in the comment. No year-over-year
  measure, because there is no prior year in the data. None is invented.
- `docs/build_guide.md` and `docs/build_guide.pdf` — the Power BI build sequence: get data, model, measures, page, target
  lookup, publish, refresh. The PDF is 3 pages A4, rendered from the markdown by `src/build_guide.py`. The renderer is simple:
  it handles headings, bold, bullets, and inline code, but not code fences, so the two lookup measures print with stray
  backticks. The guide also has the model mismatch described in section 12.
- `data/processed/ravi.db` — the built database. It is present in my working copy but not committed. `.gitignore` excludes
  `*.db`, and it rebuilds from the scripts.
- `outputs/.recalc/dashboard_workbook_SAMPLE.xlsx` — the LibreOffice recalculated copy the checks read. Local verification only,
  also gitignored.

## 9. Data-quality checks

`src/checks.py` is the verification suite. It runs 260 checks and exits non-zero if any fail. I ran it twice: once on the
delivered files, and once in a clean copy after rebuilding everything from the raw CSVs. Both runs passed 260 of 260.

The checks fall in eight groups:

- A. Data, 11 checks. Raw row counts: 622 sales, 16 products, 45 customers, 5 targets. Manifest counts match. Exactly 2
  duplicate sale IDs, exactly 1 unknown product, exactly 1 wrong total, and the wrong total is RT-0201. All dates inside
  November 2026. Only the 3 known channels.
- B. Load, 24 checks. The load rules are re-implemented from scratch in Python. The recompute keeps 619 rows, rejects 3, and
  corrects 1. The fact sale IDs, rejected set, and corrected set match the database exactly. No null keys, every qty above zero,
  every amount equals qty times price, every cost equals qty times cost, every profit equals amount minus cost. No orphan
  product, customer, date, or channel keys. Dimension row counts 16, 45, 3, 30, and 5. Exactly 1 corrected flag, on RT-0201. Raw
  landing holds all 622 rows.
- C. Summary, 108 checks. The summary JSON agrees with fresh queries of the star schema: revenue, cost, profit, units, margin,
  orders, average order value, active customers, target, attainment, variance, all 5 categories, all 30 daily rows, best and
  worst day, all 3 channels, top 5 products, and the 11.11 week.
- D. DAX, 29 checks. The DAX file holds exactly 18 measures, in the documented build order, each present, none referencing a
  later measure. DIVIDE is used. No YoY measure exists. The model document states the revenue, cost, profit, and target figures,
  2,400 units, and 478 orders. These are text checks. They prove the file is complete and ordered. They do not prove the DAX
  calculates in Power BI, because Power BI never ran here.
- E. Workbook, 61 checks. The recalculated copy exists and has zero error cells. Eleven Dashboard KPIs match the summary
  exactly, plus margin, attainment, average order value, and the best-day date. All 5 category rows and all 30 daily rows match.
  The Sign-off sheet reads PASS on all six checks. The workbook has the 5 expected sheets, and Sales holds 619 data rows. Note
  what is not checked: Average Daily Revenue, Avg Basket Size, and Revenue per Customer. The average-daily range error in
  section 7 sits in that gap.
- F. Outputs, 15 checks. Report PDF exists and is 2 pages. Guide PDF exists and is at least 2 pages; it is 3. Both charts exist
  and are non-empty. Workbook exists. The sign-off sheet states the six expected values. No `.db` file sits in `outputs/`. The
  summary JSON has all top-level sections.
- G. Guards, 5 checks. One month only, 2026-11-01 to 2026-11-30, so no YoY claim is possible. SAMPLE labels present in the
  README and the model doc. The README states the business question. The LICENSE is present.
- H. Variant input, 7 checks. The whole project is copied to a temp folder. An unknown-customer row, a December row, and a
  target-only category are added. The build must survive, quarantine the unknown customer, show the target-only category, and
  follow the period into December. An empty sales file must fail with a clear message. The README below-target count and the
  weekend ratio are also checked against the summary.

The suite has limits I should state. Many checks pin the sample counts and rupees, so a real client file would fail them by
design. The suite needs the database, the workbook, the recalculated copy, and both PDFs to already exist. On a fresh clone it
fails until the build has run. It also needs LibreOffice for the recalc step and `pdfinfo` for page counts. Neither is in
`requirements.txt`. The independent load recompute in group B covers duplicates, unknown products, and wrong totals, but not the
unknown-customer or invalid-value rules. Group H covers the unknown customer once.

## 10. How to run / reproduce

From a fresh clone, five steps rebuild and verify the whole pack. You need Python 3.12, LibreOffice for step 4, and `pdfinfo`
for the checks in step 5.

1. Install the pinned packages: `pip install -r requirements.txt`. That is openpyxl 3.1.2, reportlab 5.0.1, matplotlib 3.8.4,
   and numpy 1.26.4. The loader and checks need only the standard library plus openpyxl. Reportlab and matplotlib build the PDFs
   and charts.
2. Generate the SAMPLE data: `python3 src/generate_data.py`. This writes the four CSVs and the manifest into `data/raw/`. Skip
   this step for a client run. It overwrites whatever is in `data/raw/` with sample data.
3. Build the warehouse: `python3 src/build.py`. This writes `data/processed/ravi.db` and `outputs/dashboard_summary.json`.
   Expect 622 raw rows, 619 fact rows, 3 rejected, 1 corrected, revenue PKR 21,735,500, attainment 100.9%.
4. Build the outputs: `python3 src/build_charts.py && python3 src/build_workbook.py && python3 src/recalc.py && python3
   src/build_report.py && python3 src/build_guide.py`. If LibreOffice is missing, `recalc.py` exits non-zero and the chain stops
   before the report. Install LibreOffice, or run the report and guide scripts separately and accept that the checks will fail
   on the missing recalc copy.
5. Verify: `python3 src/checks.py`. Expect 260 checks, 0 failed, and ALL CHECKS PASSED.

To reuse the pack for a real client, replace the four files in `data/raw/` with their sales, catalogue, customers, and targets,
then re-run steps 3 to 5. Do not re-run step 2. The loader, summary, charts, workbook, and report rebuild from the new rows.
Three things do not rebuild themselves: the sign-off sheet, which is hand-written; the SAMPLE labels and November text inside
the workbook, charts, and report; and the checks, which pin the sample numbers and will fail on client data until they are
updated. The model document, DAX file, and build guide stay with the client as the kept model. The `.pbix` is then built from
the guide in Power BI Desktop, on a machine that has it.

## 11. Results

All results are SAMPLE, Ravi Traders, 1–30 Nov 2026. I recomputed them independently from the raw CSVs, outside the build
scripts, and they match the summary, the database, and the workbook, except the one workbook KPI named in section 7.

The month in one line: revenue PKR 21,735,500 against a PKR 21,550,000 target. Attainment 100.9%, variance PKR 185,500 above.
Gross profit PKR 3,454,350 at 15.9% margin. 619 sale lines, 478 orders, 2,400 units, 45 active retailers.

Revenue vs target by category:

| Category | Lines | Units | Revenue (PKR) | Target (PKR) | Attainment | Margin |
|---|---|---|---|---|---|---|
| Home Appliances | 191 | 456 | 13,893,500 | 13,500,000 | 102.9% | 13.5% |
| Mobile Accessories | 209 | 1,174 | 3,490,600 | 3,600,000 | 97.0% | 22.1% |
| Kitchen Appliances | 104 | 425 | 2,409,200 | 2,300,000 | 104.7% | 16.7% |
| Computing | 77 | 200 | 1,391,200 | 1,500,000 | 92.7% | 20.4% |
| Personal Care | 38 | 145 | 551,000 | 650,000 | 84.8% | 21.1% |
| Total | 619 | 2,400 | 21,735,500 | 21,550,000 | 100.9% | 15.9% |

Home Appliances is 63.9% of revenue and the thinnest margin. The five Home Appliances products are also the top 5 products, so
the top-5 total equals the whole category: PKR 13,893,500. Refrigerator 12 cu ft leads at PKR 5,355,000 on 43 lines and 63
units. That is 24.6% of the month from one product. LED TV 32 inch follows at PKR 2,813,000, then Washing Machine 10kg at PKR
2,184,000, Ceiling Fan 56 inch at PKR 1,802,000, and Air Cooler 70L at PKR 1,739,500.

Mobile Accessories has the most lines, 209, and the most units, 1,174, but only 16.1% of revenue. It keeps the best margin,
22.1%. Personal Care is one product, Hair Dryer 2200W, and the furthest below target at 84.8%. The decision list is Personal
Care, Computing, and Mobile Accessories. Either those targets were wrong, or those ranges need attention. The dashboard cannot
tell which. That judgement belongs to the owner.

Channel mix is even. Walk-in: 220 lines, PKR 7,851,500, 36.1%. WhatsApp order: 215 lines, PKR 7,060,000, 32.5%. Phone order: 184
lines, PKR 6,824,000, 31.4%. No channel dominates. Each deserves the same order discipline as the counter.

The daily pattern carries the designed weights, so read it as a measure test, not a market finding. Best day 14 Nov, a Saturday,
PKR 1,505,300. Second best 22 Nov, PKR 1,336,800. Worst day 1 Nov, PKR 244,800. Weekend revenue is PKR 7,681,400 over 9 days,
PKR 853,489 per day. Weekday revenue is PKR 14,054,100 over 21 days, PKR 669,243 per day. The ratio is 1.28. The 11.11 week,
9–13 Nov, did PKR 4,470,600 on 125 lines, 20.6% of the month in 5 days.

The top retailer is Shahid Chaudhry — Electronics Shop, Raiwind: 27 lines, PKR 887,900, 4.1% of the month. The top 3 retailers
together are 11.2% of revenue. No single retailer is a concentration risk.

What was fixed, row by row: RT-0051 and RT-0301 were duplicates, dropped first-seen-wins. RT-0201 stated PKR 15,800 and was
recomputed to PKR 10,800. RT-0451 named PRD-99, which has no catalogue row, and was quarantined. 622 raw rows arrived. 619
reached the dashboard. The gap is exactly those 3 rejected rows.

## 12. Limitations & honest notes

I list the limits plainly. A client should read this section before paying for anything.

- The data is synthetic SAMPLE data. Ravi Traders, the retailers, the products, and the sale lines are fictional. The weekend
  and 11.11 patterns are designed into the generator. The findings prove the method. They describe no real business.
- There is no `.pbix`, and the DAX has never run in Power BI. Power BI Desktop was not on the build machine. The checks verify
  the DAX file as text: 18 measures, right order, no forward references. They cannot verify that Power BI accepts every formula
  or returns the SAMPLE values. The Excel twin proves the same arithmetic in Excel formulas. It does not prove the DAX.
- The guide and the DAX describe two slightly different models. The DAX is written against the SQLite star schema, with columns
  such as `fact_sales[customer_key]` and `dim_date[date_key]`. The guide builds the model from the raw CSVs, where the fact
  carries `customer_id` and `sale_date`, and CALENDAR creates a column named Date, not `date_key`. The guide never renames those
  columns. Followed literally, some measures would not find their columns. The fix is small — rename the columns to the schema
  names, or import the built tables — but it is not in the guide. Previous Day Revenue also needs `dim_date` to work as a proper
  date table in Power BI. The guide does not say to mark it as one.
- Two DAX measures do less than their names promise. Revenue Share % only gives product and category shares, not channel shares.
  Margin vs Target Flag reads month attainment, so it cannot flag a single category. Per-category attainment needs the two extra
  lookup measures in guide section 5, which are not in the DAX file. Section 7 explains both.
- The workbook Average Daily Revenue KPI is wrong. It reads PKR 738,800 instead of PKR 724,517, because its formula range misses
  29 and 30 Nov. The best-day and worst-day formulas use the same short range. They read correctly in this sample only because
  the best and worst days fall earlier in the month. On another month they could silently miss the true best or worst day. The
  checks do not test these three KPIs against the full month. This is a real defect in a delivered file. I found it while
  writing this document and left the code untouched, as documentation work should. It needs a fix before any client use.
- The refresh instructions in `powerbi/model.md` section 6 and `docs/build_guide.md` section 7 say to re-run
  `src/generate_data.py` for December. That script overwrites `data/raw/` with sample data. Followed literally, it would destroy
  the client's December file. The README reuse steps are correct: replace the files, re-run the build only. Section 10 of this
  document follows the README.
- The manifest says `clean_rows_expected` is 620. The clean fact holds 619. The generator docstring repeats the wrong 620. The
  README, loader, summary, and checks all use 619.
- Labels do not follow the data. Ravi Traders, SAMPLE, November 2026, the 619 line count, and the 11.11 week are written
  directly into the workbook, charts, report, model doc, DAX comments, guide, and sign-off sheet. Numbers rebuild from new rows.
  Labels do not. The sign-off sheet has no generator at all.
- The loader trusts the sales file for price and cost, and only takes name and category from the catalogue. A sale-line price
  that disagrees with the catalogue passes silently. Malformed numbers are worse: the raw landing insert converts qty and money
  fields before validation, so a blank or decimal qty crashes the build instead of landing in `load_rejected`. Duplicate product
  or customer IDs also crash on the reference-table keys before the friendly duplicate check runs. A sale ID first seen on a
  quarantined row blocks a later clean row with the same ID, which is then dropped as a duplicate.
- Dimensions only hold what the kept sales show. A day with no sales gets no `dim_date` row, so daily averages and previous-day
  logic would skip it. A channel with no kept sales gets no row. Category targets are summed over every month in the file, so a
  two-month targets file would judge one month of revenue against two months of target. The target lookup in the guide has the
  same one-month limit, and the guide says so.
- The checks pin the sample. Counts, rupees, dates, and the best day are written into `src/checks.py`. That is right for proving
  this sample and wrong for a client file, which would fail until the checks are updated. The checks also need LibreOffice and
  `pdfinfo`, which are not in `requirements.txt`, and they fail on a fresh clone until the build has run.
- Smaller notes. The schema has no CHECK constraints. The workbook fact rows, category targets, and daily dates are values, so
  adding rows by hand does not update the Dashboard ranges, which are fixed at build time. Category Summary counts top products
  by product name, so two products sharing a name would merge. The guide PDF prints the lookup measures with stray backticks.
  The recalc script docstring mentions a database from another project and its temp profile is named for P37. Neither affects
  the output. The sample city column says Lahore for retailers in Sheikhupura, Kasur, and Gujranwala.

What the pack does not do at all: no live data connection, no scheduled refresh, no Power BI workspace or licence, no returns,
discounts, tax, stock, or payments. Gross profit here is revenue minus product cost only. It is not net profit. One month only,
so no year-over-year, no trend, and no forecast. None is invented.

## 13. File structure

Every file in the repo, one line each. The database and the recalc copy are built locally and gitignored, so they are marked as
such.

```text
p38-dashboard-build-pack/
├── README.md                        project overview and headline numbers
├── DOCUMENTATION.md                 this document
├── PACKAGE-NOTE.md                  service package, tiers, and honest note
├── LICENSE                          all rights reserved, Muhammad Hashir
├── requirements.txt                 pinned Python packages
├── .gitignore                       keeps .db, recalc copy, caches out
├── data/
│   ├── README.md                    data dictionary and planted defects
│   ├── schema.sql                   star schema, grain, load-log tables
│   ├── raw/
│   │   ├── sales_SAMPLE.csv         622 landed sale lines
│   │   ├── products_SAMPLE.csv      16 catalogue products
│   │   ├── customers_SAMPLE.csv     45 retailers
│   │   ├── targets_SAMPLE.csv       5 category targets, Nov 2026
│   │   └── data_manifest.json       seed, counts, planted defects
│   └── processed/
│       └── ravi.db                  built star schema (not committed)
├── docs/
│   ├── build_guide.md               Power BI build sequence
│   └── build_guide.pdf              the guide rendered as PDF, 3 pages
├── powerbi/
│   ├── model.md                     model, relationships, 18 measures
│   └── dax_measures.dax             the 18 DAX measures in paste order
├── outputs/
│   ├── dashboard_report_SAMPLE.pdf  2-page owner report
│   ├── dashboard_workbook_SAMPLE.xlsx  5-sheet Excel twin, live KPIs
│   ├── signoff_SAMPLE.md            six acceptance checks, signatures
│   ├── dashboard_summary.json       machine-readable headline numbers
│   ├── daily_revenue.png            revenue per day chart
│   ├── category_revenue.png         revenue vs target by category chart
│   └── .recalc/                     LibreOffice copy (not committed)
└── src/
    ├── generate_data.py             SAMPLE data generator, seed 38
    ├── build.py                     loader, star schema, summary JSON
    ├── build_charts.py              the two charts
    ├── build_workbook.py            the Excel twin
    ├── build_report.py              the 2-page report PDF
    ├── build_guide.py               guide markdown to PDF
    ├── recalc.py                    LibreOffice formula recalculation
    └── checks.py                    260-check verification suite
```

I built this pack to answer one month honestly: did we hit it, where did the money come from, and what needs a decision. The
sample month was hit by PKR 185,500. Three categories were not. That list, with the model and the checks behind it, is the
deliverable.
