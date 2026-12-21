# Command options

Generated from the CLI. See [examples](cli.md).

## cache

Inspect cached snapshots (info) or delete them (clear).

~~~text
action
~~~

## check

Run a quick health check for a ticker.

~~~text
ticker
~~~

## compare

Compare two tickers side by side.

~~~text
ticker_a
ticker_b
--export                             Save comparison to file (.xlsx, .csv, or .json).
--report, --no-report                Write the Excel + HTML reports (default: yes).
--open, --no-open                    Open the HTML report in your browser (default: yes).
~~~

## info

Print package info.

~~~text
~~~

## peers

Compare a company with a list of sector or industry peers.

~~~text
ticker
members
--export                             Save .html, .json or .csv
--json
~~~

## powerbi

Export portfolio metrics formatted for Power BI.

~~~text
extra_tickers                        Additional tickers to scan.
--tickers                            List of tickers to scan.
--export                             Save results to a CSV file.
--flags                              Export red flags details instead of standard portfolio metrics.
~~~

## reverse

Find the year-one free cash flow growth implied by a share price.

~~~text
ticker
--price                              Per-share price in reporting currency. Defaults to a matching market quote.
--discount                           Cost of equity as a decimal (default 0.10).
--terminal                           Terminal growth (default 0.025).
--years                              Explicit forecast years (1-15).
--json                               Print raw JSON output.
~~~

## scan

Run a financial scan for a ticker.

~~~text
ticker
--provider                           auto, yahoo, sec or fmp
--refresh                            Fetch fresh data and replace the cached snapshot.
--json                               Print raw JSON output.
--export                             Save result to file (.xlsx, .csv, or .json).
--report, --no-report                Write the Excel + HTML reports (default: yes).
--open, --no-open                    Open the HTML report in your browser (default: yes).
~~~

## screen

Screen a small example sector universe (IT, Banking) by Piotroski F and debt/equity.

~~~text
--universe                           Ticker file or example sector.
--where
--sort                               Metric, prefix with - for descending.
--limit
--json
sector                               Sector to screen.
--min-piotroski                      Minimum Piotroski score.
--max-de                             Maximum debt-to-equity ratio.
--export                             Save screening results to file (.xlsx, .csv, or .json).
--report, --no-report                Write the Excel + HTML reports (default: yes).
--open, --no-open                    Open the HTML report in your browser (default: yes).
~~~

## serve

Start the isoline MCP server (needs the optional mcp extra).

~~~text
~~~

## statements

Income statement, balance sheet and cash flow, up to four fiscal years.

~~~text
ticker
--provider
--period                             annual, quarterly or ttm
--currency
--refresh
--json                               Print raw JSON output.
--export                             Save the statements to a .csv or .json file.
~~~

## tui

Open the full-screen terminal interface (needs the optional tui extra).

~~~text
~~~

## value

Discounted-cash-flow estimate with bear/base/bull scenarios and a sensitivity grid.

~~~text
ticker
--discount                           Discount rate (cost of equity), e.g. 0.11. Default 0.10 is an assumption.
--growth                             Year-1 growth of free cash flow, e.g. 0.08. Default: 3-year revenue CAGR, capped at 15%.
--terminal                           Terminal growth, e.g. 0.025 (default 0.025).
--years                              Explicit forecast years (1-15).
--json                               Print raw JSON output.
~~~

## watch

Add, remove, list or run a local watchlist.

~~~text
action
tickers
--where
--sort
--json
~~~
