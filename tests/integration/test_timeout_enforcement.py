"""Run child pytest processes and prove hangs, failures and empty suites exit nonzero."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

CONFIG = Path(__file__).resolve().parents[2] / "pyproject.toml"


def run_child_pytest(folder: Path, *options: str) -> subprocess.CompletedProcess[str]:
    # pytest treats any non-empty value, even "0", as "disable plugin autoload".
    env = {name: value for name, value in os.environ.items() if name != "PYTEST_DISABLE_PLUGIN_AUTOLOAD"}
    # Without confcutdir pytest also collects every parent of the folder, up to the drive root.
    command = [sys.executable, "-m", "pytest", "-c", str(CONFIG), "--confcutdir", str(folder), "-p", "no:cacheprovider", *options, str(folder)]
    return subprocess.run(command, cwd=CONFIG.parent, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)


def test_pytest_timeout_stops_a_hanging_test(tmp_path):
    (tmp_path / "test_hang.py").write_text("def test_hang():\n    while True: pass\n", encoding="utf-8")
    result = run_child_pytest(tmp_path, "-o", "timeout=1")
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "+ Timeout +" in output, output
    assert "in test_hang" in output, output


def test_failing_assertion_exits_nonzero(tmp_path):
    (tmp_path / "test_failure.py").write_text("def test_failure():\n    assert False\n", encoding="utf-8")
    result = run_child_pytest(tmp_path)
    output = result.stdout + result.stderr
    assert result.returncode == pytest.ExitCode.TESTS_FAILED, output
    assert "1 failed" in output, output


def test_empty_suite_exits_nonzero(tmp_path):
    result = run_child_pytest(tmp_path)
    assert result.returncode == pytest.ExitCode.NO_TESTS_COLLECTED, result.stdout + result.stderr
