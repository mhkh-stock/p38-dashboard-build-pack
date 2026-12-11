"""P38 — build the warehouse model: raw SAMPLE CSVs -> SQLite star
schema (data/schema.sql) + outputs/dashboard_summary.json.

Load rules (the contract src/checks.py verifies, from the planted
defects in src/generate_data.py):
  * duplicate sale_id in the raw file: first-seen wins, the repeat
    goes to load_rejected with reason 'duplicate'
  * unknown product_id (no catalogue row): the row goes to
    load_rejected with reason 'unknown_product', never into fact
  * wrong stated total: line_amount_pkr is recomputed as
    qty * unit_price_pkr, the row is kept with total_corrected = 1
    and the fix recorded in load_corrected
  * line_cost_pkr = qty * unit_cost_pkr and
    line_profit_pkr = line_amount_pkr - line_cost_pkr, always

The summary JSON is the single source of truth every other file
reads (charts, workbook, report, README numbers).

Usage:  python3 src/build.py   (after src/generate_data.py)
Output: data/processed/ravi.db + outputs/dashboard_summary.json
"""
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
SCHEMA = ROOT / "data" / "schema.sql"
DB = PROCESSED / "ravi.db"
SUMMARY = OUTPUTS / "dashboard_summary.json"


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())

    products = read_csv(RAW / "products_SAMPLE.csv")
    customers = read_csv(RAW / "customers_SAMPLE.csv")
    targets = read_csv(RAW / "targets_SAMPLE.csv")
    sales = read_csv(RAW / "sales_SAMPLE.csv")
    manifest = json.loads((RAW / "data_manifest.json").read_text())

    conn.executemany(
        "INSERT INTO ref_product VALUES (?,?,?,?,?)",
        [(p["product_id"], p["product_name"], p["category"],
          float(p["unit_price_pkr"]), float(p["unit_cost_pkr"]))
         for p in products])
    conn.executemany(
        "INSERT INTO ref_customer VALUES (?,?,?,?,?)",
        [(c["customer_id"], c["customer_name"], c["area"], c["city"],
          c["signup_date"]) for c in customers])
    conn.executemany(
        "INSERT INTO ref_target VALUES (?,?,?)",
        [(t["month"], t["category"], float(t["target_revenue_pkr"]))
         for t in targets])
    conn.executemany(
        "INSERT INTO raw_sales VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r["sale_id"], r["sale_date"], r["order_id"], r["customer_id"],
          r["product_id"], r["channel"], int(r["qty"]),
          float(r["unit_price_pkr"]), float(r["unit_cost_pkr"]),
          float(r["line_amount_pkr"]), i + 1)
         for i, r in enumerate(sales)])

    if not sales:
        raise SystemExit("no sales rows in data/raw/sales_SAMPLE.csv — "
                         "nothing to build; add rows and re-run")
    for label, rows_, key in (("products", products, "product_id"),
                              ("customers", customers, "customer_id")):
        ids = [r[key] for r in rows_]
        if len(ids) != len(set(ids)):
            raise SystemExit(f"duplicate {key} in {label} file — "
                             "fix the catalogue and re-run")
    known_products = {p["product_id"] for p in products}
    known_customers = {c["customer_id"] for c in customers}
    seen = set()
    rejected = []
    corrected = []
    kept = 0
    for i, r in enumerate(sales):
        sid = r["sale_id"]
        if sid in seen:
            rejected.append((sid, i + 1, "duplicate",
                             "sale_id already loaded (first-seen wins)",
                             r["product_id"]))
            continue
        seen.add(sid)
        if r["product_id"] not in known_products:
            rejected.append((sid, i + 1, "unknown_product",
                             "product_id has no catalogue row",
                             r["product_id"]))
            continue
        if r["customer_id"] not in known_customers:
            rejected.append((sid, i + 1, "unknown_customer",
                             "customer_id has no customer row",
                             r["product_id"]))
            continue
        try:
            date.fromisoformat(r["sale_date"])
            valid = (int(r["qty"]) > 0
                     and float(r["unit_price_pkr"]) > 0
                     and float(r["unit_cost_pkr"]) >= 0
                     and float(r["line_amount_pkr"]) >= 0
                     and bool(r["channel"].strip())
                     and bool(sid.strip()))
        except (ValueError, TypeError):
            valid = False
        if not valid:
            rejected.append((sid, i + 1, "invalid_value",
                             "qty/price must be positive, cost/amount "
                             "non-negative, date ISO, channel named",
                             r["product_id"]))
            continue
        qty = int(r["qty"])
        correct = round(qty * float(r["unit_price_pkr"]), 2)
        if abs(float(r["line_amount_pkr"]) - correct) > 0.005:
            corrected.append((sid, float(r["line_amount_pkr"]), correct))
        kept += 1
    conn.executemany("INSERT INTO load_rejected VALUES (?,?,?,?,?)",
                     rejected)
    conn.executemany("INSERT INTO load_corrected VALUES (?,?,?)",
                     corrected)

    # ---- dimensions ----
    conn.executemany(
        "INSERT INTO dim_product (product_id, product_name, category,"
        " unit_price_pkr, unit_cost_pkr) VALUES (?,?,?,?,?)",
        [(p["product_id"], p["product_name"], p["category"],
          float(p["unit_price_pkr"]), float(p["unit_cost_pkr"]))
         for p in products])
    conn.executemany(
        "INSERT INTO dim_customer (customer_id, customer_name, area,"
        " city) VALUES (?,?,?,?)",
        [(c["customer_id"], c["customer_name"], c["area"], c["city"])
         for c in customers])
    rejected_rows_early = {r[1] for r in rejected}
    kept_sales = [r for i, r in enumerate(sales)
                  if i + 1 not in rejected_rows_early]
    if not kept_sales:
        raise SystemExit("every sales row was rejected — see the load "
                         "rules; nothing honest to dashboard")
    for ch in sorted({r["channel"] for r in kept_sales}):
        conn.execute("INSERT INTO dim_channel (channel) VALUES (?)", (ch,))
    dates = sorted({r["sale_date"] for r in kept_sales})
    for d in dates:
        dt = date.fromisoformat(d)
        conn.execute(
            "INSERT INTO dim_date VALUES (?,?,?,?,?,?)",
            (d, dt.strftime("%A"), dt.day, dt.month, dt.year,
             1 if dt.weekday() >= 5 else 0))
    conn.executemany(
        "INSERT INTO dim_target VALUES (?,?,?)",
        [(t["month"], t["category"], float(t["target_revenue_pkr"]))
         for t in targets])

    # ---- fact: one clean row per sale line, amounts recomputed ----
    corrected_ids = {c[0] for c in corrected}
    rejected_rows = {r[1] for r in rejected}  # by file row, NOT sale_id:
    # a duplicate shares its sale_id with the original, so matching
    # on sale_id would drop the original too
    fact_rows = []
    for idx, r in enumerate(sales):
        if idx + 1 in rejected_rows:
            continue
        qty = int(r["qty"])
        price = float(r["unit_price_pkr"])
        cost = float(r["unit_cost_pkr"])
        amount = round(qty * price, 2)
        line_cost = round(qty * cost, 2)
        fact_rows.append((
            r["sale_id"], r["sale_date"], r["product_id"],
            r["customer_id"], r["channel"], r["order_id"], qty, price,
            cost, amount, line_cost, round(amount - line_cost, 2),
            1 if r["sale_id"] in corrected_ids else 0))
    conn.executemany(
        "INSERT INTO fact_sales (sale_id, date_key, product_key,"
        " customer_key, channel_key, order_id, qty, unit_price_pkr,"
        " unit_cost_pkr, line_amount_pkr, line_cost_pkr,"
        " line_profit_pkr, total_corrected)"
        " SELECT ?, d.date_key, dp.product_key, dc.customer_key,"
        " dch.channel_key, ?, ?, ?, ?, ?, ?, ?, ?"
        " FROM dim_date d, dim_product dp, dim_customer dc,"
        " dim_channel dch"
        " WHERE dp.product_id = ? AND dc.customer_id = ?"
        " AND dch.channel = ? AND d.date_key = ?",
        [(f[0], f[5], f[6], f[7], f[8], f[9], f[10], f[11], f[12],
          f[2], f[3], f[4], f[1]) for f in fact_rows])
    conn.commit()

    # ---- summary: the single source of truth for every other file ----
    q = conn.execute
    revenue, cost, profit, units, lines = q(
        "SELECT SUM(line_amount_pkr), SUM(line_cost_pkr),"
        " SUM(line_profit_pkr), SUM(qty), COUNT(*) FROM fact_sales"
    ).fetchone()
    orders, customers_n = q(
        "SELECT COUNT(DISTINCT order_id),"
        " COUNT(DISTINCT customer_key) FROM fact_sales").fetchone()
    margin = profit / revenue if revenue else 0
    aov = revenue / orders if orders else 0
    target_total = q("SELECT SUM(target_revenue_pkr)"
                     " FROM dim_target").fetchone()[0]
    categories = q(
        "SELECT dp.category, COUNT(*), SUM(f.line_amount_pkr),"
        " SUM(f.line_profit_pkr), SUM(f.qty)"
        " FROM fact_sales f JOIN dim_product dp"
        " ON dp.product_key = f.product_key"
        " GROUP BY dp.category ORDER BY SUM(f.line_amount_pkr) DESC"
    ).fetchall()
    cat_targets = {}
    for t in targets:  # a category may carry several months of target
        cat_targets[t["category"]] = (cat_targets.get(t["category"], 0)
                                      + float(t["target_revenue_pkr"]))
    cat_list = [{
        "category": c[0], "lines": c[1], "revenue_pkr": c[2],
        "profit_pkr": c[3], "units": c[4],
        "share": c[2] / revenue if revenue else 0,
        "margin": c[3] / c[2] if c[2] else 0,
        "target_pkr": cat_targets.get(c[0], 0),
        "attainment": (c[2] / cat_targets[c[0]]) if cat_targets.get(c[0])
                      else None,
    } for c in categories]
    sold_cats = {c["category"] for c in cat_list}
    for cat, tgt in sorted(cat_targets.items()):
        if cat not in sold_cats:  # target but no sales: still shown
            cat_list.append({
                "category": cat, "lines": 0, "revenue_pkr": 0,
                "profit_pkr": 0, "units": 0, "share": 0, "margin": 0,
                "target_pkr": tgt,
                "attainment": 0.0 if tgt else None})
    top_products = q(
        "SELECT dp.product_name, dp.category, COUNT(*),"
        " SUM(f.line_amount_pkr), SUM(f.line_profit_pkr)"
        " FROM fact_sales f JOIN dim_product dp"
        " ON dp.product_key = f.product_key"
        " GROUP BY dp.product_id, dp.product_name, dp.category"
        " ORDER BY SUM(f.line_amount_pkr) DESC"
        " LIMIT 5"
    ).fetchall()
    channels = q(
        "SELECT dch.channel, COUNT(*), SUM(f.line_amount_pkr),"
        " SUM(f.line_profit_pkr) FROM fact_sales f"
        " JOIN dim_channel dch ON dch.channel_key = f.channel_key"
        " GROUP BY dch.channel ORDER BY SUM(f.line_amount_pkr) DESC"
    ).fetchall()
    daily = q(
        "SELECT f.date_key, COUNT(*), SUM(f.line_amount_pkr),"
        " SUM(f.line_profit_pkr) FROM fact_sales f"
        " GROUP BY f.date_key ORDER BY f.date_key"
    ).fetchall()
    best_day = max(daily, key=lambda d: d[2])
    worst_day = min(daily, key=lambda d: d[2])
    weekend_rev, weekday_rev = q(
        "SELECT SUM(CASE WHEN d.is_weekend = 1 THEN f.line_amount_pkr"
        " ELSE 0 END), SUM(CASE WHEN d.is_weekend = 0 THEN"
        " f.line_amount_pkr ELSE 0 END)"
        " FROM fact_sales f JOIN dim_date d"
        " ON d.date_key = f.date_key").fetchone()
    top_customer = q(
        "SELECT dc.customer_name, dc.area, COUNT(*),"
        " SUM(f.line_amount_pkr) FROM fact_sales f"
        " JOIN dim_customer dc ON dc.customer_key = f.customer_key"
        " GROUP BY dc.customer_key ORDER BY SUM(f.line_amount_pkr) DESC"
        " LIMIT 1").fetchone()
    sale_11_11 = q(
        "SELECT COUNT(*), SUM(line_amount_pkr) FROM fact_sales"
        " WHERE date_key BETWEEN '2026-11-09' AND '2026-11-13'"
    ).fetchone()

    summary = {
        "scenario": manifest["scenario"],
        "period": {"start": dates[0], "end": dates[-1],
                   "days": len(dates)},
        "counts": {
            "raw_rows": len(sales),
            "fact_rows": lines,
            "rejected": len(rejected),
            "duplicates_dropped": sum(1 for r in rejected
                                      if r[2] == "duplicate"),
            "quarantined": sum(1 for r in rejected
                               if r[2] != "duplicate"),
            "totals_corrected": len(corrected),
            "products": len(products),
            "customers": len(customers),
            "active_customers": customers_n,
            "orders": orders,
            "channels": len({r["channel"] for r in kept_sales}),
            "days": len(dates),
        },
        "headline": {
            "revenue_pkr": revenue, "cost_pkr": cost,
            "profit_pkr": profit, "margin": margin,
            "units": units, "avg_order_value_pkr": aov,
            "target_pkr": target_total,
            "attainment": revenue / target_total if target_total else 0,
            "variance_pkr": revenue - target_total,
        },
        "categories": cat_list,
        "top_products": [{
            "product": t[0], "category": t[1], "lines": t[2],
            "revenue_pkr": t[3], "profit_pkr": t[4],
        } for t in top_products],
        "channels": [{
            "channel": c[0], "lines": c[1], "revenue_pkr": c[2],
            "profit_pkr": c[3],
            "share": c[2] / revenue if revenue else 0,
        } for c in channels],
        "daily": [{
            "date": d[0], "lines": d[1], "revenue_pkr": d[2],
            "profit_pkr": d[3],
        } for d in daily],
        "best_day": {"date": best_day[0], "lines": best_day[1],
                     "revenue_pkr": best_day[2]},
        "worst_day": {"date": worst_day[0], "lines": worst_day[1],
                      "revenue_pkr": worst_day[2]},
        "weekend_revenue_pkr": weekend_rev,
        "weekday_revenue_pkr": weekday_rev,
        "weekend_days": sum(1 for d in dates
                            if date.fromisoformat(d).weekday() >= 5),
        "weekday_days": sum(1 for d in dates
                            if date.fromisoformat(d).weekday() < 5),
        "top_customer": {"name": top_customer[0], "area": top_customer[1],
                         "lines": top_customer[2],
                         "revenue_pkr": top_customer[3]},
        "sale_week_11_11": {"lines": sale_11_11[0],
                            "revenue_pkr": sale_11_11[1] or 0},
        "rejected": [{"sale_id": r[0], "file_row": r[1], "reason": r[2],
                      "detail": r[3], "product_id": r[4]}
                     for r in rejected],
        "corrected": [{"sale_id": c[0], "stated_pkr": c[1],
                       "correct_pkr": c[2]} for c in corrected],
    }
    SUMMARY.write_text(json.dumps(summary, indent=2))
    conn.close()

    print(f"raw rows: {len(sales)} | fact rows: {len(fact_rows)} | "
          f"rejected: {len(rejected)} "
          f"({summary['counts']['duplicates_dropped']} duplicates, "
          f"{summary['counts']['quarantined']} quarantined) | "
          f"totals corrected: {len(corrected)}")
    print(f"revenue PKR {revenue:,.0f} | profit PKR {profit:,.0f} | "
          f"margin {margin:.1%} | orders {orders} | "
          f"AOV PKR {aov:,.0f}")
    print(f"target PKR {target_total:,.0f} | attainment "
          f"{summary['headline']['attainment']:.1%}")
    print(f"wrote {DB} and {SUMMARY}")


if __name__ == "__main__":
    main()
