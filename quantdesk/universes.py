"""Point-in-time universes for cross-sectional research (membership as of each date).

``membership(name, index)`` answers one question for every date and ticker: was the ticker a
member of the universe that day AND does the store have a price for it that day? Today's index
members are never used for the past. Names:

- ``sp500``: S&P 500 intervals (``meta/sp500_membership.csv``, renames resolved by
  ``config/ticker_changes.yaml``), 1996 on.
- ``ndx100``: Nasdaq-100 intervals (``meta/ndx100_membership.csv``, written by
  ``scripts/fetch_data.py ndx`` from Wikipedia's change log), from 2007-02-01 on only. Before that
  date nothing is a member: there is no free point-in-time list and none is invented.
- ``liquid_us``: the 1,000 US stocks of the store with the highest trailing 63-day (at least 50
  observed days) median dollar volume (``store.dollar_volume``) among those with a raw close
  above $5, decided with data up to and including the date. The store has no delisted stocks,
  so this list is survivorship-biased.
- ``sector_etfs``: the SPDR sector ETFs (a member once it has a price).
- ``industry_etfs``: liquid industry ETFs (SMH, XBI, KRE, ...), same rule.
- ``multi_asset``: broad ETFs across equities, bonds, gold, commodities, real estate.

Prices come from ``quantdesk.store``; tests pass a tiny temporary store.
"""

from __future__ import annotations

import pandas as pd

from . import store as store_mod
from .refdata import apply_ticker_changes

NAMES = ("sp500", "ndx100", "liquid_us", "sector_etfs", "industry_etfs", "multi_asset")

SECTOR_ETFS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "XLRE", "XLC"]
INDUSTRY_ETFS = ["SMH", "SOXX", "XBI", "IBB", "KRE", "ITB", "XHB", "XRT", "OIH", "GDX", "IYT",
                 "IYR", "KBE", "XME", "XOP"]
MULTI_ASSET = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "GLD", "DBC", "TLT", "IEF", "AGG",
               "LQD", "HYG"]
_FIXED = {"sector_etfs": SECTOR_ETFS, "industry_etfs": INDUSTRY_ETFS, "multi_asset": MULTI_ASSET}

LIQUID_N = 1000
LIQUID_WINDOW = 63
LIQUID_MIN_PRICE = 5.0
LIQUID_MIN_OBS = 50              # of the 63 days (the index may contain holidays)


def _ndx_intervals(store=None) -> pd.DataFrame:
    p = store_mod.meta_dir(store) / "ndx100_membership.csv"
    if not p.exists():
        return pd.DataFrame(columns=["ticker", "start", "end", "orig"])
    df = pd.read_csv(p, dtype={"ticker": str}, keep_default_na=False)
    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"].replace("", None))
    return apply_ticker_changes(df)


def intervals(name: str, store=None) -> pd.DataFrame:
    """Membership intervals ``ticker, start, end`` (end exclusive, NaT = still a member), before
    the price condition. ``liquid_us`` has no intervals (it is computed from prices)."""
    if name == "sp500":
        return store_mod.read_membership(store)[["ticker", "start", "end"]]
    if name == "ndx100":
        return _ndx_intervals(store)[["ticker", "start", "end"]]
    if name in _FIXED:
        return pd.DataFrame({"ticker": _FIXED[name], "start": pd.Timestamp("1990-01-01"),
                             "end": pd.NaT})
    raise ValueError(f"no intervals for universe {name!r}; choose from {NAMES}")


def interval_mask(ivs: pd.DataFrame, index: pd.DatetimeIndex) -> pd.DataFrame:
    """Bool frame (index x tickers): True inside any ``[start, end)`` interval of the ticker."""
    idx = pd.DatetimeIndex(index)
    tickers = sorted(set(ivs["ticker"]))
    col = {t: i for i, t in enumerate(tickers)}
    out = pd.DataFrame(False, index=idx, columns=tickers)
    arr = out.to_numpy(copy=True)
    for t, s, e in ivs[["ticker", "start", "end"]].itertuples(index=False):
        lo = idx.searchsorted(s, side="left")
        hi = len(idx) if pd.isna(e) else idx.searchsorted(e, side="left")
        if hi > lo:
            arr[lo:hi, col[t]] = True
    out[:] = arr
    return out


