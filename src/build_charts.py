"""P38 — charts: daily revenue across November, and revenue vs
target by category.

Reads outputs/dashboard_summary.json (written by src/build.py) and
renders two charts into outputs/:
  daily_revenue.png      — revenue per day, 1–30 Nov 2026, best day
                           (14 Nov) highlighted
  category_revenue.png   — revenue by category with the monthly
                           target as a marker, so the gap is visible

Usage:  python3 src/build_charts.py   (after src/build.py)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
SUMMARY = OUTPUTS / "dashboard_summary.json"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#666666",
    "axes.labelcolor": "#222222",
    "xtick.color": "#222222",
    "ytick.color": "#222222",
})
BLUE = "#2563eb"
TEAL = "#0d9488"
GREY = "#9ca3af"
RED = "#dc2626"
NAVY = "#1F4E79"


def main():
    s = json.loads(SUMMARY.read_text())
    daily = s["daily"]
    cats = s["categories"]
    best = s["best_day"]["date"]
    title_suffix = "(Ravi Traders — SAMPLE, Nov 2026)"

    # ---- chart 1: daily revenue ----
    dates = [d["date"][5:] for d in daily]
    rev = [d["revenue_pkr"] for d in daily]
    x = np.arange(len(daily))
    colors = [TEAL if d["date"] == best else BLUE for d in daily]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.bar(x, rev, 0.7, color=colors)
    ax.set_xticks(x)
    ax.set_xticklabels([d[5:] for d in dates], rotation=45,
                       ha="right", fontsize=8)
    ax.set_ylabel("Revenue (PKR)")
    ax.set_title(f"Daily revenue, November 2026 {title_suffix}")
    ax.set_ylim(0, max(rev) * 1.15)
    ax.yaxis.set_major_formatter(
        plt.FuncFormatter(lambda v, _p: f"{v / 1000:,.0f}k"))
    bi = next(i for i, d in enumerate(daily) if d["date"] == best)
    ax.text(bi, rev[bi] * 1.03,
            f"Best day: {best} — PKR {rev[bi]:,.0f}",
            ha="center", fontsize=9, fontweight="bold", color=TEAL)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUTPUTS / "daily_revenue.png", dpi=150)
    plt.close(fig)

    # ---- chart 2: revenue vs target by category ----
    names = [c["category"] for c in cats]
    rev_c = [c["revenue_pkr"] for c in cats]
    tgt_c = [c["target_pkr"] for c in cats]
    y = np.arange(len(names))[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.barh(y, rev_c, 0.55, color=BLUE, label="Revenue")
    ax.barh(y, tgt_c, 0.55, color="none", edgecolor=RED, linewidth=1.6,
            label="Target")
    for yi, r, t in zip(y, rev_c, tgt_c):
        att = r / t if t else 0
        ax.text(r * 1.01, yi, f"PKR {r:,.0f} ({att:.0%} of target)",
                va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xlabel("PKR")
    ax.set_title(f"Revenue vs target by category {title_suffix}")
    ax.set_xlim(0, max(max(rev_c), max(tgt_c)) * 1.45)
    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(lambda v, _p: f"{v / 1_000_000:.0f}M"))
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUTPUTS / "category_revenue.png", dpi=150)
    plt.close(fig)

    print(f"best day {best} PKR {max(rev):,.0f}; "
          f"total revenue PKR {sum(rev):,.0f}")
    print(f"wrote {OUTPUTS / 'daily_revenue.png'} and "
          f"{OUTPUTS / 'category_revenue.png'}")


if __name__ == "__main__":
    main()
