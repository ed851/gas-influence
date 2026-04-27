"""
UK ETS carbon price feed.

Sources (merged, best-available per date):
  1. Investing.com weekly close — data/investing_uka.csv
     UK ETS front-month futures (c1), weekly, May 2021 – Mar 2026.
     Direct download: Investing.com › UK Emissions Allowances Energy c1
  2. ICAP auction prices — data/icap_carbon.csv
     UK primary auction prices (biweekly GBP), May 2021 – Dec 2025.
     Used to fill any gaps left by the Investing.com series.

Both sources are interpolated to daily resolution between anchor points.

To extend 2026 coverage: download a fresh CSV from Investing.com and
replace data/investing_uka.csv. No code changes needed.
"""

from pathlib import Path
import sys
import csv
from datetime import date, timedelta, datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import CARBON_ANNUAL_AVERAGES

DATA = Path(__file__).resolve().parents[1] / "data"
INVESTING_CSV = DATA / "investing_uka.csv"
ICAP_CSV = DATA / "icap_carbon.csv"


def _parse_investing() -> list[tuple[date, float]]:
    """Weekly UK ETS close prices from Investing.com."""
    if not INVESTING_CSV.exists():
        return []
    points = []
    with open(INVESTING_CSV, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                d = datetime.strptime(row["Date"].strip(), "%m/%d/%Y").date()
                v = float(row["Price"].strip().replace(",", ""))
                points.append((d, v))
            except (ValueError, KeyError):
                continue
    return sorted(points)


def _parse_icap() -> list[tuple[date, float]]:
    """Biweekly UK ETS auction prices from ICAP."""
    if not ICAP_CSV.exists():
        return []
    points = []
    with open(ICAP_CSV, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # skip group header row
        next(reader)  # skip column names row
        for row in reader:
            if len(row) < 5 or not row[0].strip() or not row[4].strip():
                continue
            try:
                d = date.fromisoformat(row[0].strip())
                v = float(row[4].strip())
                points.append((d, v))
            except (ValueError, TypeError):
                continue
    return sorted(points)


def _merge_anchors(primary: list[tuple[date, float]],
                   secondary: list[tuple[date, float]]) -> list[tuple[date, float]]:
    """Merge two anchor lists. Primary wins on same date; secondary fills gaps."""
    combined = dict(secondary)
    combined.update(dict(primary))  # primary overwrites
    return sorted(combined.items())


def _interpolate(anchor_points: list[tuple[date, float]]) -> dict[str, float]:
    """Linearly interpolate between anchor points to produce a daily series."""
    if not anchor_points:
        return {}
    result = {}
    for i in range(len(anchor_points) - 1):
        d0, v0 = anchor_points[i]
        d1, v1 = anchor_points[i + 1]
        days = (d1 - d0).days
        if days <= 0:
            continue
        for offset in range(days):
            d = d0 + timedelta(days=offset)
            frac = offset / days
            result[d.isoformat()] = round(v0 + frac * (v1 - v0), 2)
    last_date, last_val = anchor_points[-1]
    result[last_date.isoformat()] = round(last_val, 2)
    return result


def get_carbon_prices(date_from=None, date_to=None) -> dict[str, float]:
    """
    Return {date_str: gbp_per_tonne} for all available dates.

    Merges Investing.com weekly data (primary) with ICAP auction data
    (secondary), linearly interpolated to daily resolution.
    """
    investing = _parse_investing()
    icap = _parse_icap()
    anchors = _merge_anchors(investing, icap)
    return _interpolate(anchors)


def get_carbon_for_date(date_str: str) -> float:
    """
    Return £/tonne CO₂ for a given date.

    Uses interpolated data where available, falls back to annual average.
    """
    prices = get_carbon_prices()
    if date_str in prices:
        return prices[date_str]
    year = int(date_str[:4])
    return CARBON_ANNUAL_AVERAGES.get(year, 40.0)


if __name__ == "__main__":
    prices = get_carbon_prices()
    print(f"Total daily prices: {len(prices)}")
    if prices:
        dates = sorted(prices)
        print(f"Range: {dates[0]} to {dates[-1]}")
        for yr in [2022, 2023, 2024, 2025, 2026]:
            yr_prices = {d: v for d, v in prices.items() if d.startswith(str(yr))}
            if yr_prices:
                vals = list(yr_prices.values())
                print(f"  {yr}: mean £{sum(vals)/len(vals):.1f}  "
                      f"min £{min(vals):.0f}  max £{max(vals):.0f}  ({len(vals)} days)")
