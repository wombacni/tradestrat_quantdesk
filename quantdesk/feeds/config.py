"""Load ``config/data_sources.yaml`` and expand per-asset defaults."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .schema import Spec

DEFAULT_PATH = "config/data_sources.yaml"


@dataclass
class Asset:
    id: str
    cls: str
    mic: str = ""
    td: str | None = None            # Twelve Data symbol (None = not on TD)
    td_mic: str = ""
    live: list[str] = field(default_factory=list)
    daily: list[str] = field(default_factory=list)
    proxy: str | None = None
    distribution_months: list[int] = field(default_factory=list)
    roll_check: bool = False
    check: dict = field(default_factory=dict)
    plan: str = "basic"              # plan needed on Twelve Data
    ysym: str = ""                   # Yahoo symbol when it differs from the id (yield indices)

    def spec(self, source: str) -> Spec:
        if source == "twelvedata":
            return Spec(self.id, self.td or self.id, self.td_mic, self.cls)
        return Spec(self.id, self.ysym or self.id, self.mic, self.cls)


@dataclass
class Sources:
    raw: dict
    assets: dict[str, Asset]
    yields: dict[str, dict]

    def __getitem__(self, k):
        return self.raw[k]

    @property
    def td(self) -> dict:
        return self.raw["twelvedata"]

    def yield_live(self) -> list[Asset]:
        """Yahoo CBOE yield indices (^TNX, ^TYX) as pseudo-assets keyed by the yield id."""
        out = []
        for k, y in self.yields.items():
            if str(y.get("live", "")).startswith("yahoo:"):
                out.append(Asset(id=k, cls="yield", mic="XNYS", live=["yahoo"], daily=[],
                                 ysym=y["live"].split(":", 1)[1]))
        return out

    def td_assets(self) -> list[Asset]:
        """Assets Twelve Data may be asked for on the configured plan."""
        order = {"basic": 0, "grow": 1, "pro": 2}
        have = order[self.td["plan"]]
        white = set(self.raw["basic_symbols"])
        return [a for a in self.assets.values() if a.td and order[a.plan] <= have
                and (a.plan != "basic" or a.td in white or self.td["plan"] != "basic")]


def load(path: str | Path = DEFAULT_PATH) -> Sources:
    raw = yaml.safe_load(Path(path).read_text())
    assets = {}
    for id_, over in raw["assets"].items():
        base = dict(raw["defaults"][over["cls"]])
        base.update(over)
        td = base.get("td")
        symbol = base.get("td_symbol") or (id_ if td else None)
        assets[id_] = Asset(
            id=id_, cls=base["cls"], mic=base.get("mic", ""), td=symbol if td else None,
            td_mic=base.get("mic", "") if td and base["cls"] == "etf" else "",
            live=list(base.get("live", [])), daily=list(base.get("daily", [])),
            proxy=base.get("proxy"), distribution_months=list(base.get("distribution_months", [])),
            roll_check=bool(base.get("roll_check")), check=dict(base.get("check", {})),
            plan=base.get("plan", "basic"))
    return Sources(raw=raw, assets=assets, yields=raw.get("yields", {}))
