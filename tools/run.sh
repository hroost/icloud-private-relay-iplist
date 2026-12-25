#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT
curl -fsS --proto "=https" --connect-timeout 10 --max-time 90 --max-filesize 33554432 --retry 3 --retry-delay 2 --retry-connrefused \
  https://mask-api.icloud.com/egress-ip-ranges.csv -o "$tmpdir/feed.csv"
python3 tools/generate.py "$tmpdir/feed.csv" --check-coverage
