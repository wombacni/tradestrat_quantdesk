"""Test setup of multi_premium: a temporary project root for the bench (registry, frozen
pre-registration) and no data file."""

import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

WORKTREE = Path(__file__).resolve().parents[4]
for _p in (WORKTREE, WORKTREE / "scripts" / "nl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import registry  # noqa: E402

PREREG = WORKTREE / "docs" / "research" / "next-level" / "prereg"


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root with the frozen pre-registration of multi_premium."""
    root = tmp_path / "nlroot"
    target = root / "docs" / "research" / "next-level" / "prereg"
    target.mkdir(parents=True)
    for name in ("multi_premium.md", "frozen.csv"):
        shutil.copy(PREREG / name, target / name)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.delenv("QUANTDESK_STORE", raising=False)
    assert registry.root() == root.resolve()
    return root


@pytest.fixture(autouse=True)
def no_data_files(monkeypatch):
    """The store is parquet: nothing here may read it."""
    def closed(*args, **kwargs):
        raise AssertionError("this test tried to read a data file")

    monkeypatch.setattr(pd, "read_parquet", closed)
