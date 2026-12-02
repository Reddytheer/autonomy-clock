"""Load the synthetic scenarios shared by the CLI, the tests and the web page."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from .core import Workflow
from .deal import Account

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "scenarios" / "scenarios.json"


def _read(path: Path | str | None) -> dict:
    return json.loads(Path(path or DEFAULT_PATH).read_text())


def load_workflows(name: str, path: Path | str | None = None) -> list[Workflow]:
    data = _read(path)["workflows"]
    if name not in data:
        raise KeyError(f"unknown scenario {name!r}; choose from {sorted(data)}")
    return [Workflow(**w) for w in data[name]]


def load_portfolio(path: Path | str | None = None) -> list[Account]:
    data = _read(path)
    accounts = []
    for a in data["portfolio"]:
        flows = [Workflow(**w) for w in data["workflows"][a["scenario"]]]
        scaled = tuple(replace(w, daily_volume=w.daily_volume * a["scale"]) for w in flows)
        accounts.append(Account(a["name"], a["start_day"], scaled))
    return accounts
