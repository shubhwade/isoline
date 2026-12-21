"""Generate CLI option reference and versioned JSON output schemas."""

import json
from pathlib import Path

from pydantic import TypeAdapter
from typer.main import get_command
from typing_extensions import TypedDict

from isoline.cli.app import app
from isoline.core.dcf import DCFResult
from isoline.core.result import ScanResult, StatementsResult
from isoline.core.reverse import ReverseDCFResult
from isoline.core.universe import PeerResult

DOCS = Path(__file__).resolve().parents[2] / "docs"
lines = ["# Command options", "", "Generated from the CLI. See [examples](cli.md).", ""]
for name, cmd in sorted(get_command(app).commands.items()):
    if cmd.hidden:
        continue
    lines += ["## " + name, "", (cmd.help or "").split("\n")[0], "", "~~~text"]
    for param in cmd.params:
        names = ", ".join(param.opts + param.secondary_opts)
        lines.append(f"{names:36} {getattr(param, 'help', None) or ''}".rstrip())
    lines += ["~~~", ""]
(DOCS / "options.md").write_text("\n".join(lines), encoding="utf-8")


class Screen(TypedDict):
    matches: list[ScanResult]
    skipped: dict[str, str]


for name, cls in {
    "scan": ScanResult,
    "statements": StatementsResult,
    "value": DCFResult,
    "reverse": ReverseDCFResult,
    "peers": PeerResult,
    "screen": Screen,
    "watch": list[str] | Screen,
}.items():
    schema = TypeAdapter(cls).json_schema(mode="serialization")
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = f"https://shubhwade.github.io/isoline/schemas/{name}-v1.json"
    for model in [schema, *schema.get("$defs", {}).values()]:
        if "properties" in model:
            model["required"] = list(model["properties"])
            if "schema_version" in model["properties"]:
                model["properties"]["schema_version"]["const"] = 1
    (DOCS / "schemas" / f"{name}-v1.json").write_text(
        json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
