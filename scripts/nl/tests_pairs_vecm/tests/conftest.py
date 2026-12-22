"""A throw-away project root for the ``pairs_vecm`` tests: the registry, the read log and the
pre-registrations (``QUANTDESK_NL_ROOT``) and the result folder (``QUANTDESK_STORE``) point at a
temporary folder, so that no test can touch the real files."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT / "scripts" / "nl") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts" / "nl"))

import tests_pairs_vecm  # noqa: E402, F401  (puts this checkout first on sys.path)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root
