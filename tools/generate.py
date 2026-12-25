"""Generate all formats from one validated Apple snapshot."""
import argparse
import csv
import gzip
import shutil
import ipaddress
import json
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
LOCATION = ("country_code", "region", "city", "postal_code")


def read_feed(source):
    families = {4: [], 6: []}
    locations = {}
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for cidr, country, region, city, postal in csv.reader(stream, strict=True):
            net = ipaddress.ip_network(cidr)
            if not net.prefixlen or net in locations:
                raise ValueError(f"Unexpected default route or duplicate: {net}")
            families[net.version].append(net)
            locations[net] = (country, region, city, postal)
    if not all(families.values()):
        raise ValueError("Expected both IPv4 and IPv6")
    return families, locations


def record(net):
    # Keep the existing plain-address convention for single hosts.
    address = str(net.network_address)
    return dict(cidr=address if net.num_addresses == 1 else str(net),
                ip_version=net.version, prefix_length=net.prefixlen,
                network_address=address, last_ip=str(net.broadcast_address))


def export(base, networks, locations=None):
    base.parent.mkdir(exist_ok=True)
    geo = locations is not None
    schema_file = ROOT / "bigquery" / ("schema-geo.json" if geo else "schema.json")
    types = {"STRING": pa.string(), "INTEGER": pa.int64()}
    schema = pa.schema([(f["name"], types[f["type"]])
                        for f in json.loads(schema_file.read_text())])
    fields = schema.names if geo else ["cidr", "ip_version"]
    with (base.with_suffix(".csv").open("w", encoding="utf8", newline="") as csvfile,
          base.with_suffix(".jsonl").open("w", encoding="utf8") as lines,
          pq.ParquetWriter(base.with_suffix(".parquet"), schema) as parquet):
        writer = csv.DictWriter(csvfile, fields, lineterminator="\n")
        writer.writeheader()
        batch = []
        for net in networks:
            row = record(net)
            if geo:
                row.update(zip(LOCATION, locations[net]))
            batch.append(row)
            if len(batch) == 16384:
                parquet.write_table(pa.Table.from_pylist(batch, schema=schema))
                batch.clear()
            public = {key: row[key] for key in fields}
            writer.writerow(public)
            lines.write(json.dumps(public, ensure_ascii=False, separators=(",", ":")) + "\n")
        if batch:
            parquet.write_table(pa.Table.from_pylist(batch, schema=schema))
    if geo:
        for ext in (".csv", ".jsonl"):
            path = base.with_suffix(ext)
            with path.open("rb") as src, gzip.GzipFile(str(path) + ".gz", "wb", mtime=0, compresslevel=6) as dst:
                shutil.copyfileobj(src, dst)
            path.unlink()
        return
    cidrs = [record(net)["cidr"] for net in networks]
    base.with_suffix(".txt").write_text("\n".join(cidrs) + "\n")
    base.with_suffix(".json").write_text(json.dumps(cidrs, separators=(",", ":")) + "\n")
    with base.with_suffix(".ipset").open("w") as out:
        for version in sorted({net.version for net in networks}):
            name = "icloudrelay" if version == 4 and base.name == "ip-ranges" else f"icloudrelayipv{version}"
            family = "inet" if version == 4 else "inet6"
            print(f"create {name} hash:net family {family}", file=out)
            for net, cidr in zip(networks, cidrs):
                if net.version == version:
                    print(f"add {name} {cidr}", file=out)


def check_coverage(previous, current):
    # Both lists are sorted and disjoint. Count retained addresses without
    # enumerating hosts or letting unrelated additions mask removed ranges.
    retained = 0
    j = 0
    for old in previous:
        while j < len(current) and current[j].broadcast_address < old.network_address:
            j += 1
        k = j
        while k < len(current) and current[k].network_address <= old.broadcast_address:
            retained += min(old.num_addresses, current[k].num_addresses)
            k += 1
    total = sum(net.num_addresses for net in previous)
    if not total or retained * 10 < total * 9:
        raise ValueError("Less than 90% of prior address coverage retained")
    if sum(net.num_addresses for net in current) > total * 2:
        raise ValueError("Address coverage more than doubled")


def generate(source, root, *, check_snapshot=False):
    families, locations = read_feed(source)
    with tempfile.TemporaryDirectory(dir=root) as directory:
        stage = Path(directory)
        combined = []
        for version, nets in families.items():
            merged = list(ipaddress.collapse_addresses(nets))
            if check_snapshot:
                if len(nets) < 1000:
                    raise ValueError(f"Too few IPv{version} feed records")
                baseline = root / f"ipv{version}/ipv{version}-ranges.txt"
                previous = [ipaddress.ip_network(line) for line in baseline.read_text().splitlines()]
                check_coverage(previous, merged)
            combined.extend(merged)
            export(stage / f"ipv{version}/ipv{version}-ranges", merged)
        export(stage / "ip-ranges", combined)
        export(stage / "geo/ip-ranges", sorted(locations, key=lambda n: (n.version, n)), locations)
        for path in stage.rglob("*"):
            if path.is_file():
                dest = root / path.relative_to(stage)
                dest.parent.mkdir(exist_ok=True)
                path.replace(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--check-coverage", action="store_true")
    args = parser.parse_args()
    generate(args.source, ROOT, check_snapshot=args.check_coverage)
