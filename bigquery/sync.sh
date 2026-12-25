#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
dest=${1:?Usage: bigquery/sync.sh gs://BUCKET/PREFIX}
case "$dest" in
  gs://?*) ;;
  *) echo "Expected a gs:// destination" >&2; exit 2 ;;
esac
for file in ip-ranges.parquet geo/ip-ranges.parquet; do
  test -s "$file"
  gcloud storage cp "$file" "${dest%/}/$file"
done
