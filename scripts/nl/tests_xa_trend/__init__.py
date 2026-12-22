"""Developer code of the frozen strategy ``xa_trend`` (prereg/xa_trend.md, CLARIFICATIONS C2).

Importing the package puts the bench, the data loaders and ``quantdesk`` on ``sys.path``.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import quantdesk  # noqa: E402

if Path(quantdesk.__file__).resolve().parents[1] != ROOT:  # the venv also has the main checkout
    raise ImportError(f"quantdesk comes from {quantdesk.__file__}, not from {ROOT}; import "
                      "tests_xa_trend before anything that imports quantdesk")
