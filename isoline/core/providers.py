"""Statement provider contract and expiring, process-independent response cache."""

from __future__ import annotations

import json
import math
import os
from typing import Any, Protocol
from urllib.parse import urlencode

import pandas as pd
import requests

from isoline.core import edgar, storage
from isoline.core.errors import NoDataError, ProviderUnavailableError
from isoline.core.loaders import _load_data_with_retry
from isoline.core.validation import validate_ticker

FRAMES = ("income_stmt", "balance_sheet", "cashflow")


class Provider(Protocol):
    name: str

    def fetch(self, ticker: str, quarterly: bool) -> dict[str, Any]: ...


class Yahoo:
    name = "yahoo"

    def fetch(self, ticker: str, quarterly: bool) -> dict[str, Any]:
        if quarterly:
            from isoline.core.loaders import _import_yfinance

            yf = _import_yfinance()

            item = yf.Ticker(ticker)
            data: tuple[Any, ...] = (
                item.info,
                item.quarterly_income_stmt,
                item.quarterly_balance_sheet,
                item.quarterly_cashflow,
                {},
            )
        else:
            data = _load_data_with_retry(ticker)
        return dict(
            zip(("info", *FRAMES, "fast_info"), data, strict=True),
            source="Yahoo Finance (via yfinance)",
        )


class Edgar:
    name = "sec"

    def fetch(self, ticker: str, quarterly: bool) -> dict[str, Any]:
        if quarterly:
            raise ValueError("SEC provider supports annual filings. Choose Yahoo for quarters.")
        return edgar.load_edgar(ticker)


class FMP:
    name = "fmp"

    def fetch(self, ticker: str, quarterly: bool) -> dict[str, Any]:
        key = os.getenv("FMP_API_KEY") or storage.config().get("fmp_api_key")
        if not key:
            raise ValueError("Set FMP_API_KEY before choosing fmp.")
        mappings = [
            {
                "revenue": "Total Revenue",
                "netIncome": "Net Income",
                "grossProfit": "Gross Profit",
                "operatingIncome": "Operating Income",
                "costOfRevenue": "Cost Of Revenue",
                "ebit": "EBIT",
                "interestExpense": "Interest Expense",
                "incomeBeforeTax": "Pretax Income",
                "ebitda": "EBITDA",
            },
            {
                "totalAssets": "Total Assets",
                "totalCurrentAssets": "Current Assets",
                "totalCurrentLiabilities": "Current Liabilities",
                "totalLiabilities": "Total Liabilities Net Minority Interest",
                "totalStockholdersEquity": "Stockholders Equity",
                "inventory": "Inventory",
                "longTermDebt": "Long Term Debt",
                "totalDebt": "Total Debt",
                "retainedEarnings": "Retained Earnings",
                "netReceivables": "Accounts Receivable",
            },
            {
                "operatingCashFlow": "Operating Cash Flow",
                "capitalExpenditure": "Capital Expenditure",
                "freeCashFlow": "Free Cash Flow",
            },
        ]
        out: dict[str, Any] = {"source": "Financial Modeling Prep", "info": {"symbol": ticker}}
        currencies = set()
        for frame, endpoint, labels in zip(
            FRAMES,
            ("income-statement", "balance-sheet-statement", "cash-flow-statement"),
            mappings,
            strict=True,
        ):
            query = urlencode(
                {"symbol": ticker, "period": "quarter" if quarterly else "annual", "limit": 10}
            )
            try:
                response = requests.get(
                    f"https://financialmodelingprep.com/stable/{endpoint}?{query}",
                    headers={"apikey": key},
                    timeout=15,
                    allow_redirects=False,
                )
                response.raise_for_status()
                records = response.json()
            except (requests.RequestException, ValueError):
                raise ProviderUnavailableError(
                    "FMP request failed. Check access and plan limits."
                ) from None
            if not isinstance(records, list) or not records:
                raise NoDataError("FMP returned no statements. Check the symbol and plan.")
            cols = {}
            for row in records:
                currencies.add(row.get("reportedCurrency"))
                cols[pd.Timestamp(row["date"])] = {label: row.get(k) for k, label in labels.items()}
            out[frame] = pd.DataFrame(cols)
        if len(currencies) != 1 or not all(currencies):
            raise NoDataError("Missing or inconsistent FMP reporting currencies.")
        out["info"]["financialCurrency"] = currencies.pop()
        return out


def fetch(
    ticker: str,
    provider: str | Provider = "auto",
    quarterly: bool = False,
    refresh: bool = False,
    *,
    loader: Any = None,
) -> dict[str, Any]:
    ticker = validate_ticker(ticker)
    if isinstance(provider, str):
        options: dict[str, Provider] = {"yahoo": Yahoo(), "sec": Edgar(), "fmp": FMP()}
        if provider not in (*options, "auto"):
            raise ValueError("Choose auto, yahoo, sec or fmp.")
        backend = options.get(provider, Yahoo())
        name = provider
    else:
        backend = provider
        name = provider.name
    if name == "fmp" and not (os.getenv("FMP_API_KEY") or storage.config().get("fmp_api_key")):
        raise ValueError("Set FMP_API_KEY before choosing fmp.")
    key = json.dumps([name, ticker, quarterly])
    cached: dict[str, Any] | None = None if refresh else storage.read(key)
    if cached:
        for k in FRAMES:
            raw = cached[k]
            cached[k] = pd.DataFrame(
                raw["data"], index=raw["index"], columns=pd.to_datetime(raw["columns"])
            )
        return cached
    if name == "auto" and not quarterly:
        from isoline.core.loaders import load_financials

        loader = loader or load_financials
        if hasattr(loader, "cache_clear"):
            loader.cache_clear()
        bundle: dict[str, Any] = loader(ticker)
    else:
        bundle = backend.fetch(ticker, quarterly)
    if (
        name == "auto"
        and not quarterly
        and bundle.get("info", {}).get("symbol")
        and not any(isinstance(bundle.get(k), pd.DataFrame) and not bundle[k].empty for k in FRAMES)
    ):
        # Preserve the original scan of quote-only listings without caching empty statements.
        return bundle
    if not any(isinstance(bundle.get(k), pd.DataFrame) and not bundle[k].empty for k in FRAMES):
        raise NoDataError("No statements returned. Check the ticker or select another provider.")
    payload: dict[str, Any] = {k: bundle[k] for k in ("source", "notes", "derived") if k in bundle}
    payload["info"] = {
        k: v
        for k, v in bundle.get("info", {}).items()
        if isinstance(v, (str, int, float, bool)) and (not isinstance(v, float) or math.isfinite(v))
    }
    for k in FRAMES:
        frame = bundle.get(k)
        if not isinstance(frame, pd.DataFrame):
            frame = pd.DataFrame()
        payload[k] = json.loads(
            frame.to_json(orient="split", date_format="iso", double_precision=15)
        )
    storage.write(key, payload, 86400 if name == "sec" else 900)
    return bundle
