"""P38 — live-formula Excel twin of the Power BI dashboard.

The workbook is the working proof that the dashboard's measures
compute to the same numbers: every KPI on the Dashboard sheet is a
formula over the Sales, Category Summary and Daily sheets — nothing is
hand-typed. Post-2007 functions (MAXIFS / MINIFS / AGGREGATE) are
written with the `_xlfn.` prefix: openpyxl stores formulas verbatim,
and without the prefix LibreOffice shows #NAME? for them (verified
2026-11-08, P12 workbook lesson). The recalc copy from src/recalc.py
is what src/checks.py verifies.

Sheets: Dashboard (live KPIs) + Sales (the 619 fact rows, including
order_id so Orders is a true distinct count) + Category Summary
(revenue vs target by category, live formulas) + Daily (revenue by
day, live formulas) + Sign-off (stakeholder sign-off sheet).

Usage:  python3 src/build_workbook.py   (after src/build.py)
Output: outputs/dashboard_workbook_SAMPLE.xlsx
"""
import json
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
DB = ROOT / "data" / "processed" / "ravi.db"
SUMMARY = OUTPUTS / "dashboard_summary.json"
WORKBOOK = OUTPUTS / "dashboard_workbook_SAMPLE.xlsx"

TITLE_FONT = Font(bold=True, size=14)
HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F4E79")
KPI_FONT = Font(bold=True, size=12)
PKR_FMT = '#,##0'
NAVY = "1F4E79"


def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal="center", wrap_text=True)


