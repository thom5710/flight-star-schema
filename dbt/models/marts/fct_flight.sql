-- Grain: one scheduled flight leg (cancelled and diverted flights included,
-- so cancellation rates can be computed from this table alone).

with f as (
    select * from {{ ref('stg_flights') }}
)

select
    -- keys
    f.flight_id,
    cast(strftime(f.flight_date, '%Y%m%d') as integer)  as date_key,
    f.sched_dep_hour                                    as time_of_day_key,
    f.origin_airport_id                                 as origin_airport_key,
    f.dest_airport_id                                   as dest_airport_key,
    r.route_key,
    c.carrier_key,

    -- degenerate dimensions (identifiers with no attributes of their own)
    f.flight_number,
    f.tail_number,

    -- status
    f.is_cancelled,
    case f.cancellation_code
        when 'A' then 'Carrier'
        when 'B' then 'Weather'
        when 'C' then 'National Air System'
        when 'D' then 'Security'
    end                                                 as cancellation_reason,
    f.is_diverted,
    f.is_dep_delayed_15,
    f.is_arr_delayed_15,

    -- measures (minutes unless noted)
    f.dep_delay_min,
    f.arr_delay_min,
    f.taxi_out_min,
    f.taxi_in_min,
    f.air_time_min,
    f.sched_elapsed_min,
    f.actual_elapsed_min,
    f.distance_miles,
    f.carrier_delay_min,
    f.weather_delay_min,
    f.nas_delay_min,
    f.security_delay_min,
    f.late_aircraft_delay_min
from f
left join {{ ref('dim_route') }} r
    on  r.origin_airport_key = f.origin_airport_id
    and r.dest_airport_key   = f.dest_airport_id
-- Type 2 lookup: the carrier version that was valid on the flight date.
left join {{ ref('dim_carrier') }} c
    on  c.carrier_code = f.carrier_code
    and f.flight_date between c.valid_from and c.valid_to
