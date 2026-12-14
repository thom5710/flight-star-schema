-- The fact must have exactly as many rows as staging. More rows would mean a join
-- fanned out (e.g. two overlapping versions of a carrier in dim_carrier); fewer
-- would mean rows were dropped. Returns a row (= failure) if the counts differ.
select
    (select count(*) from {{ ref('stg_flights') }}) as staging_rows,
    (select count(*) from {{ ref('fct_flight') }})  as fact_rows
where staging_rows <> fact_rows
