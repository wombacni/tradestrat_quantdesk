"""Constants (``config/research/crypto_engine.yaml``), bar sizes, the 64 cells (52 tests, 12
described) and the hash that ties a noise check and stored fits to code and settings."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from crypto_base import settings as base
from tests_chart_patterns import data as parent_data
from tests_chart_patterns.settings import CONFIG as PARENT
from tests_crypto_map.settings import CONFIG as MAP

CONFIG = yaml.safe_load((base.ROOT / "config" / "research" / "crypto_engine.yaml").read_text())
BASE, ID = base.CONFIG, CONFIG["id"]
LockedDates, refuse_locked = base.LockedDates, base.refuse_locked
SIZES = ("h4", "d1")
WORDS = {"h1": "1 hour", "h4": "4 hours", "d1": "1 day"}


@dataclass(frozen=True)
class Spec:
    """One bar size. ``k``: fine bars in a bar. ``shift``: hours the bars are cut late."""

    name: str
    hours: int
    fine: int
    level: str
    shift: int = 0

    @property
    def minutes(self) -> int:
        return 60 * self.hours

    @property
    def k(self) -> int:
        return self.minutes // self.fine

    @property
    def unit(self) -> str:
        return BASE["levels"][self.level]["unit"]

    @property
    def block(self) -> int:
        return BASE["levels"][self.level]["block"]


def spec(name: str, least_fine: int = 5, shift: int = 0) -> Spec:
    """``least_fine``: minutes of the finest bars there are (30 on made-up markets)."""
    c = CONFIG["bars"][name]
    return Spec(name, c["hours"], max(c["fine"], least_fine), c["level"], shift)


@dataclass(frozen=True)
class Test:
    """``control``: price or geometry. ``sided`` 0: read both ways."""

    __test__ = False
    name: str
    family: str
    size: str
    control: str = "price"
    sided: int = 0
    of: dict = field(default_factory=dict, hash=False)


def rule_tests(size: str) -> list[Test]:
    r = CONFIG["rules"]
    out = [Test(f"R1_{size}_{k}", "R1", size, of={"events": k}) for k in r["R1"]]
    out += [Test(f"R2_{size}_{k}", "R2", size, of={"mark": k}) for k in r["R2"]]
    out += [Test(f"V_{size}_{k}", "V", size, of={"events": k}) for k in r["V"]]
    return out + [Test(f"G_{size}_{g}", "G", size, of={"group": g}) for g in r["G"]]


def engine_tests(size: str) -> list[Test]:
    out = [Test(f"{k}_{size}", k, size, sided=1) for k in ("E2", "E3", "S")]
    return out + [Test(f"F_{size}_{g}", "F", size, sided=1, of={"group": g})
                  for g in CONFIG["early"]["groups"]]


def geometry_tests(size: str) -> list[Test]:
    out = [Test(f"X_{size}_engine_over_E0", "X", size, "geometry", 1),
           Test(f"X_{size}_balance_in_E0", "X", size, "geometry", 1)]
    return out + [Test(f"X_{size}_forming_{g}", "X", size, "geometry", 1, {"group": g})
                  for g in CONFIG["rules"]["G"]]


def all_tests() -> list[Test]:
    return [t for make in (rule_tests, engine_tests, geometry_tests) for s in SIZES
            for t in make(s)]


# --------------------------------------------------------------------------------- the groups
def groups() -> dict[str, list]:
    """The parent's groups without the gap patterns."""
    return {g: [k for k in own if k not in CONFIG["dropped"]]
            for g, own in PARENT["groups"].items()}


# ----------------------------------------------------------------------------------- the hash
def files() -> list[Path]:
    """This folder, the shared base, the parent's modules in use and what they and the books use
    of the two maps; tests and the viewer aside."""
    here = Path(__file__).resolve().parent
    parent = Path(parent_data.__file__).resolve().parent
    out = [*base.own_files(), *(p for p in here.glob("*.py") if not p.name.startswith("test_"))]
    out += [parent / f"{n}.py" for n in ("data", "patterns", "library", "levels", "targets",
                                         "pictures", "models", "walk", "evaluate", "describe",
                                         "explain")]
    out += [here.parent / "tests_crypto_map" / f"{n}.py" for n in ("measure", "books", "settings",
                                                                   "middle_long", "trend")]
    return out + [here.parent / "tests_x_rs_short_map" / f"{n}.py" for n in ("evaluate",
                                                                             "measures")]


def open_points() -> list[str]:
    return [k for k, v in CONFIG["open_points"].items() if not str(v["ruling"]).strip()]


def code_state() -> str:
    """The rulings are left out (writing "ok" changes nothing), what the code does is in."""
    points = {k: v["now"] for k, v in CONFIG["open_points"].items()}
    own = {k: v for k, v in CONFIG.items() if k != "open_points"} | {"open_points": points}
    parent = {k: v for k, v in PARENT.items() if k not in ("minute_version", "data_versions")}
    books = {k: MAP[k] for k in ("verdict", "owner", "overlays", "event_books",
                               "confirm_below")}
    # names of files repeat between folders: the folder goes in through the order and the text
    return base.code_hash(files(), BASE, own, parent, books)