def _closes(tickers, store=None, fields=("close",), start=None) -> dict[str, pd.DataFrame]:
    return store_mod.read_daily(sorted(set(tickers)), start=start, fields=fields, store=store)


def _liquid_us(index: pd.DatetimeIndex, store=None) -> pd.DataFrame:
    uni = store_mod.read_universe(store)
    have = set(store_mod.list_daily(store))
    cand = [t for t in uni.loc[uni["type"] == "stock", "ticker"] if t in have] if len(uni) else []
    f = _closes(cand, store, ("close", "close_raw", "volume"))
    close, raw, vol = (f[k].reindex(index) for k in ("close", "close_raw", "volume"))
    dv = store_mod.dollar_volume(close, raw, vol)
    dv = dv.rolling(LIQUID_WINDOW, min_periods=LIQUID_MIN_OBS).median()
    dv = dv.where(raw > LIQUID_MIN_PRICE).where(close.notna())
    rank = dv.rank(axis=1, ascending=False, method="first")
    return (rank <= LIQUID_N)


def membership(name: str, index: pd.DatetimeIndex, store=None) -> pd.DataFrame:
    """Bool frame (dates x tickers): True where the ticker was a member of universe ``name`` on
    that date AND has a price in the store that date. Columns are only tickers that are a member
    at some date of ``index`` and have a price file."""
    if name not in NAMES:
        raise ValueError(f"unknown universe {name!r}; choose from {NAMES}")
    idx = pd.DatetimeIndex(index)
    if name == "liquid_us":
        return _liquid_us(idx, store)
    mask = interval_mask(intervals(name, store), idx)
    mask = mask.loc[:, mask.any(axis=0)]
    have = set(store_mod.list_daily(store))
    cols = [t for t in mask.columns if t in have]
    if not cols:
        return mask.iloc[:, :0]
    close = _closes(cols, store)["close"].reindex(idx)
    mask = mask[cols]
    return mask & close.reindex(columns=cols).notna()


def current_members(name: str, store=None) -> list[str]:
    """Tickers that are members on the latest date of the store (membership only for the
    interval universes; for ``liquid_us`` also the price rule)."""
    spy = store_mod.read_daily(["SPY"], fields=("close",), store=store)["close"]
    last = spy.index.max() if len(spy) else pd.Timestamp.today().normalize()
    if name == "liquid_us":
        idx = spy.index[-(LIQUID_WINDOW + 5):]
        m = membership(name, idx, store)
        return sorted(m.columns[m.iloc[-1].to_numpy()])
    ivs = intervals(name, store)
    live = (ivs["start"] <= last) & (ivs["end"].isna() | (ivs["end"] > last))
    return sorted(set(ivs.loc[live, "ticker"]))


def coverage(name: str, store=None) -> pd.DataFrame:
    """Per calendar year, on the last trading day of the year: ``members`` (in the universe),
    ``with_data`` (a price that day) and ``share`` = with_data / members."""
    spy = store_mod.read_daily(["SPY"], fields=("close",), store=store)["close"]
    days = spy.index
    if len(days) == 0:
        return pd.DataFrame(columns=["year", "asof", "members", "with_data", "share"])
    last_of_year = pd.Series(days, index=days).groupby(days.year).max()
    idx = pd.DatetimeIndex(last_of_year.to_numpy())
    rows = []
    if name == "liquid_us":
        m = membership(name, days, store)
        for y, d in last_of_year.items():
            n = int(m.loc[d].sum()) if d in m.index and len(m.columns) else 0
            rows.append({"year": int(y), "asof": d, "members": n, "with_data": n,
                         "share": 1.0 if n else float("nan")})
        return pd.DataFrame(rows)
    ivs = intervals(name, store)
    tickers = sorted(set(ivs["ticker"]))
    inside = interval_mask(ivs, idx) if len(tickers) else pd.DataFrame(index=idx)
    have = [t for t in tickers if t in set(store_mod.list_daily(store))]
    px = (_closes(have, store)["close"].reindex(idx) if have else pd.DataFrame(index=idx))
    for y, d in last_of_year.items():
        n = int(inside.loc[d].sum()) if len(tickers) else 0
        w = int((inside.loc[d, have] & px.loc[d, have].notna()).sum()) if have else 0
        rows.append({"year": int(y), "asof": d, "members": n, "with_data": w,
                     "share": (w / n) if n else float("nan")})
    return pd.DataFrame(rows)


