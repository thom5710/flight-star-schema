-- Directional airport pair: ORD->LGA and LGA->ORD are separate routes, because
-- delays differ by direction (e.g. the inbound leg into a congested hub).

with pairs as (
    select
        origin_airport_id,
        dest_airport_id,
        origin_code,
        dest_code,
        flight_date,
        distance_miles
    from {{ ref('stg_flights') }}
),

routes as (
    select
        origin_airport_id,
        dest_airport_id,
        arg_max(origin_code, flight_date)     as origin_code,
        arg_max(dest_code, flight_date)       as dest_code,
        -- Published distance rarely changes; take the most recent value.
        arg_max(distance_miles, flight_date)  as distance_miles
    from pairs
    group by origin_airport_id, dest_airport_id
)

select
    row_number() over (order by origin_code, dest_code)   as route_key,
    origin_airport_id                                     as origin_airport_key,
    dest_airport_id                                       as dest_airport_key,
    origin_code || '-' || dest_code                       as route_code,
    distance_miles,
    case
        when distance_miles < 500  then '1 Short (<500 mi)'
        when distance_miles < 1000 then '2 Medium (500-999 mi)'
        when distance_miles < 2000 then '3 Long (1,000-1,999 mi)'
        else                            '4 Very long (2,000+ mi)'
    end                                                   as distance_band
from routes
