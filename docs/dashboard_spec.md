# Dashboard plan (Power BI)

## Data model

Load the parquet files from `outputs/powerbi/` (made by `make export`).

| Relationship | Notes |
|---|---|
| `fct_route_month[month_date_key]` to `dim_date[date_key]` | Monthly rows point at the first day of the month |
| `fct_flight[date_key]` to `dim_date[date_key]` | |
| `fct_flight[time_of_day_key]` to `dim_time_of_day[time_of_day_key]` | |
| both facts `[carrier_key]` to `dim_carrier[carrier_key]` | |
| both facts `[route_key]` to `dim_route[route_key]` | |
| both facts `[origin_airport_key]` to **Origin Airport** | `dim_airport` loaded a second time and renamed |
| both facts `[dest_airport_key]` to **Destination Airport** | `dim_airport` loaded a second time and renamed |

Power BI allows only one active relationship between two tables, so I load `dim_airport` twice (Origin Airport and Destination Airport) instead of keeping one table with an inactive relationship. That way every visual and slicer works without `USERELATIONSHIP`, and the field list says plainly which role is which. This is the Power BI version of a role-playing dimension.

Mark `dim_date` as the date table. Measures are in `powerbi/measures.dax`.

## Pages

**1. Is it getting better?**
- Cards: On-Time %, Cancelled %, Avg Minutes Late per Delayed Flight, each with the change from last year
- Line: On-Time % by month, 2019 to latest
- Stacked area: delay minutes by cause by month
- Slicer: carrier

**2. Where do delays pile up?**
- Bar: origin airports ranked by Delayed %, at least 10,000 flights a year so small airports don't top the list on a few bad days
- Filled map: Delayed % by state
- Table: worst routes (route, flights, On-Time %, top delay cause)
- Slicers: year, carrier, distance band

**3. When should you fly?**
- Matrix heat map: On-Time % (detail) by scheduled departure hour and day of week
- Line: On-Time % by departure hour, showing delays building through the day
- Column: On-Time % by month of year (seasonality)

## Style

One accent color for "on time" and one for "delayed", grey for everything else. Percentages to one decimal place. Every page title asks its question in plain words.
