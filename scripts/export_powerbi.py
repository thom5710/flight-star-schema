"""
Export the star schema from flights.duckdb to parquet files for Power BI Desktop
(Get Data -> Parquet, or Get Data -> Folder on outputs/powerbi/).

What gets exported, and why:
  - every dimension table, whole
  - fct_route_month, whole (route x carrier x month; small enough for import mode)
  - fct_flight for the most recent 12 months only, by default

Power BI Desktop's import mode can hold 45M rows, but the file gets large, refreshes
slowly and is hard to share. The dashboard's trend pages read the monthly aggregate
across the full window; only the time-of-day and single-flight pages need flight
detail, and recent detail answers those. Pass --all-flights to export everything.

Usage:
  python scripts/export_powerbi.py
  python scripts/export_powerbi.py --all-flights
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("WAREHOUSE_PATH", ROOT / "flights.duckdb"))
OUT = ROOT / "outputs" / "powerbi"

TABLES = ["dim_date", "dim_time_of_day", "dim_airport", "dim_carrier", "dim_route", "fct_route_month"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--all-flights", action="store_true")
    args = p.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)

    for t in TABLES:
        dest = OUT / f"{t}.parquet"
        con.execute(f"COPY marts.{t} TO '{dest}' (FORMAT parquet, COMPRESSION zstd)")
        print(f"{dest.name}: {con.execute(f'select count(*) from marts.{t}').fetchone()[0]:,} rows")

    where = "" if args.all_flights else """
        where date_key >= (
            select cast(strftime(date_trunc('month', max(full_date)) - interval 11 month, '%Y%m%d') as integer)
            from marts.dim_date d
            where d.date_key in (select distinct date_key from marts.fct_flight)
        )"""
    dest = OUT / "fct_flight.parquet"
    # flight_id and tail_number are long unique strings that the dashboard never uses,
    # and they are most of the file size, so they stay in the warehouse.
    con.execute(f"COPY (select * exclude (flight_id, tail_number) from marts.fct_flight {where}) TO '{dest}' (FORMAT parquet, COMPRESSION zstd)")
    n = con.execute(f"select count(*) from '{dest}'").fetchone()[0]
    print(f"{dest.name}: {n:,} rows ({'all months' if args.all_flights else 'latest 12 months'})")


if __name__ == "__main__":
    main()
