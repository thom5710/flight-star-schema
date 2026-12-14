-- Carrier dimension, Type 2 (one row per version of a carrier code).
--
-- The history comes from BTS's own carrier history table, which records when each
-- code was in use and by whom. Codes get reused (a code retired after a merger can
-- later go to a different airline), so the fact table has to join on the code AND
-- the flight date to get the right carrier.
--
-- BTS records years, not exact dates, so each version runs Jan 1 of its start year
-- to Dec 31 of its end year. Where two versions of a code overlap, the earlier one
-- is cut off the day before the later one starts, so a flight always matches
-- exactly one row (tested in tests/assert_fact_rowcount_matches_staging.sql).

with history as (
    select *
    from {{ ref('stg_carrier_history') }}
    where carrier_code in (select distinct carrier_code from {{ ref('stg_flights') }})
),

ranged as (
    select
        *,
        make_date(start_year, 1, 1)                                   as raw_valid_from,
        coalesce(make_date(end_year, 12, 31), date '9999-12-31')      as raw_valid_to,
        lead(make_date(start_year, 1, 1)) over (partition by carrier_code order by start_year) as next_valid_from
    from history
)

select
    row_number() over (order by carrier_code, start_year)             as carrier_key,
    carrier_code,
    carrier_name,
    carrier_description,
    start_year,
    end_year,
    raw_valid_from                                                    as valid_from,
    least(raw_valid_to, coalesce(next_valid_from - 1, raw_valid_to))  as valid_to,
    next_valid_from is null and end_year is null                      as is_current
from ranged
