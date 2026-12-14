-- One row per scheduled flight leg, straight from the BTS monthly files.
-- This model only renames, casts and derives keys; no rows are filtered or joined.

with source as (
    select *
    from read_parquet('{{ var("raw_dir") }}/ontime/*/*/*.parquet', hive_partitioning = true)
),

typed as (
    select
        cast(FlightDate as date)                              as flight_date,
        Reporting_Airline                                     as carrier_code,
        {{ to_num('Flight_Number_Reporting_Airline', 'integer') }}      as flight_number,
        nullif(Tail_Number, '')                               as tail_number,
        {{ to_num('OriginAirportID', 'integer') }}                      as origin_airport_id,
        Origin                                                as origin_code,
        {{ to_num('DestAirportID', 'integer') }}                        as dest_airport_id,
        Dest                                                  as dest_code,

        -- Scheduled times are local "hhmm" text. BTS uses 2400 for midnight, so mod 24.
        {{ to_num('CRSDepTime', 'integer') }}                           as sched_dep_hhmm,
        ({{ to_num('CRSDepTime', 'integer') }} // 100) % 24             as sched_dep_hour,
        {{ to_num('CRSArrTime', 'integer') }}                           as sched_arr_hhmm,

        -- Flags arrive as "0.00"/"1.00" text.
        {{ to_flag('Cancelled') }}        as is_cancelled,
        nullif(CancellationCode, '')                          as cancellation_code,
        {{ to_flag('Diverted') }}         as is_diverted,
        {{ to_flag('DepDel15') }}         as is_dep_delayed_15,
        {{ to_flag('ArrDel15') }}         as is_arr_delayed_15,

        -- Minutes. Negative delay = early. Null when the flight didn't depart/arrive.
        {{ to_num('DepDelay') }}                              as dep_delay_min,
        {{ to_num('ArrDelay') }}                              as arr_delay_min,
        {{ to_num('TaxiOut') }}                               as taxi_out_min,
        {{ to_num('TaxiIn') }}                                as taxi_in_min,
        {{ to_num('AirTime') }}                               as air_time_min,
        {{ to_num('CRSElapsedTime') }}                        as sched_elapsed_min,
        {{ to_num('ActualElapsedTime') }}                     as actual_elapsed_min,
        {{ to_num('Distance') }}                              as distance_miles,

        -- Cause minutes. BTS only fills these when the arrival was 15+ minutes late,
        -- and the five causes add up to the arrival delay.
        {{ to_num('CarrierDelay') }}                          as carrier_delay_min,
        {{ to_num('WeatherDelay') }}                          as weather_delay_min,
        {{ to_num('NASDelay') }}                              as nas_delay_min,
        {{ to_num('SecurityDelay') }}                         as security_delay_min,
        {{ to_num('LateAircraftDelay') }}                     as late_aircraft_delay_min
    from source
)

select
    -- Natural key for a flight leg: the same carrier, flight number, origin and
    -- scheduled departure can't happen twice on one day.
    md5(concat_ws('|', flight_date, carrier_code, flight_number, origin_code, sched_dep_hhmm)) as flight_id,
    *
from typed
