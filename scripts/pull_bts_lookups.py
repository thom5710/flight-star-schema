"""
Download the BTS lookup tables the dimensions are built from.

  L_AIRPORT_ID       BTS airport ID -> "City, ST: Airport Name"
  L_CARRIER_HISTORY  carrier code   -> "Carrier Name (start year - end year)"

These are small (a few hundred KB), so they are written to data/reference/ and
committed. That way the dimension tables can be rebuilt and reviewed without
re-downloading anything.

Why L_CARRIER_HISTORY and not L_UNIQUE_CARRIERS: the history table keeps one row
per period a code was in use, with the years in the description. That is what
dim_carrier's Type 2 history is built from, so every version of a carrier traces
back to a BTS record instead of a rule I made up.

Usage:
  python scripts/pull_bts_lookups.py
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import requests

LOOKUP_URL = "https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_{name}"
# TranStats scrambles the table names in its lookup links (a letter rotation), so the
# plain names like Y_CARRIER_HISTORY return 404. These are the names its own download
# page links to, checked Dec 16, 2026.
TABLES = {
    "NVecbeg_VQ": "l_airport_id.csv",            # L_AIRPORT_ID
    "PNeeVRe_UVfgbel": "l_carrier_history.csv",  # L_CARRIER_HISTORY
}
OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "flight-delay-warehouse data pull (portfolio project)"
    for name, filename in TABLES.items():
        r = session.get(LOOKUP_URL.format(name=name), timeout=120)
        r.raise_for_status()
        # Some airport names have accented letters saved in Windows-1252, not UTF-8.
        try:
            text = r.content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = r.content.decode("cp1252")
        if not text.startswith('"Code"') and not text.startswith("Code"):
            raise RuntimeError(f"{name}: unexpected response, first line was {text[:80]!r}")
        (OUT_DIR / filename).write_text(text, encoding="utf-8")
        print(f"{filename}: {text.count(chr(10)):,} lines")
    (OUT_DIR / "_pulled_at.txt").write_text(dt.date.today().isoformat() + "\n")


if __name__ == "__main__":
    main()
