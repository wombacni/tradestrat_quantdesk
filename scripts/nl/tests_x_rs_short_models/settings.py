"""Constants of the model test (``config/research/rs_short_models.yaml``) and of its parent."""

from __future__ import annotations

from pathlib import Path

import yaml
from tests_x_rs_short_map.settings import CONFIG as PARENT  # noqa: F401
from tests_x_rs_short_map.settings import ID as PARENT_ID  # noqa: F401

CONFIG = yaml.safe_load((Path(__file__).resolve().parents[3] / "config" / "research"
                         / "rs_short_models.yaml").read_text())
ID = "x_rs_short_models"
