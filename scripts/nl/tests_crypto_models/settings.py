"""Constants of the test (``config/research/crypto_models.yaml``), and the codes that tie a noise
check to code and settings and a stored fit to everything it was made from."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml
from crypto_base import settings as base

_DATA = str(base.ROOT / "scripts" / "nl" / "data")           # the network's module imports from it
if _DATA not in sys.path:
    sys.path.append(_DATA)

CONFIG = yaml.safe_load((base.ROOT / "config" / "research" / "crypto_models.yaml").read_text())
ID, PARENT = CONFIG["id"], "crypto_map"
HOURS = tuple(CONFIG["horizons"])
MODELS = ("M0", "M1", "M2", "M3")
HERE = Path(__file__).resolve().parent
# what is imported from the sister map: books, the four yardsticks, volume at price, their settings
SISTER = ("books.py", "middle_long.py", "measure.py", "trend.py", "geometry.py", "settings.py")
FIT = ("features.py", "models.py", "walk.py", "settings.py", "made_up.py")


def open_points() -> list[str]:
    return [k for k, v in CONFIG["open_points"].items() if not str(v["ruling"]).strip()]


def _sister_config() -> dict:
    c = yaml.safe_load((base.ROOT / "config" / "research" / "crypto_map.yaml").read_text())
    return {k: c[k] for k in ("nodes", "verdict", "owner", "states", "event_books")}


def _own(leave: tuple = ()) -> dict:
    points = {k: v["now"] for k, v in CONFIG["open_points"].items()}
    return {k: v for k, v in CONFIG.items() if k not in ("open_points", *leave)} | {
        "open_points": points}


def files() -> list[Path]:
    """The code a noise check belongs to, tests aside."""
    nl = HERE.parent
    return [*base.own_files(), *(nl / "tests_crypto_map" / f for f in SISTER),
            nl / "tests_chart_patterns" / "models.py", nl / "bench" / "stats.py",
            *(p for p in HERE.glob("*.py") if not p.name.startswith("test_"))]


def code_state() -> str:
    """Margins are left out, as the data version is: they are what the check finds, and the run
    compares them with it."""
    return base.code_hash(files(), base.CONFIG, _own(("margins",)), _sister_config())


def fit_state() -> str:
    """Of what a fit depends on: a changed statistic leaves finished fits valid."""
    nl = HERE.parent
    paths = [*(p for p in base.own_files() if p.name not in ("stats.py", "tables.py")),
             nl / "tests_crypto_map" / "geometry.py", nl / "tests_chart_patterns" / "models.py",
             *(HERE / f for f in FIT)]
    keep = ("horizons", "walk", "target_cut", "features", "models", "dense", "epoch_step",
            "validation_step", "update")
    own = {k: CONFIG[k] for k in keep} | {"nodes": _sister_config()["nodes"]}
    return base.code_hash(paths, {k: v for k, v in base.CONFIG.items() if k != "stats"}, own)
