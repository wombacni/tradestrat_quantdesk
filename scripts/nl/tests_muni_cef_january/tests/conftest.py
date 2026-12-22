"""Paths, a temporary project root for every test (nothing reaches the real registry or results),
no real data store, and the hedge's synthetic name."""

import sys
from pathlib import Path

import pytest

_WORKTREE = Path(__file__).resolve().parents[4]
for _p in (str(_WORKTREE / "scripts" / "nl"), str(_WORKTREE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tests_muni_cef_january import rule  # noqa: E402


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "no-store"))
    monkeypatch.setitem(rule.RULE, "hedge_symbol", "SYNMUB")
    return root
