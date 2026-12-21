"""Decide what this run fetches: only stale items of open markets, within the credit budget."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

import pandas as pd

from . import calendar
from .budget import DailyLedger
from .cache import Cache
from .config import Asset, Sources

BACKFILL_ROWS = 1200          # fewer cached TD rows than this: back-fill 6 years
BACKFILL_PER_RUN = 10
MODES = ("intraday", "close", "cache-only")


@dataclass
class Plan:
    mode: str
    now: pd.Timestamp
    td_quotes: list[Asset] = field(default_factory=list)
    td_final: list[Asset] = field(default_factory=list)
    td_backfill: list[Asset] = field(default_factory=list)
    yahoo_live: list[Asset] = field(default_factory=list)
    yahoo_daily_full: list[Asset] = field(default_factory=list)
    finnhub: list[Asset] = field(default_factory=list)
    official: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    final_target: dict = field(default_factory=dict)       # mic -> date of the last closed session

    @property
    def td_credits(self) -> int:
        fin = sum(2 if a.cls == "etf" else 1 for a in self.td_final)
        return fin + len(self.td_quotes) + 2 * len(self.td_backfill)

    @property
    def noop(self) -> bool:
        return not (self.td_quotes or self.td_final or self.td_backfill or self.yahoo_live
                    or self.yahoo_daily_full or self.finnhub or self.official)


def mic_of(a: Asset) -> str:
    return a.mic or ("FX" if a.cls == "fx" else "XNYS")


def last_closed_session(mic: str, now: pd.Timestamp):
    d = calendar.last_session(mic, now)
    s = calendar.session(mic, d)
    while s is None or s[1] > now:
        d = calendar.last_session(mic, pd.Timestamp(s[0] if s else pd.Timestamp(d, tz="UTC"))
                                  - timedelta(days=1))
        s = calendar.session(mic, d)
    return d


def quote_due(a: Asset, source: str, cache_q: dict, now: pd.Timestamp, ttl: float) -> bool:
    """Open market: stale after ``ttl`` minutes. Closed: one post-close fetch (final), then none."""
    mic = mic_of(a)
    cur = cache_q.get(a.id)
    if calendar.is_open(mic, now):
        if cur is None or not cur.fetched_utc:
            return True
        return (now - pd.Timestamp(cur.fetched_utc)).total_seconds() / 60 >= ttl
    last = calendar.last_session(mic, now)
    s = calendar.session(mic, last)
    if s is None:
        return False
    if cur is None:
        return True
    if pd.Timestamp(cur.session_date or "1970-01-01").date() < last:
        return True
    return (not cur.is_final) and now >= s[1] + pd.Timedelta(minutes=10)


def plan(src: Sources, cache: Cache, now, mode: str, ledger: DailyLedger,
         available: dict[str, bool]) -> Plan:
    now = pd.Timestamp(now)
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    p = Plan(mode=mode, now=now)
    if mode == "cache-only":
        return p
    ttl = src["ttl_min"]
    force = mode == "close"

    def usable(source: str, id_: str = "*") -> bool:
        return available.get(source, False) and not cache.breaker_open(source, now, id_) \
            and not cache.breaker_open(source, now)

    # ---------------------------------------------------------------- Twelve Data
    if usable("twelvedata"):
        td_q = cache.read_quotes("twelvedata")
        td_assets = [a for a in src.td_assets() if a.td not in cache.state["not_on_plan"]]
        # 1. morning finalisation: consolidated EOD of the last closed session, from 05:00 UTC
        td_daily = [a for a in td_assets if "twelvedata" in a.daily]
        for a in td_daily:
            target = last_closed_session(mic_of(a), now)
            p.final_target[mic_of(a)] = target
            ready = now >= pd.Timestamp(target, tz="UTC") + timedelta(days=1, hours=5) \
                if a.cls == "etf" else True
            df = cache.read_daily("twelvedata", a.id)
            if df.empty or len(df) < 50:
                continue                                    # back-fill handles it
            fin = df.index[df["final"].astype(bool)]
            if ready and (len(fin) == 0 or fin[-1].date() < target):
                p.td_final.append(a)
        # 2. quotes of open markets (ETFs first, then FX)
        quotes = [a for a in td_assets if quote_due(a, "twelvedata", td_q, now, ttl["twelvedata"])]
        p.td_quotes = sorted(quotes, key=lambda a: a.cls != "etf")
        # 4. back-fills (low priority)
        need = [a for a in td_daily if len(cache.read_daily("twelvedata", a.id)) < BACKFILL_ROWS
                or cache.item("twelvedata", a.id).get("backfill")]
        p.td_backfill = need[:BACKFILL_PER_RUN]
        _cut_to_budget(p, ledger)

    # ---------------------------------------------------------------- Yahoo
    if usable("yahoo"):
        yq = cache.read_quotes("yahoo")
        every = [*(a for a in src.assets.values() if "yahoo" in a.live), *src.yield_live()]
        p.yahoo_live = [a for a in every if force or quote_due(a, "yahoo", yq, now, ttl["yahoo"])]
        for a in src.assets.values():
            if "yahoo" in a.daily and (force or len(cache.read_daily("yahoo", a.id)) < 250):
                p.yahoo_daily_full.append(a)
    # ---------------------------------------------------------------- Finnhub
    if usable("finnhub"):
        fq = cache.read_quotes("finnhub")
        p.finnhub = [a for a in src.assets.values() if "finnhub" in a.live and a.cls == "etf"
                     and quote_due(a, "finnhub", fq, now, ttl["finnhub"])][:60]
    # ---------------------------------------------------------------- official feeds
    poll = ttl["official_poll"]
    for key, y in src.yields.items():
        name = _official_name(y["history"])
        s = cache.read_official(name)
        age = cache.last_try_age_min("official", now, name)
        have = len(s) > 0 and s.index[-1].date() >= expected_date(y["history"], now)
        if force or len(s) < 30 or (not have and (age is None or age >= poll)):
            p.official.append(key)
    return p


PUB_UTC = {"treasury": (21, 30), "bundesbank": (12, 30), "fred": (22, 30), "ecb": (14, 30)}


def expected_date(spec: str, now: pd.Timestamp):
    """Latest business date whose value should be published by ``now`` (UTC)."""
    kind = spec.partition(":")[0]
    h, m = PUB_UTC.get(kind, (12, 0))
    d = now.date()
    if now.weekday() >= 5 or (now.hour, now.minute) < (h, m):
        d = (pd.Timestamp(d) - pd.offsets.BDay(1)).date()
    return d


def _official_name(spec: str) -> str:
    kind, _, ref = spec.partition(":")
    return f"{kind}_{ref}"


def _cut_to_budget(p: Plan, ledger: DailyLedger) -> None:
    """Drop low-priority Twelve Data items until the plan fits the day's remaining credits."""
    def fits(n: int, priority: bool) -> bool:
        return ledger.can_spend(n, priority=priority)

    fin: list[Asset] = []
    spent = 0
    for a in p.td_final:
        c = 2 if a.cls == "etf" else 1
        if fits(spent + c, True):
            fin.append(a)
            spent += c
        else:
            p.dropped.append(f"final:{a.id}")
    p.td_final = fin
    for name in ("td_quotes", "td_backfill"):
        keep = []
        for a in getattr(p, name):
            c = 2 if name == "td_backfill" else 1
            prio = name == "td_quotes"
            if fits(spent + c, prio):
                keep.append(a)
                spent += c
            else:
                p.dropped.append(f"{name}:{a.id}")
        setattr(p, name, keep)
