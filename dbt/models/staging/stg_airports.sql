-- BTS airport lookup. Description looks like "Chicago, IL: Chicago O'Hare International".

with source as (
    select *
    from read_csv('{{ var("reference_dir") }}/l_airport_id.csv', header = true, all_varchar = true)
)

select
    cast(Code as integer)                                   as airport_id,
    Description                                             as airport_description,
    trim(split_part(Description, ':', 1))                   as city_state,
    trim(substr(Description, strpos(Description, ':') + 1)) as airport_name,
    -- The text after the last comma in "City, ST" is the state (or country, for foreign airports).
    trim(regexp_extract(split_part(Description, ':', 1), ',\s*([^,]+)$', 1)) as state_or_country,
    trim(regexp_extract(split_part(Description, ':', 1), '^(.*),', 1))       as city
from source
