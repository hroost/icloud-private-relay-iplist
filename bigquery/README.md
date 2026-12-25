# Private Relay in BigQuery

Run these commands from the repository root with an authenticated Google Cloud CLI and an existing dataset. Replace `my-project` and `network` throughout the examples. Choose a dataset in the same location as your logs.

## Load a snapshot

```sh
./bigquery/load.sh my-project:network
./bigquery/load.sh my-project:network geo
```

Each command **replaces** its destination table. The first loads merged networks into `icloud_relay_current`. The second loads Apple's original network boundaries and location labels into `icloud_relay_geo`. Parquet supplies the schema automatically. [Current schema](schema.json) and [geographical schema](schema-geo.json) describe the columns. The plain CSV and JSONL outside geo retain only `cidr` and `ip_version`.

- `network_address` is the first address, and `last_ip` is inclusive. Use NET functions for comparisons because address strings sort lexicographically.
- `prefix_length` includes 32 and 128 for single hosts, which appear without a suffix in `cidr`.
- Empty location fields are empty strings. Postal codes are strings. Locations describe the relay feed and do not establish a visitor's precise location.
- These files represent the latest generated snapshot. Archive dated copies separately for historical analysis.

## Check an IP or enrich logs

1. Edit project and dataset names in [the SQL function](is-icloud-relay.sql) and run it in BigQuery. Run [the sample lookup](examples/check-ip.sql) to try it. NULL and malformed input return false. IPv4-mapped IPv6 addresses are treated as IPv6.
2. For bulk analysis, adapt [the log query](examples/enrich-access-logs.sql) to your table. It expects a STRING client_ip and a TIMESTAMP timestamp. Bind the DATE parameter `log_date` to the desired UTC day. The query checks each distinct parsed address against the prefix lengths present in its family, then joins on network and prefix. It preserves duplicate log rows and unmatched clients. It works independently of the function.
3. For location enrichment, use the geo table instead and carry the location columns through the match. Avoid assigning a merged range a single city.

## Optional Cloud Storage refresh

```sh
./bigquery/sync.sh gs://my-bucket/relay
```

This uploads only the two Parquet files, overwriting the same objects on subsequent runs. Use a bucket compatible with your dataset location. Adapt and run [the external table definitions](create-external-table.sql) once. To query these tables instead of native ones, change the SQL references to `icloud_relay_current_external` or `icloud_relay_geo_external`.

For scheduled refreshes, run the following in a scheduler with a configured Python environment, Google Cloud credentials and write access to the target prefix. The two uploads are independent. If one fails, rerun the sync.

```sh
cd /path/to/checkout && . .venv/bin/activate && sh tools/run.sh && ./bigquery/sync.sh gs://my-bucket/relay
```

The repository workflow does not use Google Cloud credentials or upload to a bucket.
