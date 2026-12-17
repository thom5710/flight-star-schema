"""Delay minutes per scheduled flight, by cause and year (January to October of each year).

Writes outputs/tables/delay_minutes_by_cause_year.csv from flights.duckdb.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "tables" / "delay_minutes_by_cause_year.csv"

SQL = """
select
    d.year,
    count(*) as scheduled_flights,
    round(100 * avg(case when not f.is_cancelled and not f.is_diverted
                         and not coalesce(f.is_arr_delayed_15, false) then 1 else 0 end), 1) as on_time_pct,
    round(sum(f.late_aircraft_delay_min) / count(*), 2) as late_aircraft_min,
    round(sum(f.carrier_delay_min) / count(*), 2) as carrier_min,
    round(sum(f.nas_delay_min) / count(*), 2) as air_traffic_system_min,
    round(sum(f.weather_delay_min) / count(*), 2) as weather_min,
    round(sum(f.security_delay_min) / count(*), 2) as security_min,
    round(100.0 * count(*) filter (where f.cancellation_reason = 'National Air System') / count(*), 2)
        as air_traffic_system_cancel_pct
from marts.fct_flight f
join marts.dim_date d using (date_key)
where d.month <= 10
group by 1
order by 1
"""

con = duckdb.connect(str(ROOT / "flights.duckdb"), read_only=True)
df = con.sql(SQL).df()
OUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT, index=False)
print(df.to_string(index=False))
