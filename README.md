<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/shubhwade/isoline/main/docs/assets/wordmark-dark.svg">
    <img src="https://raw.githubusercontent.com/shubhwade/isoline/main/docs/assets/wordmark.svg" alt="Isoline" width="300">
  </picture>
</p>

<p align="center"><b>Financial statements, measured precisely.</b><br>
Piotroski, Altman and Beneish scores, quality metrics and print-ready reports for any listed company, from your terminal.</p>

<p align="center">
  <a href="https://pypi.org/project/isoline/"><img src="https://img.shields.io/pypi/v/isoline?color=111111" alt="PyPI version"></a>
  <a href="https://pypi.org/project/isoline/"><img src="https://img.shields.io/pypi/pyversions/isoline?color=111111" alt="Python versions"></a>
  <a href="https://pepy.tech/projects/isoline"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fshubhwade%2Fisoline%2Fbadges%2Fdownloads.json" alt="Downloads (isoline + legacy telmus)"></a>
  <a href="https://github.com/shubhwade/isoline/actions/workflows/ci.yml"><img src="https://github.com/shubhwade/isoline/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/shubhwade/isoline/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT license"></a>
  <a href="https://isolinee.vercel.app"><img src="https://img.shields.io/badge/website-isolinee.vercel.app-111111" alt="Website"></a>
  <a href="https://shubhwade.github.io/isoline/"><img src="https://img.shields.io/badge/docs-isoline-111111" alt="Documentation"></a>
</p>

```bash
pip install isoline
isoline scan AAPL
```

<p align="center">
  <img src="https://raw.githubusercontent.com/shubhwade/isoline/main/docs/assets/demo.gif" alt="isoline scan in the terminal, then the HTML report it writes" width="800">
</p>

