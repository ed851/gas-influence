"""
Gas Influence Pipeline — orchestrator.

Usage:
  python run.py                              # full run, 2023-01-01 → today
  python run.py --from-date 2025-01-01      # incremental: only fetch from date
  python run.py --to-date 2025-12-31        # custom end date
  python run.py --charts-only               # skip fetch/clean/compute, re-render charts
  python run.py --month 3                   # also render Chart 3 for this month

Steps:
  1. Fetch  — N2EX + gas SAP (raw JSON cached in data/)
  2. Clean  — deduplicate, anomaly removal, interpolation
  3. Compute — SRMC comparison, monthly aggregation
  4. Charts  — render all three chart types to charts/
"""

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CHARTS_OUT = ROOT / "charts"
DATA.mkdir(exist_ok=True)
CHARTS_OUT.mkdir(exist_ok=True)

sys.path.insert(0, str(ROOT))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gas Influence Pipeline")
    parser.add_argument("--from-date", default="2023-01-01",
                        help="Start date YYYY-MM-DD (default: 2023-01-01)")
    parser.add_argument("--to-date", default=None,
                        help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--charts-only", action="store_true",
                        help="Skip fetch/clean/compute, re-render charts from cached data")
    parser.add_argument("--month", type=int, default=None,
                        help="Also render Chart 3 for this month number (1-12)")
    return parser.parse_args()


def step_fetch(date_from: date, date_to: date) -> None:
    print("\n── Step 1: Fetch ────────────────────────────────────────────────")
    from fetch.fetch_n2ex import fetch_and_save as fetch_n2ex
    from fetch.fetch_gas_sap import fetch_and_save as fetch_gas

    fetch_n2ex(date_from, date_to, DATA / "n2ex_raw.json")
    fetch_gas(date_from, date_to, DATA / "gas_raw.json")


def step_clean() -> None:
    print("\n── Step 2: Clean ────────────────────────────────────────────────")
    from clean.clean_n2ex import clean_and_save as clean_n2ex
    from clean.clean_gas import clean_and_save as clean_gas

    clean_n2ex(DATA / "n2ex_raw.json", DATA / "n2ex_clean.json")
    clean_gas(DATA / "gas_raw.json", DATA / "gas_clean.json")


def step_compute() -> None:
    print("\n── Step 3: Compute ──────────────────────────────────────────────")
    from compute.srmc_hourly import compute_and_save

    compute_and_save(
        DATA / "n2ex_clean.json",
        DATA / "gas_clean.json",
        DATA / "monthly_results.json",
    )


def step_charts(target_month: int | None) -> None:
    print("\n── Step 4: Charts ───────────────────────────────────────────────")
    import json
    from charts.chart_monthly_pct import render as render_monthly_pct
    from charts.chart_annual_cumul import render as render_annual_cumul
    from charts.chart_month_view import render as render_month_view

    results = json.loads((DATA / "monthly_results.json").read_text())

    render_monthly_pct(results, CHARTS_OUT / "gas_influence_monthly_pct.html")
    render_annual_cumul(results, CHARTS_OUT / "gas_influence_annual_cumul.html")

    if target_month is not None:
        render_month_view(results, target_month, CHARTS_OUT / f"gas_influence_month_{target_month:02d}.html")


def main() -> None:
    args = parse_args()

    date_from = date.fromisoformat(args.from_date)
    date_to = date.fromisoformat(args.to_date) if args.to_date else date.today()

    print(f"Gas Influence Pipeline")
    print(f"  Range : {date_from} → {date_to}")
    print(f"  Charts: {CHARTS_OUT}")

    if not args.charts_only:
        step_fetch(date_from, date_to)
        step_clean()
        step_compute()

    step_charts(args.month)

    print("\n✓ Done.")


if __name__ == "__main__":
    main()
