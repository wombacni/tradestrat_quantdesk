"""Constants of the third map, and the one place where values of the first map are replaced.

The first map's modules read their constants from one shared dictionary at run time. This map uses
those modules unchanged and replaces the few keys under ``first_map`` in ``rs_smid.yaml`` inside
``with first_map():``; on leaving the block the old values are back.
"""

from __future__ import annotations

import copy
from contextlib import contextmanager
from pathlib import Path

import yaml
from tests_x_rs_onset_map import core

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "rs_smid.yaml").read_text())
ID = "x_rs_smid_map"


@contextmanager
def first_map():
    old = copy.deepcopy(core.CONFIG)
    try:
        for key, value in CONFIG["first_map"].items():
            if key not in core.CONFIG:
                raise KeyError(f"{key} is no constant of the first map")
            if isinstance(value, dict) and key != "halves":
                core.CONFIG[key].update(value)
            else:
                core.CONFIG[key] = copy.deepcopy(value)
        yield core.CONFIG
    finally:
        for key, value in old.items():
            if isinstance(value, dict) and key != "halves":
                core.CONFIG[key].clear()
                core.CONFIG[key].update(value)
            else:
                core.CONFIG[key] = value
