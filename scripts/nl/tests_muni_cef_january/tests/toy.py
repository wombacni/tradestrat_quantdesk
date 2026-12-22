"""Toy data on planned NYSE sessions, instrument names SYN...; flat unless a test changes it."""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from bench.panel import synthetic_panel

from quantdesk.feeds import calendar

HEDGE = "SYNMUB"


def sessions(start: str, end: str) -> pd.DatetimeIndex:
    day, stop, out = date.fromisoformat(start), date.fromisoformat(end), []
    while day <= stop:
        if calendar.is_session("XNYS", day):
            out.append(pd.Timestamp(day))
        day += timedelta(days=1)
    return pd.DatetimeIndex(out)


def day(text: str) -> pd.Timestamp:
    return pd.Timestamp(text)


def flat(days, names, value=10.0) -> pd.DataFrame:
    return pd.DataFrame(value, index=days, columns=list(names))


def panel(prices, close_raw=None, volume=None, rf=None, eval_start=None):
    """A synthetic panel with the extras the rule reads; close_raw 10 and volume 100,000 (1
    million USD a day) unless given."""
    close_raw = prices.where(prices.isna(), 10.0) if close_raw is None else close_raw
    volume = flat(prices.index, prices.columns, 100_000.0) if volume is None else volume
    spy = pd.Series(100.0, index=prices.index, name="spy")
    return synthetic_panel(prices, rf, extra={"close_raw": close_raw, "volume": volume,
                                              "spy": spy}, eval_start=eval_start)


def returns_to_prices(returns: pd.DataFrame, start=100.0) -> pd.DataFrame:
    return start * (1.0 + returns).cumprod()


def random_panel(seed: int = 0, start="2004-01-02", end="2012-06-29", funds=10):
    """Random funds around the eligibility thresholds (price near 5, dollar volume near 500,000),
    some listed late, one with zero-volume days, plus the hedge."""
    rng = np.random.default_rng(seed)
    days = sessions(start, end)
    names = [f"SYNF{i:02d}" for i in range(funds)] + [HEDGE]
    steps = rng.normal(0.0, 0.012, size=(len(days), len(names)))
    level = np.exp(np.cumsum(steps, axis=0))
    base = np.where(np.arange(len(names)) % 3 == 0, 6.0, 12.0)
    close_raw = pd.DataFrame(level * base, index=days, columns=names)
    volume = pd.DataFrame(rng.lognormal(np.log(60_000), 0.6, size=close_raw.shape),
                          index=days, columns=names)
    volume[rng.random(close_raw.shape) < 0.02] = 0.0
    for k in range(1, funds, 4):
        late = rng.integers(200, 900)
        close_raw.iloc[:late, k] = np.nan
        volume.iloc[:late, k] = np.nan
    return panel(close_raw.copy(), close_raw=close_raw, volume=volume)


def fake_fund(days: pd.DatetimeIndex, seed: int, price: float = 12.0, shares: float = 80_000.0,
              paid: float = 0.004) -> pd.DataFrame:
    """A store-like file (float32): raw close with a monthly distribution (``paid`` x the price
    of the day before), the adjusted close by Yahoo's formula, volume with some zero days."""
    rng = np.random.default_rng(seed)
    month = days.to_period("M")
    first = np.append(False, month[1:] != month[:-1])
    raw, adjusted = np.empty(len(days)), np.empty(len(days))
    raw[0] = adjusted[0] = price
    for i in range(1, len(days)):
        cash = paid * raw[i - 1] if first[i] else 0.0
        raw[i] = raw[i - 1] * (1 + rng.normal(0.0002, 0.008)) - cash
        adjusted[i] = adjusted[i - 1] * raw[i] / (raw[i - 1] - cash)
    volume = np.round(rng.lognormal(np.log(shares), 0.5, len(days)))
    volume[rng.random(len(days)) < 0.01] = 0.0
    return pd.DataFrame({"close": adjusted, "close_raw": raw, "volume": volume},
                        index=days.rename("date")).astype("float32")


def write_store(store: Path, days: pd.DatetimeIndex, funds: dict[str, pd.DataFrame]) -> Path:
    """A throw-away data store: daily files, the SPY calendar, DTB3 and the ETF table."""
    (store / "daily").mkdir(parents=True)
    (store / "meta").mkdir()
    (store / "ext" / "etf_daily" / "clean").mkdir(parents=True)
    for name, frame in funds.items():
        frame.to_parquet(store / "daily" / f"{name}.parquet")
    spy = fake_fund(days, seed=999, price=100.0, shares=1e7)
    spy.to_parquet(store / "daily" / "SPY.parquet")
    observed = pd.date_range(days[0] - pd.Timedelta(days=10), days[-1], freq="D")
    pd.DataFrame({"date": observed.strftime("%Y-%m-%d"), "dtb3": 1.8}).to_csv(
        store / "meta" / "rates.csv", index=False)
    table = pd.DataFrame({"ticker": "SPY", "adj_close": spy["close"].to_numpy(float)},
                         index=days.rename("date"))     # the real table's layout
    table["ticker"] = table["ticker"].astype("category")
    table.to_parquet(store / "ext" / "etf_daily" / "clean" / "daily.parquet")
    return store
