-- BTS says the five cause columns add up to the arrival delay whenever they are
-- filled in. If that stops holding, the cause analysis would be wrong.
-- Warn rather than fail: a handful of source rows are off by rounding.
{{ config(severity = 'warn') }}
select flight_id, arr_delay_min,
       carrier_delay_min + weather_delay_min + nas_delay_min
       + security_delay_min + late_aircraft_delay_min as cause_total
from {{ ref('fct_flight') }}
where carrier_delay_min is not null
  and abs(arr_delay_min - (carrier_delay_min + weather_delay_min + nas_delay_min
                           + security_delay_min + late_aircraft_delay_min)) > 1
