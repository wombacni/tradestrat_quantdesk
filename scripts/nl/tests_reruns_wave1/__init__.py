"""Reruns on better data, wave 1 (docs/research/next-level/prereg/reruns_wave1.md).

Importing the package puts the bench, the data loaders and the repository root on ``sys.path``.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
