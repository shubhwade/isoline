# Providers and local data

`scan` and `statements` use snapshots in SQLite under `~/.config/isoline` (Windows
`%APPDATA%/isoline`, override with `ISOLINE_HOME`). Use `--refresh` to replace a snapshot.
Yahoo, automatic fallback bundles and FMP expire after 15 minutes. Explicit SEC
and historic FX quotes expire after one day. Other commands use the original session loader.
Expired snapshots are deleted the next time one is saved.
The cache is local and unencrypted. Clear it with `isoline cache clear`.

Choose `--provider auto` (Yahoo with annual US SEC fallback), `yahoo`, `sec` or
`fmp`. For SEC set `ISOLINE_CONTACT` to your email address. The SEC refuses requests without one. Companyfacts annual
10-K observations are fetched with at least 150 ms between request starts in one process.
The Financial Modeling Prep adapter is experimental: it has not been checked against a live
account. Supply `FMP_API_KEY` and a plan covering all three
statement endpoints. Prefer environment variables over plaintext config. For a custom
Python source, implement `isoline.core.providers.Provider` with a unique name and
`fetch(ticker, quarterly)` returning info, source and three date-column dataframes.
Pass the instance to `isoline.core.providers.fetch`.

Optional config.toml in the same directory:

```toml
provider = "auto"
currency = "EUR" # statement display only
[peers]
AAPL = ["MSFT", "GOOG", "DELL"]
```

Quarterly and trailing views use Yahoo or FMP. TTM sums four consecutive quarters
only when all four values exist, takes the closing balance sheet and omits EPS.
Use annual data for scores. Currency display multiplies each monetary line by the
[Frankfurter](https://frankfurter.dev/) period-end reference rate, including flows.
For TTM the single closing rate applies to the full period. The quote date and original
currency appear in notes. This is a display conversion, unsuitable for statutory translation.

Use the [SEC frames API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
directly from Python for a US-GAAP USD cross-section. The calendar convention differs
from a fiscal year. These rows are never mixed into company statements.

```python
from isoline.core.edgar import frame

assets = frame("Assets", 2023, 4, instant=True)
print(assets["data"][:2])
```

For Companyfacts the newest filing wins within each concept and fiscal date.
Different values filed on different dates trigger a review note. A difference
may indicate a reclassification rather than an accounting error.
