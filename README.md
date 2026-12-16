# Flight Delay Warehouse

![U.S. flights arrive on time less often than before the pandemic](outputs/figures/headline_card.png)

## The question

Where and when do U.S. flight delays pile up, what causes them, and have they gotten better or worse since 2019?

## Data

- **Source:** Bureau of Transportation Statistics, [Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/ONTIME/). Every domestic flight flown by the larger U.S. airlines, with scheduled and actual times, delay minutes by cause, cancellations and diversions.
- **Lookups:** BTS airport and carrier history tables, saved in `data/reference/`.
- **Window:** January 2019 through October 2026, the latest month BTS had published.
- **Pulled:** December 16, 2026. Row counts and a checksum for every monthly file are in `data/raw/ontime/_manifest.csv`.
- **Size:** 51.7 million flights in 94 monthly files. That's about 2.6 GB of zips, which come down to 785 MB of parquet.

The raw files aren't in the repo. The scripts in `scripts/` rebuild them.

## Approach

I built a star schema in DuckDB with dbt. DuckDB runs as a single file, so the whole warehouse runs on a laptop with no server, and anyone who clones the repo can rebuild it.

| Table | One row per |
|---|---|
| `fct_flight` | scheduled flight leg, including cancelled and diverted flights |
| `fct_route_month` | route, carrier and month (summary table for the dashboard) |
| `dim_date` | day |
| `dim_time_of_day` | scheduled departure hour |
| `dim_airport` | airport, used twice: once as origin and once as destination |
| `dim_carrier` | version of a carrier code over time |
| `dim_route` | origin and destination pair, by direction |

The diagram is in [docs/erd.md](docs/erd.md).

A few decisions worth explaining:

- **Carrier history.** Airlines merge and codes get retired or handed to a different airline later. I built `dim_carrier` as a Type 2 dimension from BTS's own carrier history table, so each flight joins to the airline that held the code on that date. A test checks that this join never duplicates or drops a flight.
- **Airport key.** I keyed airports on BTS's permanent airport ID instead of the three-letter code, because codes can move between airports.
- **Keeping cancellations in the fact table.** Cancelled and diverted flights stay in `fct_flight`, so delay rates and cancellation rates come from the same table and use the same denominator.
- **Summary table.** Most dashboard questions are monthly and route-level. `fct_route_month` is far smaller than the flight table and stores totals instead of averages, so it can be rolled up to airport, carrier or year without averaging averages. A test reconciles it to the flight table on every build.
- **Type conversion in dbt.** The pull script saves BTS's values exactly as published. All of the type conversion happens in one staging model where it can be read and tested.

The dbt project has 46 tests. The full build, 51.7 million rows plus every test, takes about a minute and a half on one machine. The tests cover keys, relationships between tables, allowed values, row counts from staging to fact, the summary table reconciliation, and a check that BTS's five delay causes add up to the arrival delay.

## Key findings

1. **Flights are less punctual than before the pandemic, and 2026 is the worst year in the data.** From January to October 2019, 78.7% of scheduled flights arrived on time. Over the same months in 2026, it was 75.2%, with about the same number of flights. The 2020 and 2021 numbers look better only because far fewer planes were flying.
2. **Most delay is passed down the line from earlier flights.** In every year since 2022, a plane arriving late from its previous flight accounts for 37% to 41% of all delay minutes, and problems on the airline's side for another 33% to 40%. Weather is 5% to 7% in every year. Once a plane falls behind, every later flight it operates that day starts late.
3. **Departure time matters more than almost anything you control.** In the last twelve months, 90% of 5 AM departures arrived on time, compared with 65% at 7 and 8 PM. That 25-point gap follows directly from finding 2: delays build up through the day.

![On-time rate by departure hour](outputs/figures/ontime_by_hour.png)

![On-time rate by year](outputs/figures/ontime_by_year.png)

## Dashboard

_Power BI screenshot goes here. The page layout and measures are in [docs/dashboard_spec.md](docs/dashboard_spec.md) and [powerbi/measures.dax](powerbi/measures.dax)._

## How to run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make pull        # download from BTS (see note below)
make build       # build and test the warehouse in flights.duckdb
make export      # parquet files for Power BI in outputs/powerbi/
make docs        # dbt docs and lineage graph
python scripts/headline_card.py --refresh   # redraw the card at the top of this page
```

You can also download the monthly files yourself from the [TranStats download page](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr) (tick "Prezipped File"), put the zips in `data/raw/zips/`, and run `make load-zips`.

To try the pipeline without downloading anything, `make test-fixture` builds and tests everything against a small made-up dataset in the same format.

## Limitations and next steps

- The data only covers the larger reporting carriers. Regional flights sold under a mainline brand show up under the regional airline's code.
- BTS only records delay causes for flights that arrived 15 or more minutes late.
- The carrier history is recorded by year, so a code change in the middle of a year is dated to January 1.
- BTS lists 59 flights twice, usually once as cancelled and once as flown. I kept both copies, and a dbt test flags them, because 59 out of 51.7 million doesn't change any result and I'd rather not guess which copy is right.
- Next, I'd like to add weather station data to separate true weather delays from airport congestion, and load new months incrementally instead of rebuilding the whole fact table.
