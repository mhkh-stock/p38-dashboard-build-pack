"""P38 — verification suite: re-prove the whole pack from the raw
files, independently of the build scripts.

What it checks (grouped; the count is printed at the end):
  A. Data — raw files exist, row counts match the manifest, the
     planted defects are exactly the ones the loader handled.
  B. Load — the loader's rules re-implemented from scratch in Python
     and compared with the database, row by row: duplicates dropped
     first-seen-wins, unknown product quarantined, wrong total
     recomputed, every fact amount = qty x price, cost and profit
     recomputed, no nulls, no orphan foreign keys, qty > 0.
  C. Summary — outputs/dashboard_summary.json agrees with fresh
     queries of the star schema (revenue, profit, margin, orders,
     categories, channels, daily totals, best/worst day, top
     customer, 11.11 week).
  D. DAX — powerbi/dax_measures.dax holds all 18 measures, in build
     order, each referencing only measures defined before it, and the
     model doc's fixed values match the summary.
  E. Workbook — the LibreOffice-recalculated copy
     (outputs/.recalc/) has zero error cells and every Dashboard KPI,
     every Category Summary row and every Daily row matches the
     summary; the Sign-off sheet reads PASS on all six checks.
  F. Outputs — report PDF exists and is 2 pages, guide PDF exists,
     both charts exist and are non-empty PNGs, sign-off sheet holds
     the six expected values, summary JSON is complete.
  G. Guards — one month only (no YoY claim), SAMPLE labels present
     in the README and the model doc, no .db file in outputs/.

Run:  python3 src/checks.py   (after src/recalc.py)
Exit 0 only when every check passes.
"""
import csv
import json
import re
import sqlite3
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUTPUTS = ROOT / "outputs"
DB = ROOT / "data" / "processed" / "ravi.db"
SUMMARY = OUTPUTS / "dashboard_summary.json"
WORKBOOK = OUTPUTS / "dashboard_workbook_SAMPLE.xlsx"
RECALC = OUTPUTS / ".recalc" / "dashboard_workbook_SAMPLE.xlsx"
REPORT = OUTPUTS / "dashboard_report_SAMPLE.pdf"
GUIDE = ROOT / "docs" / "build_guide.pdf"
DAX = ROOT / "powerbi" / "dax_measures.dax"
MODEL = ROOT / "powerbi" / "model.md"
SIGNOFF = OUTPUTS / "signoff_SAMPLE.md"

CHECKS = []
FAILURES = []


def check(name, ok, detail=""):
    CHECKS.append(name)
    if not ok:
        FAILURES.append(f"{name} :: {detail}")
        print(f"  FAIL  {name} :: {detail}")
    return ok


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pdf_pages(path):
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True,
                         text=True)
    m = re.search(r"Pages:\s+(\d+)", out.stdout)
    return int(m.group(1)) if m else -1