<p align="center"><sub>A real run of the real engines on a <b>synthetic sample company</b> (no real firm's figures are implied): the terminal scan, then the report it writes.</sub></p>

## What you get

The new research commands below are in the **0.10.0 preview**. Install from this checkout with `python -m pip install .` until the release is published.

| | |
|---|---|
| **Scores** | Piotroski F (9 signals), Altman Z-double-prime, Beneish M (8 variables) |
| **Quality** | DuPont ROE, ROIC, FCF margin, accruals, cash conversion cycle, dilution |
| **Statements** | `isoline statements AAPL`: income statement, balance sheet and cash flow for four years, as reported |
| **Reports** | A print-ready report laid out like a company's published statements, readable by a first-time investor: every number explained in plain English, strengths and concerns, scores, a DCF, charts and a glossary. Excel workbook with statement sheets; JSON and CSV export |
| **Compare and screen** | Side-by-side comparison; sector screens with reasons for every skipped ticker |
| **Terminal UI** | `pip install "isoline[tui]"` then `isoline tui`: modes, command palette (Ctrl+K), session history |
| **Valuation** | `isoline value AAPL`: DCF with scenarios, sensitivity and every assumption shown |
| **Peer context** | `isoline peers AAPL MSFT DELL HPQ --export peers.html` shows medians, quartiles and percentiles |
| **Research** | Annual score history, Springate, Zmijewski, Graham, Greenblatt components, cash accruals and software Rule of 40 |
| **Watchlists** | `isoline watch add AAPL MSFT` then `isoline watch run --where "roe>0.12"` |
| **Period & currency** | `isoline statements AAPL --period ttm --currency EUR` with dated exchange rates |
| **Custom screens** | `isoline screen --universe IT --where "piotroski>=7 and altman_z>3" --json` |
| **Reverse DCF** | `isoline reverse AAPL` shows the cash flow growth implied by the quote. Try a different price with `--price` (unreleased) |
| **Integrations** | Python SDK, Power BI export, optional MCP server for AI coding tools |
| **Honest data** | Missing inputs show `n/a` with a note, never a zero. Yahoo Finance first, SEC EDGAR fallback for US tickers |
| **Secure by default** | Self-contained reports with a strict CSP, spreadsheet formula-injection protection, validated inputs everywhere (CLI, SDK, MCP), no network calls from exporters; see [SECURITY.md](SECURITY.md) |

> **Formerly Telmus.** Isoline is the new name of the `telmus` project. `pip install -U telmus`
> installs this package and keeps the old command working. Earlier `telmus` releases and their
> history remain on PyPI.

## Install

Works on Windows 10/11, macOS and Linux with **Python 3.10 or newer**.

```bash
pip install isoline            # or, keeping it isolated:  pipx install isoline
isoline --version
```

Optional MCP server for Claude Desktop, Cursor, Windsurf and similar tools:

```bash
pip install "isoline[mcp]"
```

If `pip` is not found, use `python -m pip install isoline` (Windows: `py -m pip install isoline`).
Upgrade with `pip install -U isoline`.

## Quick start

```bash
isoline scan AAPL                    # tables in the terminal + Excel and HTML reports
isoline scan INFY.NS --no-report     # terminal only: no files written, no browser opened
isoline scan MSFT --json             # machine-readable output
isoline scan AAPL --export aapl.csv  # .json, .csv or .xlsx
isoline compare AAPL MSFT            # side by side
isoline check TSLA                   # just the health scores
isoline --help
```

Tickers use Yahoo Finance symbols. Outside the US add the exchange suffix: `INFY.NS` (NSE),
`RELIANCE.BO` (BSE), `VOD.L` (London), `SAP.DE` (Xetra).

Sample output (a **synthetic** company with deliberately incomplete data, real formatting):

```text
───────────────────── Acme Corp (synthetic) — ACME — DEMO ─────────────────────
┏━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━┓
┃ Engine ┃ Metric            ┃ Value ┃ Status ┃
┡━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━┩
│ Health │ Piotroski F-score │ 8     │ ok     │
│ Health │ Altman Z-score    │ 4.65  │ ok     │
│ Health │ Current ratio     │ 2.00  │ ok     │
└────────┴───────────────────┴───────┴────────┘
Note: ROIC not reported: effective tax rate unavailable (no rate is assumed).
Screening statistics from public data (Yahoo Finance); not investment advice.
```

## What it computes

| Area | Metrics |
|---|---|
| Health | Piotroski F-score (9 signals), Altman Z″-score, liabilities/equity, current ratio, interest coverage |
| Earnings quality | Beneish M-score (8 variables), negative-equity and free-cash-flow flags |
| Valuation | P/E, P/B, EV/EBITDA |
| Growth | 3-year revenue and profit CAGR, operating-margin trend, FCF yield |
| Quality | DuPont ROE, ROIC, FCF margin, accruals ratio, cash conversion cycle, share dilution |

Formulas, sources and limits are in [docs/methodology.md](docs/methodology.md).

**Missing data is never turned into a zero.** If an input is not available the metric shows `n/a`
and a note says why. A score is only shown when everything it needs is present. Banks and insurers
get `n/a` for Altman and Beneish because those models do not apply to them.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | No data for that ticker, or an unexpected error (re-run with `--debug`) |
| 2 | Bad usage, e.g. an invalid ticker |
| 3 | Yahoo Finance unreachable or rate-limiting |

## Troubleshooting

| Problem | Fix |
|---|---|
| `isoline: command not found` | Open a new terminal; with pip use `python -m isoline`, or install with `pipx` |
| `No financial data available` | Check the symbol on finance.yahoo.com and add the exchange suffix |
| Rate limited / unreachable | Wait a few minutes; check proxy/VPN. Isoline retries 3 times automatically |
| `isoline serve` says it needs an extra | `pip install "isoline[mcp]"` |
| Anything else | `isoline --debug scan AAPL` and open an issue with the output |

The HTML report is fully self-contained (no scripts, fonts or CDN), so it opens and prints the same offline.

## MCP server (optional)

```json
{ "mcpServers": { "isoline": { "command": "isoline", "args": ["serve"] } } }
```

## Data and limitations

Data comes from Yahoo Finance through [yfinance](https://github.com/ranaroussi/yfinance), an
unofficial interface: coverage differs by company, figures can be restated or missing, and use is
subject to Yahoo's terms. Annual statements use the reporting currency by default. Choose your own peer set for percentile comparisons. Scores are screening statistics, **not investment advice**.

## Development

```bash
git clone https://github.com/shubhwade/isoline && cd isoline
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
ruff check isoline tests && mypy && pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Tests never use the live internet unless marked `network`.

### Repository layout

```text
isoline/          the package (cli/, core/ engines, exporters/, mcp/, sdk/)
tests/           offline test suite
docs/            documentation site (MkDocs): guides, methodology, project docs
examples/        runnable examples (Streamlit app)
website/         the landing page
.github/         CI, release and docs workflows, issue/PR templates
```

Architecture, data sources, the release process and the roadmap are in [docs/project](docs/project/).

## License

MIT, see [LICENSE](LICENSE).
