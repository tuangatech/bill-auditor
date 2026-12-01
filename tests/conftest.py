from __future__ import annotations

import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture(scope="session")
def data_dir() -> Path:
    return DATA


@pytest.fixture(scope="session")
def answer_key() -> dict:
    return json.loads((DATA / "answer_key.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def scenario_file() -> dict:
    return json.loads((DATA / "scenarios.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def scenarios(scenario_file: dict) -> list[dict]:
    return scenario_file["scenarios"]
