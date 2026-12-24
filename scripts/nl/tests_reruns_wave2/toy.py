"""Made-up worlds for ``run.py --check`` and the tests. Stock names start with "SYN".

Sector rules: wave 1's world, with opens and two sectors. Earnings books: a small store behind the
parents' own loader (its reading functions are replaced, its logic runs), with every case the reruns
count: a ticker used again by another company, a store file of another company, a dead share whose
prices go on, companies the panel does not have, and one whose CIK differs.
"""

from __future__ import annotations

import contextlib
import dataclasses

import numpy as np
import pandas as pd
from tests_earn_reaction import data as base
from tests_mom_div import nyse_calendar
from tests_reruns_wave1 import toy as wave1_toy

from quantdesk import us_panel

from . import events, sectors

REUSED = {"SYNRUA": "2021-07-20", "SYNRUB": "2022-04-20", "SYNRUC": "2023-10-20"}
BACK_AFTER = 420                          # sessions until another company takes the ticker
WRONG, CARRIED, OTHER_CIK, SPLIT = "SYNWR", "SYNCD", "SYNTK", "SYN000"
CARRIED_END = "2022-07-20"
SPLIT_DAY = "2020-06-15"


def record_like(index: pd.DatetimeIndex) -> pd.DataFrame:
    net = 0.0004 + np.random.default_rng(1).normal(0, 0.01, len(index))
    return pd.DataFrame({"net": net, "excess": net - 0.00005, "rf": 0.00005}, index=index)


@contextlib.contextmanager
def world(rid: str, **options):
    """A ``run.World`` of made-up data for one rerun."""
    if sectors.CONFIG["reruns"][rid]["kind"] == "sector":
        yield sector_world(**options)
    else:
        with event_world(**options) as made:
            yield made


# --------------------------------------------------------------------------------- sector rules
def sector_world(end: str = "2026-12-11", survivors: int = 60, **options):
    from .run import World

    made = wave1_toy.world(end=end, survivors=survivors, **options)
    old, src = made["old"], made["sources"]
    stay = list(old["extra"]["member"].columns)
    rng = np.random.default_rng(5)
    days = old["prices"].index
    names = sorted(sectors.sr.SECTOR_ETF)
    mine = names.index("Energy"), names.index("Financials")
    opens = old["prices"][stay].shift() * np.exp(rng.normal(0, 0.004, (len(days), len(stay))))
    code = np.array([mine[k % 2] for k in range(len(stay))], dtype=float)
    keep = ("member", "close_raw", "dollar_volume")
    extra = {k: old["extra"][k] for k in keep}
    extra |= {"open": opens, "sector": pd.DataFrame(
        np.tile(code, (len(days), 1)), index=days, columns=stay)}
    prices = old["prices"].rename(columns={wave1_toy.BENCH: "SYN_SPY"})
    p = src.panel
    more = {"open": p.close.shift() * np.exp(rng.normal(0, 0.004, p.close.shape))}
    # a dollar volume above the parent's floor for the companies of the panel as well
    p = dataclasses.replace(p, more=more, volume=5e8 / p.price)
    lists = src.lists.assign(known_from=src.lists["date"], cik=1, sector_basis="dated")
    order = {x: k for k, x in enumerate(sorted(lists["label"].unique()))}
    lists["sector"] = [["Energy", "Financials"][order[x] % 2] for x in lists["label"]]
    lists.loc[lists["label"] == made["gone"][1], ["sector", "sector_basis"]] = None
    return World(dataclasses.replace(src, panel=p), lists,
                 lambda last: ({**old, "prices": prices, "extra": extra}, made["pieces"], names),
                 lambda rid, cell: record_like(days), "SYN_SPY")


