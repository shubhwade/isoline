import json
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from examples.make_sample_assets import synthetic
from isoline.cli.app import app
from isoline.core.dcf import run_dcf
from isoline.sdk import reverse
from tests.test_dcf import _fin


@pytest.mark.parametrize("years", [1, 2, 5, 15])
@pytest.mark.parametrize("growth", [-0.65, 0, 0.12, 1.0])
def test_round_trip(years, growth):
    fin = _fin([150], [-50])
    price = run_dcf(fin, "X", growth=growth, years=years).per_share
    fin.pop("income_stmt")
    fin["info"]["regularMarketPrice"] = price
    with patch("isoline.core.loaders.load_financials", return_value=fin):
        result = reverse("X", years=years)
    assert result.price_source == "market"
    assert result.implied_growth == pytest.approx(growth)
    assert result.projected_fcf[0] == pytest.approx(100 * (1 + growth))
    assert len(result.projected_fcf) == years
    assert result.sensitivity[2]["implied_growth"] == result.implied_growth


@pytest.mark.parametrize(
    "kwargs",
    [
        {"price": 0},
        {"price": float("nan")},
        {"years": 1.2},
        {"years": 16},
        {"discount": 0.025},
        {"terminal": -0.06},
        {"discount": float("inf")},
    ],
)
def test_reject_before_fetch(kwargs):
    with patch("isoline.core.loaders.load_financials") as load, pytest.raises(ValueError):
        reverse("X", **kwargs)
    load.assert_not_called()


def test_price_override_and_unavailable_inputs():
    fin = _fin([150], [-50], price=10)
    fin["info"]["currency"] = "GBP"
    with patch("isoline.core.loaders.load_financials", return_value=fin):
        assert reverse("X").implied_growth is None
        result = reverse("X", price=10, terminal=0, years=1)
        assert result.implied_growth == 0
        assert result.currency == "USD" and result.price_source == "input"
        assert reverse("X", price=1000).implied_growth is None
        assert reverse("X", price=10, discount=0.03).sensitivity[0]["implied_growth"] is None
        fin["info"].clear()
        assert reverse("X", price=10).implied_growth is None
    with patch("isoline.core.loaders.load_financials", return_value=_fin([1], [-2])):
        assert reverse("X", price=10).implied_growth is None


def test_cli_and_website_match_synthetic_company():
    page = (Path(__file__).parents[1] / "website/index.html").read_text(encoding="utf-8")
    runner = CliRunner()
    with patch("isoline.core.loaders.load_financials", return_value=synthetic()):
        for price in [15, 20, 25]:
            args = ["reverse", "ACME", "--price", str(price)]
            data = json.loads(runner.invoke(app, [*args, "--json"]).stdout)
            growth = f"{data['implied_growth']:.2%}"
            flow = f"{data['projected_fcf'][0] / 1e6:.2f}"
            low, high = [f"{data['sensitivity'][i]['implied_growth']:.2%}" for i in (1, 3)]
            assert f"{price}: {[growth, flow, low, high]}" in page
            assert growth in runner.invoke(app, args).stdout
