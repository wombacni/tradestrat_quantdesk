"""A throw-away project root for the ``loser_eom`` tests.

The autouse fixture points the registry, the read log and the pre-registrations
(``QUANTDESK_NL_ROOT``) and the result folder (``QUANTDESK_STORE``) at a temporary folder, so no
test can touch the real files.
"""

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
for _p in (str(HERE), str(HERE.parent), str(ROOT / "scripts" / "nl" / "data"),
           str(ROOT / "scripts" / "nl"), str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root
