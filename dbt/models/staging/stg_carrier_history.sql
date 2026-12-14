-- BTS carrier history lookup. One row per period a code was in use, e.g.
--   "US", "US Airways Inc. (Merged with America West 9/05. Reporting for both starting 10/07.) (1987 - 2015)"
-- The years in the final parentheses are the start and end of that period;
-- a blank end year means the code is still in use.

with source as (
    select *
    from read_csv('{{ var("reference_dir") }}/l_carrier_history.csv', header = true, all_varchar = true)
),

parsed as (
    select
        Code                                                                   as carrier_code,
        Description                                                            as carrier_description,
        trim(regexp_replace(Description, '\s*\(\d{4}\s*-\s*\d{0,4}\s*\)\s*$', '')) as carrier_name,
        cast(regexp_extract(Description, '\((\d{4})\s*-\s*\d{0,4}\s*\)\s*$', 1) as integer) as start_year,
        cast(nullif(regexp_extract(Description, '\(\d{4}\s*-\s*(\d{0,4})\s*\)\s*$', 1), '') as integer) as end_year
    from source
)

select * from parsed
