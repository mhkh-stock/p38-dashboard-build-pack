"""P38 — generate the SAMPLE sales data for Ravi Traders, Lahore,
a fictional wholesale distributor of electronics & appliances
(SAMPLE). One month of sales (1–30 Nov 2026), 619 clean sale lines,
plus the product catalogue, the retailer pool, the channel list and
monthly revenue targets per category.

Planted defects (the contract src/checks.py verifies the build
against — every one is meant to be caught and handled, not hidden):
  * 2 duplicate rows in the raw sales file (same sale_id, same
    values, appearing twice) — the loader must keep the first and
    drop the repeat
  * 1 wrong total: one row whose line_amount_pkr is not
    qty * unit_price_pkr — the loader must recompute it and flag it
  * 1 unknown product: PRD-99 has no catalogue row — the loader
    must quarantine it, never load it into the fact table

Seed 38, deterministic: re-running regenerates byte-identical files.
Usage:  python3 src/generate_data.py
"""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 38

START = date(2026, 11, 1)
DAYS = 30
N_NORMAL = 620

# (product_id, name, category, unit price PKR, unit cost PKR, qty range)
PRODUCTS = [
    ("PRD-01", "LED TV 32 inch", "Home Appliances", 48500, 42000, (1, 3)),
    ("PRD-02", "Ceiling Fan 56 inch", "Home Appliances", 8500, 7200, (2, 8)),
    ("PRD-03", "Air Cooler 70L", "Home Appliances", 24500, 21000, (1, 3)),
    ("PRD-04", "Washing Machine 10kg", "Home Appliances", 42000, 36500, (1, 2)),
    ("PRD-05", "Refrigerator 12 cu ft", "Home Appliances", 85000, 74000, (1, 2)),
    ("PRD-06", "Microwave Oven 28L", "Kitchen Appliances", 18500, 15800, (1, 3)),
    ("PRD-07", "Electric Kettle 1.7L", "Kitchen Appliances", 3200, 2600, (2, 8)),
    ("PRD-08", "Steam Iron 2400W", "Kitchen Appliances", 4500, 3700, (2, 6)),
    ("PRD-09", "LED Bulb Pack of 4", "Mobile Accessories", 1200, 900, (3, 12)),
    ("PRD-10", "Extension Board 5-way", "Mobile Accessories", 1800, 1350, (2, 10)),
    ("PRD-11", "Bluetooth Speaker", "Mobile Accessories", 6500, 5200, (1, 5)),
    ("PRD-12", "Power Bank 10000mAh", "Mobile Accessories", 5500, 4400, (2, 8)),
    ("PRD-13", "Earphones Wired", "Mobile Accessories", 1800, 1300, (3, 10)),
    ("PRD-14", "Hair Dryer 2200W", "Personal Care", 3800, 3000, (2, 6)),
    ("PRD-15", "Laptop Charger 65W", "Computing", 4200, 3300, (1, 5)),
    ("PRD-16", "Smart Watch Fit", "Computing", 9500, 7600, (1, 4)),
]

CHANNELS = ["Walk-in", "Phone order", "WhatsApp order"]
# A weekend (Sat/Sun) sells more; the 11.11 sale week sells most.
DAY_WEIGHTS = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.05, 4: 1.1, 5: 1.35, 6: 1.3}

FIRST_NAMES = ["Ahmed", "Bilal", "Usman", "Hassan", "Ali", "Imran",
               "Faisal", "Khalid", "Tariq", "Waqar", "Noman", "Shahid",
               "Zainab", "Fatima", "Ayesha", "Maryam", "Sana", "Hira"]
LAST_NAMES = ["Khan", "Malik", "Sheikh", "Butt", "Chaudhry", "Rana",
              "Awan", "Gujjar", "Rajput", "Ansari", "Qureshi", "Mughal"]
SHOP_TYPES = ["General Store", "Karyana Store", "Cash & Carry",
              "Super Store", "Mini Mart", "Electronics Shop"]
AREAS = ["Gulberg", "Model Town", "DHA", "Iqbal Town", "Samanabad",
         "Faisal Town", "Johar Town", "Cantt", "Shadman", "Walled City",
         "Sheikhupura", "Kasur", "Gujranwala", "Raiwind", "Hall Road",
         "Liberty Market"]

# Monthly revenue targets per category (PKR) — the dashboard's
# Target vs Actual measures read these. Set from the same price
# list and a realistic month plan, so attainment lands near 100%
# with some categories above and some below (the honest story a
# decision dashboard has to show).
TARGETS = {
    "Home Appliances": 13_500_000,
    "Kitchen Appliances": 2_300_000,
    "Mobile Accessories": 3_600_000,
    "Personal Care": 650_000,
    "Computing": 1_500_000,
}

