"""
Fetch gas SAP (System Average Price) from the Modo API.

Strategy: annual batches.
Multiple records per day — keep the latest applicableAt per applicableFor date.
Unit returned: p/kWh. Multiply by 10 for £/MWh thermal.
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import MODO_API_KEY, MODO_BASE_URL, GAS_FETCH_LIMIT

ENDPOINT = "/gb/national-grid/system/gas-prices"


def _annual_windows(date_from: date, date_to: date) -> list[tuple[date, date]]:
    windows = []
    cursor = date_from
    while cursor < date_to:
        year_end = date(cursor.year, 12, 31)
        window_end = min(year_end, date_to)
        windows.append((cursor, window_end))
        cursor = date(cursor.year + 1, 1, 1)
    return windows


def fetch_gas_sap(date_from: date, date_to: date) -> dict[str, float]:
    """
    Return {date_str: sap_p_kwh} keeping the latest record per day.
    date_str format: "YYYY-MM-DD"
    """
    if not MODO_API_KEY:
        raise ValueError("MODO_API_KEY is not set.")

    headers = {"X-Token": MODO_API_KEY}
    # day → (applicableAt, value)
    best: dict[str, tuple[str, float]] = {}

    for window_start, window_end in _annual_windows(date_from, date_to):
        params = {
            "date_from": window_start.isoformat(),
            "date_to": window_end.isoformat(),
            "limit": GAS_FETCH_LIMIT,
        }
        resp = requests.get(
            f"{MODO_BASE_URL}{ENDPOINT}",
            headers=headers,
            params=params,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        records = data if isinstance(data, list) else data.get("data", data.get("results", []))

        for r in records:
            day = r["applicableFor"][:10]          # "YYYY-MM-DD"
            applicable_at = r.get("applicableAt", "")
            value = float(r["value"])
            if day not in best or applicable_at > best[day][0]:
                best[day] = (applicable_at, value)

        print(f"  Gas SAP {window_start} → {window_end}: {len(records)} raw records")

    return {day: v for day, (_, v) in best.items()}


def fetch_and_save(date_from: date, date_to: date, out_path: Path) -> dict[str, float]:
    """Fetch gas SAP and merge with existing cache."""
    existing: dict[str, float] = {}
    if out_path.exists():
        existing = json.loads(out_path.read_text())
        print(f"Loaded {len(existing)} existing gas SAP records from cache")

    new_data = fetch_gas_sap(date_from, date_to)

    merged = {**existing, **new_data}   # new overwrites existing for same date
    out_path.write_text(json.dumps(dict(sorted(merged.items())), indent=2))
    print(f"Saved {len(merged)} gas SAP records to {out_path}")
    return merged


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "gas_raw.json"
    data = fetch_and_save(date(2023, 1, 1), date.today(), out)
    print(f"Total gas SAP days: {len(data)}")
