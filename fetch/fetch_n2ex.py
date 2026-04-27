"""
Fetch N2EX day-ahead hourly prices from the Modo API.

Strategy: quarterly batches to stay within the 5,000-record limit.
Note: UTC boundary quirk means last ~23 hours of June 30 / Dec 31 may fall
between windows. Acceptable gap — percentages use actual denominator.
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import MODO_API_KEY, MODO_BASE_URL, N2EX_FETCH_LIMIT

ENDPOINT = "/gb/n2ex/day-ahead-hourly/prices"


def _quarter_windows(date_from: date, date_to: date) -> list[tuple[date, date]]:
    """Split date range into quarterly chunks."""
    windows = []
    cursor = date_from
    while cursor < date_to:
        # End of quarter: last day of Mar / Jun / Sep / Dec
        q_ends = [
            date(cursor.year, 3, 31),
            date(cursor.year, 6, 30),
            date(cursor.year, 9, 30),
            date(cursor.year, 12, 31),
        ]
        window_end = next((d for d in q_ends if d >= cursor), date(cursor.year, 12, 31))
        window_end = min(window_end, date_to)
        windows.append((cursor, window_end))
        cursor = window_end + timedelta(days=1)
    return windows


def fetch_n2ex(date_from: date, date_to: date) -> list[dict]:
    """Return raw N2EX records (list of {start_time, price}) for the date range."""
    if not MODO_API_KEY:
        raise ValueError("MODO_API_KEY is not set. Export it as an environment variable.")

    headers = {"X-Token": MODO_API_KEY}
    all_records: list[dict] = []

    for window_start, window_end in _quarter_windows(date_from, date_to):
        params = {
            "date_from": window_start.isoformat(),
            "date_to": window_end.isoformat(),
            "limit": N2EX_FETCH_LIMIT,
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
        all_records.extend(records)
        print(f"  N2EX {window_start} → {window_end}: {len(records)} records")

    return all_records


def fetch_and_save(date_from: date, date_to: date, out_path: Path) -> list[dict]:
    """Fetch N2EX data and merge with any existing cache at out_path."""
    existing: list[dict] = []
    if out_path.exists():
        existing = json.loads(out_path.read_text())
        print(f"Loaded {len(existing)} existing N2EX records from cache")

    new_records = fetch_n2ex(date_from, date_to)

    # Merge: index by start_time, new records overwrite
    index = {r["start_time"]: r for r in existing}
    for r in new_records:
        index[r["start_time"]] = r

    merged = sorted(index.values(), key=lambda r: r["start_time"])
    out_path.write_text(json.dumps(merged, indent=2))
    print(f"Saved {len(merged)} N2EX records to {out_path}")
    return merged


if __name__ == "__main__":
    from datetime import date

    out = Path(__file__).resolve().parents[1] / "data" / "n2ex_raw.json"
    records = fetch_and_save(date(2023, 1, 1), date.today(), out)
    print(f"Total N2EX records: {len(records)}")
