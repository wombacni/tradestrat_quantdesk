"""Normalised records exchanged between adapters, validation and consensus."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import pandas as pd

ASSET_CLASSES = ("etf", "index", "future", "fx", "yield", "rate", "vol")
DAILY_COLUMNS = ["date", "open", "high", "low", "close_raw", "close_adj", "volume", "final"]


@dataclass
class Quote:
    id: str                      # canonical id (config/market.yaml key)
    source: str                  # adapter name
    source_symbol: str
    price: float
    asset_class: str = "etf"
    prev_close: float | None = None          # same source's previous official close, raw
    change: float | None = None              # recomputed from price and prev_close
    change_pct: float | None = None
    volume: float | None = None
    volume_scope: str = "none"               # consolidated | partial_venue | none
    currency: str = "USD"
    mic: str = ""
    exchange_tz: str = ""
    ts_utc: str = ""                         # time of last trade / bar (ISO 8601, Z)
    session_date: str = ""                   # exchange-local trading date
    is_final: bool = False
    adjusted: str = "raw"                    # raw | split | all
    delay_min: int = 0
    fetched_utc: str = ""
    day_range: dict | None = None            # {high, high_at, low, low_at}: checked, else None
    contract_prev: float | None = None       # futures: previous settlement of TODAY'S contract
    flags: list[str] = field(default_factory=list)

    def __post_init__(self):
        if self.prev_close and self.price is not None and self.prev_close > 0:
            self.change = self.price - self.prev_close
            self.change_pct = self.price / self.prev_close - 1

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, d: dict) -> Quote:
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    @property
    def ts(self) -> pd.Timestamp | None:
        return pd.Timestamp(self.ts_utc) if self.ts_utc else None


def empty_daily() -> pd.DataFrame:
    return pd.DataFrame(columns=DAILY_COLUMNS[1:], index=pd.DatetimeIndex([], name="date"))


def daily_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to the DailySeries layout: DatetimeIndex ``date`` and ``DAILY_COLUMNS[1:]``, one row
    per date (Twelve Data served 157 EEM dates twice, with equal closes)."""
    out = df.copy()
    out.index = pd.to_datetime(out.index).tz_localize(None).normalize()
    out.index.name = "date"
    for c in DAILY_COLUMNS[1:]:
        if c not in out:
            out[c] = float("nan") if c != "final" else False
    out = out[DAILY_COLUMNS[1:]].sort_index(kind="stable")
    return out[~out.index.duplicated(keep="last")]


@dataclass
class Resolved:
    """The consensus result for one asset: the shown value plus provenance."""
    id: str
    quote: Quote
    flag: str = "ok"                         # ok single_source resolved disputed fallback ...
    vs: list[str] = field(default_factory=list)
    dev_bp: float | None = None
    n: int = 1
    extra_flags: list[str] = field(default_factory=list)

    def src(self) -> dict:
        q = self.quote
        return {"id": q.source, "asof": q.ts_utc or q.fetched_utc, "final": q.is_final,
                "vs": self.vs, "dev_bp": None if self.dev_bp is None else round(self.dev_bp, 2),
                "flag": self.flag, "n": self.n, "flags": self.extra_flags,
                **({"range": q.day_range} if q.day_range else {})}


@dataclass
class Spec:
    """What the planner asks an adapter for: canonical id plus the vendor symbol."""
    id: str
    symbol: str
    mic: str = ""
    asset_class: str = "etf"
    currency: str = "USD"
