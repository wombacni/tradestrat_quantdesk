"""Constants of the fourth map (``config/research/rs_short.yaml``)."""

from __future__ import annotations

from pathlib import Path

import yaml

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "rs_short.yaml").read_text())
ID = "x_rs_short_map"
