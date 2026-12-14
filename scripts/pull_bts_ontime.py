"""
Download BTS Reporting Carrier On-Time Performance data, one month at a time.

Source: Bureau of Transportation Statistics, TranStats
        https://www.transtats.bts.gov/ONTIME/
Files:  the "pre-zipped" monthly extracts BTS publishes for every month since 1987.

For each month this script:
  1. downloads the zip (skips months already on disk),
  2. reads the CSV inside with DuckDB and keeps only the columns the warehouse uses,
  3. writes data/raw/ontime/year=YYYY/month=M/flights.parquet,
  4. records the zip's SHA-256 and the row count in data/raw/ontime/_manifest.csv.

Why parquet partitioned by year/month: a month is the unit BTS publishes, so a
re-pull only rewrites the months that changed, and DuckDB can skip whole folders
when a query filters on year or month.

Usage:
  python scripts/pull_bts_ontime.py                     # Jan 2019 to the latest month BTS has
  python scripts/pull_bts_ontime.py --start 2024-01 --end 2024-03
  python scripts/pull_bts_ontime.py --from-dir data/raw/zips
      # use zips already downloaded by hand from the TranStats page (Prezipped File)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb
import requests

BASE_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "raw" / "ontime"
MANIFEST = OUT_DIR / "_manifest.csv"

# The BTS file has 109 columns. These are the ones the star schema needs.
# Everything about diverted-flight landings (Div1..Div5 columns) is left out.
KEEP_COLUMNS = [
    "FlightDate", "Reporting_Airline", "DOT_ID_Reporting_Airline",
    "Flight_Number_Reporting_Airline", "Tail_Number",
    "OriginAirportID", "Origin", "DestAirportID", "Dest",
    "CRSDepTime", "DepTime", "DepDelay", "DepDel15",
    "TaxiOut", "TaxiIn",
    "CRSArrTime", "ArrTime", "ArrDelay", "ArrDel15",
    "Cancelled", "CancellationCode", "Diverted",
    "CRSElapsedTime", "ActualElapsedTime", "AirTime", "Distance",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]

# BTS publishes no lender or bank data in this file, so there is nothing to drop
# for the portfolio's no-bank-names rule. The list is kept for consistency with
# the other repos' pull scripts.
DROP_COLUMNS: list[str] = []


def months_between(start: dt.date, end: dt.date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def parquet_path(year: int, month: int) -> Path:
    return OUT_DIR / f"year={year}" / f"month={month}" / "flights.parquet"


def download(year: int, month: int, session: requests.Session) -> bytes | None:
    """Return the zip bytes, or None if BTS hasn't published that month yet."""
    url = BASE_URL.format(year=year, month=month)
    # BTS's server is slow and sometimes drops connections; retry a few times.
    for attempt in range(4):
        try:
            r = session.get(url, timeout=300)
        except requests.RequestException as exc:
            print(f"  attempt {attempt + 1} failed: {exc}", file=sys.stderr)
            continue
        if r.status_code == 404:
            return None
        r.raise_for_status()
        # A missing month sometimes comes back as a small HTML page instead of a 404.
        if not r.content.startswith(b"PK"):
            return None
        return r.content
    raise RuntimeError(f"Could not download {url} after 4 attempts")


def to_parquet(zip_bytes: bytes, dest: Path) -> int:
    """Extract the CSV, keep KEEP_COLUMNS, write parquet. Returns the row count."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = zf.extract(csv_name, tmp)
            dest.parent.mkdir(parents=True, exist_ok=True)
            cols = ", ".join(f'"{c}"' for c in KEEP_COLUMNS if c not in DROP_COLUMNS)
            con = duckdb.connect()
            # all_varchar keeps the raw file faithful; types are set in dbt staging,
            # where the casting rules are visible and tested.
            con.execute(
                f"""
                COPY (
                    SELECT {cols}
                    FROM read_csv('{csv_path}', header = true, all_varchar = true)
                ) TO '{dest}' (FORMAT parquet, COMPRESSION zstd)
                """
            )
            return con.execute(f"SELECT count(*) FROM '{dest}'").fetchone()[0]


def append_manifest(row: dict) -> None:
    new = not MANIFEST.exists()
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


ZIP_NAME = re.compile(r"_(\d{4})_(\d{1,2})\.zip$")


def load_local_zips(zip_dir: Path, force: bool) -> None:
    """Convert zips downloaded by hand. Year and month come from the file name."""
    zips = sorted(zip_dir.glob("*.zip"))
    if not zips:
        sys.exit(f"No .zip files in {zip_dir}")
    for z in zips:
        m = ZIP_NAME.search(z.name)
        if not m:
            print(f"{z.name}: name doesn't end in _YYYY_M.zip, skipping")
            continue
        year, month = int(m.group(1)), int(m.group(2))
        dest = parquet_path(year, month)
        if dest.exists() and not force:
            print(f"{year}-{month:02d}: already converted, skipping")
            continue
        data = z.read_bytes()
        rows = to_parquet(data, dest)
        append_manifest({
            "year": year, "month": month, "rows": rows,
            "zip_sha256": hashlib.sha256(data).hexdigest(),
            "zip_bytes": len(data),
            "pulled_at": dt.datetime.fromtimestamp(z.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
            "source_url": f"manual download: {z.name}",
        })
        print(f"{year}-{month:02d}: {rows:,} flights written")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--start", default="2019-01", help="first month, YYYY-MM")
    p.add_argument("--end", default=None, help="last month, YYYY-MM (default: this month)")
    p.add_argument("--force", action="store_true", help="re-download months already on disk")
    p.add_argument("--from-dir", type=Path, default=None,
                   help="convert zips already downloaded into this folder instead of downloading")
    args = p.parse_args()

    if args.from_dir:
        load_local_zips(args.from_dir, args.force)
        return

    start = dt.date.fromisoformat(args.start + "-01")
    end = dt.date.fromisoformat(args.end + "-01") if args.end else dt.date.today()

    session = requests.Session()
    session.headers["User-Agent"] = "flight-delay-warehouse data pull (portfolio project)"

    for year, month in months_between(start, end):
        dest = parquet_path(year, month)
        if dest.exists() and not args.force:
            print(f"{year}-{month:02d}: already on disk, skipping")
            continue
        print(f"{year}-{month:02d}: downloading ...", flush=True)
        data = download(year, month, session)
        if data is None:
            # BTS publishes about two months behind; the first missing month is the end.
            print(f"{year}-{month:02d}: not published yet, stopping")
            break
        rows = to_parquet(data, dest)
        append_manifest({
            "year": year, "month": month, "rows": rows,
            "zip_sha256": hashlib.sha256(data).hexdigest(),
            "zip_bytes": len(data),
            "pulled_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "source_url": BASE_URL.format(year=year, month=month),
        })
        print(f"{year}-{month:02d}: {rows:,} flights written")


if __name__ == "__main__":
    main()
