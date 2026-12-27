"""Constants of the map (``config/research/crypto_map.yaml``), its 166 tests (154 on prices, 12 on
risk) and the five geometry cells that are only described."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from crypto_base import settings as base

CONFIG = yaml.safe_load((base.ROOT / "config" / "research" / "crypto_map.yaml").read_text())
ID, C = CONFIG["id"], CONFIG["cells"]
MINUTES = {"m": 1, "h": 60, "d": 1440}
BAR = {k: v["bar"] for k, v in base.CONFIG["levels"].items()}
UNIT = {k: v["unit"] for k, v in base.CONFIG["levels"].items()}
BLOCK = {k: v["block"] for k, v in base.CONFIG["levels"].items()}


def minutes(text) -> int:
    return int(text[:-1]) * MINUTES[text[-1]]


def bars(text, level: str) -> int:
    """A duration in bars of the level."""
    if text == "1bar":
        return 1
    n, rest = divmod(minutes(text), BAR[level])
    if rest:
        raise ValueError(f"{text} is no whole number of {level} bars")
    return n


@dataclass(frozen=True)
class Cell:
    """One test. ``family``: T1, B3L, ...; ``control``: price, risk or described. ``h``: holding
    time in bars of the level. ``small``: read on the small class only. ``beside``: counted in the
    family at p = 1 and shown, never for a pass."""

    name: str
    family: str
    level: str
    h: int
    readings: tuple
    control: str = "price"
    sided: int = 0
    small: bool = False
    beside: bool = False
    of: dict = field(default_factory=dict, hash=False)

    @property
    def letter(self) -> str:
        return self.family[0]


KEYS = ("control", "sided", "small", "beside")


def _cell(family, level, h, readings, tag="", **more) -> Cell:
    of = {k: v for k, v in more.items() if k not in KEYS}
    kept = {k: v for k, v in more.items() if k in KEYS}
    name = "_".join(x for x in (family, level[0].upper(), tag, f"H{h}") if x)
    return Cell(name, family, level, bars(h, level), tuple(readings), of=of, **kept)


def price_cells() -> list[Cell]:
    out, two = [], ("eb", "e2")
    for n in C["T1"]["n"]:
        out.append(_cell("T1", "long", "1d", ["diff"], f"n{n}", n=bars(n, "long"), sided=1))
    for fam in ("T2", "T3", "T4", "B1"):
        for level in ("short", "middle", "long"):
            for n in C[fam].get(level, {}).get("n", []):
                for h in C[fam][level]["h"]:
                    out.append(_cell(fam, level, h, C[fam][level].get("readings", two), f"n{n}",
                                     n=bars(n, level)))
    f = C["T3"]["filter"]
    out += [_cell("T3", "long", f["h"], ("e1", "eb"), f"filter_n{n}", n=bars(n, "long"),
                  filter=True) for n in f["n"]]
    out += [_cell("D", "long", C["D"]["h"], ["basket"], s, state=s) for s in C["D"]["states"]]
    for level in ("middle", "long"):
        c = C["B2"][level]
        for end in ("fallen", "risen"):
            out += [_cell("B2", level, h, two, f"{end}_n{c['n']}", n=bars(c["n"], level), end=end)
                    for h in c["h"]]
    for level in ("short", "middle"):
        for side in ("selling", "buying"):
            out += [_cell("B3", level, h, ["eb"], side, side=side) for h in C["B3"][level]]
        out.append(_cell("B3L", level, C["B3L"][level], ["eb"]))
        hs = C["B5"][level] if level == "middle" else [C["B5"][level]]
        for way in ("up", "down"):
            out += [_cell("B5", level, h, two, way, way=way) for h in hs]
    c = C["B4"]
    for q in ("new_longs", "shorts_closing", "new_shorts", "longs_closing"):
        out += [_cell("B4", "middle", h, two, q, quadrant=q) for h in c["h"]]
    for s in ("all_ratio", "top_over_all", "funding"):
        out += [_cell("B4", "middle", h, two, s, signal=s) for h in c["h"]]
        out.append(_cell("B4", "long", c["long_h"], two, s, signal=s))
    out += [_cell("B6", "short", h, two) for h in C["B6"]["short"]]
    out.append(_cell("B6", "middle", C["B6"]["middle"], two))
    for level in ("short", "middle"):
        c = C["B7"][level]
        out += [_cell("B7", level, h, two, f"n{c['n']}", n=bars(c["n"], level),
                      beside=level == "short") for h in c["h"]]
    return out + _small_cells() + _pair_cells()


def _small_cells() -> list[Cell]:
    out, pair = [], ("e1", "eb")

    def small(*a, **k):
        out.append(_cell(*a, small=True, **k))
    for level in ("short", "middle"):
        for h in C["K1"][level]:
            small("K1", level, h, ["basket"], n=bars(h, level))
        for h in C["K1b"][level]:
            small("K1b", level, h, pair, n=bars(h, level))
    for end in ("best", "worst"):
        for h in C["K2"]["middle"]:
            small("K2", "middle", h, pair, end, end=end)
        small("K2", "long", C["K2"]["long"], pair, end, end=end)
    for d in C["K3"]["after_days"]:
        for h in C["K3"]["h"]:
            small("K3", "long", h, pair, f"day{d}", after=d)
    for h in C["K3"]["h"]:
        small("K3", "long", h, pair, "perpetual", after=0)
    for k in range(6):
        small("K4", "short", f"{C['K4']['hours']}h", ["basket"], f"from{4 * k:02d}", block=k)
    small("K4", "middle", "24h", ["basket"], "weekend")
    for h in C["K5"]["middle"]:
        small("K5", "middle", h, pair, "day")
        small("K5", "middle", h, pair, "day_split", split=True)
    small("K5", "long", C["K5"]["long"], pair, "day")
    small("K5", "short", C["K5"]["short"], pair, "hour")
    small("K6", "long", C["K6"]["basket_h"], ["basket"], "size")
    for s in ("illiquid", "lottery"):
        for h in C["K6"]["h"]:
            small("K6", "long", h, pair, s, signal=s)
    return out


def _pair_cells() -> list[Cell]:
    out, c = [], C["P"]
    for end in ("behind", "ahead"):
        out += [_cell("P1", "middle", h, ("eb", "e2"), end, end=end) for h in c["h"]]
    out += [_cell("P2", "middle", h, ("eb", "e2"), "twin") for h in c["h"]]
    return out + [_cell("P3", "middle", c["h"][-1], ["eb"], w, of_kind=w) for w in ("coins",
                                                                                 "twins")]


def risk_cells() -> list[Cell]:
    return [Cell(f"R_{o}_{b}", "R", "long", 7, ("worst",), "risk", 1, of={"overlay": o, "base": b})
            for b in CONFIG["overlays"]["bases"] for o in ("O1", "O2", "O3", "O4", "O5", "O6")]


def geometry_cells() -> list[Cell]:
    g, out = CONFIG["geometry"], []
    for level in ("short", "middle"):
        out += [_cell("G", level, h, ["share"], "attract", control="described", sided=1,
                      what="attract") for h in g["attract"][level]]
        out.append(_cell("G", level, f"{g['hold']['limit_hours'][level]}h", ["share"], "hold",
                         control="described", sided=1, what="hold"))
    return out


def all_cells() -> list[Cell]:
    """The tests with a verdict."""
    return price_cells() + risk_cells()


def null_of(c: Cell) -> str:
    """What each family is compared with when nothing is there (plan, section 4)."""
    if c.control == "described":
        return "node and mirror point change places by unit"
    if c.control == "risk" or c.family == "T1":
        return "block bootstrap alone"
    if c.family in ("D", "K1"):
        return "states shifted in time"
    if c.family == "K4":
        return "clock labels dealt again inside the unit"
    if c.readings == ("basket",):
        return "small and large coins dealt again among both"
    if c.family == "K3":
        return "random eligible middle or small coin"
    if c.family == "P2":
        return "random partner of the size class each month"
    whole = ", whole coin-days" if c.level == "short" else ""
    return f"picks dealt again among the coins of the class{whole}"


def open_points() -> list[str]:
    return [k for k, v in CONFIG["open_points"].items() if not str(v["ruling"]).strip()]


def files() -> list[Path]:
    """The code a noise check belongs to: this folder and the shared base, tests aside."""
    here = Path(__file__).resolve().parent
    return [*base.own_files(), *(p for p in here.glob("*.py") if not p.name.startswith("test_"))]


def code_state() -> str:
    points = {k: v["now"] for k, v in CONFIG["open_points"].items()}
    own = {k: v for k, v in CONFIG.items() if k != "open_points"} | {"open_points": points}
    return base.code_hash(files(), base.CONFIG, own)
