# P38 — Dashboard Build Pack: a warehouse model → a decision dashboard

**Client (SAMPLE):** Ravi Traders, Lahore — wholesale distributor of
electronics & appliances to 45 retailers · **Period:** 1–30 Nov 2026
· **Status: SAMPLE delivery on synthetic data**
**Tools:** Power BI (model + DAX) · SQL (SQLite star schema) · Excel
(live formulas, MAXIFS/MINIFS/AGGREGATE) · Python (loader + checks)
**Deliverable:** `outputs/dashboard_report_SAMPLE.pdf` (2 pages) +
`outputs/dashboard_workbook_SAMPLE.xlsx` + `outputs/signoff_SAMPLE.md`
+ `powerbi/model.md` + `powerbi/dax_measures.dax` +
`docs/build_guide.md` (+ PDF) + `outputs/daily_revenue.png` +
`outputs/category_revenue.png` — a dashboard built properly from a
warehouse, not pasted on top of a spreadsheet

> ⚠️ **What this is and is not.** Ravi Traders, the retailers, the
> products and the 619 sale lines are synthetic SAMPLE data,
> generated in this repo with a fixed seed — not a real distributor's
> books. What is real is the method: the same star schema, the same
> 18 DAX measures, the same target-vs-actual logic, the same load
> rules and the same sign-off discipline a real client delivery
> uses — and every number in the pack is recomputed from the loaded
> data, never typed. The 2 duplicates, 1 wrong total and 1 unknown
> product in the sample were set on purpose so the load rules could
> be proven against them — the checks prove each one was handled
> exactly as the run log says. The `.pbix` itself is built from
> `docs/build_guide.md`: Power BI Desktop was not on this build
> machine, so no unverified `.pbix` is shipped — the Excel twin
> proves the same measures compute to the same numbers.

## Business question it answers

> "Did we hit the month, where did the money come from, and what
> needs a decision this week?"

A wholesaler whose owner runs the business from a spreadsheet does
not want another chart pasted on top of it. He wants a dashboard
built properly from his warehouse: one fact table, clean dimensions,
measures that mean the same thing on every page, and a target to
judge the month against. This delivery answers it with a star schema
(619 clean sale lines), 18 DAX measures, a category target table,
and a stakeholder sign-off sheet that only passes when the dashboard
agrees with the warehouse to the rupee.

## Key findings (SAMPLE — Ravi Traders, Nov 2026)

- **The month was hit — barely: revenue PKR 21,735,500 against a
  PKR 21,550,000 target (100.9%, PKR 185,500 above).** Gross profit
  PKR 3,454,350 at a 15.9% margin, on 478 orders from all 45
  retailers (average order PKR 45,472).
- **Home Appliances is 63.9% of revenue — and the thinnest margin
  (13.5%).** Refrigerator 12 cu ft alone is PKR 5,355,000, a quarter
  of the month. Mobile Accessories keeps the most per rupee sold
  (22.1% margin) while Personal Care is the only category below
  target (84.8%) — that is the decision for this week.
- **No channel dominates, and the weekend is worth staffing:**
  Walk-in 36.1%, WhatsApp 32.5%, Phone 31.4%; a weekend day earns
  1.5× a weekday. The 11.11 sale week (9–13 Nov) did 20.6% of the
  month in 5 days; best day 14 Nov (PKR 1,505,300), worst day 1 Nov
  (PKR 244,800).

## The method (plainly stated)

**Warehouse first:** `src/build.py` loads the raw SAMPLE CSVs into
the star schema in `data/schema.sql` — fact_sales (one row per clean
sale line) + dim_product (16) + dim_customer (45) + dim_channel (3)
+ dim_date (30 days) + dim_target (5 category targets). The loader
enforces the grain and the arithmetic: every amount is qty × price,
every cost qty × cost, every profit amount − cost.

**Load rules, proven:** 622 raw rows arrived; 619 reached the
dashboard. 2 duplicates dropped first-seen-wins (RT-0051, RT-0301),
1 unknown product quarantined (RT-0451, PRD-99, no catalogue row),
1 total corrected (RT-0201: stated PKR 15,800 → recomputed
PKR 10,800). The rejected rows sit in `load_rejected` with their
reasons — the dashboard shows the count, never the rows.

