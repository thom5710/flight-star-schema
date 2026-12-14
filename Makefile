# Run from the repo root. `make all` = pull + build + export.
PY ?= python3
DBT = cd dbt && dbt

.PHONY: all pull load-zips build docs export test-fixture clean

all: pull build export

pull:            ## download BTS lookups and monthly on-time files (2019 to latest)
	$(PY) scripts/pull_bts_lookups.py
	$(PY) scripts/pull_bts_ontime.py

load-zips:        ## convert hand-downloaded zips in data/raw/zips/ to parquet
	$(PY) scripts/pull_bts_ontime.py --from-dir data/raw/zips

build:           ## build and test the star schema in flights.duckdb
	$(DBT) build --profiles-dir .

docs:            ## dbt docs site with the lineage graph
	$(DBT) docs generate --profiles-dir . && $(DBT) docs serve --profiles-dir .

export:          ## parquet files for Power BI
	$(PY) scripts/export_powerbi.py

test-fixture:    ## build everything against a small synthetic dataset (no download needed)
	$(PY) tests/make_fixture.py
	cd dbt && WAREHOUSE_PATH=../tests/fixtures/fixture.duckdb dbt build --profiles-dir . \
	  --vars '{raw_dir: ../tests/fixtures/raw, reference_dir: ../tests/fixtures/reference}'

clean:
	rm -rf dbt/target dbt/logs flights.duckdb tests/fixtures
