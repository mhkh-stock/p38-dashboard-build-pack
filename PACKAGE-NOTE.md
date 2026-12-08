# P38 — Package Note (Fiverr-ready)

**Gig title:** I will build your decision dashboard properly from your warehouse — Power BI model, DAX, Excel twin and sign-off

**What the client gets:** a dashboard built properly from their
warehouse, not pasted on top of a spreadsheet: a star schema (one
fact table, four dimensions, one target table) with the grain stated
and the arithmetic enforced (every amount qty × price, every cost
qty × cost, every profit amount − cost), a Power BI model document
(every table, every single-direction relationship, every measure
with its expected value), 18 DAX measures in paste order (revenue,
cost, profit, margin, units, orders, average order value, basket
size, active customers, revenue per customer, target, variance,
attainment, best day, previous day, daily change, revenue share,
target flag), a 20-minute step-by-step build guide (Get Data →
model → measures → page → publish, including the target lookup and
the honest limits), a live-formula Excel twin (Dashboard + Sales +
Category Summary + Daily + Sign-off, formulas recalculated in
LibreOffice with zero errors), a 2-page client-facing report PDF
(the month in six numbers, revenue vs target by category, top
products, channel mix, the 11.11 week, top retailers, what was
fixed row by row), two charts (daily revenue, revenue vs target by
category), a stakeholder sign-off sheet (six acceptance checks with
live-formula PASS/CHECK, signature lines, open-issues box), and
data-quality checks as code that re-prove the whole pack from the
raw files. Delivered as a GitHub repo they can re-run on their own
files.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — a fictional electronics & appliances
wholesaler in Lahore, 619 sale lines over 30 days (1–30 Nov 2026),
revenue PKR 21,735,500 against a PKR 21,550,000 target (100.9%
attainment). The skill and the method are real, the business is not.
The `.pbix` is built from the guide, not shipped as a file: Power BI
Desktop was not on the build machine, so no unverified `.pbix` is
included — the Excel twin proves the same measures compute to the
same numbers. One month only, so there is no year-over-year measure
(none is invented). The 2 duplicates, 1 wrong total and 1 unknown
product in the sample were set on purpose so the load rules could be
proven: both duplicates dropped (RT-0051, RT-0301), the wrong total
corrected (RT-0201: PKR 15,800 → 10,800), the unknown product
quarantined (RT-0451, PRD-99) — and the checks prove the fact table
holds exactly the 619 clean rows at PKR 21,735,500.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | The warehouse model: the star schema (fact + dimensions + targets), the loader with the load rules (duplicates / wrong totals / unknown products handled and logged), and the data dictionary — so the client can see their data modelled properly before any dashboard is built |
| Standard | $65 | 4 days | Everything in Basic + the full Power BI model document, all 18 DAX measures in paste order, the 20-minute build guide, the live-formula Excel twin (Dashboard + Sales + Category Summary + Daily + Sign-off), the two charts, the 2-page report PDF, and the data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + the stakeholder sign-off sheet walked through with the owner (six acceptance checks, signatures, open issues), a worked run on their own files with the report and workbook rebuilt from their data, and 1 revision round |

**What's NOT included:** the client's data itself (this service
builds the dashboard from the files they share — a sample month is
enough to start); a Power BI Pro licence or workspace (the client
publishes on their own account, or the publish step is a separate
engagement); a live data connection / scheduled refresh to their
live system (this service delivers the model and the guide — the
refresh wiring for their source is a separate pack); the pipeline
that feeds the warehouse (that is the companion service, P37 — this
pack is the dashboard half of the same story).

**Delivery time note:** counts from the day the client shares their
sales file, their catalogue, their customers and their targets (or
the workshop call that agrees the measures and the page), not from
order placement.

**Proof this service works:** this repo's SAMPLE — 619 clean sale
lines, revenue PKR 21,735,500, profit PKR 3,454,350 (15.9% margin),
target PKR 21,550,000 hit at 100.9%; Home Appliances PKR 13,893,500
(63.9%) led by Refrigerator 12 cu ft (PKR 5,355,000); best day 14 Nov
PKR 1,505,300, worst day 1 Nov PKR 244,800; every defect handled and
named row by row; a verified 2-page report PDF, a workbook whose
formulas were recalculated in LibreOffice with zero error values
(including the MAXIFS/MINIFS/AGGREGATE lookups), a sign-off sheet
reading PASS on all six checks, and a full verification suite
passing.