**Model, then measures, then visuals:** `powerbi/model.md` documents
every table, every relationship (all single-direction, one-to-many)
and all 18 measures with their SAMPLE values; `powerbi/dax_measures.dax`
is the paste-in order (base measures first). The one subtle piece —
targets live by month + category, not by sale — is handled with a
documented lookup, not a hidden bridge (model.md §4, guide §5).

**Excel twin:** the workbook's Dashboard KPIs are live formulas over
the Sales, Category Summary and Daily sheets, recalculated in
LibreOffice with zero error values — the same numbers the DAX
measures must show. The Sign-off sheet runs six acceptance checks as
live formulas and prints PASS or CHECK.

**Sign-off before ship:** `outputs/signoff_SAMPLE.md` — six checks,
signature lines for the owner, the accountant and the builder, and
an open-issues box. A dashboard that fails a check does not ship.

## What is inside

| File | What it does |
|---|---|
| `outputs/dashboard_report_SAMPLE.pdf` | The deliverable: 2-page report — the month in six numbers, revenue vs target by category, top products, channel mix, the 11.11 week, top retailers, what was fixed |
| `outputs/dashboard_workbook_SAMPLE.xlsx` | The deliverable: Excel twin — Dashboard (live KPIs) + Sales (619 fact rows) + Category Summary + Daily + Sign-off |
| `outputs/signoff_SAMPLE.md` | The deliverable: stakeholder sign-off sheet — six acceptance checks, signatures, open issues |
| `outputs/daily_revenue.png` | Revenue per day, 1–30 Nov, best day highlighted |
| `outputs/category_revenue.png` | Revenue vs target by category, with attainment |
| `outputs/dashboard_summary.json` | Machine-readable headline numbers — every other file reads it |
| `powerbi/model.md` | The model: star schema, relationships, all 18 measures with SAMPLE values, page layout, refresh, honest limits |
| `powerbi/dax_measures.dax` | The 18 DAX measures, in paste order, with comments |
| `docs/build_guide.md` + `docs/build_guide.pdf` | The 20-minute Power BI build sequence: Get Data → model → measures → page → publish |
| `data/raw/sales_SAMPLE.csv` (622 rows) | The raw SAMPLE sales file (619 clean + 2 duplicates + 1 unknown product) |
| `data/raw/products_SAMPLE.csv` (16 rows) | The catalogue |
| `data/raw/customers_SAMPLE.csv` (45 rows) | The retailer pool |
| `data/raw/targets_SAMPLE.csv` (5 rows) | Monthly revenue targets per category |
| `data/raw/data_manifest.json` | The generation contract + planted-defect list |
| `data/processed/ravi.db` | The built star schema (NOT committed; rebuilds from the scripts) |
| `data/schema.sql` | The star schema — tables, grain statement, load rules |
| `data/README.md` | Data dictionary |
| `src/generate_data.py` | Generates the SAMPLE data (seed 38, deterministic) |
| `src/build.py` | Loads the CSVs into the star schema + summary JSON |
| `src/build_charts.py` | The 2 charts |
| `src/build_workbook.py` | Builds the workbook: 5 sheets, live formulas incl. _xlfn. MAXIFS/MINIFS/AGGREGATE |
| `src/recalc.py` | Recalculates the workbook in LibreOffice (headless) |
| `src/build_report.py` | Builds the 2-page report PDF |
| `src/build_guide.py` | Renders docs/build_guide.md as a PDF |
| `src/checks.py` | Verification suite — 200+ checks, all passing (incl. LibreOffice recalc) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4` (Python 3.12) |

## Headline numbers (SAMPLE — Ravi Traders, 1–30 Nov 2026)

- **Revenue PKR 21,735,500 · profit PKR 3,454,350 (15.9% margin) ·
  619 sale lines · 478 orders · 45 retailers · target PKR 21,550,000
  (100.9% attainment, PKR 185,500 above)**
- **Top category Home Appliances PKR 13,893,500 (63.9%)** — led by
  Refrigerator 12 cu ft (PKR 5,355,000)
- **Best day 14 Nov PKR 1,505,300 · worst day 1 Nov PKR 244,800 ·
  average day PKR 724,517**
- **2 duplicates dropped · 1 total corrected · 1 row quarantined**
  — every one named in the report, row by row

## Revenue vs target by category (gold)

| Category | Sale lines | Revenue (PKR) | Target (PKR) | Attainment | Margin |
|---|---|---|---|---|---|
| Home Appliances | 191 | 13,893,500 | 13,500,000 | 102.9% | 13.5% |
| Mobile Accessories | 209 | 3,490,600 | 3,600,000 | 97.0% | 22.1% |
| Kitchen Appliances | 104 | 2,409,200 | 2,300,000 | 104.7% | 16.7% |
| Computing | 77 | 1,391,200 | 1,500,000 | 92.7% | 20.4% |
| Personal Care | 38 | 551,000 | 650,000 | 84.8% | 21.1% |
| **Total** | **619** | **21,735,500** | **21,550,000** | **100.9%** | **15.9%** |

## Channel mix (gold)

| Channel | Sale lines | Revenue (PKR) | Share |
|---|---|---|---|
| Walk-in | 220 | 7,851,500 | 36.1% |
| WhatsApp order | 215 | 7,060,000 | 32.5% |
| Phone order | 184 | 6,824,000 | 31.4% |
| **Total** | **619** | **21,735,500** | **100%** |

## What was fixed — row by row

| Sale | Problem | What the loader did |
|---|---|---|
| RT-0051 | Duplicate | First seen in the file; the repeat at the end was dropped |
| RT-0301 | Duplicate | First seen in the file; the repeat at the end was dropped |
| RT-0201 | Wrong total | Stated PKR 15,800, recomputed PKR 10,800 (qty × price) |
| RT-0451 | Unknown product | PRD-99 has no catalogue row — quarantined, never reached the fact |

## The 18 DAX measures

Total Revenue · Total Cost · Gross Profit · Gross Margin % · Units
Sold · Orders · Avg Order Value · Avg Basket Size · Active Customers
· Revenue per Customer · Target Revenue · Target Variance · Target
Attainment % · Best Day Revenue · Previous Day Revenue · Daily
Change % · Revenue Share % · Margin vs Target Flag — in
`powerbi/dax_measures.dax`, in paste order, each with its SAMPLE
value in the comment. One month only: there is no year-over-year
measure, because there is no prior year in the data — none is
invented.

## Same logic, three ways — and they must agree

The headline numbers exist in three forms: the summary JSON, the SQL
database, and the workbook's formulas (and a fourth, the DAX, once
the `.pbix` is built from the guide). `src/checks.py` recomputes all
of them from the raw files independently — re-implementing the load
rules from scratch in Python and comparing the result with the
database, row by row — including an independent recompute of the
revenue (PKR 21,735,500), a check that every fact amount equals
qty × price, and a check that the DAX file holds all 18 measures in
build order with no measure referencing a later one. The workbook's
formulas were also recalculated in LibreOffice: every KPI matches
the recompute exactly, including the `_xlfn.`-prefixed
MAXIFS/MINIFS/AGGREGATE lookups, with zero error values, and the
Sign-off sheet reads PASS on all six checks.

## Reproduce it (2 minutes)

```bash
pip install -r requirements.txt
python3 src/generate_data.py   # SAMPLE data -> data/raw/
python3 src/build.py           # CSVs -> star schema + summary JSON
python3 src/build_charts.py    # 2 charts -> outputs/
python3 src/build_workbook.py  # outputs/dashboard_workbook_SAMPLE.xlsx
python3 src/recalc.py          # LibreOffice recalc -> outputs/.recalc/
python3 src/build_report.py    # outputs/dashboard_report_SAMPLE.pdf (2 pages)
python3 src/build_guide.py     # docs/build_guide.pdf
python3 src/checks.py          # verification suite — expect all passing
```

To reuse it for a real client: replace `data/raw/` with their sales
file, their catalogue, their customers and their targets, then re-run
steps 2–8. The loader, the workbook and the PDF rebuild themselves
from the new rows, and `powerbi/model.md` + `dax_measures.dax` +
`docs/build_guide.md` stay with the client as the kept, runnable
model. The `.db` file is never committed; it rebuilds from the
scripts. To refresh for December: drop the new month's file in,
re-run the build, then Home → Refresh in Power BI — the measures,
the relationships and the page do not change, only the rows do.
