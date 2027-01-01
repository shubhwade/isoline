from unittest.mock import Mock, patch

import pandas as pd
import pytest
from typer.testing import CliRunner

from examples.make_sample_assets import synthetic
from isoline.cli.app import app
from isoline.core import providers, storage
from isoline.core.engines.statements import StatementsEngine
from isoline.core.periods import convert, trailing


def test_snapshots():
    source = Mock()
    source.name = "sample"
    source.fetch.return_value = synthetic()
    with patch("isoline.core.storage.time.time", return_value=100):
        a = providers.fetch("ABC", source)
        b = providers.fetch("ABC", source)
        assert source.fetch.call_count == 1
        assert storage.cache_info() == (1, 1)
        pd.testing.assert_frame_equal(a["cashflow"], b["cashflow"], check_dtype=False)
        providers.fetch("ABC", source, refresh=True)
    providers.fetch("ABC", source)
    assert source.fetch.call_count == 3
    assert CliRunner().invoke(app, ["cache", "clear"]).exit_code == 0
    assert storage.cache_info() == (0, 0)


@pytest.mark.parametrize("damage", ["home_is_a_file", "corrupt_database"])
def test_unusable_cache_never_blocks_a_scan(tmp_path, monkeypatch, damage):
    """Containers and notebooks often have no writable home; the cache is only an optimisation."""
    root = tmp_path / "broken"
    if damage == "home_is_a_file":
        root.write_text("not a directory")
    else:
        root.mkdir()
        (root / "state.sqlite3").write_text("not a database" * 50)
    monkeypatch.setenv("ISOLINE_HOME", str(root))
    with patch("isoline.core.scanner.load_financials", return_value=synthetic()):
        res = CliRunner().invoke(app, ["scan", "ACME", "--no-report"])
    assert res.exit_code == 0, res.output
    # Watchlists hold user data, so they still report the problem instead of losing it.
    assert CliRunner().invoke(app, ["watch", "add", "AAPL"]).exit_code != 0


def test_expired_snapshots_are_deleted_but_watchlists_stay(tmp_path, monkeypatch):
    monkeypatch.setenv("ISOLINE_HOME", str(tmp_path))
    storage.watch(add=["AAPL"])
    with patch("isoline.core.storage.time.time", return_value=100):
        storage.write("old", {"n": 1}, 10)
        storage.write("fresh", {"n": 2}, 1000)
    with patch("isoline.core.storage.time.time", return_value=200):
        storage.write("new", {"n": 3}, 10)
        assert storage.cache_info() == (2, 2)
        assert storage.read("old") is None and storage.read("fresh") == {"n": 2}
    assert storage.watch() == ["AAPL"]


def test_ttm_and_fx():
    st = StatementsEngine().run(synthetic())
    with pytest.raises(ValueError):
        trailing(st)
    st.periods = ["2024-12-31", "2024-09-30", "2024-06-30", "2024-03-31"]
    st.income[0].values = [10, 20, 30, 40]
    st.cashflow[0].values = [10, 20, None, 40]
    balance = st.balance[0].values[0]
    trailing(st)
    assert st.balance[0].values == [balance]
    assert st.cashflow[0].values == [None]
    assert st.income[0].values == [100]
    with patch("requests.get") as get:
        get.return_value.json.return_value = {
            "base": "USD",
            "rates": {"EUR": 0.8},
            "date": "2024-12-30",
        }
        convert(st, "EUR", False)
        assert st.income[0].values == [80]
        assert "2024-12-30" in st.notes[-1]
        with pytest.raises(ValueError):
            convert(st, "EU", False)


def test_keyed(monkeypatch):
    monkeypatch.delenv("FMP_API_KEY", raising=False)
    with pytest.raises(ValueError):
        providers.fetch("ABC", "fmp")
    monkeypatch.setenv("FMP_API_KEY", "sample")
    with patch("requests.get") as get:
        get.return_value.json.return_value = [
            {"date": "2024-12-31", "reportedCurrency": "USD", "revenue": 25}
        ]
        assert providers.fetch("ABC", "fmp")["income_stmt"].loc["Total Revenue"].iloc[0] == 25
        assert get.call_count == 3


def test_provider_selection():
    with pytest.raises(ValueError):
        providers.fetch("ABC", "unknown")
    with pytest.raises(ValueError):
        providers.fetch("ABC", "sec", quarterly=True)
    with patch("isoline.core.edgar.load_edgar", return_value=synthetic()):
        assert providers.fetch("ABC", "sec")["info"]["symbol"] == "ACME"
    with patch("isoline.core.loaders._import_yfinance") as yf:
        item = yf.return_value.Ticker.return_value
        item.info = {}
        item.quarterly_income_stmt = synthetic()["income_stmt"]
        assert providers.fetch("ABC", "yahoo", True)["info"] == {}
