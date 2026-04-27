"""
Clean gas SAP data:
  1. Filter out-of-range values (≤0 or >30 p/kWh)
  2. Replace known anomalies (e.g. 2024-07-25 returned 72.82 p/kWh)
  3. Carry forward Dec 30 to Dec 31 where missing
  4. Linearly interpolate short gaps (≤ GAS_INTERP_MAX_GAP days)
     — covers Easter bank holidays and similar OCM closures
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import GAS_SAP_MIN_VALID, GAS_SAP_MAX_VALID, GAS_INTERP_MAX_GAP


def _date_range(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def clean_gas_sap(raw: dict[str, float]) -> dict[str, float]:
    """
    Accept {date_str: p_kwh}, return cleaned {date_str: p_kwh}.
    """
    cleaned: dict[str, float] = {}
    anomalies: list[str] = []

    # Step 1: filter obviously bad values
    for day, value in raw.items():
        if GAS_SAP_MIN_VALID < value <= GAS_SAP_MAX_VALID:
            cleaned[day] = value
        else:
            anomalies.append(day)
            print(f"  [clean_gas] Removed anomaly {day}: {value} p/kWh")

    if not cleaned:
        return cleaned

    all_days = sorted(cleaned)
    start_date = date.fromisoformat(all_days[0])
    end_date = date.fromisoformat(all_days[-1])

    # Step 2: carry forward Dec 30 → Dec 31 where Dec 31 is missing
    for year in range(start_date.year, end_date.year + 1):
        dec31 = f"{year}-12-31"
        dec30 = f"{year}-12-30"
        if dec31 not in cleaned and dec30 in cleaned:
            cleaned[dec31] = cleaned[dec30]
            print(f"  [clean_gas] Carried forward {dec30} → {dec31}: {cleaned[dec31]:.4f}")

    # Step 3: linear interpolation for short gaps
    sorted_days = sorted(cleaned)
    sorted_dates = [date.fromisoformat(d) for d in sorted_days]
    cleaned_set = set(sorted_days)

    prev_date: date | None = None
    prev_val: float | None = None

    for ref_date, ref_val in zip(sorted_dates, [cleaned[d] for d in sorted_days]):
        if prev_date is not None:
            gap_days = (ref_date - prev_date).days - 1
            if 0 < gap_days <= GAS_INTERP_MAX_GAP:
                for i in range(1, gap_days + 1):
                    fill_date = prev_date + timedelta(days=i)
                    fill_str = fill_date.isoformat()
                    if fill_str not in cleaned_set:
                        frac = i / (gap_days + 1)
                        interp_val = prev_val + frac * (ref_val - prev_val)
                        cleaned[fill_str] = round(interp_val, 6)
                        print(f"  [clean_gas] Interpolated {fill_str}: {interp_val:.4f} p/kWh")
            elif gap_days > GAS_INTERP_MAX_GAP:
                print(
                    f"  [clean_gas] WARNING: gap of {gap_days} days ending {ref_date} — "
                    "needs manual review"
                )
        prev_date = ref_date
        prev_val = ref_val

    print(f"  [clean_gas] {len(raw)} → {len(cleaned)} records after cleaning "
          f"({len(anomalies)} removed, gaps interpolated)")
    return dict(sorted(cleaned.items()))


def clean_and_save(in_path: Path, out_path: Path) -> dict[str, float]:
    raw = json.loads(in_path.read_text())
    cleaned = clean_gas_sap(raw)
    out_path.write_text(json.dumps(cleaned, indent=2))
    print(f"Saved {len(cleaned)} cleaned gas SAP records to {out_path}")
    return cleaned


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parents[1] / "data"
    clean_and_save(data_dir / "gas_raw.json", data_dir / "gas_clean.json")
