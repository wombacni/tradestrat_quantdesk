"""Constants of the test (``config/research/chart_patterns.yaml``)."""

from __future__ import annotations

from pathlib import Path

import yaml

FILE = Path(__file__).resolve().parents[3] / "config" / "research" / "chart_patterns.yaml"
CONFIG = yaml.safe_load(FILE.read_text())
ID = "chart_patterns"
