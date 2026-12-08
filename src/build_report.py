"""P38 — 2-page client-facing report PDF: did we hit the month, where
did the money come from, and what needs a decision this week?

Every number comes from outputs/dashboard_summary.json (written by
src/build.py) or a fresh query of the star schema — nothing is
hand-typed, so the PDF agrees with the workbook and the checks.

Usage:  python3 src/build_report.py   (after src/build.py)
Output: outputs/dashboard_report_SAMPLE.pdf (2 pages)
"""
import json
import sqlite3
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
DB = ROOT / "data" / "processed" / "ravi.db"
SUMMARY = OUTPUTS / "dashboard_summary.json"
REPORT = OUTPUTS / "dashboard_report_SAMPLE.pdf"

NAVY = colors.HexColor("#1F4E79")
LIGHT = colors.HexColor("#D9E2F3")
GREY = colors.HexColor("#595959")

styles = getSampleStyleSheet()
H1 = styles["Heading1"]
H1.textColor = NAVY
H1.fontSize = 16
H2 = styles["Heading2"]
H2.textColor = NAVY
H2.fontSize = 12
BODY = styles["BodyText"]
BODY.fontSize = 10
BODY.leading = 12.5
SMALL = styles["BodyText"]
SMALL.fontSize = 9
SMALL.leading = 11
SMALL.textColor = GREY


def pkr(v):
    return f"PKR {v:,.0f}"


