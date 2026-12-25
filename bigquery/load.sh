#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
dataset=${1:?Usage: bigquery/load.sh PROJECT:DATASET [current|geo]}
case ${2:-current} in
  current) table=icloud_relay_current; file=ip-ranges.parquet ;;
  geo) table=icloud_relay_geo; file=geo/ip-ranges.parquet ;;
  *) echo "Choose current or geo" >&2; exit 2 ;;
esac
test -s "$file"
bq load --replace --source_format=PARQUET "$dataset.$table" "$file"
