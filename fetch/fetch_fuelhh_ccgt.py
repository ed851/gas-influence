"""
Fetch CCGT half-hourly generation from Modo API for multiple years.
Uses monthly batches to stay within timeout limits.
Outputs: data/fuelhh_ccgt_{year}.json per year.
"""
import sys, json, requests, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import MODO_API_KEY, MODO_BASE_URL

ENDPOINT = f"{MODO_BASE_URL}/gb/elexon/system/fuelhh"
HEADERS  = {"X-Token": MODO_API_KEY}
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def month_windows(year):
    """Return list of (date_from_str, date_to_str) monthly windows for the year."""
    windows = []
    d = date(year, 1, 1)
    end = date(2026, 4, 28) if year == 2026 else date(year + 1, 1, 1)
    while d < end:
        # next month start
        if d.month == 12:
            nxt = date(d.year + 1, 1, 1)
        else:
            nxt = date(d.year, d.month + 1, 1)
        nxt = min(nxt, end)
        windows.append((f"{d}T00:00:00", f"{nxt}T00:00:00"))
        d = nxt
    return windows


def fetch_month(year, d_from, d_to, offset):
    """Fetch one page of FUELHH for a month window."""
    for attempt in range(3):
        try:
            r = requests.get(ENDPOINT, headers=HEADERS,
                             params={"publish_date_from": d_from,
                                     "publish_date_to": d_to,
                                     "limit": 10000, "offset": offset},
                             timeout=90)
            data = r.json()
            results = data.get("results", [])
            count   = data.get("count", 0)
            ccgt    = [{"settlementDate": rec["settlementDate"],
                        "settlementPeriod": rec["settlementPeriod"],
                        "generation": rec["generation"]}
                       for rec in results if rec.get("fuelType") == "CCGT"]
            return year, d_from, offset, count, ccgt
        except Exception as e:
            if attempt == 2:
                print(f"  FAILED {year} {d_from} offset={offset}: {e}")
                return year, d_from, offset, 0, []
            time.sleep(2)


def fetch_year(year):
    out_path = DATA_DIR / f"fuelhh_ccgt_{year}.json"
    if out_path.exists():
        print(f"  {year}: already exists, skipping")
        return

    print(f"  {year}: fetching...")
    windows = month_windows(year)

    # Build task list: first fetch offset=0 to get count, then remaining pages
    tasks = [(year, d_from, d_to, 0) for d_from, d_to in windows]
    all_ccgt = []
    extra_tasks = []

    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = {ex.submit(fetch_month, *t): t for t in tasks}
        for fut in as_completed(futures):
            yr, d_from, offset, count, ccgt = fut.result()
            all_ccgt.extend(ccgt)
            # Queue additional pages if count > 10000
            pages = (count + 9999) // 10000
            for p in range(1, pages):
                extra_tasks.append((yr, d_from, futures[fut][2], p * 10000))

    # Fetch extra pages
    if extra_tasks:
        with ThreadPoolExecutor(max_workers=6) as ex:
            futures = [ex.submit(fetch_month, *t) for t in extra_tasks]
            for fut in as_completed(futures):
                _, _, _, _, ccgt = fut.result()
                all_ccgt.extend(ccgt)

    # Deduplicate on (settlementDate, settlementPeriod)
    seen = {}
    for rec in all_ccgt:
        key = (rec["settlementDate"], rec["settlementPeriod"])
        seen[key] = rec
    deduped = sorted(seen.values(), key=lambda r: (r["settlementDate"], r["settlementPeriod"]))

    out_path.write_text(json.dumps(deduped, indent=2))
    print(f"  {year}: saved {len(deduped)} CCGT records → {out_path.name}")


if __name__ == "__main__":
    years = [int(y) for y in sys.argv[1:]] if len(sys.argv) > 1 else [2022, 2023, 2024, 2026]
    print(f"Fetching CCGT FUELHH for years: {years}")
    for year in years:
        fetch_year(year)
    print("Done.")