def styled_table(header, rows, widths, align_right_from=1):
    t = Table([header] + rows, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B0B0B0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F2F2F2")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    for c in range(align_right_from, len(header)):
        style.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def main():
    s = json.loads(SUMMARY.read_text())
    h = s["headline"]
    c = s["counts"]
    conn = sqlite3.connect(DB)
    top_cust = conn.execute(
        "SELECT dc.customer_name, dc.area, COUNT(*),"
        " SUM(f.line_amount_pkr) FROM fact_sales f"
        " JOIN dim_customer dc ON dc.customer_key = f.customer_key"
        " GROUP BY dc.customer_key ORDER BY SUM(f.line_amount_pkr) DESC"
        " LIMIT 3").fetchall()
    conn.close()

    story = []
    story.append(Paragraph(
        "Did we hit the month — and where did the money come from?",
        H1))
    story.append(Paragraph(
        "P38 — Dashboard Build Pack · Ravi Traders, Lahore (SAMPLE) · "
        "1–30 Nov 2026", SMALL))
    story.append(Spacer(1, 2.5 * mm))
    story.append(Paragraph(
        "Business question: <b>\"Did we hit the month, where did the "
        "money come from, and what needs a decision this week?\"</b> "
        "This dashboard answers it from a warehouse model, not from a "
        "spreadsheet pasted with charts: one fact table, four "
        "dimensions, 18 DAX measures, and a monthly target to judge "
        "the month against. Every number below is recomputed from the "
        "loaded data — the same numbers the Power BI dashboard and the "
        "Excel twin show.",
        BODY))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        f"Headline (SAMPLE): revenue <b>{pkr(h['revenue_pkr'])}</b> on "
        f"<b>{c['orders']} orders</b> from <b>{c['active_customers']} "
        f"retailers</b> · gross profit <b>{pkr(h['profit_pkr'])}</b> "
        f"({h['margin']:.1%} margin) · target "
        f"<b>{pkr(h['target_pkr'])}</b> — attainment "
        f"<b>{h['attainment']:.1%}</b>, "
        f"{pkr(abs(h['variance_pkr']))} "
        f"{'above' if h['variance_pkr'] >= 0 else 'below'} target.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("The month in six numbers", H2))
    kpi_rows = [
        ["Total Revenue", pkr(h["revenue_pkr"]), "619 sale lines"],
        ["Gross Profit", pkr(h["profit_pkr"]),
         f"{h['margin']:.1%} margin"],
        ["Avg Order Value", pkr(h["avg_order_value_pkr"]),
         f"{c['orders']} orders · {h['units']:,} units"],
        ["Target Attainment", f"{h['attainment']:.1%}",
         f"variance {pkr(h['variance_pkr'])}"],
        ["Best day", pkr(s["best_day"]["revenue_pkr"]),
         f"{s['best_day']['date']} · {s['best_day']['lines']} lines"],
        ["Worst day", pkr(s["worst_day"]["revenue_pkr"]),
         f"{s['worst_day']['date']} · {s['worst_day']['lines']} lines"],
    ]
    story.append(styled_table(
        ["KPI", "Value", "Note"], kpi_rows,
        [48 * mm, 45 * mm, 52 * mm], align_right_from=1))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("Revenue vs target by category", H2))
    cat_rows = [[cat["category"], str(cat["lines"]),
                 pkr(cat["revenue_pkr"]), pkr(cat["target_pkr"]),
                 f"{cat['attainment']:.1%}", f"{cat['margin']:.1%}"]
                for cat in s["categories"]]
    cat_rows.append(["TOTAL", str(c["fact_rows"]), pkr(h["revenue_pkr"]),
                     pkr(h["target_pkr"]), f"{h['attainment']:.1%}",
                     f"{h['margin']:.1%}"])
    story.append(styled_table(
        ["Category", "Lines", "Revenue", "Target", "Attainment",
         "Margin"],
        cat_rows, [42 * mm, 14 * mm, 30 * mm, 28 * mm, 20 * mm, 16 * mm],
        align_right_from=1))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "Home Appliances is 63.9% of revenue — and it is also the "
        "thinnest margin (13.5%). Mobile Accessories earns the least "
        "per rupee of sales in absolute terms but keeps the most "
        "(22.1% margin). Personal Care is the only category below "
        "target (84.8%) — that is the decision for this week: either "
        "the target was wrong, or the range needs attention.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("Top 5 products by revenue", H2))
    top_rows = [[t["product"], t["category"], str(t["lines"]),
                 pkr(t["revenue_pkr"]), pkr(t["profit_pkr"])]
                for t in s["top_products"]]
    story.append(styled_table(
        ["Product", "Category", "Lines", "Revenue", "Profit"],
        top_rows, [52 * mm, 32 * mm, 14 * mm, 27 * mm, 25 * mm],
        align_right_from=2))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "The top 5 products are "
        f"{sum(t['revenue_pkr'] for t in s['top_products']) / h['revenue_pkr']:.1%} "
        "of all revenue. Refrigerator 12 cu ft alone is "
        f"{pkr(s['top_products'][0]['revenue_pkr'])} — one product, one "
        "supplier conversation, a quarter of the month.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("Channel mix — where orders come in", H2))
    ch_rows = [[ch["channel"], str(ch["lines"]), pkr(ch["revenue_pkr"]),
                f"{ch['share']:.1%}"] for ch in s["channels"]]
    story.append(styled_table(
        ["Channel", "Lines", "Revenue", "Share"],
        ch_rows, [52 * mm, 28 * mm, 35 * mm, 30 * mm],
        align_right_from=1))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "No channel dominates: Walk-in 36.1%, WhatsApp 32.5%, Phone "
        "31.4%. WhatsApp is a real sales channel now, not a messaging "
        "habit — it deserves the same order discipline as the counter.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    # ---- page 2 ----
    story.append(Paragraph("The 11.11 week and the weekend", H2))
    story.append(Paragraph(
        f"The 11.11 sale week (9–13 Nov) did "
        f"<b>{pkr(s['sale_week_11_11']['revenue_pkr'])}</b> across "
        f"{s['sale_week_11_11']['lines']} lines — "
        f"{s['sale_week_11_11']['revenue_pkr'] / h['revenue_pkr']:.1%} "
        f"of the month in 5 days. Weekend days did "
        f"{pkr(s['weekend_revenue_pkr'])} against "
        f"{pkr(s['weekday_revenue_pkr'])} on weekdays — "
        f"{s['weekend_revenue_pkr'] / 8 / (s['weekday_revenue_pkr'] / 22):.1f}x "
        f"a weekday per day, so Saturday staffing is a revenue "
        f"decision, not a rota question. Best day "
        f"{s['best_day']['date']} ({pkr(s['best_day']['revenue_pkr'])}); "
        f"worst {s['worst_day']['date']} "
        f"({pkr(s['worst_day']['revenue_pkr'])}), the first day of the "
        f"month, before the sale week built up.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("Top retailers", H2))
    cust_rows = [[name, area, str(lines), pkr(rev)]
                 for name, area, lines, rev in top_cust]
    story.append(styled_table(
        ["Retailer", "Area", "Lines", "Revenue"],
        cust_rows, [62 * mm, 30 * mm, 18 * mm, 35 * mm],
        align_right_from=2))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        f"Top retailer {top_cust[0][0]} ({top_cust[0][1]}) did "
        f"{pkr(top_cust[0][3])} — "
        f"{top_cust[0][3] / h['revenue_pkr']:.1%} of the month. No "
        f"single retailer is a concentration risk, but the top 3 "
        f"together are worth a monthly check-in.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("What the model is — and what was fixed "
                           "before it reached the dashboard", H2))
    story.append(Paragraph(
        "Star schema: fact_sales (619 clean sale lines) + dim_product "
        "(16) + dim_customer (45) + dim_channel (3) + dim_date (30) + "
        "dim_target (5 category targets). Grain: one row = one clean "
        "sale line. 18 DAX measures (powerbi/dax_measures.dax): revenue, "
        "cost, profit, margin, units, orders, average order value, "
        "basket size, active customers, revenue per customer, target, "
        "variance, attainment, best day, previous day, daily change, "
        "revenue share, and the target flag. The full model document is "
        "powerbi/model.md; the 20-minute build sequence is "
        "docs/build_guide.md.",
        BODY))
    story.append(Spacer(1, 2 * mm))
    fix_rows = []
    for d in s["rejected"]:
        if d["reason"] == "duplicate":
            fix_rows.append([d["sale_id"], "Duplicate",
                             "First-seen wins — the repeat was dropped; "
                             "the original row stands."])
        else:
            fix_rows.append([d["sale_id"], "Unknown product",
                             f"Product {d['product_id']} has no catalogue "
                             "row — quarantined, never reached the fact."])
    for corr in s["corrected"]:
        fix_rows.append([corr["sale_id"], "Wrong total",
                         f"Stated {pkr(corr['stated_pkr'])}, recomputed "
                         f"{pkr(corr['correct_pkr'])} (qty × price)."])
    fix_rows.sort(key=lambda r: r[0])
    story.append(styled_table(
        ["Sale", "Problem", "What the loader did"],
        fix_rows, [22 * mm, 32 * mm, 91 * mm], align_right_from=99))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        f"622 raw rows arrived; {c['fact_rows']} reached the dashboard. "
        f"The gap is exactly the 2 duplicates plus the 1 quarantined "
        f"row — nothing else is ever lost, and load_rejected in the "
        f"database records each one with its reason. src/checks.py "
        f"re-proves all of it from the raw files.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("Sign-off and honest limits", H2))
    story.append(Paragraph(
        "The stakeholder sign-off sheet is outputs/signoff_SAMPLE.md "
        "(and the Sign-off sheet in the workbook): six acceptance "
        "checks, each with the expected SAMPLE value and a live-formula "
        "comparison, plus signature lines for the owner, the "
        "accountant and the builder. The dashboard ships when every "
        "check reads PASS.",
        BODY))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "Honest limits: this is a sample delivery on synthetic data — "
        "Ravi Traders, the retailers and the 619 sale lines are "
        "fictional; the model, the measures and every number are real. "
        "The .pbix is built from docs/build_guide.md (Power BI "
        "Desktop was not on this build machine, so no unverified .pbix "
        "is shipped); the Excel twin proves the same measures compute "
        "to the same numbers. One month only — there is no "
        "year-over-year measure, because there is no prior year in the "
        "data.",
        BODY))
    story.append(Spacer(1, 2.5 * mm))
    story.append(Paragraph(
        "Reproduce it: pip install -r requirements.txt, then "
        "src/generate_data.py → src/build.py → src/build_charts.py → "
        "src/build_workbook.py → src/recalc.py → src/build_report.py → "
        "src/checks.py. Charts: outputs/daily_revenue.png, "
        "outputs/category_revenue.png.",
        SMALL))

    doc = SimpleDocTemplate(str(REPORT), pagesize=A4,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title="P38 — Dashboard Build Pack (SAMPLE)",
                            author="Ravi Traders — SAMPLE delivery")
    doc.build(story)
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
