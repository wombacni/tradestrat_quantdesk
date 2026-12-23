"""learned_weights: learned weights on five of the dashboard's price metrics against their
equal-weight mix (the frozen rule, its data, its runners).

Importing the package puts the bench, the data loaders and the repository root on ``sys.path``.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
