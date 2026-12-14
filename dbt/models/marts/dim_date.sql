-- Calendar dimension at day grain, covering every day in the flight data.
-- date_key is yyyymmdd as an integer: readable, sortable, and small to join on.

with bounds as (
    select
        date_trunc('year', min(flight_date))::date as first_day,
        (date_trunc('year', max(flight_date)) + interval 1 year - interval 1 day)::date as last_day
    from {{ ref('stg_flights') }}
),

days as (
    select unnest(generate_series(first_day, last_day, interval 1 day))::date as full_date
    from bounds
)

select
    cast(strftime(full_date, '%Y%m%d') as integer)  as date_key,
    full_date,
    year(full_date)                                 as year,
    quarter(full_date)                              as quarter,
    month(full_date)                                as month,
    strftime(full_date, '%B')                       as month_name,
    strftime(full_date, '%Y-%m')                    as year_month,
    cast(strftime(date_trunc('month', full_date), '%Y%m%d') as integer) as month_start_date_key,
    day(full_date)                                  as day_of_month,
    isodow(full_date)                               as day_of_week,      -- 1 = Monday
    strftime(full_date, '%A')                       as day_name,
    isodow(full_date) in (6, 7)                     as is_weekend,
    case
        when month(full_date) in (12, 1, 2) then 'Winter'
        when month(full_date) in (3, 4, 5)  then 'Spring'
        when month(full_date) in (6, 7, 8)  then 'Summer'
        else 'Fall'
    end                                             as season
from days
