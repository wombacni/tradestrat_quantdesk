"""Made-up data for the rb_core tests."""

import numpy as np
import pandas as pd
from tests_rb_core import rule


def sessions(start, end) -> pd.DatetimeIndex:
    """NYSE sessions by the holiday rules."""
    days = pd.date_range(pd.Timestamp(start) - pd.Timedelta(days=10), end, freq="D")
    following = rule.nyse_following(days)
    return following[(following >= start) & (following <= end)].unique()


def synthetic_contracts(dates: pd.DatetimeIndex, seed: int, roll_every: int) -> pd.DataFrame:
    """A Carver-like frame: the contract changes every ``roll_every`` rows; the next contract
    trades above or below the held one."""
    rng = np.random.default_rng(seed)
    n = len(dates)
    number = np.arange(n) // roll_every
    level = 100 * np.cumprod(1 + rng.normal(0, 0.01, n))
    # one price per contract and day: contract k = level times its own factor
    factor = np.cumprod(np.concatenate([[1.0], rng.uniform(0.98, 1.04, number[-1] + 1)]))
    names = np.array([f"{2000 + k:04d}0300" for k in range(number[-1] + 2)])
    frame = pd.DataFrame({"price": level * factor[number], "price_contract": names[number],
                          "forward": level * factor[number + 1],
                          "forward_contract": names[number + 1]}, index=dates)
    frame["carry"], frame["carry_contract"] = frame["forward"], frame["forward_contract"]
    return frame


def etf_data(end: str) -> dict:
    """SPY, IEF, GLD, DBC (from 2006-02-06) and a constant T-bill return; the same history for
    every ``end``."""
    dates = sessions("2004-06-01", "2021-12-31")
    dates = dates[dates != pd.Timestamp("2007-01-02")]  # closed that day (not in the rules)
    rng = np.random.default_rng(5)
    returns = rng.normal([4e-4, 1e-4, 2e-4, 1e-4], [0.012, 0.004, 0.011, 0.013], (len(dates), 4))
    prices = pd.DataFrame(100 * np.cumprod(1 + returns, axis=0), dates,
                          ["SPY", "IEF", "GLD", "DBC"])
    prices.loc[prices.index < "2006-02-06", "DBC"] = np.nan
    rf = pd.Series(6e-5, dates)
    return {"prices": prices.loc[:end], "rf": rf.loc[:end]}
