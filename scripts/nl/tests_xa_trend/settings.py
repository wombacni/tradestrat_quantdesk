"""``params.yaml`` as read-only objects: rule numbers, calendar rules, market tables."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

PARAMS = Path(__file__).with_name("params.yaml")
KINDS = ("etf", "futures")
CLASSES = ("equity", "rates", "commodities", "currencies")


@dataclass(frozen=True)
class RuleParams:
    fill_sessions: tuple[int, ...]
    tranches: int
    min_markets: int
    min_returns: int
    lookbacks: Mapping[str, tuple[int, ...]]
    vol_com: float
    basket_window: int
    tie: float


@dataclass(frozen=True)
class NyseRules:
    juneteenth_from: int
    mlk_from: int
    special_closures: frozenset[date]


@dataclass(frozen=True)
class Universe:
    """Markets and their class. ``kind`` "etf": return_sign compares with the T-bill return;
    "futures": with 0, and the sessions are the reference calendar."""

    name: str
    kind: str
    classes: Mapping[str, str]  # market -> class, in the order of the text

    @property
    def markets(self) -> list[str]:
        return list(self.classes)

    @property
    def tbill_hurdle(self) -> bool:
        return self.kind == "etf"


@dataclass(frozen=True)
class Benchmarks:
    base: str
    sixty_forty: Mapping[str, float]


@dataclass(frozen=True)
class Settings:
    rule: RuleParams
    nyse: NyseRules
    n_boot: int
    seed: int
    calendar_market: str
    capital: float
    ticks_per_side: float
    benchmarks: Mapping[str, Benchmarks]  # by kind of universe
    universes: Mapping[str, Universe]


def _universe(name: str, entry: dict) -> Universe:
    kind, table = entry["kind"], entry["classes"]
    if kind not in KINDS:
        raise ValueError(f"universe {name}: kind {kind!r}")
    if set(table) - set(CLASSES):
        raise ValueError(f"universe {name}: unknown classes {set(table) - set(CLASSES)}")
    pairs = [(market, group) for group, markets in table.items() for market in markets]
    classes = dict(pairs)
    if len(classes) != len(pairs):
        raise ValueError(f"universe {name}: a market is listed twice")
    return Universe(name, kind, classes)


def load_settings(path: Path = PARAMS) -> Settings:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    rule, futures = data["rule"], data["futures"]
    return Settings(
        rule=RuleParams(
            fill_sessions=tuple(rule["fill_sessions"]), tranches=rule["tranches"],
            min_markets=rule["min_markets"], min_returns=rule["min_returns"],
            lookbacks={k: tuple(v) for k, v in rule["lookbacks"].items()},
            vol_com=rule["vol_com"], basket_window=rule["basket_window"], tie=float(rule["tie"])),
        nyse=NyseRules(data["nyse"]["juneteenth_from"], data["nyse"]["mlk_from"],
                       frozenset(data["nyse"]["special_closures"])),
        n_boot=data["analysis"]["n_boot"], seed=data["analysis"]["seed"],
        calendar_market=futures["calendar_market"], capital=float(futures["capital"]),
        ticks_per_side=float(futures["ticks_per_side"]),
        benchmarks={k: Benchmarks(v["base"], dict(v["sixty_forty"]))
                    for k, v in data["benchmarks"].items()},
        universes={name: _universe(name, entry) for name, entry in data["universes"].items()},
    )