def main():
    s = json.loads(SUMMARY.read_text())
    n_fact = s["counts"]["fact_rows"]
    cats = s["categories"]
    n_cat = len(cats)
    daily = s["daily"]
    n_days = len(daily)
    last_sales = 1 + n_fact  # Sales sheet: header row 1, data 2..n+1

    conn = sqlite3.connect(DB)
    fact_rows = conn.execute(
        "SELECT f.sale_id, f.date_key, f.order_id, dp.product_name,"
        " dp.category, dc.customer_id, dc.customer_name, dch.channel, f.qty,"
        " f.unit_price_pkr, f.unit_cost_pkr, f.line_amount_pkr,"
        " f.line_cost_pkr, f.line_profit_pkr FROM fact_sales f"
        " JOIN dim_product dp ON dp.product_key = f.product_key"
        " JOIN dim_customer dc ON dc.customer_key = f.customer_key"
        " JOIN dim_channel dch ON dch.channel_key = f.channel_key"
        " ORDER BY f.date_key, f.sale_id"
    ).fetchall()
    conn.close()
    assert len(fact_rows) == n_fact

    wb = Workbook()

    # ================= Sales (the fact table, values) =================
    # Columns: 1 Sale ID, 2 Date, 3 Order ID, 4 Product, 5 Category,
    # 6 Customer ID, 7 Customer, 8 Channel, 9 Qty, 10 Unit price,
    # 11 Unit cost, 12 Revenue, 13 Cost, 14 Profit. Customer ID is its
    # own column because two retailers can share a name — the Active
    # Customers distinct count must run on the ID, not the name.
    ws_sales = wb.active
    ws_sales.title = "Sales"
    headers = ["Sale ID", "Date", "Order ID", "Product", "Category",
               "Customer ID", "Customer", "Channel", "Qty",
               "Unit price (PKR)", "Unit cost (PKR)", "Revenue (PKR)",
               "Cost (PKR)", "Profit (PKR)"]
    ws_sales.append(headers)
    style_header(ws_sales, 1, len(headers))
    for r in fact_rows:
        ws_sales.append(list(r))
    for row in range(2, last_sales + 1):
        for col in (10, 11, 12, 13, 14):
            ws_sales.cell(row=row, column=col).number_format = PKR_FMT
    tot = last_sales + 1
    ws_sales.cell(row=tot, column=1, value="TOTAL").font = Font(bold=True)
    for col in (9, 12, 13, 14):
        letter = get_column_letter(col)
        c = ws_sales.cell(row=tot, column=col,
                         value=f"=SUM({letter}2:{letter}{last_sales})")
        c.font = Font(bold=True)
        if col != 9:
            c.number_format = PKR_FMT
    for col, width in zip(range(1, 15),
                          [10, 12, 20, 24, 18, 11, 30, 15, 7, 15, 14, 15,
                           14, 14]):
        ws_sales.column_dimensions[get_column_letter(col)].width = width

    # ================= Dashboard =================
    # KPI rows start at 5, in the order below:
    #  5 Total Revenue | 6 Total Cost | 7 Gross Profit |
    #  8 Gross Margin % | 9 Units Sold | 10 Orders |
    #  11 Avg Order Value | 12 Avg Basket Size | 13 Active Customers |
    #  14 Revenue per Customer | 15 Target Revenue |
    #  16 Target Variance | 17 Target Attainment % |
    #  18 Best Day Revenue | 19 Best Day | 20 Worst Day Revenue |
    #  21 Average Daily Revenue | 22 Fact rows
    ws = wb.create_sheet("Dashboard", 0)
    ws["A1"] = "P38 — Dashboard Build Pack: Ravi Traders decision dashboard"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = ("Ravi Traders, Lahore — SAMPLE data, 1–30 Nov 2026 · "
                "619 sale lines · every KPI below is a live formula "
                "over the Sales, Category Summary and Daily sheets — "
                "the Excel twin of the Power BI dashboard")
    ws["A2"].font = Font(italic=True, size=10)
    ws.merge_cells("A2:F2")
    ws["A4"] = "Metric"
    ws["B4"] = "Value"
    ws["C4"] = "How it is computed"
    style_header(ws, 4, 3)
    kpis = [
        ("Total Revenue (PKR)", f"=SUM(Sales!L2:L{last_sales})",
         "SUM of line revenue over the fact rows"),
        ("Total Cost (PKR)", f"=SUM(Sales!M2:M{last_sales})",
         "SUM of line cost over the fact rows"),
        ("Gross Profit (PKR)", "=B5-B6",
         "Total Revenue − Total Cost"),
        ("Gross Margin %", "=B7/B5",
         "Gross Profit ÷ Total Revenue"),
        ("Units Sold", f"=SUM(Sales!I2:I{last_sales})",
         "SUM of qty over the fact rows"),
        ("Orders", f"=SUMPRODUCT(1/COUNTIF(Sales!C2:C{last_sales},"
         f"Sales!C2:C{last_sales}))",
         "distinct order_id values (one order can hold several lines)"),
        ("Avg Order Value (PKR)", "=B5/B10",
         "Total Revenue ÷ Orders"),
        ("Avg Basket Size", "=B9/B10",
         "Units Sold ÷ Orders"),
        ("Active Customers",
         f"=SUMPRODUCT(1/COUNTIF(Sales!F2:F{last_sales},"
         f"Sales!F2:F{last_sales}))",
         "distinct customer_id values in the fact rows"),
        ("Revenue per Customer (PKR)", "=B5/B13",
         "Total Revenue ÷ Active Customers"),
        ("Target Revenue (PKR)",
         f"=SUM('Category Summary'!D4:D{3 + n_cat})",
         "SUM of category targets"),
        ("Target Variance (PKR)", "=B5-B15",
         "Total Revenue − Target Revenue"),
        ("Target Attainment %", "=B5/B15",
         "Total Revenue ÷ Target Revenue"),
        ("Best Day Revenue (PKR)",
         f"=_xlfn.MAXIFS(Daily!C2:C{1 + n_days},"
         f"Daily!C2:C{1 + n_days},\">0\")",
         "MAXIFS over daily revenue"),
        ("Best Day",
         f"=INDEX(Daily!A2:A{1 + n_days},"
         f"MATCH(_xlfn.MAXIFS(Daily!C2:C{1 + n_days},"
         f"Daily!C2:C{1 + n_days},\">0\"),"
         f"Daily!C2:C{1 + n_days},0))",
         "INDEX + MATCH on the MAXIFS result"),
        ("Worst Day Revenue (PKR)",
         f"=_xlfn.MINIFS(Daily!C2:C{1 + n_days},"
         f"Daily!C2:C{1 + n_days},\">0\")",
         "MINIFS over daily revenue"),
        ("Average Daily Revenue (PKR)",
         f"=_xlfn.AGGREGATE(1,6,Daily!C2:C{1 + n_days})",
         "AGGREGATE average, errors ignored"),
        ("Fact rows", f"=COUNTA(Sales!A2:A{last_sales})",
         "must equal 619 — the clean sale lines"),
    ]
    r = 5
    for metric, formula, note in kpis:
        ws.cell(row=r, column=1, value=metric)
        c = ws.cell(row=r, column=2, value=formula)
        c.font = KPI_FONT
        ws.cell(row=r, column=3, value=note)
        r += 1
    for row in range(5, r):
        label = str(ws.cell(row=row, column=1).value)
        if "PKR" in label:
            ws.cell(row=row, column=2).number_format = PKR_FMT
        elif "%" in label:
            ws.cell(row=row, column=2).number_format = "0.0%"
        elif label == "Avg Basket Size":
            ws.cell(row=row, column=2).number_format = "0.0"
    note_row = r + 1
    ws.cell(row=note_row, column=1,
           value="Orders counts distinct order_id values from the Sales "
                 "sheet — the same DISTINCTCOUNT the Power BI Orders "
                 "measure uses.").font = Font(italic=True, size=10)
    ws.merge_cells(start_row=note_row, start_column=1,
                   end_row=note_row, end_column=3)
    ws.cell(row=note_row + 1, column=1,
           value="Honest limit: this workbook is the Excel twin of the "
                 "Power BI dashboard — the .pbix itself is built from "
                 "docs/build_guide.md, because Power BI Desktop is not "
                 "installed on this build machine. The DAX measures are "
                 "in powerbi/dax_measures.dax.").font = Font(italic=True,
                                                             size=10)
    ws.merge_cells(start_row=note_row + 1, start_column=1,
                   end_row=note_row + 2, end_column=3)
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 52

    # ================= Category Summary =================
    ws3 = wb.create_sheet("Category Summary")
    ws3["A1"] = "Revenue vs target by category (gold — fact_sales, SAMPLE)"
    ws3["A1"].font = TITLE_FONT
    ws3.append([])
    ws3.cell(row=3, column=1, value="Category")
    ws3.cell(row=3, column=2, value="Sale lines")
    ws3.cell(row=3, column=3, value="Revenue (PKR)")
    ws3.cell(row=3, column=4, value="Target (PKR)")
    ws3.cell(row=3, column=5, value="Attainment")
    ws3.cell(row=3, column=6, value="Profit (PKR)")
    ws3.cell(row=3, column=7, value="Margin")
    style_header(ws3, 3, 7)
    cat_first = 4
    cat_last = 3 + n_cat
    for i, c in enumerate(cats):
        row = 4 + i
        ws3.cell(row=row, column=1, value=c["category"])
        ws3.cell(row=row, column=2,
                value=f"=COUNTIF(Sales!E2:E{last_sales},A{row})")
        cc = ws3.cell(row=row, column=3,
                     value=f"=SUMIF(Sales!E2:E{last_sales},A{row},"
                           f"Sales!L2:L{last_sales})")
        cc.number_format = PKR_FMT
        tc = ws3.cell(row=row, column=4, value=c["target_pkr"])
        tc.number_format = PKR_FMT
        ws3.cell(row=row, column=5,
                value=f"=IF(D{row}=0,\"\",C{row}/D{row})"
                ).number_format = "0.0%"
        pc = ws3.cell(row=row, column=6,
                     value=f"=SUMIF(Sales!E2:E{last_sales},A{row},"
                           f"Sales!N2:N{last_sales})")
        pc.number_format = PKR_FMT
        ws3.cell(row=row, column=7,
                value=f"=IF(C{row}=0,\"\",F{row}/C{row})"
                ).number_format = "0.0%"
    tot = cat_last + 1
    ws3.cell(row=tot, column=1, value="TOTAL").font = Font(bold=True)
    for col in (2, 3, 4, 6):
        letter = get_column_letter(col)
        c = ws3.cell(row=tot, column=col,
                    value=f"=SUM({letter}{cat_first}:{letter}{cat_last})")
        c.font = Font(bold=True)
        if col in (3, 4, 6):
            c.number_format = PKR_FMT
    ws3.cell(row=tot, column=5,
            value=f"=C{tot}/D{tot}").number_format = "0.0%"
    ws3.cell(row=tot, column=5).font = Font(bold=True)
    ws3.cell(row=tot, column=7,
            value=f"=F{tot}/C{tot}").number_format = "0.0%"
    ws3.cell(row=tot, column=7).font = Font(bold=True)
    r = tot + 2
    ws3.cell(row=r, column=1,
            value="Top 5 products by revenue (gold)").font = Font(
                bold=True, size=12)
    r += 1
    ws3.cell(row=r, column=1, value="Product")
    ws3.cell(row=r, column=2, value="Sale lines")
    ws3.cell(row=r, column=3, value="Revenue (PKR)")
    style_header(ws3, r, 3)
    for i, t in enumerate(s["top_products"]):
        row = r + 1 + i
        ws3.cell(row=row, column=1, value=t["product"])
        ws3.cell(row=row, column=2,
                value=f"=COUNTIF(Sales!D2:D{last_sales},A{row})")
        cc = ws3.cell(row=row, column=3,
                     value=f"=SUMIF(Sales!D2:D{last_sales},A{row},"
                           f"Sales!L2:L{last_sales})")
        cc.number_format = PKR_FMT
    for col, width in zip(range(1, 8),
                          [22, 11, 16, 15, 11, 15, 9]):
        ws3.column_dimensions[get_column_letter(col)].width = width

    # ================= Daily =================
    ws4 = wb.create_sheet("Daily")
    ws4["A1"] = "Revenue by day, 1–30 Nov 2026 (SAMPLE)"
    ws4["A1"].font = TITLE_FONT
    ws4.append([])
    ws4.cell(row=3, column=1, value="Date")
    ws4.cell(row=3, column=2, value="Sale lines")
    ws4.cell(row=3, column=3, value="Revenue (PKR)")
    ws4.cell(row=3, column=4, value="Profit (PKR)")
    style_header(ws4, 3, 4)
    for i, d in enumerate(daily):
        row = 4 + i
        ws4.cell(row=row, column=1, value=d["date"])
        ws4.cell(row=row, column=2,
                value=f"=COUNTIF(Sales!B2:B{last_sales},A{row})")
        cc = ws4.cell(row=row, column=3,
                     value=f"=SUMIF(Sales!B2:B{last_sales},A{row},"
                           f"Sales!L2:L{last_sales})")
        cc.number_format = PKR_FMT
        pc = ws4.cell(row=row, column=4,
                     value=f"=SUMIF(Sales!B2:B{last_sales},A{row},"
                           f"Sales!N2:N{last_sales})")
        pc.number_format = PKR_FMT
    tot = 4 + n_days
    ws4.cell(row=tot, column=1, value="TOTAL").font = Font(bold=True)
    for col in (2, 3, 4):
        letter = get_column_letter(col)
        c = ws4.cell(row=tot, column=col,
                    value=f"=SUM({letter}4:{letter}{3 + n_days})")
        c.font = Font(bold=True)
        if col != 2:
            c.number_format = PKR_FMT
    for col, width in zip(range(1, 5), [14, 11, 16, 15]):
        ws4.column_dimensions[get_column_letter(col)].width = width

    # ================= Sign-off =================
    # Dashboard KPI rows (see the map above): revenue B5, profit B7,
    # margin B8, attainment B17, best-day revenue B18, fact rows B22.
    ws5 = wb.create_sheet("Sign-off")
    ws5["A1"] = "Stakeholder sign-off — Ravi Traders decision dashboard"
    ws5["A1"].font = TITLE_FONT
    ws5["A2"] = ("P38 — Dashboard Build Pack · Ravi Traders, Lahore "
                 "(SAMPLE) · November 2026 · see outputs/signoff_SAMPLE.md "
                 "for the full sheet")
    ws5["A2"].font = Font(italic=True, size=10)
    ws5.merge_cells("A2:F2")
    ws5["A4"] = "Acceptance check"
    ws5["B4"] = "Expected (SAMPLE)"
    ws5["C4"] = "Workbook value (live formula)"
    ws5["D4"] = "Pass?"
    style_header(ws5, 4, 4)
    checks = [
        ("Total Revenue (PKR)",
         f"{s['headline']['revenue_pkr']:,.0f}",
         "=TEXT(Dashboard!B5,\"#,##0\")",
         f"=IF(Dashboard!B5={s['headline']['revenue_pkr']:.0f},"
         f"\"PASS\",\"CHECK\")"),
        ("Gross Profit (PKR)",
         f"{s['headline']['profit_pkr']:,.0f}",
         "=TEXT(Dashboard!B7,\"#,##0\")",
         f"=IF(Dashboard!B7={s['headline']['profit_pkr']:.0f},"
         f"\"PASS\",\"CHECK\")"),
        ("Gross Margin %",
         f"{s['headline']['margin']:.1%}",
         "=TEXT(Dashboard!B8,\"0.0%\")",
         f"=IF(ABS(Dashboard!B8-{s['headline']['margin']:.6f})<0.001,"
         f"\"PASS\",\"CHECK\")"),
        ("Target Attainment %",
         f"{s['headline']['attainment']:.1%}",
         "=TEXT(Dashboard!B17,\"0.0%\")",
         f"=IF(ABS(Dashboard!B17-{s['headline']['attainment']:.6f})"
         f"<0.001,\"PASS\",\"CHECK\")"),
        ("Fact rows",
         str(n_fact),
         "=TEXT(Dashboard!B22,\"#,##0\")",
         f"=IF(Dashboard!B22={n_fact},\"PASS\",\"CHECK\")"),
        ("Best Day Revenue (PKR)",
         f"{s['best_day']['revenue_pkr']:,.0f}",
         "=TEXT(Dashboard!B18,\"#,##0\")",
         f"=IF(Dashboard!B18={s['best_day']['revenue_pkr']:.0f},"
         f"\"PASS\",\"CHECK\")"),
    ]
    r = 5
    for label, expected, formula, verdict in checks:
        ws5.cell(row=r, column=1, value=label)
        ws5.cell(row=r, column=2, value=expected)
        ws5.cell(row=r, column=3, value=formula)
        ws5.cell(row=r, column=4, value=verdict).font = Font(bold=True)
        r += 1
    r += 1
    ws5.cell(row=r, column=1, value="Sign-off").font = Font(bold=True,
                                                          size=12)
    r += 1
    for role in ("Business owner (Ravi Traders)", "Accountant / finance",
                 "Built by (Hashir — Data Analyst)"):
        ws5.cell(row=r, column=1, value=role)
        ws5.cell(row=r, column=2, value="Name:")
        ws5.cell(row=r, column=3, value="Signature:")
        ws5.cell(row=r, column=4, value="Date:")
        r += 1
    r += 1
    ws5.cell(row=r, column=1,
           value="Open issues (write them here — an empty box with a "
                 "known issue is a failed sign-off):").font = Font(
                     italic=True, size=10)
    ws5.merge_cells(start_row=r, start_column=1, end_row=r,
                    end_column=4)
    for col, width in zip(range(1, 5), [28, 20, 26, 10]):
        ws5.column_dimensions[get_column_letter(col)].width = width

    wb.save(WORKBOOK)
    print(f"wrote {WORKBOOK} (Dashboard + Sales + Category Summary + "
          f"Daily + Sign-off)")


if __name__ == "__main__":
    main()
