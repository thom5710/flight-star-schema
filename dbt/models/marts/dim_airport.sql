-- Airports that appear in the flight data. Role-played in the fact table as
-- origin_airport_key and dest_airport_key, so one table serves both.
--
-- Key choice: BTS's AirportID is already a stable integer that never gets reused,
-- while the three-letter code can move between airports over the years. So the
-- BTS ID is the key and the code is an attribute.

with used as (
    select origin_airport_id as airport_id, origin_code as airport_code, flight_date from {{ ref('stg_flights') }}
    union all
    select dest_airport_id, dest_code, flight_date from {{ ref('stg_flights') }}
),

latest_code as (
    -- If an ID's code changed during the window, show the most recent one.
    select airport_id, arg_max(airport_code, flight_date) as airport_code
    from used
    group by airport_id
)

select
    c.airport_id                as airport_key,
    c.airport_code,
    a.airport_name,
    a.city,
    a.state_or_country          as state,
    a.city_state
from latest_code c
left join {{ ref('stg_airports') }} a using (airport_id)
