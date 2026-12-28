"""The coin trend rule (book `trend` of docs/research/next-level/prereg/coin_neutral.md).

Same arithmetic as scripts/research/neutral/crypto_books.py, for one decision hour: a table row is
one day that ends at that hour. ``tests/test_desk_account.py`` holds the two against each other.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def eligible(close: pd.DataFrame, quote: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    n = cfg["median_days"]
    median = quote.rolling(n, min_periods=n).median()
    ok = (median >= cfg["least_usd_day"]) & close.notna()
    ok &= close.notna().cumsum() >= cfg["least_days"]
    return ok & (median.where(ok).rank(axis=1, ascending=False) <= cfg["top"])


def weights(close: pd.DataFrame, quote: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Shares of the part's money by day, scaled to the volatility target by the part's own past
    (known two days before), gross at most ``most_gross``."""
    ok = eligible(close, quote, cfg)
    vol = np.log(close).diff().rolling(30, min_periods=25).std()
    days = cfg["days"]
    sign = sum(np.sign(close / close.shift(k) - 1).fillna(0) for k in days) / len(days)
    raw = (sign / vol).where(ok)
    raw = raw.div((1 / vol).where(ok).sum(axis=1), axis=0).fillna(0)
    held = (close.ffill().shift(-1) / close.ffill() - 1).where(close.notna()).fillna(0)
    gain = (raw * held).sum(axis=1)
    gross = raw.abs().sum(axis=1)
    gain = gain.where(gross > 0)
    sd = gain.ewm(span=cfg["vol_span"], min_periods=cfg["vol_least"]).std() * 365**0.5
    scale = (cfg["vol_target"] / sd).shift(2)
    scale = np.minimum(scale, cfg["most_gross"] / gross.replace(0, np.nan))
    return raw.mul(scale, axis=0).fillna(0)


def by_hour(close6: pd.DataFrame, quote6: pd.DataFrame, at: pd.Timestamp
            ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily tables that end at ``at`` from six-hour bars labelled by their end."""
    close6, quote6 = close6.loc[:at], quote6.loc[:at]
    full = pd.date_range(close6.index[0], at, freq="6h")
    close6, quote6 = close6.reindex(full), quote6.reindex(full)
    day = quote6.fillna(0).rolling(4).sum()
    pick = full[(at - full) % pd.Timedelta(days=1) == pd.Timedelta(0)]
    return close6.ffill(limit=4).loc[pick], day.loc[pick]


def history_days(cfg: dict) -> int:
    """The longest trend, and then enough days for the part's own volatility."""
    return max(cfg["days"]) + cfg["vol_least"] + 60


def decide(close6: pd.DataFrame, quote6: pd.DataFrame, at: pd.Timestamp, cfg: dict) -> dict:
    """``{symbol: share}`` of the part decided at ``at``, from bars that ended by then. Always
    the same length of history, so that a late run decides like one in time."""
    first = at - pd.Timedelta(days=history_days(cfg))
    close, quote = by_hour(close6.loc[first:], quote6.loc[first:], at)
    if len(close) < history_days(cfg) - 20:
        raise ValueError(f"only {len(close)} days of coin prices before {at}")
    row = weights(close, quote, cfg).iloc[-1]
    return {s: float(w) for s, w in row.items() if w}
