"""
Build a small SYNTHETIC dataset in the exact shape of the BTS files, so the dbt
models and tests can run in seconds without the 3 GB download (and in CI).

Nothing here is real flight data. It is only for testing the pipeline.

It deliberately includes the awkward cases the models have to handle:
  - a carrier code reused by a different airline (Type 2 join, see dim_carrier)
  - CRSDepTime = 2400 (midnight, written BTS-style)
  - cancelled flights with a cancellation code and no times
  - a diverted flight
  - delay causes that add up to the arrival delay

Usage:  python tests/make_fixture.py      -> writes tests/fixtures/
"""

from __future__ import annotations

import datetime as dt
import random
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent / "fixtures"
RAW = OUT / "raw" / "ontime"
REF = OUT / "reference"

AIRPORTS = {  # BTS-style id: (code, description)
    13930: ("ORD", "Chicago, IL: Chicago O'Hare International"),
    12953: ("LGA", "New York, NY: LaGuardia"),
    12892: ("LAX", "Los Angeles, CA: Los Angeles International"),
    11298: ("DFW", "Dallas/Fort Worth, TX: Dallas/Fort Worth International"),
    14771: ("SFO", "San Francisco, CA: San Francisco International"),
}
CARRIER_HISTORY = [
    ("AA", "American Airlines Inc. (1960 - )"),
    ("XX", "Old Regional Air (Merged into AA 6/23.) (2010 - 2023)"),
    ("XX", "New Fixture Airways (2024 - )"),        # same code, new airline
    ("ZZ", "Never Flies Here Inc. (1990 - 2001)"),   # should be filtered out of dim_carrier
]


def hhmm(minutes: int) -> str:
    minutes %= 24 * 60
    return f"{minutes // 60:02d}{minutes % 60:02d}"


def main() -> None:
    random.seed(531)
    REF.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [{"Code": k, "Description": v[1]} for k, v in AIRPORTS.items()]
    ).to_csv(REF / "l_airport_id.csv", index=False)
    pd.DataFrame(CARRIER_HISTORY, columns=["Code", "Description"]).to_csv(
        REF / "l_carrier_history.csv", index=False
    )

    ids = list(AIRPORTS)
    for year, month in [(2023, 12), (2024, 1), (2024, 2)]:
        rows = []
        day = dt.date(year, month, 1)
        while day.month == month:
            for n in range(40):
                o, d = random.sample(ids, 2)
                carrier = random.choice(["AA", "XX"])
                dep = random.randint(5 * 60, 23 * 60)
                if n == 0:
                    dep = 24 * 60  # "2400" midnight case
                dist = random.randint(300, 2500)
                sched_elapsed = dist // 8 + 30
                cancelled = random.random() < 0.03
                diverted = not cancelled and random.random() < 0.005
                dep_delay = None if cancelled else random.choice([-5, -2, 0, 3, 10, 25, 60, 120])
                arr_delay = None if (cancelled or diverted) else dep_delay + random.randint(-10, 10)
                causes = [None] * 5
                if arr_delay is not None and arr_delay >= 15:
                    # split arr_delay across the five causes so they sum exactly
                    cuts = sorted(random.randint(0, arr_delay) for _ in range(4))
                    parts = [b - a for a, b in zip([0] + cuts, cuts + [arr_delay])]
                    causes = parts
                rows.append({
                    "FlightDate": day.isoformat(),
                    "Reporting_Airline": carrier,
                    "DOT_ID_Reporting_Airline": "19805",
                    "Flight_Number_Reporting_Airline": str(100 + n),
                    "Tail_Number": f"N{random.randint(100, 999)}XX",
                    "OriginAirportID": str(o), "Origin": AIRPORTS[o][0],
                    "DestAirportID": str(d), "Dest": AIRPORTS[d][0],
                    "CRSDepTime": "2400" if dep == 24 * 60 else hhmm(dep),
                    "DepTime": "" if cancelled else hhmm(dep + dep_delay),
                    "DepDelay": "" if dep_delay is None else f"{dep_delay:.2f}",
                    "DepDel15": "" if dep_delay is None else ("1.00" if dep_delay >= 15 else "0.00"),
                    "TaxiOut": "" if cancelled else "15.00",
                    "TaxiIn": "" if (cancelled or diverted) else "7.00",
                    "CRSArrTime": hhmm(dep + sched_elapsed),
                    "ArrTime": "" if arr_delay is None else hhmm(dep + sched_elapsed + arr_delay),
                    "ArrDelay": "" if arr_delay is None else f"{arr_delay:.2f}",
                    "ArrDel15": "" if arr_delay is None else ("1.00" if arr_delay >= 15 else "0.00"),
                    "Cancelled": "1.00" if cancelled else "0.00",
                    "CancellationCode": random.choice("ABCD") if cancelled else "",
                    "Diverted": "1.00" if diverted else "0.00",
                    "CRSElapsedTime": f"{sched_elapsed:.2f}",
                    "ActualElapsedTime": "" if arr_delay is None else f"{sched_elapsed + arr_delay - dep_delay:.2f}",
                    "AirTime": "" if arr_delay is None else f"{sched_elapsed - 22:.2f}",
                    "Distance": f"{dist:.2f}",
                    "CarrierDelay": "" if causes[0] is None else f"{causes[0]:.2f}",
                    "WeatherDelay": "" if causes[1] is None else f"{causes[1]:.2f}",
                    "NASDelay": "" if causes[2] is None else f"{causes[2]:.2f}",
                    "SecurityDelay": "" if causes[3] is None else f"{causes[3]:.2f}",
                    "LateAircraftDelay": "" if causes[4] is None else f"{causes[4]:.2f}",
                })
            day += dt.timedelta(days=1)
        dest = RAW / f"year={year}" / f"month={month}" / "flights.parquet"
        dest.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).astype("string").to_parquet(dest, index=False)
        print(f"{dest.relative_to(OUT)}: {len(rows)} rows")


if __name__ == "__main__":
    main()
