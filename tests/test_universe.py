import json
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from isoline.cli.app import app
from isoline.core.universe import parse, peers, screen_list
from tests.test_cli_commands import _fin


def data(t):
    if t == "BAD":
        raise ValueError("missing")
    f = _fin(t)
    f["info"]["trailingPE"] = {"X": 20, "Y": 10, "Z": 30}.get(t)
    return f


@pytest.mark.parametrize(
    "expr", ["roe>1 or 1", "__import__('os')", "profit<2", "roe>nan", "roe>1;foo", "x" * 1025]
)
def test_invalid(expr):
    with pytest.raises(ValueError):
        parse(expr)


@patch("isoline.core.scanner.load_financials", side_effect=data)
def test_distribution(load, tmp_path):
    result = peers("X", ["X", "Y", "Z", "BAD", "z"])
    row = result.distributions["pe_ratio"]
    assert row == {
        "value": 20,
        "percentile": 50,
        "q1": 15,
        "median": 20,
        "q3": 25,
        "n": 2,
        "reason": None,
    }
    assert result.to_frame().loc["pe_ratio", "n"] == 2
    assert result.skipped == {"BAD": "missing"}
    path = tmp_path / "sample.html"
    res = CliRunner().invoke(app, ["peers", "X", "Y", "Z", "--export", str(path)])
    assert res.exit_code == 0, res.output
    html = path.read_text(encoding="utf-8")
    assert "Content-Security-Policy" in html and "<script" not in html and "Percentile" in html


@patch("isoline.core.scanner.load_financials", side_effect=data)
def test_screen_and_watch(load, tmp_path):
    result = screen_list(["X", "Y", "Z", "BAD", "NA"], "pe_ratio>=20", "-pe_ratio", 1)
    assert result.matches[0].ticker == "Z"
    assert set(result.skipped) == {"X", "Y", "BAD", "NA"}
    path = tmp_path / "u.csv"
    path.write_text("ticker\nX\nY\nZ\n")
    runner = CliRunner()
    res = runner.invoke(
        app, ["screen", "--universe", str(path), "--where", "pe_ratio>25", "--json"]
    )
    assert json.loads(res.output)["matches"][0]["ticker"] == "Z"
    for args in [["add", "X", "Y"], ["add", "Y"], ["remove", "X"]]:
        assert runner.invoke(app, ["watch", *args]).exit_code == 0
    assert json.loads(runner.invoke(app, ["watch", "list", "--json"]).output) == ["Y"]
    assert (
        json.loads(runner.invoke(app, ["watch", "run", "--json"]).output)["matches"][0]["ticker"]
        == "Y"
    )