# Planted-defect positions (indices into the normal rows, before
# sale_ids are assigned).
DUP_SOURCE_1 = 50    # repeated later in the file
DUP_SOURCE_2 = 300   # repeated later in the file
WRONG_TOTAL_IDX = 200
UNKNOWN_IDX = 450    # becomes PRD-99 in place


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---- retailer customers (45) ----
    customers = []
    for i in range(1, 46):
        customers.append({
            "customer_id": f"CUST-{i:03d}",
            "customer_name": f"{rng.choice(FIRST_NAMES)} "
                             f"{rng.choice(LAST_NAMES)} — "
                             f"{rng.choice(SHOP_TYPES)}",
            "area": rng.choice(AREAS),
            "city": "Lahore",
            "signup_date": date(2025, rng.randint(1, 12),
                                rng.randint(1, 28)).isoformat(),
        })

    # ---- sale dates: weight by weekday, heavier in the 11.11 week ----
    day_pool = []
    for d in range(DAYS):
        day = START + timedelta(days=d)
        w = DAY_WEIGHTS[day.weekday()]
        if 9 <= day.day <= 13:      # 11.11 sale week
            w *= 1.5
        day_pool.extend([day] * int(w * 10))

    # ---- normal sale lines ----
    rows = []
    order_seq = 0
    sale_fields = ["sale_id", "sale_date", "order_id", "customer_id",
                   "product_id", "channel", "qty", "unit_price_pkr",
                   "unit_cost_pkr", "line_amount_pkr"]
    for _ in range(N_NORMAL):
        # ~1 in 3 orders has 2 lines; the rest have 1
        order_seq += 1
        sale_day = rng.choice(day_pool)
        order_id = f"ORD-{sale_day.strftime('%Y%m%d')}-{order_seq:04d}"
        cust = rng.choice(customers)
        channel = rng.choice(CHANNELS)
        n_lines = 2 if rng.random() < 0.33 else 1
        for _ in range(n_lines):
            if len(rows) >= N_NORMAL:
                break
            pid, _n, _c, price, cost, (qlo, qhi) = rng.choice(PRODUCTS)
            qty = rng.randint(qlo, qhi)
            rows.append({
                "sale_id": None,
                "sale_date": sale_day.isoformat(),
                "order_id": order_id,
                "customer_id": cust["customer_id"],
                "product_id": pid,
                "channel": channel,
                "qty": qty,
                "unit_price_pkr": price,
                "unit_cost_pkr": cost,
                "line_amount_pkr": round(qty * price, 2),
            })

    # ---- planted defects ----
    defects = {"duplicates": [], "wrong_total": None,
               "unknown_products": []}
    # wrong total: corrupt one normal row's stated amount in place
    bad = rows[WRONG_TOTAL_IDX]
    bad["line_amount_pkr"] = round(
        bad["qty"] * bad["unit_price_pkr"] + 5000, 2)
    defects["wrong_total"] = {
        "sale_id": None,  # filled after sale_ids are assigned
        "stated_pkr": bad["line_amount_pkr"],
        "correct_pkr": round(bad["qty"] * bad["unit_price_pkr"], 2),
    }
    # unknown product: PRD-99 in place of a normal row
    unk = rows[UNKNOWN_IDX]
    unk["product_id"] = "PRD-99"
    unk["unit_price_pkr"] = 999
    unk["unit_cost_pkr"] = 500
    unk["line_amount_pkr"] = round(unk["qty"] * 999, 2)
    defects["unknown_products"].append(
        {"product_id": "PRD-99", "row_index": UNKNOWN_IDX})

    # assign sale_ids in file order
    for i, r in enumerate(rows):
        if r["sale_id"] is None:
            r["sale_id"] = f"RT-{i + 1:04d}"
    defects["wrong_total"]["sale_id"] = rows[WRONG_TOTAL_IDX]["sale_id"]
    defects["unknown_products"][0]["sale_id"] = rows[UNKNOWN_IDX]["sale_id"]

    # duplicates: byte-identical copies appended at the end of the file
    dup_rows = []
    for src_idx in (DUP_SOURCE_1, DUP_SOURCE_2):
        dup = dict(rows[src_idx])
        dup_rows.append(dup)
        defects["duplicates"].append(
            {"sale_id": dup["sale_id"],
             "first_seen_row": src_idx + 1,
             "repeated_at_row": N_NORMAL + len(dup_rows)})
    all_rows = rows + dup_rows

    # ---- reference files ----
    products_rows = [{
        "product_id": pid, "product_name": name, "category": cat,
        "unit_price_pkr": price, "unit_cost_pkr": cost,
    } for pid, name, cat, price, cost, _qr in PRODUCTS]
    with open(RAW / "products_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(products_rows[0]))
        w.writeheader()
        w.writerows(products_rows)
    cust_fields = ["customer_id", "customer_name", "area", "city",
                   "signup_date"]
    with open(RAW / "customers_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cust_fields)
        w.writeheader()
        w.writerows(customers)
    with open(RAW / "targets_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["month", "category",
                                          "target_revenue_pkr"])
        w.writeheader()
        for cat, tgt in TARGETS.items():
            w.writerow({"month": "2026-11", "category": cat,
                        "target_revenue_pkr": tgt})

    with open(RAW / "sales_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sale_fields)
        w.writeheader()
        w.writerows(all_rows)

    manifest = {
        "seed": SEED,
        "scenario": "Ravi Traders — fictional electronics & appliances "
                    "wholesale distributor, Lahore (SAMPLE)",
        "period": {"start": START.isoformat(),
                   "end": (START + timedelta(days=DAYS - 1)).isoformat(),
                   "days": DAYS},
        "counts": {
            "raw_rows_total": len(all_rows),
            "clean_rows_expected": N_NORMAL - 1,  # one normal row becomes the quarantined unknown product
            "products": len(PRODUCTS),
            "customers": len(customers),
            "orders": len({r["order_id"] for r in rows}),
            "channels": CHANNELS,
            "target_total_pkr": sum(TARGETS.values()),
        },
        "planted_defects": defects,
    }
    with open(RAW / "data_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"raw rows: {len(all_rows)} "
          f"({N_NORMAL} normal + {len(dup_rows)} duplicates)")
    print(f"products: {len(PRODUCTS)} | customers: {len(customers)} | "
          f"orders: {manifest['counts']['orders']} | "
          f"channels: {len(CHANNELS)}")
    print(f"target total: PKR {sum(TARGETS.values()):,}")
    print("planted defects: 2 duplicates, 1 wrong total, "
          "1 unknown product (PRD-99)")


if __name__ == "__main__":
    main()
