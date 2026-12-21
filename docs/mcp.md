# MCP Server Guide

isoline can run as an MCP server so AI assistants and agents can call financial analytics tools directly. This makes valuation, health, growth, and red-flag metrics available to Claude, Cursor, Windsurf, and other MCP-compatible clients.

## Why use isoline as an MCP server

- Get deterministic, documented financial metrics instead of model-generated numbers.
- Let AI agents fetch company analysis automatically during conversations.
- Keep your local environment in control while giving assistants structured access to tools.
- Same engine as the CLI and the Python SDK.

## Install and start

```bash
pip install "isoline[mcp]"
isoline serve
```

`isoline serve` speaks MCP over **stdio**: it opens no network port and writes nothing to standard output except protocol messages (run by hand in a terminal, it shows a setup hint on standard error). It works with the MCP Python SDK 1.x and 2.x. You normally don't run it by hand; your MCP client launches it (see the client examples below). Without the extra installed, the command exits with a message telling you to install it.

## Available MCP tools

| Tool | Inputs | Returns |
|---|---|---|
| `scan` | `ticker` | `{"result": ScanResult}` (same JSON as `scan(...).to_dict()`) |
| `scan_ticker` | `ticker`, optional `exchange` (`NSE`, `BSE`, `LSE`, `NYSE`, `NASDAQ`, `US`) | same; `INFY` + `NSE` scans `INFY.NS`; a ticker that already has a suffix is left alone; unknown exchange is an error |
| `compare` | `ticker_a`, `ticker_b` | `{"result": CompareResult}` |
| `peers` | `ticker`, `members` (ticker list) | Distributions, periods and exceptions |
| `history`, `red_flags` | `ticker` | Annual indicators or flags with source and currency |
| `screen` | optional `sector` (`IT` or `Banking`, default `IT`), `min_piotroski` (default 0), `max_de` (default 10) | `{"matches": [ScanResult...], "skipped": {ticker: reason}}`; unknown sector is an error |
| `statements` | `ticker` | `{"ticker", "statements": {periods, currency, income, balance, cashflow, notes}}`; values as reported, `sign` -1 marks a cost |
| `reverse` | `ticker`, optional `price` (positive, per share in reporting currency), `discount`, `terminal`, `years` | `{"result": ReverseDCFResult}` with [implied growth](valuation.md#reverse-dcf), annual cash flows and discount sensitivity |
| `value` | `ticker`, optional `discount` (0-1), `growth` (-0.5-1), `terminal` (-0.05-0.2), `years` (1-15) | `{"result": DCFResult}` with every assumption, scenarios and the sensitivity grid |
| `info` | none | `{version, data_source, coverage, description}` |

Every argument is validated before anything is fetched: tickers must look like tickers (no paths, markup or control characters) and numbers must be finite and within the stated ranges. Invalid input is returned as an error, never passed to a data provider.

Missing metrics are `null` with an explanation in each result's `notes`. `screen` only covers the small built-in example lists described in the [CLI](cli.md#screen) page.

## Client setup examples

### Claude Desktop

```json
{
  "mcpServers": {
    "isoline": {
      "command": "isoline",
      "args": ["serve"],
      "description": "Financial statement analysis - real ratios for any ticker"
    }
  }
}
```

### Cursor

```json
{
  "mcpServers": {
    "isoline": {
      "command": "isoline",
      "args": ["serve"],
      "description": "Financial statement analysis - real ratios for any ticker"
    }
  }
}
```

### Windsurf

```json
{
  "mcpServers": {
    "isoline": {
      "command": "isoline",
      "args": ["serve"],
      "description": "Financial statement analysis - real ratios for any ticker"
    }
  }
}
```

## Using the tools

### Example: scan a company

Ask the assistant to:

- `Analyze INFY financials`
- `Run a scan for AAPL`
- `Get Piotroski and Altman Z for TCS`

### Example: compare two names

Ask the assistant to:

- `Compare INFY and TCS`
- `Show me valuation and health differences between Apple and Microsoft`

### Example: screen for quality companies

Ask the assistant to:

- `Find IT stocks with Piotroski above 6 and debt-to-equity below 1.5`
- `Give me a shortlist of low-leverage, high-quality companies in the technology sector`

## Troubleshooting

- `isoline serve` prints "needs the optional mcp extra": run `pip install "isoline[mcp]"`.
- The client cannot start the server: make sure `isoline` is on the PATH of the app that launches it (on Windows/macOS GUI apps this can differ from your terminal; use the full path to `isoline` in `command`).
- A ticker is not found: add the exchange suffix (`INFY.NS`) or pass `exchange` to `scan_ticker`.
- Data is from Yahoo Finance (unofficial). Output is screening statistics, not investment advice.

For custom `screen` requests supply a ticker array in `universe` and optional
`where`, `sort` and `limit` as in [custom screening](cli.md#custom-screening).
The server accepts no file paths. Put all custom thresholds in the expression.
