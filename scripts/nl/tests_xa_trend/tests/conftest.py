"""Every test runs against empty temporary roots: no test reads the store or writes the registry.

    python -m pytest scripts/nl/tests_xa_trend/tests -q
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # scripts/nl

import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def temporary_roots(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nl"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return tmp_path
