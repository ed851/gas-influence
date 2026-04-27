"""
Clean N2EX day-ahead hourly prices:
  1. Deduplicate on start_time — keep single value if duplicates exist
  2. Parse start_time to a sortable key
  3. Produce list sorted by start_time

Note: UTC boundary quirk (last ~23 hrs of Jun 30 / Dec 31 missing between
quarterly windows) is accepted — percentages use actual denominator, so the
coverage gap self-corrects.
"""

import json
from pathlib import Path


def clean_n2ex(raw: list[dict]) -> list[dict]:
    """Deduplicate and sort N2EX hourly records."""
    index: dict[str, dict] = {}
    dupes = 0
    for r in raw:
        key = r["start_time"]
        if key in index:
            dupes += 1
        index[key] = r

    deduped = sorted(index.values(), key=lambda r: r["start_time"])
    if dupes:
        print(f"  [clean_n2ex] Removed {dupes} duplicate start_time entries")
    print(f"  [clean_n2ex] {len(raw)} → {len(deduped)} records after deduplication")
    return deduped


def clean_and_save(in_path: Path, out_path: Path) -> list[dict]:
    raw = json.loads(in_path.read_text())
    cleaned = clean_n2ex(raw)
    out_path.write_text(json.dumps(cleaned, indent=2))
    print(f"Saved {len(cleaned)} clean N2EX records to {out_path}")
    return cleaned


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "data"
    clean_and_save(data_dir / "n2ex_raw.json", data_dir / "n2ex_clean.json")
