"""Transform statement views only. Annual risk models never consume quarterly data."""

from __future__ import annotations

import math
import re
from datetime import date

import requests

from isoline.core import storage
from isoline.core.errors import ProviderUnavailableError
from isoline.core.result import StatementsResult


def trailing(st: StatementsResult) -> None:
    dates = list(map(date.fromisoformat, st.periods))
    if len(dates) != 4 or any(
        not 75 <= (a - b).days <= 105 for a, b in zip(dates, dates[1:], strict=False)
    ):
        raise ValueError("TTM requires four consecutive fiscal quarters. Try --period quarterly.")
    for line in st.balance:
        line.values = line.values[:1]
    for line in st.income + st.cashflow:
        values = [v for v in line.values if v is not None]
        line.values = [sum(values) if len(values) == 4 and not line.per_share else None]
        line.computed = True
    st.notes.append(
        f"TTM ending {dates[0]} from quarters ending {', '.join(st.periods)}. Balance sheet at period end. EPS and incomplete flows unavailable."
    )
    st.periods = st.periods[:1]


def rate(base: str, target: str, end: str, refresh: bool) -> tuple[float, str]:
    key = f"fx:{base}:{target}:{end}"
    data = None if refresh else storage.read(key)
    from_cache = bool(data)
    if not data:
        try:
            res = requests.get(
                f"https://api.frankfurter.dev/v1/{end}",
                params={"base": base, "symbols": target},
                timeout=12,
            )
            res.raise_for_status()
            data = res.json()
        except (requests.RequestException, ValueError):
            raise ProviderUnavailableError(
                "FX rate unavailable. Check the currency pair or omit --currency."
            ) from None
    try:
        fx = float(data["rates"][target])
        day = date.fromisoformat(data["date"])
        if (
            not math.isfinite(fx)
            or fx <= 0
            or data["base"] != base
            or not 0 <= (date.fromisoformat(end) - day).days <= 7
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("Unusable FX quote. Retry in the original currency.") from None
    if not from_cache:
        storage.write(key, data, 86400)
    return fx, day.isoformat()


def convert(st: StatementsResult, target: str, refresh: bool) -> None:
    target = target.upper()
    if not all(re.fullmatch("[A-Z]{3}", code) for code in (target, st.currency)):
        raise ValueError("Use a three-letter currency and a source with known reporting currency.")
    if target == st.currency:
        return
    for i, end in enumerate(st.periods):
        fx, day = rate(st.currency, target, end, refresh)
        for line in st.income + st.cashflow + st.balance:
            v = line.values[i]
            if v is not None:
                line.values[i] = v * fx
        st.notes.append(
            f"{end} translated at Frankfurter closing reference rate on {day}: 1 {st.currency} = {fx:g} {target}."
        )
    st.currency = target
