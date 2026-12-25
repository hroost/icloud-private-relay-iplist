import csv
import gzip
import ipaddress
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import pyarrow.parquet as pq
import sqlglot

from tools.artifacts import FILES, transfer
from tools.generate import ROOT, check_coverage, generate

FEED = """192.0.2.0/25,NL,NL-NH,"City, North",0012
192.0.2.128/25,NL,NL-ZH,South,
2001:db8::/127,GB,,London,
2001:db8::2/128,GB,,London,"""


class Exports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "feed.csv"
        self.source.write_text(FEED)
        generate(self.source, self.root)

    def test_formats(self):
        expected = ["192.0.2.0/24", "2001:db8::/127", "2001:db8::2"]
        for base, cidrs in [("ip-ranges", expected), ("ipv4/ipv4-ranges", expected[:1]),
                            ("ipv6/ipv6-ranges", expected[1:])]:
            path = self.root / base
            self.assertEqual(path.with_suffix(".txt").read_text().splitlines(), cidrs)
            self.assertEqual(json.loads(path.with_suffix(".json").read_text()), cidrs)
            rows = pq.read_table(path.with_suffix(".parquet")).to_pylist()
            self.assertEqual([r["cidr"] for r in rows], cidrs)
            public = [dict(cidr=r["cidr"], ip_version=r["ip_version"]) for r in rows]
            with path.with_suffix(".jsonl").open() as f:
                self.assertEqual(list(map(json.loads, f)), public)
            with path.with_suffix(".csv").open() as f:
                self.assertEqual([dict(r, ip_version=int(r["ip_version"])) for r in csv.DictReader(f)], public)
        self.assertEqual(rows[-1]["prefix_length"], 128)
        self.assertEqual(rows[0]["last_ip"], "2001:db8::1")
        self.assertIn("family inet6", (self.root / "ip-ranges.ipset").read_text())

    def test_geo(self):
        rows = pq.read_table(self.root / "geo/ip-ranges.parquet").to_pylist()
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["city"], "City, North")
        self.assertEqual(rows[0]["postal_code"], "0012")
        self.assertEqual(rows[1]["network_address"], "192.0.2.128")
        with gzip.open(self.root / "geo/ip-ranges.jsonl.gz", "rt") as f:
            self.assertEqual(list(map(json.loads, f)), rows)
        with gzip.open(self.root / "geo/ip-ranges.csv.gz", "rt") as f:
            self.assertEqual(list(csv.DictReader(f)), [{k: str(v) for k, v in r.items()} for r in rows])

    def test_reject_bad_snapshots(self):
        for feed in ["", FEED.splitlines()[0], FEED.replace("/25", "/33"),
                     FEED + "\n" + FEED, FEED + "\ninvalid"]:
            self.source.write_text(feed)
            with self.assertRaises(ValueError):
                generate(self.source, self.root)
            self.assertTrue((self.root / "ip-ranges.txt").read_text().startswith("192.0.2.0/24"))

    def test_coverage_guard(self):
        for cidr in ("192.0.2.0/24", "2001:db8::/64"):
            net = ipaddress.ip_network(cidr)
            parts = list(net.subnets(prefixlen_diff=4))
            check_coverage([net], parts[:-1])
            check_coverage(parts, [net])
            with self.assertRaises(ValueError):
                check_coverage([net], parts[:-2] + [ipaddress.ip_network((int(net.network_address) + net.num_addresses, net.prefixlen))])
            with self.assertRaises(ValueError):
                check_coverage([net], parts[:-2])
            with self.assertRaises(ValueError):
                check_coverage([net], [net.supernet(prefixlen_diff=2)])
        with self.assertRaisesRegex(ValueError, "Too few"):
            generate(self.source, self.root, check_snapshot=True)

    def test_artifact_boundary(self):
        artifact = self.root / "artifact"
        transfer(self.root, artifact, False)
        target = self.root / "output"
        target.mkdir()
        transfer(target, artifact, True)
        for name in FILES:
            self.assertEqual((target / name).read_bytes(), (self.root / name).read_bytes())
        extra = artifact / ".gitconfig"
        extra.write_text("unexpected")
        with self.assertRaises(ValueError):
            transfer(target, artifact, True)
        extra.unlink()
        item = artifact / FILES[0]
        item.unlink()
        with self.assertRaises(ValueError):
            transfer(target, artifact, True)
        item.symlink_to(self.source)
        with self.assertRaises(ValueError):
            transfer(target, artifact, True)

    def test_sql_parses(self):
        for path in (ROOT / "bigquery").rglob("*.sql"):
            self.assertTrue(sqlglot.parse(path.read_text(), read="bigquery", error_level=sqlglot.ErrorLevel.RAISE))

    def test_cloud_commands_offline(self):
        for name in ("bq", "gcloud"):
            stub = self.root / name
            stub.write_text('#!/bin/sh\necho "$@"\n')
            stub.chmod(0o755)
        def run(script, *args):
            return subprocess.check_output([ROOT / "bigquery" / script, *args], text=True,
                                           env=dict(os.environ, PATH=f"{self.root}:/usr/bin:/bin"))
        for mode, prefix in [("current", ""), ("geo", "geo/")]:
            self.assertEqual(run("load.sh", "p:d", mode),
                             f"load --replace --source_format=PARQUET p:d.icloud_relay_{mode} {prefix}ip-ranges.parquet\n")
        self.assertEqual(run("sync.sh", "gs://bucket/relay/").splitlines(),
                         [f"storage cp {p} gs://bucket/relay/{p}" for p in
                          ("ip-ranges.parquet", "geo/ip-ranges.parquet")])
