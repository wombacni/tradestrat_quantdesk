"""Test setup for rb_core: every test gets a throw-away project root and data root, so none can
touch the real registry, read log, results or store. All data is made up."""

import sys
from pathlib import Path

import pytest

_NL = Path(__file__).resolve().parents[2]
if str(_NL) not in sys.path:
    sys.path.insert(0, str(_NL))

import tests_rb_core  # noqa: E402,F401  (puts the bench and the loaders on sys.path)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root
