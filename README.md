Check one saved AMTRELAY line for precedence, D-bit, relay type, and relay.

![Checks](https://github.com/bde-labs/amtrelay-rr-check/actions/workflows/checks.yml/badge.svg) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-green) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/amtrelay-rr-check amtrelay-rr-check samples/clean.txt
```

Or install with pipx:

```sh
pipx install git+https://github.com/bde-labs/amtrelay-rr-check
amtrelay-rr-check samples/clean.txt
```

From a checkout, use `python3 -B -m amtrelay_rr_check samples/clean.txt`.

The clean sample prints nothing and exits 0. The failing sample:

```sh
python3 -B -m amtrelay_rr_check samples/failing.txt
```

prints:

```text
error unknown-type
```

and exits 1. Usage or unreadable paths exit 2.

## What it checks

The tool checks the line shape, precedence, D-bit, relay type, and relay text for types 0 through 3. It reports the first error.

## Scope and non-goals

The tool reads one saved line offline. It does not query DNS, compare records, perform AMT discovery, or emit wire data. Owner, TTL, and class fields are outside its scope.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
