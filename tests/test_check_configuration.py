"""Verify the mandatory per-test timeout stays below the watcher command limits."""
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pytest_timeout_is_required():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    watcher = json.loads((ROOT / "tools" / "tickets-watcher.json").read_text(encoding="utf-8"))
    settings = config["tool"]["pytest"]["ini_options"]
    command_limit = min(watcher["analysis_test_timeout_seconds"], watcher["analysis_code_quality_timeout_seconds"])
    assert settings["required_plugins"] == ["pytest-timeout==2.4.0"]
    assert 0 < settings["timeout"] < command_limit
