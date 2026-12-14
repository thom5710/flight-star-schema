# Data

| Path | What | Committed? |
|---|---|---|
| `raw/ontime/year=YYYY/month=M/flights.parquet` | One BTS monthly on-time file, 31 of its 109 columns, all kept as text | No (`make pull`) |
| `raw/ontime/_manifest.csv` | Row count, SHA-256 of the source zip, and pull time for each month | No |
| `reference/l_airport_id.csv` | BTS airport lookup | Yes |
| `reference/l_carrier_history.csv` | BTS carrier history lookup (source of the Type 2 carrier dimension) | Yes |

Source: U.S. DOT Bureau of Transportation Statistics, public domain.
