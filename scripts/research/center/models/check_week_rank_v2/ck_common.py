"""Paths, and steps 0 to 5 by import from week_rank (as the plan of version 2 says)."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SCRATCH = Path(os.environ["CK_SCRATCH"])
sys.path.append(str(ROOT / "scripts" / "research" / "center" / "models" / "week_rank"))

import wr_inputs  # noqa: E402,F401
import wr_settings  # noqa: E402,F401  (adds the other paths; used by the scripts that import this)
