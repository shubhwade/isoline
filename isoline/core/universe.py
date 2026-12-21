"""Shared finite metric vocabulary for peer distributions, filters and watchlists."""

from __future__ import annotations

import math
import operator
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import quantiles
from typing import Any, cast

from isoline.core.labels import to_float
from isoline.core.result import ScanResult
from isoline.core.scanner import IsolineScanner
from isoline.core.screening import UNIVERSES, ScreenOutcome, resolve_sector
from isoline.core.validation import InvalidInputError, validate_ticker

FIELDS = {
    "health": "piotroski_f altman_z debt_to_equity current_ratio interest_coverage",
    "quality": "net_margin asset_turnover equity_multiplier roe roic fcf fcf_margin fcf_to_net_income accruals_ratio dso_days dio_days dpo_days cash_conversion_cycle_days share_count_change",
    "growth": "revenue_cagr_3y pat_cagr_3y fcf_yield",
    "valuation": "pe_ratio pb_ratio ev_ebitda",
}
MODELS = "montier_c zmijewski springate sloan_cash graham_number earnings_yield return_on_capital rule_of_40".split()
NAMES = ["beneish_m", *(key for group in FIELDS.values() for key in group.split()), *MODELS]
OPS = {
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}


def metrics(r: ScanResult) -> dict[str, float | None]:
    data = {"beneish_m": r.beneish_m}
    for group, keys in FIELDS.items():
        for key in keys.split():
            data[key] = to_float(getattr(getattr(r, group), key, None))
    annual = r.score_history[-1]["metrics"] if r.score_history else {}
    data.update({k: annual.get(k) for k in MODELS})
    return data


def tickers(items: list[str]) -> list[str]:
    if not isinstance(items, list) or not 1 <= len(items) <= 500:
        raise InvalidInputError("Supply 1 to 500 tickers.")
    return list(dict.fromkeys(validate_ticker(item).upper() for item in items))


def universe(name: str) -> list[str]:
    path = Path(name)
    if path.is_file():
        with path.open(encoding="utf-8-sig") as handle:
            data = handle.read(64001)
        if len(data) > 64000:
            raise InvalidInputError("Use a one-column ticker list under 64,000 characters.")
        lines = [x.strip() for x in data.splitlines() if x.strip()]
        return tickers(lines[1:] if lines and lines[0].lower() == "ticker" else lines)
    return UNIVERSES[resolve_sector(name)]


def field(name: str) -> str:
    if name == "piotroski":
        return "piotroski_f"
    if name not in NAMES:
        raise InvalidInputError("Unknown metric. Try piotroski, altman_z or roe.")
    return name


def parse(where: str) -> list[tuple[str, str, float]]:
    if not isinstance(where, str) or len(where) > 1024:
        raise InvalidInputError("Use a filter of at most 1024 characters.")
    clauses = []
    for term in re.split(r"\s+and\s+", where.strip()) if where else []:
        match = re.fullmatch(
            r"([a-z][a-z_0-9]*)\s*(>=|<=|==|!=|>|<)\s*(-?(?:\d+(?:\.\d*)?|\.\d+))", term
        )
        if not match or not math.isfinite(float(match[3])):
            raise InvalidInputError(
                "Use numeric comparisons joined by and, e.g. piotroski>=7 and roe>0.1"
            )
        clauses.append((field(match[1]), match[2], float(match[3])))
    return clauses


def screen_list(
    items: list[str],
    where: str = "",
    sort: str = "",
    limit: int = 500,
    scanner: IsolineScanner | None = None,
) -> ScreenOutcome:
    rules = parse(where)
    if type(limit) is not int or not 1 <= limit <= 500 or not isinstance(sort, str):
        raise InvalidInputError("Use a metric for sort and a limit from 1 to 500.")
    by = field(sort.removeprefix("-")) if sort else ""
    out = ScreenOutcome()
    engine = scanner or IsolineScanner()
    for ticker in tickers(items):
        try:
            r = engine.scan(ticker)
        except (ValueError, OSError) as exc:
            out.skipped[ticker] = str(exc)
            continue
        values = metrics(r)
        for key, op, threshold in rules:
            v = values[key]
            if v is None or not OPS[op](v, threshold):
                out.skipped[ticker] = (
                    f"{key} unavailable" if v is None else f"{key} {v:g} fails {op} {threshold:g}"
                )
                break
        else:
            if by and values[by] is None:
                out.skipped[ticker] = f"{by} unavailable for sorting"
            else:
                out.matches.append(r)
    if by:
        out.matches.sort(key=lambda r: cast(float, metrics(r)[by]), reverse=sort.startswith("-"))
    for r in out.matches[limit:]:
        out.skipped[r.ticker] = "Outside result limit"
    out.matches = out.matches[:limit]
    return out


@dataclass
class PeerResult:
    ticker: str
    members: list[str]
    distributions: dict[str, dict[str, Any]]
    skipped: dict[str, str]
    periods: dict[str, dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_frame(self) -> Any:
        import pandas as pd

        return pd.DataFrame.from_dict(self.distributions, orient="index")


def peers(ticker: str, members: list[str], scanner: IsolineScanner | None = None) -> PeerResult:
    target = validate_ticker(ticker).upper()
    cohort = [t for t in tickers(members) if t != target]
    if not cohort:
        raise InvalidInputError("Choose peers other than the target ticker.")
    engine = scanner or IsolineScanner()
    subject = engine.scan(target)
    out = screen_list(cohort, scanner=engine)
    seen = {subject.ticker.upper()}
    rows = []
    periods = {}
    for r in [subject, *out.matches]:
        if r is not subject:
            if r.ticker.upper() in seen:
                out.skipped[r.ticker] = "Duplicate resolved symbol"
                continue
            seen.add(r.ticker.upper())
            rows.append((r, metrics(r)))
        periods[r.ticker] = {
            "source": r.source,
            "currency": r.reporting_currency,
            "period": r.statements.periods[0] if r.statements and r.statements.periods else None,
        }
    result = PeerResult(target, [r.ticker for r, _ in rows], {}, out.skipped, periods)
    for key, v in metrics(subject).items():
        sample = []
        for r, data in rows:
            x = data[key]
            if key in ("fcf", "graham_number") and (
                not subject.reporting_currency or r.reporting_currency != subject.reporting_currency
            ):
                continue
            if x is not None:
                sample.append(x)
        n = len(sample)
        q1 = mid = q3 = rank = None
        if n >= 2:
            q1, mid, q3 = quantiles(sample, n=4, method="inclusive")
            if v is not None:
                rank = 100 * sum((x < v) + 0.5 * (x == v) for x in sample) / n
        result.distributions[key] = {
            "value": v,
            "n": n,
            "median": mid,
            "q1": q1,
            "q3": q3,
            "percentile": rank,
            "reason": "Need two comparable peers"
            if n < 2
            else "Target unavailable"
            if v is None
            else None,
        }
    return result
