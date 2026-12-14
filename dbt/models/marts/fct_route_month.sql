-- Aggregate fact. Grain: route x carrier x month.
--
-- Why it exists: the dashboard mostly asks monthly, route-level questions. Answering
-- those from 45M flight rows means scanning all of them every time a filter changes.
-- This table is a few hundred thousand rows, small enough for Power BI import mode,
-- and it is built from fct_flight so the two can't disagree
-- (tested in tests/assert_route_month_reconciles.sql).
--
-- Delay totals are kept as sums and counts, not averages, so they can be rolled up
-- further (to airport, carrier or year) without averaging averages.

select
    d.month_start_date_key                                 as month_date_key,
    f.route_key,
    f.carrier_key,
    f.origin_airport_key,
    f.dest_airport_key,

    count(*)                                               as scheduled_flights,
    count(*) filter (where f.is_cancelled)                 as cancelled_flights,
    count(*) filter (where f.is_diverted)                  as diverted_flights,
    count(*) filter (where not f.is_cancelled and not f.is_diverted) as completed_flights,
    count(*) filter (where f.is_arr_delayed_15)            as arr_delayed_15_flights,

    -- Sum of positive arrival delay only, so early arrivals don't cancel out late ones.
    sum(greatest(f.arr_delay_min, 0))                      as arr_delay_min_total,
    sum(f.carrier_delay_min)                               as carrier_delay_min,
    sum(f.weather_delay_min)                               as weather_delay_min,
    sum(f.nas_delay_min)                                   as nas_delay_min,
    sum(f.security_delay_min)                              as security_delay_min,
    sum(f.late_aircraft_delay_min)                         as late_aircraft_delay_min
from {{ ref('fct_flight') }} f
join {{ ref('dim_date') }} d using (date_key)
group by all
