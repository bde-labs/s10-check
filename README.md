Check one saved 13-character postal item identifier with the UPU S10 weighted modulus 11 rules.

[![Checks](https://github.com/bde-labs/s10-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/s10-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/s10-check s10-check samples/clean.txt
pipx install git+https://github.com/bde-labs/s10-check
python3 -B -m s10_check samples/clean.txt
```

The sample output is:

```text
s10 EE473124829KR
```

## What it checks

The file contains one identifier, optionally followed by one LF. The checker validates ASCII characters, length, character classes, the section 5.6 service indicator set, and the weighted modulus 11 check digit. It reports the first error.

## Scope and non-goals

This is an offline S10-12 check. It does not cover S10-13, an ISO country table, operator lookup, section 5.7 product priority, barcode size, the 12-month reuse rule, tracking, or a second identifier in the file.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
