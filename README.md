# iCloud Private Relay Egress IP Address List

![iCloud Private Relay](https://support.apple.com/library/content/dam/edam/applecare/images/en_US/icloud/icloud-private-relay-how-private-relay-works-path-through-relays.png)

This project provides a comprehensive list of auto-generated iCloud Private Relay egress IP addresses in various formats (`ipset`, JSON, JSONL, CSV, Parquet, and TXT) for easy integration into your network infrastructure.

## What is iCloud Private Relay?

[iCloud Private Relay](https://developer.apple.com/support/prepare-your-network-for-icloud-private-relay) is a privacy-focused feature offered by Apple Inc. It enhances the security and privacy of your internet connections by providing an additional layer of encryption and anonymity when browsing the web. This feature routes your internet traffic through two separate servers, making it difficult for anyone, including Apple, to identify your IP address or the websites you visit.

## Purpose of this Repository

This repository aims to provide an up-to-date and automatically generated (from [original IP feed](https://mask-api.icloud.com/egress-ip-ranges.csv)) list of iCloud Private Relay egress IP addresses in various formats. By using these IP address lists, you can easily integrate iCloud Private Relay support into your network infrastructure, such as firewalls, proxy servers, or load balancers.

## Downloads

| Format | Combined | IPv4 | IPv6 |
| --- | --- | --- | --- |
| TXT | [Download](ip-ranges.txt) | [Download](ipv4/ipv4-ranges.txt) | [Download](ipv6/ipv6-ranges.txt) |
| JSON | [Download](ip-ranges.json) | [Download](ipv4/ipv4-ranges.json) | [Download](ipv6/ipv6-ranges.json) |
| IPSET | [Download](ip-ranges.ipset) | [Download](ipv4/ipv4-ranges.ipset) | [Download](ipv6/ipv6-ranges.ipset) |
| CSV | [Download](ip-ranges.csv) | [Download](ipv4/ipv4-ranges.csv) | [Download](ipv6/ipv6-ranges.csv) |
| JSONL | [Download](ip-ranges.jsonl) | [Download](ipv4/ipv4-ranges.jsonl) | [Download](ipv6/ipv6-ranges.jsonl) |
| PARQUET | [Download](ip-ranges.parquet) | [Download](ipv4/ipv4-ranges.parquet) | [Download](ipv6/ipv6-ranges.parquet) |

TXT contains one range per line. JSON contains an array of strings. CSV and JSONL include `cidr` and numeric `ip_version`. Single hosts appear as plain addresses. The combined ipset file now creates two sets, `icloudrelay` for IPv4 and `icloudrelayipv6` for IPv6. The standalone IPv4 export uses `icloudrelayipv4`.

## BigQuery and geographical data

See the [BigQuery guide](bigquery/README.md) for one-command imports, IPv4 and IPv6 lookups, access-log enrichment and optional Cloud Storage sync. Parquet includes prefix lengths and network boundaries.

For Apple's original network boundaries with country, region, city and postal code, download [Parquet](geo/ip-ranges.parquet), [compressed CSV](geo/ip-ranges.csv.gz) or [compressed JSONL](geo/ip-ranges.jsonl.gz). The lists above merge adjacent networks regardless of location.

## Updates and Maintenance

This repository is automatically updated at regular intervals to ensure the IP address lists remain up-to-date with the latest iCloud Private Relay egress IP addresses. The update process involves querying official sources and automated validation to provide accurate and reliable information.

## Local generation and tests

Use Python 3.11+ and curl. Tests run offline after installing dependencies. Production generation only needs requirements.txt.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements-test.txt
python -m unittest discover -s tests -v
sh tools/run.sh
```

To rebuild from a saved Apple snapshot, run `python tools/generate.py /path/to/feed.csv`.

## Workflow security

Public PRs run [offline tests](.github/workflows/test.yaml) with read-only repository access. Review changes to workflows, tools, dependency hashes and test commands before approving external runs. Approval lets contributor code run. It does not approve the merge.

The [daily updater](.github/workflows/fetch-merge-push.yaml) only publishes from main after tests and generation succeed. Generation runs on a separate read-only runner. The publisher verifies the same-run artifact digest and stages only the 21 data paths listed in [the transfer helper](tools/artifacts.py). Only the publisher has contents write access. Checkout does not persist credentials.

The live fetch rejects downloads over 32 MiB. Each IP family must have at least 1,000 input records, retain at least 90% of the previously published addresses and cover at most twice the previous total. If a check fails, compare the source and previous snapshot before changing the baseline. The saved-file command above skips these production thresholds unless you pass `--check-coverage`.

Dependabot proposes weekly updates. Check action commit provenance and wheel hashes before merging. Keep the GitHub Actions policy restricted to SHA-pinned GitHub-owned actions once the old setup-bin workflow is retired. The daily publisher pushes directly to main, so requiring PRs or checks on every push needs a compatible publishing identity or a change to the publication process.

## Contributing

Contributions to this project are welcome! If you have suggestions, improvements, or updates to the iCloud Private Relay egress IP address list, feel free to open an issue or submit a pull request.

## Disclaimer

This project is not affiliated with Apple Inc. The provided iCloud Private Relay egress IP address lists are generated based on available public information and might not cover all possible IP ranges used by iCloud Private Relay. Please use this information responsibly and verify it against official sources.

## License

This project is licensed under the [MIT License](LICENSE). Feel free to use the provided IP address lists for personal or commercial purposes, but please refer to the license file for more details.

Thank you for using the Auto-Generated iCloud Private Relay Egress IP Address List! If you find this project useful, consider giving it a star to show your support. If you encounter any issues or have any questions, don't hesitate to reach out. Happy coding!
