"""Invert the existing equity DCF for the first year's free cash flow growth."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

from isoline.core.dcf import base_free_cash_flow, project, value
from isoline.core.labels import at, series, to_float


@dataclass
class ReverseDCFResult:
    ticker: str
    currency: str | None
    price: float | None
    price_source: str
    shares: float | None
    base_fcf: float | None
    base_fcf_note: str
    discount_rate: float
    terminal_growth: float
    years: int
    implied_growth: float | None = None
    projected_fcf: list[float] = field(default_factory=list)
    sensitivity: list[dict[str, float | None]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _solve(base: float, target: float, rate: float, terminal: float, years: int) -> float | None:
    # With positive FCF and growth above -100%, every projected cash flow
    # increases with first-year growth, so the forward value is monotone.
    if rate <= terminal or not math.isfinite(target) or target <= 0:
        return None
    low, high = -1.0, 1.0
    ceiling, _ = value(base, rate, high, terminal, years)
    if not math.isfinite(ceiling) or target > ceiling * (1 + 1e-12):
        return None
    for _ in range(64):
        mid = (low + high) / 2
        estimate, _ = value(base, rate, mid, terminal, years)
        if math.isclose(estimate, target, rel_tol=1e-12):
            return mid
        if estimate < target:
            low = mid
        else:
            high = mid
    return None


def run_reverse_dcf(
    fin: dict[str, Any],
    ticker: str,
    price: float | None,
    discount: float,
    terminal: float,
    years: int,
) -> ReverseDCFResult:
    info = fin.get("info") or {}
    currency = info.get("financialCurrency") or info.get("currency")
    shares = to_float(info.get("sharesOutstanding")) or at(
        series(fin.get("balance_sheet"), "shares")
    )
    base, note = base_free_cash_flow(fin)
    result = ReverseDCFResult(
        ticker,
        currency,
        price,
        "input" if price is not None else "market",
        shares,
        base,
        note,
        discount,
        terminal,
        years,
    )
    if price is None:
        quote = to_float(info.get("currentPrice")) or to_float(info.get("regularMarketPrice"))
        if quote is None or quote <= 0:
            result.notes.append(
                "No positive market price. Supply --price in the reporting currency."
            )
        elif not info.get("financialCurrency") or info.get("currency") != currency:
            result.notes.append(
                "Cannot verify matching currencies. Supply --price in the reporting currency."
            )
        else:
            result.price = quote
    if shares is None or shares <= 0:
        result.notes.append("A positive share count is required.")
    if base is None or base <= 0 or not math.isfinite(base):
        result.base_fcf = None
        result.notes.append(
            note if base is None else "Average free cash flow must be positive and finite."
        )
    if result.price is None or not shares or shares <= 0 or result.base_fcf is None:
        return result

    target = result.price * shares
    for delta in (-0.02, -0.01, 0.0, 0.01, 0.02):
        rate = discount + delta
        growth = _solve(result.base_fcf, target, rate, terminal, years) if 0 <= rate <= 1 else None
        result.sensitivity.append({"discount_rate": rate, "implied_growth": growth})
        if delta == 0:
            result.implied_growth = growth
    if result.implied_growth is None:
        result.notes.append(
            "No reliable match within the supported year-one growth range (-100% to +100%)."
        )
    else:
        result.projected_fcf = project(result.base_fcf, result.implied_growth, terminal, years)
    if terminal > 0.04:
        result.notes.append(
            "Terminal growth above 4% usually exceeds long-run nominal economic growth."
        )
    return result
