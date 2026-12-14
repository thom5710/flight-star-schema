# ERD

```mermaid
erDiagram
    fct_flight }o--|| dim_date : date_key
    fct_flight }o--|| dim_time_of_day : time_of_day_key
    fct_flight }o--|| dim_airport : "origin_airport_key (role: origin)"
    fct_flight }o--|| dim_airport : "dest_airport_key (role: destination)"
    fct_flight }o--|| dim_route : route_key
    fct_flight }o--|| dim_carrier : "carrier_key (Type 2, valid on flight date)"
    fct_route_month }o--|| dim_date : "month_date_key (1st of month)"
    fct_route_month }o--|| dim_route : route_key
    fct_route_month }o--|| dim_carrier : carrier_key
    dim_route }o--|| dim_airport : origin_airport_key
    dim_route }o--|| dim_airport : dest_airport_key

    fct_flight {
        varchar flight_id "degenerate"
        int date_key FK
        int time_of_day_key FK
        int origin_airport_key FK
        int dest_airport_key FK
        int route_key FK
        int carrier_key FK
        int flight_number "degenerate"
        varchar tail_number "degenerate"
        bool is_cancelled
        varchar cancellation_reason
        bool is_diverted
        double dep_delay_min
        double arr_delay_min
        double taxi_out_min
        double taxi_in_min
        double carrier_delay_min
        double weather_delay_min
        double nas_delay_min
        double security_delay_min
        double late_aircraft_delay_min
    }
    fct_route_month {
        int month_date_key FK
        int route_key FK
        int carrier_key FK
        int scheduled_flights
        int cancelled_flights
        int arr_delayed_15_flights
        double arr_delay_min_total
    }
    dim_carrier {
        int carrier_key PK
        varchar carrier_code
        varchar carrier_name
        date valid_from
        date valid_to
        bool is_current
    }
    dim_airport {
        int airport_key PK "BTS AirportID"
        varchar airport_code
        varchar airport_name
        varchar city
        varchar state
    }
    dim_route {
        int route_key PK
        int origin_airport_key FK
        int dest_airport_key FK
        varchar route_code
        double distance_miles
        varchar distance_band
    }
    dim_date {
        int date_key PK "yyyymmdd"
        date full_date
        int year
        int month
        int month_start_date_key
        bool is_weekend
        varchar season
    }
    dim_time_of_day {
        int time_of_day_key PK "0-23"
        varchar hour_label
        varchar time_band
    }
```

A PNG version for the README will be exported once the full build is done.
