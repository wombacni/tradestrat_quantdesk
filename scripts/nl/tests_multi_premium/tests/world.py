"""Made-up data in the shape of each sleeve's loader, under the real instrument names (the frozen
signals ask for them). One history; every loader cuts it at ``end`` or, when ``leaky``, does not."""

from __future__ import annotations

from functools import cache

import numpy as np
import pandas as pd
from bench import prereg
from tests_xa_trend import sessions as xa_sessions
from tests_xa_trend import settings as xa_settings

FIRST, LAST = "2002-01-02", "2019-12-31"
COINS_FROM = "2012-01-01"
MEMBERS = [f"ST{i:02d}" for i in range(30)]
GONE, GONE_AFTER = "ST07", "2008-05-12"   # one stock stops trading
SPLIT_NAME, SPLIT_DAY, SPLIT_RATIO = "SPY", "2012-06-11", 2.0


@cache
def sessions() -> pd.DatetimeIndex:
    """NYSE sessions by the rules ``xa_trend`` checks its dates against."""
    rules = xa_settings.load_settings().nyse
    days = xa_sessions.nyse_sessions(pd.Timestamp(FIRST), pd.Timestamp(LAST), rules)
    return pd.DatetimeIndex(days, name="date")


def walk(days, names, seed, start=50.0, drift=2e-4, vol=0.01) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0, vol, (len(days), 1))
    returns = drift + 0.5 * market + rng.normal(0.0, vol, (len(days), len(names)))
    return pd.DataFrame(start * np.cumprod(1 + returns, axis=0), days, list(names))


@cache
def etfs() -> pd.DataFrame:
    names = list(xa_settings.load_settings().universes["broad31"].markets)
    return walk(sessions(), names, 1)


@cache
def rates() -> pd.Series:
    days = pd.date_range("1999-01-01", LAST, freq="D", name="date")
    return pd.Series(np.where(days.year % 2 == 0, 1.5, 3.0), index=days)


def rf_on(days) -> pd.Series:
    from quantdesk.strategies.momentum_rotation import tbill_daily

    return tbill_daily(rates(), days).rename("rf")


@cache
def stocks() -> dict:
    days = sessions()
    close = walk(days, MEMBERS, 2, start=40.0, vol=0.015)
    close.loc[close.index > GONE_AFTER, GONE] = np.nan
    factors = pd.concat([etfs()[["SPY"]], walk(days, ["IWM", "IWD", "IWF"], 3)], axis=1)
    prices = close.copy()
    prices["SPY"] = factors["SPY"]
    liquid = pd.DataFrame(5e7, days, MEMBERS)
    rf = rf_on(days)
    return {"prices": prices, "rf": rf,
            "extra": {"member": pd.DataFrame(True, days, MEMBERS), "close_raw": close.copy(),
                      "dollar_volume": liquid, "dollar_volume_traded": liquid.copy(),
                      "factors": factors, "tbill": rf.rename("tbill")}}


@cache
def funds() -> dict:
    pre = prereg.load("muni_cef_january")
    names = [*pre.universe, "MUB"]
    days = sessions()[sessions() >= "2006-01-03"]
    close = walk(days, names, 4, start=12.0, drift=1e-4, vol=0.006)
    raw = close * 1.0
    return {"prices": close, "rf": rf_on(days),
            "extra": {"close_raw": raw, "volume": pd.DataFrame(2e5, days, names),
                      "spy": etfs()["SPY"].reindex(days).rename("spy")}}


@cache
def coins() -> dict:
    days = pd.date_range(COINS_FROM, LAST, freq="D", name="date")
    prices = walk(days, ["BTC", "ETH"], 5, start=300.0, drift=1e-3, vol=0.03)
    rf = rates().reindex(days).shift(1).bfill() / 100.0 / 360.0
    return {"prices": prices, "rf": rf.rename("rf"),
            "extra": {"dollar_volume": pd.DataFrame(1e8, days, ["BTC", "ETH"])}}


def bars(names) -> pd.DataFrame:
    """The long ETF table: split-adjusted close, with one 2:1 split of SPY."""
    frames = []
    for name in names:
        close = etfs()[name]
        split = pd.Series(0.0, close.index)
        dividend = pd.Series(0.0, close.index)
        dividend.iloc[::63] = 0.1
        if name == SPLIT_NAME:
            split.loc[SPLIT_DAY] = SPLIT_RATIO
        frames.append(pd.DataFrame({"ticker": name, "close": close, "dividend": dividend,
                                    "split": split}))
    return pd.concat(frames)


def _cut(data: dict, end, leaky: bool) -> dict:
    if leaky:
        return data
    end = pd.Timestamp(end)
    return {"prices": data["prices"].loc[:end], "rf": data["rf"].loc[:end],
            "extra": {k: v.loc[:end] for k, v in data["extra"].items()}}


def _etf_sleeve(names, first=FIRST):
    prices = etfs()[list(names)].loc[first:]
    return {"prices": prices, "rf": rf_on(prices.index), "extra": {}}


def _tsy():
    data = _etf_sleeve(["IEF", "TLT"], "2002-07-30")
    days = data["prices"].index
    zero = pd.DataFrame(0.0, days, ["IEF", "TLT"])
    data["extra"] = {"spy": etfs()["SPY"].reindex(days), "close": data["prices"].copy(),
                     "dividend": zero, "split": zero.copy()}
    return data


def horizon(last: str = "2019-12-31", coins_from: str = "2012-01-01") -> None:
    """Make the world end on ``last`` and its coins begin on ``coins_from``; the defaults restore
    it. From 2013-10-07 the crypto sleeve's development warm-up is all the history there is."""
    global LAST, COINS_FROM
    LAST, COINS_FROM = last, coins_from
    for made in (sessions, etfs, rates, stocks, funds, coins):
        made.cache_clear()


def loaders(leaky: bool = False) -> dict:
    """The replacements for ``adapters.LOADERS``."""
    xa_names = list(etfs().columns)
    builders = {
        "rb_core": lambda: _etf_sleeve(["SPY", "IEF", "GLD", "DBC"]),
        "xa_trend": lambda: _etf_sleeve(xa_names), "mom_div": stocks, "crypto_trend": coins,
        "tsy_eom": _tsy, "muni_cef_january": funds}
    out = {name: (lambda end, build=build: _cut(build(), end, leaky))
           for name, build in builders.items()}
    out["sessions"] = lambda end: sessions()[sessions() <= end]
    out["rates"] = lambda end: rates().loc[:end]
    out["etf_bars"] = bars
    return out
