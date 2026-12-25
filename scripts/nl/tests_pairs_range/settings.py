"""Constants of the test (``config/research/pairs_range.yaml``)."""

from __future__ import annotations

import itertools
from pathlib import Path

import yaml

CONFIG = yaml.safe_load((Path(__file__).resolve().parents[3] / "config" / "research"
                         / "pairs_range.yaml").read_text())
ID = "pairs_range"
CELLS = [dict(zip(CONFIG["grid"], v, strict=True))
         for v in itertools.product(*CONFIG["grid"].values())]
