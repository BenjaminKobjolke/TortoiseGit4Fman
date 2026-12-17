"""Function-scoped fman imports keep plugin state isolated per test."""
import importlib
import sys

import pytest

from fman_doubles import make_fman_modules


@pytest.fixture
def plugin(monkeypatch):
    prior = {name: sys.modules.get(name) for name in ("tortoise_git", "fman", "fman.url", "fman.fs")}
    modules = make_fman_modules()
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    sys.modules.pop("tortoise_git", None)
    imported = importlib.import_module("tortoise_git")
    try:
        yield imported
    finally:
        imported.GitStatusFS._cache.clear()
        sys.modules.pop("tortoise_git", None)
        for name, module in prior.items():
            if module is not None:
                sys.modules[name] = module
