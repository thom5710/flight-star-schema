-- Scheduled departure hour (local time at the origin airport), 24 rows.
-- Hour is the grain because delays build through the day and the hour is what
-- a traveler controls when booking. Minutes would add 1,440 rows and no insight.

select
    hour                                                    as time_of_day_key,
    hour,
    lpad(hour::varchar, 2, '0') || ':00-' || lpad(hour::varchar, 2, '0') || ':59' as hour_label,
    case
        when hour between 5 and 8   then '1 Early morning (5-8)'
        when hour between 9 and 11  then '2 Late morning (9-11)'
        when hour between 12 and 16 then '3 Afternoon (12-16)'
        when hour between 17 and 20 then '4 Evening (17-20)'
        else                             '5 Overnight (21-4)'
    end                                                     as time_band
from range(0, 24) t(hour)
