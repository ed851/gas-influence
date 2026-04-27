"""
Core computation: for each N2EX hourly price, determine whether it is at or
above the SRMC of a CCGT for that day. Aggregate monthly.

SRMC formula:
  gas_cost   = sap_p_kwh × 10 / EFF                    (£/MWh electric)
  carbon_cost = (eua_£/t + CPS_£/t) × 0.202 / EFF      (£/MWh electric)
  om_cost    = OM_COST_GBP_PER_MWH                      (£/MWh electric)
  srmc = min(gas_cost + carbon_cost + om_cost, 500)

Carbon includes UK ETS price + Carbon Price Support (£18/t, frozen since 2015).

Output: monthly_results.json — list of:
  {year, month, total_hours, gas_influenced_hours, pct_gas_influenced}
"""

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (
    CCGT_EFFICIENCY, CO2_INTENSITY_GAS, MARKET_PRICE_CAP,
    CARBON_PRICE_SUPPORT, OM_COST_GBP_PER_MWH, RAMP_DISCOUNT_GBP_PER_MWH,
)
from fetch.fetch_carbon import get_carbon_for_date


def srmc(sap_p_kwh: float, eua_gbp_per_tonne: float) -> float:
    gas_cost    = (sap_p_kwh * 10) / CCGT_EFFICIENCY
    carbon_cost = ((eua_gbp_per_tonne + CARBON_PRICE_SUPPORT) * CO2_INTENSITY_GAS) / CCGT_EFFICIENCY
    full_srmc   = min(gas_cost + carbon_cost + OM_COST_GBP_PER_MWH, MARKET_PRICE_CAP)
    return full_srmc - RAMP_DISCOUNT_GBP_PER_MWH


def compute_monthly(
    n2ex_records: list[dict],
    gas_sap: dict[str, float],
) -> list[dict]:
    """
    n2ex_records: [{start_time: ISO str, price: float}, ...]
    gas_sap:      {date_str: p_kwh}

    Returns list of monthly dicts sorted by year, month.
    """
    # Counters: (year, month) → [total, influenced]
    totals: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    skipped = 0

    for rec in n2ex_records:
        start_time = rec["start_time"]
        price = float(rec["price"])

        # Parse UTC datetime
        try:
            dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        except ValueError:
            skipped += 1
            continue

        # Use GB local date: UTC hour <23 → same date, otherwise next day
        # For this analysis we use UTC date (consistent with SAP date key)
        date_str = dt.date().isoformat()
        year, month = dt.year, dt.month

        if date_str not in gas_sap:
            skipped += 1
            continue

        sap = gas_sap[date_str]
        eua = get_carbon_for_date(date_str)
        threshold = srmc(sap, eua)

        totals[(year, month)][0] += 1
        if price >= threshold:
            totals[(year, month)][1] += 1

    if skipped:
        print(f"  [srmc] Skipped {skipped} hours (no SAP match or parse error)")

    results = []
    for (year, month), (total, influenced) in sorted(totals.items()):
        pct = round(100 * influenced / total, 2) if total else 0.0
        results.append({
            "year": year,
            "month": month,
            "total_hours": total,
            "gas_influenced_hours": influenced,
            "pct_gas_influenced": pct,
        })

    return results


def compute_and_save(
    n2ex_path: Path,
    gas_path: Path,
    out_path: Path,
) -> list[dict]:
    print("Loading data...")
    n2ex = json.loads(n2ex_path.read_text())
    gas = json.loads(gas_path.read_text())

    print("Computing SRMC hourly comparison...")
    results = compute_monthly(n2ex, gas)

    out_path.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} monthly results to {out_path}")
    return results


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "data"
    compute_and_save(
        data_dir / "n2ex_clean.json",
        data_dir / "gas_clean.json",
        data_dir / "monthly_results.json",
    )
