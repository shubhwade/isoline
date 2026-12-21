"""Local state. Cached provider responses are JSON, never executable objects."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from isoline.core.validation import validate_ticker

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


def home() -> Path:
    root = os.getenv("APPDATA" if os.name == "nt" else "XDG_CONFIG_HOME")
    return Path(os.getenv("ISOLINE_HOME") or (Path(root or Path.home() / ".config") / "isoline"))


def config() -> dict[str, Any]:
    path = home() / "config.toml"
    if not path.exists():
        return {}
    try:
        options: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise ValueError("Invalid config.toml. Check TOML syntax or rename the file.") from None

    if options.get("provider", "auto") not in ("auto", "yahoo", "sec", "fmp"):
        raise ValueError("Choose provider auto, yahoo, sec or fmp in config.toml.")
    if not isinstance(options.get("peers", {}), dict):
        raise ValueError("Use a [peers] table in config.toml.")
    if any(not isinstance(options.get(k, ""), str) for k in ("currency", "fmp_api_key")):
        raise ValueError("Use strings for currency and FMP key in config.toml.")
    return options


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    home().mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(home() / "state.sqlite3")
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, expires REAL, payload TEXT)"
            )
            db.execute("CREATE TABLE IF NOT EXISTS watch (ticker TEXT PRIMARY KEY)")
            yield db
    finally:
        db.close()


def read(key: str) -> Any:
    with database() as db:
        row = db.execute(
            "SELECT payload FROM cache WHERE key=? AND expires>?", (key, time.time())
        ).fetchone()
    return json.loads(row[0]) if row else None


def write(key: str, payload: Any, ttl: int) -> None:
    data = json.dumps(payload, allow_nan=False)
    with database() as db:
        db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (key, time.time() + ttl, data))


def cache_info(clear: bool = False) -> tuple[int, int]:
    with database() as db:
        if clear:
            db.execute("DELETE FROM cache")
        total, fresh = db.execute(
            "SELECT count(*),count(CASE WHEN expires>? THEN 1 END) FROM cache", (time.time(),)
        ).fetchone()
        return total, fresh


def watch(add: list[str] | None = None, remove: list[str] | None = None) -> list[str]:
    with database() as db:
        for ticker in add or []:
            db.execute("INSERT OR IGNORE INTO watch VALUES (?)", (validate_ticker(ticker).upper(),))
        for ticker in remove or []:
            db.execute("DELETE FROM watch WHERE ticker=?", (validate_ticker(ticker).upper(),))
        return [row[0] for row in db.execute("SELECT ticker FROM watch ORDER BY ticker")]
