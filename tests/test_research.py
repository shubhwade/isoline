import math
from unittest.mock import patch

import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st

import isoline
from isoline.core.labels import divide
from isoline.core.research import models, signals, windows


def sample():
    dates = pd.to_datetime(["2025-12-31", "2024-12-31"])

    def frame(rows):
        return pd.DataFrame(rows, index=dates).T

    return {
        "info": {
            "industry": "Software",
            "enterpriseValue": 200,
            "currency": "USD",
            "financialCurrency": "USD",
        },
        "income_stmt": frame(
            {
                "Net Income": [10, 8],
                "Total Revenue": [120, 100],
                "Pretax Income": [15, 9],
                "EBIT": [20, 10],
                "Diluted EPS": [2, 1],
            }
        ),
        "balance_sheet": frame(
            {
                "Total Assets": [100, 100],
                "Total Liabilities": [50, 40],
                "Current Assets": [40, 30],
                "Current Liabilities": [20, 18],
                "Net PPE": [20, 19],
                "Ordinary Shares Number": [5, 4],
                "Stockholders Equity": [50, 60],
                "Inventory": [15, 10],
            }
        ),
        "cashflow": frame({"Operating Cash Flow": [12, 11], "Capital Expenditure": [-6, -5]}),
    }


def test_golden_models():
    fin = sample()
    fin["income_stmt"].loc["Cost Of Revenue"] = [60, 55]
    fin["balance_sheet"].loc["Other Current Assets"] = [12, 9]
    fin["balance_sheet"].loc["Accounts Receivable"] = [25, 22]
    fin["balance_sheet"].loc["Gross PPE"] = [25, 24]
    fin["cashflow"].loc["Depreciation"] = [2, 3]
    scores, notes = models(fin, True)
    assert not notes
    assert scores == pytest.approx(
        dict(
            montier_c=4,
            zmijewski=-1.908,
            springate=1.795,
            sloan_cash=-0.02,
            graham_number=math.sqrt(450),
            earnings_yield=0.1,
            return_on_capital=0.5,
            rule_of_40=0.25,
        )
    )
    assert {f.type for f in signals(fin)} == {"inventory_build", "dilution"}
    fin["cashflow"].iloc[0, 0] = 1
    assert signals(fin)[-1].type == "profit_cash_gap"
    fin["info"]["sector"] = "Financial Services"
    assert models(fin, True)[0]["zmijewski"] is None


def test_no_lookahead():
    fin = sample()
    with patch("isoline.core.scanner.load_financials", return_value=fin):
        result = isoline.analyze("X")
    assert result.to_frame().period.tolist() == ["2024-12-31", "2025-12-31"]
    assert result.score_history[0]["metrics"]["earnings_yield"] is None
    for key in ("balance_sheet", "cashflow", "income_stmt"):
        fin[key].columns = pd.to_datetime(["2025-12-31", "2022-12-31"])
    assert len(windows(fin)[0][1]["income_stmt"].columns) == 1


@given(
    st.one_of(st.none(), st.integers(-10000, 10000)),
    st.one_of(st.none(), st.integers(-10000, 10000)),
)
def test_divide(x, y):
    if x is None or not y:
        assert divide(x, y) is None
    else:
        assert divide(x, y) == x / y
