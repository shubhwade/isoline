"""Exercise the installed package offline, including a cold CLI with a real SQLite hit."""

import json
import os
import runpy
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from isoline.cli.app import app
from isoline.core import providers

ROOT = Path(__file__).resolve().parents[2]
fixture = runpy.run_path(str(ROOT / "examples/make_sample_assets.py"))["synthetic"]


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ISOLINE_HOME"] = tmp

        def cold(*args: str) -> float:
            start = time.perf_counter()
            subprocess.run(
                [sys.executable, "-m", "isoline", *args],
                cwd=tmp,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            return time.perf_counter() - start

        version = statistics.median(cold("--version") for _ in range(3))
        runner = CliRunner()
        with (
            patch("isoline.core.loaders.load_financials", return_value=fixture()),
            patch("isoline.core.scanner.load_financials", return_value=fixture()),
        ):
            providers.fetch("ACME")
            for args in (
                "scan ACME --json",
                "compare ACME OTHER --no-report",
                "screen IT --no-report",
                "tui --help",
                "serve --help",
            ):
                res = runner.invoke(app, args.split())
                if res.exit_code:
                    raise RuntimeError(f"{args}: {res.output}") from res.exception
                if args.startswith("scan") and json.loads(res.output)["health"]["piotroski_f"] != 9:
                    raise RuntimeError("Unexpected synthetic score")
        guard = Path(tmp) / "sitecustomize.py"
        guard.write_text(
            "import sys\ndef block(event,args):\n if event=='socket.connect': raise RuntimeError('offline smoke')\nsys.addaudithook(block)\n"
        )
        os.environ["PYTHONPATH"] = tmp
        scan = statistics.median(cold("scan", "ACME", "--no-report") for _ in range(3))
        # Exercise redirected Windows output on every OS, outside the timing budget.
        output = subprocess.check_output(
            [sys.executable, "-m", "isoline", "scan", "ACME", "--no-report"],
            cwd=tmp,
            env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        )
        if "ACME" not in output.decode("utf-8"):
            raise RuntimeError("Missing ticker in redirected scan")
        print(f"Cold version {version:.3f}s, cached scan {scan:.3f}s")
        if "--budget" in sys.argv and (version >= 0.3 or scan >= 1):
            raise RuntimeError("Cold start or cached scan exceeded budget")


if __name__ == "__main__":
    main()
