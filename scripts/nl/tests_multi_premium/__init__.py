"""Candidate multi_premium (the portfolio of frozen sleeves and overlays), team T6."""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
# this checkout first: the venv's editable install points to another one
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) in sys.path:
        sys.path.remove(str(_p))
    sys.path.insert(0, str(_p))

import quantdesk  # noqa: E402

if not Path(quantdesk.__file__).resolve().is_relative_to(ROOT):
    raise ImportError(f"quantdesk comes from {quantdesk.__file__}, not from {ROOT}")

CANDIDATE = "multi_premium"
HYPOTHESIS = "H1"
TEAM = "T6"

# constants of the frozen rule that are not numbers in the pre-registration's front matter
CONFIG_FILE = ROOT / "config" / "research" / "multi_premium.yaml"
PARAMS = yaml.safe_load(CONFIG_FILE.read_text())
