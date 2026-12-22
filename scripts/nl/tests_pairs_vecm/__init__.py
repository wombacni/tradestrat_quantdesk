"""``pairs_vecm``: cointegrated stock pairs with error correction (team T7).

Import as ``from tests_pairs_vecm import ...``; this puts the checkout this file lies in first on
``sys.path`` (the environment's editable install may point to another one).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT)):
    while _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)
