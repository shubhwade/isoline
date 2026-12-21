"""Date-aligned annual research. Do not backfill a historical score with today's quote."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import pandas as pd

from isoline.core.engines.flags import FlagsEngine
from isoline.core.engines.health import HealthEngine
from isoline.core.engines.statements import _dates
from isoline.core.labels import at, is_financial_company, series, to_float
from isoline.core.result import RedFlag, ScanResult


class Missing(ValueError):
    pass


def positive(x: float, label: str) -> float:
    if x <= 0:
        raise Missing(f"{label} must be positive")
    return x


def windows(fin: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    frames = {}
    for key in ("income_stmt", "balance_sheet", "cashflow"):
        df = fin.get(key)
        if not isinstance(df, pd.DataFrame) or df.empty:
            continue
        if not _dates(df.columns):
            df = df.T
        if not _dates(df.columns):
            return []
        df = df.copy(deep=False)
        df.columns = pd.to_datetime(df.columns).normalize()
        if df.columns.has_duplicates:
            return []
        frames[key] = df
    if not frames:
        return []
    dates = sorted(next(iter(frames.values())).columns, reverse=True)
    out = []
    for i, start in enumerate(dates[:10]):
        selected = [start]
        for end in dates[i + 1 : i + 4]:
            if not 340 <= (selected[-1] - end).days <= 390:
                break
            selected.append(end)
        out.append(
            (
                start.date().isoformat(),
                {**fin, **{k: f.reindex(columns=selected) for k, f in frames.items()}},
            )
        )
    return out


def models(fin: dict[str, Any], latest: bool) -> tuple[dict[str, float | None], dict[str, str]]:
    info = fin.get("info") or {}
    values: dict[str, float | None] = {}
    reasons: dict[str, str] = {}

    def get(key: str, i: int = 0) -> float:
        frame = (
            "income_stmt"
            if key in ("net_income", "ebit", "pretax", "revenue", "Diluted EPS", "cogs")
            else "cashflow"
            if key in ("cfo", "capex")
            else "balance_sheet"
        )
        v = at(series(fin.get(frame), key), i)
        if v is None:
            raise Missing(f"Missing {key} for {'prior' if i else 'current'} year")
        return v

    def record(name: str, fn: Callable[[], float], industrial: bool = True) -> None:
        try:
            if industrial and is_financial_company(info):
                raise Missing("Not applicable to financial firms")
            val = fn()
            if not math.isfinite(val):
                raise Missing("Non-finite result")
            values[name] = val
        except Missing as exc:
            values[name] = None
            reasons[name] = str(exc)

    def ev_yield() -> float:
        ev = to_float(info.get("enterpriseValue"))
        if (
            not latest
            or ev is None
            or not info.get("currency")
            or info.get("financialCurrency") != info["currency"]
        ):
            raise Missing("Requires current enterprise value in matching currency")
        return get("ebit") / positive(ev, "EV")

    def rule40() -> float:
        if "software" not in str(info.get("industry", "")).lower():
            raise Missing("Software industry classification required")
        sales = positive(get("revenue"), "Sales")
        return (
            sales / positive(get("revenue", 1), "Prior sales")
            - 1
            + (get("cfo") - abs(get("capex"))) / sales
        )

    def assets() -> float:
        return positive(get("total_assets"), "Assets")

    def wc() -> float:
        return get("current_assets") - get("current_liabilities")

    record(
        "zmijewski",
        lambda: (
            -4.3
            - 4.5 * get("net_income") / assets()
            + 5.7 * get("total_liabilities") / assets()
            - 0.004
            * get("current_assets")
            / positive(get("current_liabilities"), "Current liabilities")
        ),
    )
    record(
        "springate",
        lambda: (
            (1.03 * wc() + 3.07 * get("ebit") + 0.4 * get("revenue")) / assets()
            + 0.66 * get("pretax") / positive(get("current_liabilities"), "Current liabilities")
        ),
    )
    record(
        "sloan_cash",
        lambda: (
            2
            * (get("net_income") - get("cfo"))
            / positive(assets() + get("total_assets", 1), "Combined assets")
        ),
        False,
    )
    record(
        "graham_number",
        lambda: math.sqrt(
            22.5
            * positive(get("Diluted EPS"), "EPS")
            * positive(get("equity"), "Equity")
            / positive(get("shares"), "Shares")
        ),
        False,
    )
    record("earnings_yield", ev_yield)
    record(
        "return_on_capital",
        lambda: get("ebit") / positive(wc() + get("ppe"), "Working capital plus net PPE"),
    )

    def montier() -> float:
        def gap(i: int) -> float:
            return get("net_income", i) - get("cfo", i)

        def intensity(key: str, denom: str, i: int) -> float:
            return get(key, i) / positive(get(denom, i), denom)

        def depreciation(i: int) -> float:
            d = at(series(fin.get("cashflow"), "depreciation"), i)
            if d is None:
                raise Missing("Missing cash flow depreciation")
            return abs(d) / positive(get("Gross PPE", i), "Gross PPE")

        return sum(
            (
                gap(0) > gap(1),
                intensity("receivables", "revenue", 0) > intensity("receivables", "revenue", 1),
                intensity("inventory", "cogs", 0) > intensity("inventory", "cogs", 1),
                intensity("Other Current Assets", "revenue", 0)
                > intensity("Other Current Assets", "revenue", 1),
                depreciation(0) < depreciation(1),
                assets() / positive(get("total_assets", 1), "Prior assets") > 1.1,
            )
        )

    record("montier_c", montier)
    record("rule_of_40", rule40)
    return values, reasons


def signals(fin: dict[str, Any]) -> list[RedFlag]:
    def growth(frame: str, key: str) -> float | None:
        data = series(fin.get(frame), key)
        a, b = at(data), at(data, 1)
        return a / b - 1 if a is not None and b and b > 0 else None

    flags = []
    sales = growth("income_stmt", "revenue")
    for key in ("receivables", "inventory", "shares"):
        rate = growth("balance_sheet", key)
        if rate is None:
            continue
        if key == "shares":
            if rate > 0.05 + 1e-12:
                flags.append(
                    RedFlag(
                        "dilution",
                        round(100 * rate, 2),
                        "medium",
                        f"Share count rose {rate:.1%}, above 5%. Each existing share represents less of the company.",
                    )
                )
        elif sales is not None and rate > 0 and rate > sales + 0.10 + 1e-12:
            risk = (
                "customers may be paying more slowly"
                if key == "receivables"
                else "stock may be selling more slowly"
            )
            flags.append(
                RedFlag(
                    key + "_build",
                    round(100 * (rate - sales), 2),
                    "low",
                    f"{key.title()} grew {rate:.1%} against {sales:.1%} revenue growth. Check whether {risk}.",
                )
            )
    ni = at(series(fin.get("income_stmt"), "net_income"))
    cfo = at(series(fin.get("cashflow"), "cfo"))
    capex = at(series(fin.get("cashflow"), "capex"))
    if ni and ni > 0 and cfo is not None and capex is not None and cfo < abs(capex):
        flags.append(
            RedFlag(
                "profit_cash_gap",
                cfo - abs(capex),
                "medium",
                "Positive net income but operating cash did not cover capital expenditure. Check investment spending.",
            )
        )
    return flags


def enrich(
    result: ScanResult, fin: dict[str, Any], periods: list[tuple[str, dict[str, Any]]]
) -> None:
    info = fin.get("info") or {}
    result.source = fin.get("source") or "Source unavailable"
    result.reporting_currency = info.get("financialCurrency") or info.get("currency")
    from isoline.core.universe import metrics as scan_metrics

    for index, (period, view) in enumerate(periods):
        health = HealthEngine().run(view) if index else result.health
        flags = FlagsEngine().run(view)
        metrics, reasons = models(view, index == 0)
        metrics.update(
            piotroski_f=health.piotroski_f,
            altman_z=health.altman_z,
            beneish_m=flags.beneish_m,
            interest_coverage=health.interest_coverage,
        )
        for key, v in metrics.items():
            if v is None:
                reasons.setdefault(
                    key,
                    "; ".join(
                        health.notes
                        if key in ("piotroski_f", "altman_z")
                        else flags.notes
                        if key == "beneish_m"
                        else []
                    )
                    or "Missing inputs or zero denominator",
                )
        result.score_history.append({"period": period, "metrics": metrics, "reasons": reasons})
        if index == 0:
            result.red_flags.extend(signals(view))
            if result.highest_concern == "low" and any(
                f.severity == "medium" for f in result.red_flags
            ):
                result.highest_concern = "medium"
    result.score_history.reverse()
    latest = result.score_history[-1] if periods else {}
    direct = {
        "pe_ratio": "trailingPE",
        "pb_ratio": "priceToBook",
        "ev_ebitda": "enterpriseToEbitda",
    }
    for key, number in scan_metrics(result).items():
        provider_ratio = key in direct and to_float(info.get(direct[key])) is not None
        reason = latest.get("reasons", {}).get(key)
        if number is None and not reason:
            reason = "Insufficient comparable inputs or undefined denominator"
        result.provenance[key] = {
            "source": result.source,
            "period": None if provider_ratio else latest.get("period"),
            "currency": result.reporting_currency,
            "basis": "provider multiple" if provider_ratio else "derived",
            "reason": reason,
        }
