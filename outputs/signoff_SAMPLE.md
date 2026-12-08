# Stakeholder Sign-off — Ravi Traders Decision Dashboard (SAMPLE)

**Pack:** P38 — Dashboard Build Pack · **Client (SAMPLE):** Ravi Traders,
Lahore — wholesale electronics & appliances · **Period:** 1–30 Nov 2026
· **Built by:** Hashir — Data Analyst

This sheet is the acceptance test for the dashboard. The owner and
the accountant check each line against the dashboard itself (Power BI
page, or the Excel twin's Dashboard sheet) and sign only when every
check reads PASS. A dashboard that fails a check does not ship — it
goes back for a fix, and the issue is written in the open-issues box
below.

SAMPLE data throughout: Ravi Traders, the retailers, the products and
the 619 sale lines are fictional. The checks below compare the
dashboard against numbers recomputed from the loaded data — the
method and every figure are real.

## Acceptance checks (SAMPLE values — recomputed, never typed)

| # | Check | Expected | Where to check it |
|---|---|---|---|
| 1 | Total Revenue | PKR 21,735,500 | KPI card / Dashboard!B5 |
| 2 | Gross Profit | PKR 3,454,350 | KPI card / Dashboard!B7 |
| 3 | Gross Margin % | 15.9% | KPI card / Dashboard!B8 |
| 4 | Target Attainment % | 100.9% | KPI card / Dashboard!B17 |
| 5 | Fact rows | 619 | Dashboard!B22 |
| 6 | Best Day Revenue | PKR 1,505,300 (14 Nov 2026) | Dashboard!B18 |

The workbook's Sign-off sheet runs the same six checks as live
formulas and prints PASS or CHECK for each — that sheet is the
working copy of this one. `src/checks.py` re-proves all six from the
raw files, so a workbook that disagrees with this sheet is a build
error, not a judgement call.

## What was checked before sign-off

- **Model:** star schema — fact_sales (619 clean sale lines) +
  dim_product (16) + dim_customer (45) + dim_channel (3) + dim_date
  (30) + dim_target (5 category targets). Grain: one row = one clean
  sale line. Full model document: `powerbi/model.md`.
- **Measures:** 18 DAX measures in `powerbi/dax_measures.dax` — the
  14 fixed ones match the table in `powerbi/model.md` §3 exactly;
  the 4 context-dependent ones (Previous Day Revenue, Daily Change
  %, Revenue Share %, Margin vs Target Flag) change with the slicer
  by design.
- **Load:** 622 raw rows arrived; 619 reached the dashboard. 2
  duplicates dropped (RT-0051, RT-0301 — first-seen wins), 1 unknown
  product quarantined (RT-0451, PRD-99), 1 total corrected (RT-0201:
  stated PKR 15,800 → recomputed PKR 10,800). Each one is recorded
  in `load_rejected` / `load_corrected` in the database.
- **Build guide:** `docs/build_guide.md` (+ PDF) builds the same
  dashboard in Power BI in ~20 minutes, step by step, including the
  target lookup in §5 and the honest limits in §0.
- **Workbook:** the Excel twin's formulas were recalculated in
  LibreOffice with zero error values, including the `_xlfn.` MAXIFS /
  MINIFS / AGGREGATE lookups.

## Sign-off

| Role | Name | Signature | Date |
|---|---|---|---|
| Business owner (Ravi Traders) | | | |
| Accountant / finance | | | |
| Built by (Hashir — Data Analyst) | | | |

## Open issues

_Write them here. An empty box with a known issue is a failed
sign-off._

- (none recorded at build time — the build checks pass; add issues
  found in the live review here, with the fix and the re-check date)
