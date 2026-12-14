# Flight Delay Warehouse

## The question

Where and when do U.S. flight delays pile up, what causes them, and have they gotten better or worse since 2019?

## Data

- **Source:** Bureau of Transportation Statistics, [Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/ONTIME/). Every domestic flight flown by the larger U.S. airlines, with scheduled and actual times, delay minutes by cause, cancellations and diversions.
- **Lookups:** BTS airport and carrier history tables, saved in `data/reference/`.
- **Window:** January 2019 through the latest month BTS has published.
- **Pulled:** _date_. Row counts and a checksum for every monthly file are in `data/raw/ontime/_manifest.csv`.
- **Size:** _about 45 million flights_.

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
- **Typing in dbt, not in the pull.** The pull script saves BTS's values exactly as published. All of the type conversion happens in one staging model where it can be read and tested.

The dbt project has 46 tests: keys, relationships between tables, allowed values, row counts from staging to fact, the summary table reconciliation, and a check that BTS's five delay causes add up to the arrival delay.

## Key findings

_Coming after the full build._

## Dashboard

_Power BI screenshot goes here._

## How to run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make pull        # download from BTS (see note below)
make build       # build and test the warehouse in flights.duckdb
make export      # parquet files for Power BI in outputs/powerbi/
make docs        # dbt docs and lineage graph
```

BTS sometimes refuses scripted downloads. If `make pull` fails, download the monthly files by hand from the [TranStats download page](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr) (tick "Prezipped File"), put the zips in `data/raw/zips/`, and run `make load-zips`.

To try the pipeline without downloading anything, `make test-fixture` builds and tests everything against a small made-up dataset in the same format.

## Limitations and next steps

- The data only covers the larger reporting carriers. Regional flights sold under a mainline brand show up under the regional airline's code.
- BTS only records delay causes for flights that arrived 15 or more minutes late.
- The carrier history is recorded by year, so a code change in the middle of a year is dated to January 1.
- Next, I'd like to add weather station data to separate true weather delays from airport congestion, and load new months incrementally instead of rebuilding the whole fact table.