# ------------------------------------------------------------------------------ earnings books
def releases_of(days: pd.DatetimeIndex, k: int, fixed: bool) -> np.ndarray:
    """Rows of the release days: every 91 days, or on the 5th of January, April, July, October."""
    if fixed:
        quarters = pd.date_range(days[0], days[-1], freq="QS") + pd.Timedelta(days=4)
        at = days.searchsorted(quarters)
    else:
        at = days.searchsorted(pd.date_range(days[0] + pd.Timedelta(days=(k * 11) % 90), days[-1],
                                             freq="91D"))
    return np.unique(at[at < len(days) - 2])


def event_tables(stocks: int = 140, end: str = "2026-12-11", seed: int = 0) -> dict:
    """Level, split factor and share volume per company, the releases and who has which source."""
    rng = np.random.default_rng(seed)
    days = pd.DatetimeIndex(nyse_calendar.planned_sessions("2010-06-01", end), name="date")
    n = len(days)
    market = rng.normal(0.0001, 0.007, n)
    plain = [f"SYN{k:03d}" for k in range(stocks)]
    special = [*REUSED, WRONG, CARRIED, OTHER_CIK]
    ends = {s: pd.Timestamp(v) for s, v in REUSED.items()} | {CARRIED: pd.Timestamp(CARRIED_END)}
    late = days[days >= "2018-06-01"]
    dead = plain[int(stocks * 0.8)::2]                     # half of those only the set has
    ends |= {s: late[(k + 1) * len(late) // (len(dead) + 1)] for k, s in enumerate(dead)}
    level, volume, rows = {}, {}, []
    month = days.to_period("M")
    for k, name in enumerate([*plain, *special]):
        fixed = name in special
        ret = 0.9 * market + rng.normal(0, 0.009, n)
        vol = rng.lognormal(13.8, 0.2, n)
        at = releases_of(days, k, fixed)
        stop = days.searchsorted(ends[name], side="right") if name in ends else n
        at = at[at < stop]
        ret[at] += rng.normal(0, 0.03, len(at))
        if fixed:                                          # a strong reaction, the last one too
            ret[at[-1] if name in ends else at[::9]] = 0.30
        vol[np.isin(month, month[at])] *= 6.0 if fixed else 1.0 + 2.0 * rng.random()
        vol[at] *= 3.0
        path = 20.0 * np.exp(np.cumsum(ret))
        path[stop:], vol[stop:] = np.nan, np.nan
        level[name], volume[name] = path, vol
        rows += [{"available": days[i], "cik": f"{k + 1:010d}", "ticker": name,
                  "session": "after_close", "form": "8-K", "accession": f"A-{k}-{i}"} for i in at]
    level, volume = (pd.DataFrame(x, index=days) for x in (level, volume))
    factor = pd.DataFrame(1.0, index=days, columns=level.columns)
    factor.loc[days >= SPLIT_DAY, SPLIT] = 2.0               # raw price = level / factor
    return {"days": days, "market": market, "level": level, "volume": volume, "factor": factor,
            "events": pd.DataFrame(rows).sort_values(["available", "cik"]).reset_index(drop=True),
            "ends": ends, "store": [*plain[:int(stocks * 0.8)], WRONG],
            "unknown": plain[-5:], "rng": rng}


@contextlib.contextmanager
def event_world(**options):
    from .run import World

    t = event_tables(**options)
    days, level, volume, factor, rng = t["days"], t["level"], t["volume"], t["factor"], t["rng"]
    raw, traded = level / factor, volume * factor / factor.iloc[-1]
    n = len(days)
    foreign = 30 * np.exp(np.cumsum(rng.normal(0, 0.03, (n, len(REUSED) + 1)), axis=0))

    # the set: raw closes by symbol, with the next company under a reused ticker and a dead share
    own = raw[[c for c in level.columns if c not in t["store"]]].copy()
    own_volume = traded[own.columns].copy()
    for k, name in enumerate(REUSED):
        back = days.searchsorted(pd.Timestamp(REUSED[name])) + BACK_AFTER
        own.iloc[back:, own.columns.get_loc(name)] = foreign[back:, k]
        own_volume.iloc[back:, own.columns.get_loc(name)] = 1e6
    own[CARRIED], own_volume[CARRIED] = own[CARRIED].ffill(), own_volume[CARRIED].ffill()
    long = pd.DataFrame({"close": own.stack(), "volume": own_volume.stack()}).reset_index()
    long.columns = ["date", "symbol", "close", "volume"]
    long = long.dropna(subset=["close"])
    funds = {"SPY": 100 * np.exp(np.cumsum(t["market"])),
             "IWM": 50 * np.exp(np.cumsum(1.1 * t["market"]))}

    def read_store(ticker, end):
        if ticker in funds:
            x = pd.DataFrame({"close": funds[ticker], "volume": 1e8, "close_raw": funds[ticker]},
                             index=days)
        elif ticker == WRONG:
            x = pd.DataFrame({"close": foreign[:, -1], "volume": 1e6,
                              "close_raw": foreign[:, -1]}, index=days)
        elif ticker in t["store"]:
            x = pd.DataFrame({"close": level[ticker], "volume": volume[ticker],
                              "close_raw": raw[ticker]}, index=days)
        else:
            return None
        return x.loc[:pd.Timestamp(end)]

    def read_set(symbols, first, end):
        x = long[long["symbol"].isin(set(symbols)) & (long["date"] >= pd.Timestamp(first))
                 & (long["date"] <= pd.Timestamp(end))]
        return x.sort_values(["symbol", "date"], kind="stable").reset_index(drop=True)

    def releases(first, end):
        x = t["events"]
        x = x[(x["available"] >= pd.Timestamp(first)) & (x["available"] <= pd.Timestamp(end))]
        return x.reset_index(drop=True), {"calendar_rows": len(x), "not_an_item_2_02_row": 0}

    ciks = t["events"].drop_duplicates("ticker").set_index("ticker")["cik"]
    filed = pd.DataFrame({"date": [pd.Timestamp(v) for v in REUSED.values()],
                          "cik": [ciks[k] for k in REUSED]})
    functions = {
        "read_store": read_store, "read_set": read_set, "releases": releases,
        "set_actions": lambda end: ({}, {}), "deals": lambda end: filed,
        "company_tickers": lambda: {c: {k} for k, c in ciks.items()},
        "tbill_rates": lambda end: pd.Series(2.0, index=days).loc[:pd.Timestamp(end)],
        "factors": lambda end: pd.DataFrame({"mkt_rf": 0.0}, index=days).loc[:pd.Timestamp(end)]}

    # the panel: one column per company from 2016 to its last trade
    inside = days[days >= "2016-01-04"]
    known = [c for c in level.columns if c not in t["unknown"]]
    label = {c: f"{c}@2024" if c in REUSED else c for c in known}
    price = raw.loc[inside, known].rename(columns=label)
    ends = [(label[c], day, price.at[day, label[c]], "cash_merger" if c in REUSED else "distress",
             0.01 if c in REUSED else np.nan, "made up") for c, day in t["ends"].items()
            if c in known]
    panel = us_panel.Panel(
        inside[0], "made up", level.loc[inside, known].rename(columns=label), price,
        traded.loc[inside, known].rename(columns=label), price.notna(),
        pd.DataFrame(False, index=inside, columns=price.columns),
        pd.DataFrame(ends, columns=["label", "last", "price", "reason", "paid", "evidence"]))
    quarters = pd.date_range("2015-12-31", days[-1], freq="QE")
    lists = pd.DataFrame([(label[c], c, q, q, 999999 if c == OTHER_CIK else int(ciks[c]))
                          for c in known for q in quarters if q <= t["ends"].get(c, days[-1])],
                         columns=["label", "ticker", "date", "known_from", "cik"])
    lists["cik"] = lists["cik"].astype("Int64")
    src = sectors.wave1.Sources(panel, {v: k for k, v in label.items()}, {}, lists,
                                lambda *a: None)
    assert base.CONFIG["series"]["set_prefix"] == events.PREFIX
    with events.patched(**functions):
        yield World(src, lists, None, lambda rid, cell: record_like(days))
