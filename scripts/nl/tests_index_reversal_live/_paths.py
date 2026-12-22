"""Import paths for the files of this folder: the repo root, the bench and the data loaders."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

for _p in (ROOT, ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", HERE):
    if str(_p) in sys.path:
        sys.path.remove(str(_p))
    sys.path.insert(0, str(_p))  # HERE ends up first: data.py here, not scripts/nl/data/
