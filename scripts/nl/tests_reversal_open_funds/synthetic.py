"""Made-up panels with the shape of the real ones, for the tests and the preflight runs."""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import panel as bench_panel

from . import data

#: the real fund names behind the made-up ones, in column order: rule.FUNDS maps SYN<name>
PREFIX = "SYN"


def panel(funds, days: int = 700, seed: int = 1, late: bool = False,
          eval_start: int = 30, stale_share: float = 0.02, selloff_every: int = 17):
    """Random bars for ``funds`` (renamed SYN...); every ``selloff_every``-th session all funds
    close near their low, so that the position and gross caps bind.
    ``late``: the second half of the funds starts later. The extras as ``data.fetch_main``."""
    rng = np.random.default_rng(seed)
    names = [PREFIX + f for f in funds]
    index = pd.bdate_range("2000-01-03", periods=days, name="date")
    m = len(names)
    close = 50 * np.exp(np.cumsum(rng.normal(0.0002, 0.012, (days, m)), axis=0))
    open_ = close * np.exp(rng.normal(0, 0.006, (days, m)))
    open_[1:] = np.where(rng.random((days - 1, m)) < stale_share, close[:-1], open_[1:])
    high = np.maximum(open_, close) * (1 + rng.random((days, m)) * 0.01)
    low = np.minimum(open_, close) * (1 - rng.random((days, m)) * 0.01)
    high[::selloff_every] *= 1.04
    low[::selloff_every] = np.where(open_ < close, open_, close)[::selloff_every] * 0.9999
    frames = {k: pd.DataFrame(v, index, names)
              for k, v in {"open": open_, "high": high, "low": low, "close": close}.items()}
    if late:
        for frame in frames.values():
            frame.iloc[:days // 3, m // 2:] = np.nan
    rf = pd.Series(0.0001, index)
    factors = pd.DataFrame(rng.normal(0, 0.008, (days, len(data.FACTORS))), index, data.FACTORS)
    extra = {"open": frames["open"], "high": frames["high"], "low": frames["low"],
             "raw_open": frames["open"], "raw_high": frames["high"], "raw_low": frames["low"],
             "raw_close": frames["close"],
             "volume": frames["close"] * 0 + 1e6, "factors": factors}
    return bench_panel.synthetic_panel(frames["close"], rf, extra=extra,
                                       eval_start=index[eval_start])
