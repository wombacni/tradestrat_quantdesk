"""learned_weights_v2: the parent's five metrics with weights and signs learned by a ridge
regression shrunk towards zero (second version under protocol amendment A13; parent:
``tests_learned_weights``, from which everything unchanged is imported).

Importing the package puts the bench, the data loaders and the repository root on ``sys.path``.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
