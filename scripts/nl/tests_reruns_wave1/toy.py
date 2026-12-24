"""A made-up world for ``run.py --check`` and the tests: survivors in the store, dead companies only
in the panel, and three panel series that must be refused. Names start with "SYN", so the bench can
never take them for real data."""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_mom_div import nyse_calendar

from quantdesk import us_panel

from . import data

BENCH = "SYN_IDX"
WRONG, UNLISTED, SHORT = "SYNX0", "SYNX1", "SYNX2"     # refused: returns, lists, coverage


def world(end: str = "2026-12-11", start: str = "2013-01-02", survivors: int = 45, dead: int = 12,
          seed: int = 0, refused: bool = True) -> dict:
    """``{"old", "pieces", "sources", "truth"}``. The dead have the strongest drift until their
    end, so that every rule holds some of them; every second end is a failure."""
    rng = np.random.default_rng(seed)
    days = pd.DatetimeIndex(nyse_calendar.planned_sessions(start, end), name="date")
    n = len(days)
    market = rng.normal(0.0004, 0.01, n)

    def level(drift):
        return 50 * np.exp(np.cumsum(market + drift + rng.normal(0, 0.012, n)))

    stay = [f"SYNA{k:02d}" for k in range(survivors)]
    close = pd.DataFrame({s: level(rng.normal(0, 0.0004)) for s in stay}, index=days)
    first = days.searchsorted(pd.Timestamp(data.CONFIG["panel"]["start"]))
    window = days[first:]
    # the ends lie on the 10th session of a month, inside every rerun's window
    gone = [f"SYNZ{k:02d}" for k in range(dead)]
    late = days[days >= pd.Timestamp("2018-06-01")]
    ends = {s: late[int((k + 1) * len(late) / (dead + 1)) - 1] for k, s in enumerate(gone)}
    extra = [WRONG, UNLISTED, SHORT] if refused else []
    truth = pd.DataFrame({s: level(0.0012) for s in [*gone, *extra]}, index=days)
    for s, last in ends.items():
        truth.loc[truth.index > last, s] = np.nan
    price = truth.loc[window].copy()
    if refused:
        price.loc[: window[len(window) // 2], SHORT] = np.nan
    raw = pd.DataFrame([(s, days[0], pd.NaT) for s in stay]
                       + [(s, days[0], ends[s] + pd.Timedelta(days=1)) for s in gone]
                       + [(s, days[0], pd.NaT) for s in extra],
                       columns=["label", "start", "end"])
    raw["end"] = pd.to_datetime(raw["end"])
    stops = pd.DataFrame(
        [(s, ends[s], price.at[ends[s], s], "distress" if k % 2 == 0 else "cash_merger",
          np.nan, "made up") for k, s in enumerate(gone)],
        columns=["label", "last", "price", "reason", "paid", "evidence"])
    flat = pd.DataFrame(1e7, index=window, columns=price.columns).where(price.notna())
    panel = us_panel.Panel(window[0], "made up", price / price.bfill().iloc[0], price, flat,
                           price.notna(), pd.DataFrame(False, index=window,
                                                       columns=price.columns), stops)
    quarters = pd.date_range("2015-12-31", end, freq="QE")
    lists = pd.DataFrame([(s, s, q) for s in [*stay, *price.columns] if s != UNLISTED
                          for q in quarters if s not in ends or q <= ends[s]],
                         columns=["label", "ticker", "date"])
    other = truth.copy()                                   # a second source: right for all but one
    if refused:
        other[WRONG] = level(0.0)

    def second(index, label, a, b):
        return None if label in (gone[0], UNLISTED) or label not in other.columns \
            else other[label].dropna()

    prices = close.copy()
    prices[BENCH] = 100 * np.exp(np.cumsum(market))
    rf = pd.Series(0.00005, index=days, name="rf")
    style = {k: 100 * np.exp(np.cumsum(market + rng.normal(0, 0.004, n)))
             for k in ("SPY", "IWM", "IWD", "IWF")}
    volume = pd.DataFrame(5e8, index=days, columns=stay)
    old = {"prices": prices, "rf": rf,
           "extra": {"member": pd.DataFrame(True, index=days, columns=stay),
                     "close_raw": close.copy(), "dollar_volume": volume,
                     "dollar_volume_traded": volume.copy(),
                     "factors": pd.DataFrame(style, index=days), "tbill": rf.rename("tbill")}}
    pieces = pd.DataFrame({"label": raw["label"],
                           "file": [s if s in stay else None for s in raw["label"]],
                           "start": raw["start"], "end": raw["end"]})
    sources = data.Sources(panel, {s: s for s in price.columns},
                           {"sp500": raw, "ndx100": raw}, lists, second)
    return {"old": old, "pieces": pieces, "sources": sources, "ends": ends, "gone": gone}
