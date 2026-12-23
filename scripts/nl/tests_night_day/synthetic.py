"""A made-up panel with the layout of the real one, for the tests and the readers' preflight."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
from tests_mom_div import nyse_calendar


def panel(names: int = 30, seed: int = 0, night: float = 0.0, session: float = 0.0,
          kind: str = "synthetic") -> SimpleNamespace:
    """Random walks with a drift per night and per session; no splits, dividends or holes."""
    rng = np.random.default_rng(seed)
    days = nyse_calendar.planned_sessions("2019-01-02", "2020-08-31")
    days = pd.DatetimeIndex(days, name="date")
    cols = [f"N{i:02d}" for i in range(names)]
    a = rng.normal(night, 0.01, (len(days), names))
    b = rng.normal(session, 0.015, (len(days), names))
    close = 50.0 * np.exp(np.cumsum(a + b, axis=0))
    opens = close * np.exp(-b)
    known = opens * np.exp(0.9 * b)

    def frame(x):
        return pd.DataFrame(x, index=days, columns=cols)
    ones = np.ones_like(close)
    fund = pd.Series(100.0 * np.exp(np.cumsum(rng.normal(0, 0.01, len(days)))), index=days)
    fund_open = fund * np.exp(rng.normal(0, 0.005, len(days)))
    qqq = pd.DataFrame({"open": fund_open, "close": fund, "g": 1.0,
                        "held": fund.pct_change().fillna(0.0)})
    prices = frame(close)
    prices["QQQ"] = fund
    extra = {"member": frame(ones).astype(bool), "close_raw": frame(close), "qqq": qqq,
             "open_cross": frame(opens), "close_cross": frame(close),
             "refused": pd.DataFrame({"ticker": [], "factor": []},
                                     index=pd.DatetimeIndex([], name="date")),
             "o_in": frame(opens), "o_out": frame(opens), "c_in": frame(close),
             "c_out": frame(close), "kc": frame(known), "g": frame(ones), "sf": frame(ones),
             "ended": frame(ones * 0).astype(bool)}
    return SimpleNamespace(prices=prices, rf=pd.Series(0.0001, index=days), extra=extra,
                           eval_start=pd.Timestamp("2020-03-02"),
                           eval_end=pd.Timestamp("2020-08-31"), kind=kind, dataset="made up",
                           grid={}, candidate="night_day", assert_unchanged=lambda: None)
