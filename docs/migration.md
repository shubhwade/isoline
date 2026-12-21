# Migration and FAQ

## What changes in 0.10?

The preview retains the CLI and the `telmus` compatibility shim. Install from the
reviewed checkout with `python -m pip install .` to try the new commands before release.
Annual analysis remains the default. The console now includes score trends. Financial
measures use aligned dates, so mismatched or gapped years can produce fewer results.
New checks can change the red-flag list. Scan JSON retains schema version 1 with
additive fields. Ignore unknown fields when loading earlier or later snapshots.

## Why do scan and compare sometimes differ?

Scan and statements use a local cache. Compare uses a session loader. Use
`isoline scan AAPL --refresh` to request a new snapshot. The source, periods,
calculation basis and missing-value notes are available in scan JSON. Provider
multiples can lack an as-of date.

## Why does a percentile have a smaller sample?

Missing ratios are excluded individually. For money amounts, unknown or incompatible
currencies are excluded too. At least two peers must remain. Percentile is a position
within your selection. It does not rate the investment.

## Where are machine-readable contracts?

[Scan](schemas/scan-v1.json) · [Statements](schemas/statements-v1.json) ·
[Value](schemas/value-v1.json) · [Reverse](schemas/reverse-v1.json) ·
[Peers](schemas/peers-v1.json) · [Screen](schemas/screen-v1.json) · [Watch](schemas/watch-v1.json).
These JSON Schema 2020-12 documents validate the main output objects.
Some nested metadata dictionaries remain open to extension.

## What is checked automatically?

Run `mypy --strict isoline` with the development extras to check the complete
package. Third-party libraries with missing stubs are treated as untyped, and
NumPy stubs are skipped for Python 3.10 compatibility. The Linux smoke budget
uses three fresh processes and a real SQLite hit.
