-- The aggregate fact must add up to the detail fact, overall and per month.
with detail as (
    select d.month_start_date_key as month_date_key,
           count(*) as flights,
           count(*) filter (where f.is_cancelled) as cancelled,
           coalesce(sum(f.weather_delay_min), 0) as weather_min
    from {{ ref('fct_flight') }} f
    join {{ ref('dim_date') }} d using (date_key)
    group by 1
),
agg as (
    select month_date_key,
           sum(scheduled_flights) as flights,
           sum(cancelled_flights) as cancelled,
           coalesce(sum(weather_delay_min), 0) as weather_min
    from {{ ref('fct_route_month') }}
    group by 1
)
select *
from detail
full outer join agg using (month_date_key)
where detail.flights is distinct from agg.flights
   or detail.cancelled is distinct from agg.cancelled
   or abs(detail.weather_min - agg.weather_min) > 0.01
