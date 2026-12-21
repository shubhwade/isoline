import json
from pathlib import Path
from unittest.mock import patch

import jsonschema
import pytest
from typer.testing import CliRunner

from isoline.cli.app import app
from tests.test_cli_commands import _fin


@pytest.mark.parametrize(
    "args",
    [
        "scan X",
        "statements X",
        "value X",
        "reverse X --price 12",
        "screen IT",
        "peers X Y Z",
        "watch list",
    ],
)
def test_machine_output(args):
    name = args.split()[0]
    schema = json.loads(
        (Path(__file__).parents[1] / "docs" / "schemas" / f"{name}-v1.json").read_text(
            encoding="utf-8"
        )
    )
    with (
        patch("isoline.core.scanner.load_financials", side_effect=_fin),
        patch("isoline.core.loaders.load_financials", side_effect=_fin),
    ):
        res = CliRunner().invoke(app, [*args.split(), "--json"])
    assert res.exit_code == 0, res.output
    jsonschema.validate(json.loads(res.output), schema)


def test_cli_snapshot():
    runner = CliRunner()
    assert runner.invoke(app, ["cache", "info"]).output == "0 fresh / 0 stored snapshots\n"
    assert runner.invoke(app, ["watch", "add", "msft", "AAPL", "MSFT"]).output == "AAPL\nMSFT\n"


def test_csv_preserves_zero(tmp_path):
    import csv

    from tests.test_cli import fake_scan_result

    result = fake_scan_result()
    result.health.piotroski_f = 0
    result.health.altman_z = None
    out = tmp_path / "zero.csv"
    with patch("isoline.cli.app.IsolineScanner.scan", return_value=result):
        response = CliRunner().invoke(app, ["scan", "X", "--no-report", "--export", str(out)])
    assert response.exit_code == 0
    with out.open(encoding="utf-8") as handle:
        health = [r["Value"] for r in csv.DictReader(handle) if r["Category"] == "Health"]
    assert health[:2] == ["0", "n/a"]


def test_unknown_config_rejected_before_loading():
    from isoline.core.storage import home

    home().mkdir(exist_ok=True)
    (home() / "config.toml").write_text('provider="unknown"')
    with patch("isoline.core.scanner.load_financials") as load:
        assert CliRunner().invoke(app, ["scan", "X", "--no-report"]).exit_code != 0
        load.assert_not_called()