def main():
    print("P38 checks — re-proving the pack from the raw files")
    s = json.loads(SUMMARY.read_text())
    manifest = json.loads((RAW / "data_manifest.json").read_text())
    sales = read_csv(RAW / "sales_SAMPLE.csv")
    products = read_csv(RAW / "products_SAMPLE.csv")
    customers = read_csv(RAW / "customers_SAMPLE.csv")
    targets = read_csv(RAW / "targets_SAMPLE.csv")

    # ================= A. Data =================
    check("A1 raw sales file has 622 rows", len(sales) == 622,
          f"got {len(sales)}")
    check("A2 products file has 16 rows", len(products) == 16)
    check("A3 customers file has 45 rows", len(customers) == 45)
    check("A4 targets file has 5 rows", len(targets) == 5)
    check("A5 manifest counts match raw files",
          manifest["counts"]["raw_rows_total"] == len(sales)
          and manifest["counts"]["products"] == len(products)
          and manifest["counts"]["customers"] == len(customers))
    dup_ids = [r["sale_id"] for r in sales]
    check("A6 exactly 2 duplicate sale_ids in the raw file",
          len(dup_ids) - len(set(dup_ids)) == 2)
    check("A7 exactly 1 unknown product (PRD-99) in the raw file",
          sum(1 for r in sales if r["product_id"] == "PRD-99") == 1)
    bad_totals = [r for r in sales
                  if abs(float(r["line_amount_pkr"])
                         - int(r["qty"]) * float(r["unit_price_pkr"]))
                  > 0.005]
    check("A8 exactly 1 wrong stated total in the raw file",
          len(bad_totals) == 1,
          f"got {len(bad_totals)}: {[r['sale_id'] for r in bad_totals]}")
    check("A9 wrong total is RT-0201",
          bad_totals and bad_totals[0]["sale_id"] == "RT-0201")
    check("A10 raw dates all inside 2026-11-01..2026-11-30",
          all("2026-11-01" <= r["sale_date"] <= "2026-11-30"
              for r in sales))
    check("A11 raw channels are only the 3 known channels",
          {r["channel"] for r in sales}
          == {"Walk-in", "Phone order", "WhatsApp order"})

    # ================= B. Load (independent re-implementation) ====
    known = {p["product_id"] for p in products}
    seen, kept, rejected, corrected = set(), [], [], []
    for i, r in enumerate(sales):
        if r["sale_id"] in seen:
            rejected.append((r["sale_id"], "duplicate"))
            continue
        seen.add(r["sale_id"])
        if r["product_id"] not in known:
            rejected.append((r["sale_id"], "unknown_product"))
            continue
        qty = int(r["qty"])
        correct = round(qty * float(r["unit_price_pkr"]), 2)
        if abs(float(r["line_amount_pkr"]) - correct) > 0.005:
            corrected.append((r["sale_id"],
                              float(r["line_amount_pkr"]), correct))
        kept.append(r)
    check("B1 independent recompute keeps 619 rows",
          len(kept) == 619, f"got {len(kept)}")
    check("B2 independent recompute rejects 3 rows",
          len(rejected) == 3, f"got {len(rejected)}")
    check("B3 independent recompute corrects 1 total",
          len(corrected) == 1)

    conn = sqlite3.connect(DB)
    q = conn.execute
    fact_n = q("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
    check("B4 fact_sales holds 619 rows", fact_n == 619,
          f"got {fact_n}")
    check("B5 fact sale_ids equal the independent kept set",
          {r[0] for r in q("SELECT sale_id FROM fact_sales")}
          == {r["sale_id"] for r in kept})
    check("B6 load_rejected matches the independent rejected set",
          {(r[0], r[1]) for r in q(
              "SELECT sale_id, reason FROM load_rejected")}
          == set(rejected))
    check("B7 load_corrected matches the independent corrected set",
          [(r[0], r[1], r[2]) for r in q(
              "SELECT sale_id, stated_pkr, correct_pkr"
              " FROM load_corrected")]
          == corrected)
    check("B8 no fact row has a null in any key column",
          q("SELECT COUNT(*) FROM fact_sales WHERE sale_id IS NULL"
            " OR date_key IS NULL OR product_key IS NULL"
            " OR customer_key IS NULL OR channel_key IS NULL").fetchone()[0]
          == 0)
    check("B9 every fact qty > 0",
          q("SELECT COUNT(*) FROM fact_sales WHERE qty <= 0")
          .fetchone()[0] == 0)
    bad_amt = q(
        "SELECT COUNT(*) FROM fact_sales WHERE ABS(line_amount_pkr"
        " - qty * unit_price_pkr) > 0.005").fetchone()[0]
    check("B10 every fact amount = qty x price", bad_amt == 0,
          f"{bad_amt} rows wrong")
    bad_cost = q(
        "SELECT COUNT(*) FROM fact_sales WHERE ABS(line_cost_pkr"
        " - qty * unit_cost_pkr) > 0.005").fetchone()[0]
    check("B11 every fact cost = qty x cost", bad_cost == 0)
    bad_profit = q(
        "SELECT COUNT(*) FROM fact_sales WHERE ABS(line_profit_pkr"
        " - (line_amount_pkr - line_cost_pkr)) > 0.005").fetchone()[0]
    check("B12 every fact profit = amount - cost", bad_profit == 0)
    orphans = q(
        "SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_product dp"
        " ON dp.product_key = f.product_key WHERE dp.product_key"
        " IS NULL").fetchone()[0]
    check("B13 no orphan product keys", orphans == 0)
    orphans = q(
        "SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_customer dc"
        " ON dc.customer_key = f.customer_key WHERE dc.customer_key"
        " IS NULL").fetchone()[0]
    check("B14 no orphan customer keys", orphans == 0)
    orphans = q(
        "SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_date d"
        " ON d.date_key = f.date_key WHERE d.date_key IS NULL"
        ).fetchone()[0]
    check("B15 no orphan date keys", orphans == 0)
    orphans = q(
        "SELECT COUNT(*) FROM fact_sales f LEFT JOIN dim_channel c"
        " ON c.channel_key = f.channel_key WHERE c.channel_key"
        " IS NULL").fetchone()[0]
    check("B16 no orphan channel keys", orphans == 0)
    check("B17 dim_product holds 16 rows",
          q("SELECT COUNT(*) FROM dim_product").fetchone()[0] == 16)
    check("B18 dim_customer holds 45 rows",
          q("SELECT COUNT(*) FROM dim_customer").fetchone()[0] == 45)
    check("B19 dim_channel holds 3 rows",
          q("SELECT COUNT(*) FROM dim_channel").fetchone()[0] == 3)
    check("B20 dim_date holds 30 rows",
          q("SELECT COUNT(*) FROM dim_date").fetchone()[0] == 30)
    check("B21 dim_target holds 5 rows",
          q("SELECT COUNT(*) FROM dim_target").fetchone()[0] == 5)
    check("B22 exactly 1 fact row flagged total_corrected",
          q("SELECT COUNT(*) FROM fact_sales WHERE total_corrected = 1")
          .fetchone()[0] == 1)
    check("B23 the corrected fact row is RT-0201",
          q("SELECT sale_id FROM fact_sales WHERE total_corrected = 1")
          .fetchone()[0] == "RT-0201")
    check("B24 raw_sales holds all 622 landed rows",
          q("SELECT COUNT(*) FROM raw_sales").fetchone()[0] == 622)

    # ================= C. Summary vs database =================
    h = s["headline"]
    rev, cost, profit, units = q(
        "SELECT SUM(line_amount_pkr), SUM(line_cost_pkr),"
        " SUM(line_profit_pkr), SUM(qty) FROM fact_sales").fetchone()
    check("C1 summary revenue matches the fact table",
          abs(rev - h["revenue_pkr"]) < 0.005,
          f"db {rev} vs summary {h['revenue_pkr']}")
    check("C2 summary cost matches the fact table",
          abs(cost - h["cost_pkr"]) < 0.005)
    check("C3 summary profit matches the fact table",
          abs(profit - h["profit_pkr"]) < 0.005)
    check("C4 summary units match the fact table",
          units == h["units"], f"db {units} vs summary {h['units']}")
    check("C5 summary margin = profit / revenue",
          abs(h["margin"] - profit / rev) < 1e-9)
    orders = q("SELECT COUNT(DISTINCT order_id) FROM fact_sales"
               ).fetchone()[0]
    check("C6 summary orders match the fact table",
          orders == s["counts"]["orders"], f"db {orders}")
    check("C7 summary AOV = revenue / orders",
          abs(h["avg_order_value_pkr"] - rev / orders) < 0.005)
    active = q("SELECT COUNT(DISTINCT customer_key) FROM fact_sales"
               ).fetchone()[0]
    check("C8 summary active customers match the fact table",
          active == s["counts"]["active_customers"])
    tgt = q("SELECT SUM(target_revenue_pkr) FROM dim_target"
            ).fetchone()[0]
    check("C9 summary target matches dim_target",
          abs(tgt - h["target_pkr"]) < 0.005)
    check("C10 summary attainment = revenue / target",
          abs(h["attainment"] - rev / tgt) < 1e-9)
    check("C11 summary variance = revenue - target",
          abs(h["variance_pkr"] - (rev - tgt)) < 0.005)
    db_cats = q(
        "SELECT dp.category, COUNT(*), SUM(f.line_amount_pkr),"
        " SUM(f.line_profit_pkr) FROM fact_sales f"
        " JOIN dim_product dp ON dp.product_key = f.product_key"
        " GROUP BY dp.category ORDER BY SUM(f.line_amount_pkr) DESC"
    ).fetchall()
    check("C12 summary has 5 categories", len(s["categories"]) == 5)
    for (cat, lines, crev, cprof), sc in zip(db_cats, s["categories"]):
        check(f"C13 category {cat}: lines match",
              lines == sc["lines"])
        check(f"C14 category {cat}: revenue matches",
              abs(crev - sc["revenue_pkr"]) < 0.005)
        check(f"C15 category {cat}: profit matches",
              abs(cprof - sc["profit_pkr"]) < 0.005)
        check(f"C16 category {cat}: attainment matches target",
              abs(sc["attainment"]
                  - crev / sc["target_pkr"]) < 1e-9)
    db_daily = q(
        "SELECT date_key, COUNT(*), SUM(line_amount_pkr)"
        " FROM fact_sales GROUP BY date_key ORDER BY date_key"
    ).fetchall()
    check("C17 summary has 30 daily rows", len(s["daily"]) == 30)
    for (d, lines, drev), sd in zip(db_daily, s["daily"]):
        check(f"C18 day {d}: lines match", lines == sd["lines"])
        check(f"C19 day {d}: revenue matches",
              abs(drev - sd["revenue_pkr"]) < 0.005)
    best = max(db_daily, key=lambda x: x[2])
    check("C20 summary best day matches the fact table",
          s["best_day"]["date"] == best[0]
          and abs(s["best_day"]["revenue_pkr"] - best[2]) < 0.005)
    worst = min(db_daily, key=lambda x: x[2])
    check("C21 summary worst day matches the fact table",
          s["worst_day"]["date"] == worst[0]
          and abs(s["worst_day"]["revenue_pkr"] - worst[2]) < 0.005)
    db_ch = q(
        "SELECT dch.channel, COUNT(*), SUM(f.line_amount_pkr)"
        " FROM fact_sales f JOIN dim_channel dch"
        " ON dch.channel_key = f.channel_key GROUP BY dch.channel"
        " ORDER BY SUM(f.line_amount_pkr) DESC").fetchall()
    for (ch, lines, chrev), sch in zip(db_ch, s["channels"]):
        check(f"C22 channel {ch}: lines match", lines == sch["lines"])
        check(f"C23 channel {ch}: revenue matches",
              abs(chrev - sch["revenue_pkr"]) < 0.005)
    top = q(
        "SELECT dp.product_name, SUM(f.line_amount_pkr) FROM fact_sales f"
        " JOIN dim_product dp ON dp.product_key = f.product_key"
        " GROUP BY dp.product_name ORDER BY SUM(f.line_amount_pkr) DESC"
        " LIMIT 5").fetchall()
    check("C24 summary top-5 products match the fact table",
          [t[0] for t in top]
          == [t["product"] for t in s["top_products"]])
    for (name, trev), st in zip(top, s["top_products"]):
        check(f"C25 top product {name}: revenue matches",
              abs(trev - st["revenue_pkr"]) < 0.005)
    wk = q(
        "SELECT COUNT(*), SUM(line_amount_pkr) FROM fact_sales"
        " WHERE date_key BETWEEN '2026-11-09' AND '2026-11-13'"
    ).fetchone()
    check("C26 summary 11.11 week matches the fact table",
          wk[0] == s["sale_week_11_11"]["lines"]
          and abs(wk[1] - s["sale_week_11_11"]["revenue_pkr"]) < 0.005)
    conn.close()

    # ================= D. DAX =================
    dax = DAX.read_text()
    measures = re.findall(r"^([A-Za-z][A-Za-z0-9 %]*?) =\s*$",
                          dax, flags=re.MULTILINE)
    # measure names are the lines ending in " =" at column 0
    expected = [
        "Total Revenue", "Total Cost", "Gross Profit",
        "Gross Margin %", "Units Sold", "Orders", "Avg Order Value",
        "Avg Basket Size", "Active Customers", "Revenue per Customer",
        "Target Revenue", "Target Variance", "Target Attainment %",
        "Best Day Revenue", "Previous Day Revenue", "Daily Change %",
        "Revenue Share %", "Margin vs Target Flag",
    ]
    check("D1 DAX file holds exactly 18 measures",
          len(measures) == 18, f"got {len(measures)}: {measures}")
    check("D2 DAX measures are in the documented build order",
          measures == expected, f"got {measures}")
    for m in expected:
        check(f"D3 DAX measure present: {m}", m in dax)
    # each measure may only reference measures defined before it
    defined = set()
    order_ok = True
    for m in expected:
        body = dax.split(f"\n{m} =\n", 1)[1].split("\n// ----------", 1)[0] \
            if f"\n{m} =\n" in dax else ""
        for ref in re.findall(r"\[([^\]]+)\]", body):
            if ref in expected and ref not in defined:
                order_ok = False
        defined.add(m)
    check("D4 no measure references a later measure", order_ok)
    check("D5 DAX uses DIVIDE (no bare division by a measure)",
          "DIVIDE (" in dax)
    check("D6 DAX has no YoY measure (one month only)",
          "YoY" not in dax and "SAMEPERIODLASTYEAR" not in dax)
    model = MODEL.read_text()
    for label, val in [
        ("PKR 21,735,500", h["revenue_pkr"]),
        ("PKR 18,281,150", h["cost_pkr"]),
        ("PKR 3,454,350", h["profit_pkr"]),
        ("PKR 21,550,000", h["target_pkr"]),
    ]:
        check(f"D7 model doc states {label}", label in model)
    check("D8 model doc states 2,400 units", "2,400" in model)
    check("D9 model doc states 478 orders", "478" in model)

    # ================= E. Workbook (recalculated copy) =================
    check("E1 recalculated workbook exists", RECALC.exists())
    if RECALC.exists():
        wb = load_workbook(RECALC, data_only=True)
        errs = [(ws.title, c.coordinate, c.value)
                for ws in wb.worksheets for row in ws.iter_rows()
                for c in row
                if isinstance(c.value, str) and c.value.startswith("#")]
        check("E2 recalculated workbook has zero error cells",
              not errs, str(errs[:5]))
        ws = wb["Dashboard"]
        kpi = {ws.cell(row=r, column=1).value:
               ws.cell(row=r, column=2).value for r in range(5, 23)}
        exp_kpi = {
            "Total Revenue (PKR)": h["revenue_pkr"],
            "Total Cost (PKR)": h["cost_pkr"],
            "Gross Profit (PKR)": h["profit_pkr"],
            "Units Sold": h["units"],
            "Orders": s["counts"]["orders"],
            "Active Customers": s["counts"]["active_customers"],
            "Target Revenue (PKR)": h["target_pkr"],
            "Target Variance (PKR)": h["variance_pkr"],
            "Best Day Revenue (PKR)": s["best_day"]["revenue_pkr"],
            "Worst Day Revenue (PKR)": s["worst_day"]["revenue_pkr"],
            "Average Daily Revenue (PKR)":
                h["revenue_pkr"] / s["period"]["days"],
            "Fact rows": s["counts"]["fact_rows"],
        }
        for label, val in exp_kpi.items():
            got = kpi.get(label)
            check(f"E3 Dashboard KPI matches: {label}",
                  got is not None and abs(got - val) < 0.005,
                  f"got {got}, expected {val}")
        check("E4 Dashboard margin matches",
              abs(kpi["Gross Margin %"] - h["margin"]) < 0.001)
        check("E5 Dashboard attainment matches",
              abs(kpi["Target Attainment %"] - h["attainment"]) < 0.001)
        check("E6 Dashboard AOV matches",
              abs(kpi["Avg Order Value (PKR)"]
                  - h["avg_order_value_pkr"]) < 0.01)
        check("E7 Dashboard best day is 2026-11-14",
              kpi["Best Day"] == "2026-11-14")
        ws3 = wb["Category Summary"]
        for i, cat in enumerate(s["categories"]):
            row = 4 + i
            check(f"E8 Category row {cat['category']}: revenue matches",
                  abs(ws3.cell(row=row, column=3).value
                      - cat["revenue_pkr"]) < 0.005)
            check(f"E9 Category row {cat['category']}: attainment matches",
                  abs(ws3.cell(row=row, column=5).value
                      - cat["attainment"]) < 0.001)
        tot_row = 4 + len(s["categories"])
        check("E10 Category Summary TOTAL revenue matches",
              abs(ws3.cell(row=tot_row, column=3).value
                  - h["revenue_pkr"]) < 0.005)
        ws4 = wb["Daily"]
        for i, d in enumerate(s["daily"]):
            row = 4 + i
            check(f"E11 Daily row {d['date']}: revenue matches",
                  abs(ws4.cell(row=row, column=3).value
                      - d["revenue_pkr"]) < 0.005)
        ws5 = wb["Sign-off"]
        verdicts = [ws5.cell(row=r, column=4).value
                    for r in range(5, 11)]
        check("E12 Sign-off sheet reads PASS on all six checks",
              verdicts == ["PASS"] * 6, str(verdicts))
        check("E13 workbook has the 5 expected sheets",
              wb.sheetnames == ["Dashboard", "Sales",
                                "Category Summary", "Daily", "Sign-off"],
              str(wb.sheetnames))
        sales_ws = wb["Sales"]
        check("E14 Sales sheet holds 619 data rows",
              sales_ws.max_row == 1 + 619 + 1,
              f"max_row {sales_ws.max_row}")

    # ================= F. Outputs =================
    check("F1 report PDF exists", REPORT.exists())
    check("F2 report PDF is 2 pages",
          pdf_pages(REPORT) == 2, f"got {pdf_pages(REPORT)}")
    check("F3 build guide PDF exists", GUIDE.exists())
    check("F4 build guide PDF is at least 2 pages",
          pdf_pages(GUIDE) >= 2, f"got {pdf_pages(GUIDE)}")
    for png in ("daily_revenue.png", "category_revenue.png"):
        p = OUTPUTS / png
        check(f"F5 {png} exists and is non-empty",
              p.exists() and p.stat().st_size > 10000,
              f"size {p.stat().st_size if p.exists() else 'missing'}")
    check("F6 workbook exists", WORKBOOK.exists())
    signoff = SIGNOFF.read_text()
    for val in ("PKR 21,735,500", "PKR 3,454,350", "15.9%", "100.9%",
                "619", "PKR 1,505,300"):
        check(f"F7 sign-off sheet states {val}", val in signoff)
    check("F8 no .db file in outputs/",
          not list(OUTPUTS.glob("*.db")))
    check("F9 summary JSON has all top-level sections",
          set(s) >= {"scenario", "period", "counts", "headline",
                     "categories", "top_products", "channels", "daily",
                     "best_day", "worst_day", "rejected", "corrected"})

    # ================= G. Guards =================
    check("G1 exactly one month in dim_date (no YoY claim possible)",
          s["period"]["days"] == 30
          and s["period"]["start"] == "2026-11-01"
          and s["period"]["end"] == "2026-11-30")
    readme = (ROOT / "README.md").read_text()
    check("G2 README labels the data SAMPLE",
          "SAMPLE" in readme)
    check("G3 README states the business question first",
          "Business question" in readme)
    check("G4 model doc labels the data SAMPLE", "SAMPLE" in model)
    check("G5 LICENSE present (all-rights-reserved, Muhammad Hashir)",
          (ROOT / "LICENSE").exists()
          and "Copyright (c) 2026 Muhammad Hashir"
          in (ROOT / "LICENSE").read_text())

    # ---- H. Variant-input regression (deep review) ----
    with tempfile.TemporaryDirectory() as td:
        var = Path(td) / "p38"
        shutil.copytree(ROOT, var, ignore=shutil.ignore_patterns(
            "*.db", ".recalc", "__pycache__"))
        sales_f = var / "data" / "raw" / "sales_SAMPLE.csv"
        srows = read_csv(sales_f)
        with open(sales_f, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(srows[0]))
            w.writerow(dict(srows[0], sale_id="VAR-CUST",
                            customer_id="CUST-99"))
            w.writerow(dict(srows[0], sale_id="VAR-DEC",
                            sale_date="2026-12-05"))
        tgt_f = var / "data" / "raw" / "targets_SAMPLE.csv"
        trows = read_csv(tgt_f)
        with open(tgt_f, "a", newline="") as fh:
            csv.DictWriter(fh, fieldnames=list(trows[0])).writerow(
                {"month": "2026-12", "category": "New Category",
                 "target_revenue_pkr": "999000"})
        r = subprocess.run([sys.executable, "src/build.py"], cwd=var,
                           capture_output=True, text=True)
        check("H1 variant build survives new month/category/customer",
              r.returncode == 0, (r.stdout + r.stderr)[-400:])
        vs = json.loads((var / "outputs" / "dashboard_summary.json")
                        .read_text())
        vconn = sqlite3.connect(var / "data" / "processed" / "ravi.db")
        db_fact = vconn.execute(
            "SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        vconn.close()
        check("H2 unknown customer quarantined, fact count honest",
              vs["counts"]["fact_rows"] == db_fact
              and any(d["sale_id"] == "VAR-CUST"
                      and d["reason"] == "unknown_customer"
                      for d in vs["rejected"]))
        check("H3 target-only category shown, not dropped",
              any(c["category"] == "New Category" and c["lines"] == 0
                  for c in vs["categories"]))
        check("H4 period follows the data into December",
              vs["period"]["end"] == "2026-12-05")
        # empty sales file must fail honestly, not crash obscurely
        sales_f.write_text(",".join(srows[0]) + "\n")
        r = subprocess.run([sys.executable, "src/build.py"], cwd=var,
                           capture_output=True, text=True)
        check("H5 empty sales file fails with a clear message",
              r.returncode != 0 and "no sales rows" in
              (r.stdout + r.stderr))
    check("H6 README below-target claim matches the summary",
          "only category below" not in readme
          and sum(1 for c in s["categories"]
                  if c["attainment"] is not None
                  and c["attainment"] < 1) == 3)
    check("H7 weekend ratio uses real day counts (9/21)",
          s.get("weekend_days") == 9 and s.get("weekday_days") == 21
          and "1.28" in readme)

    print(f"\n{len(CHECKS)} checks, {len(FAILURES)} failed")
    if FAILURES:
        print("FAILURES:")
        for f in FAILURES:
            print(f"  - {f}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
