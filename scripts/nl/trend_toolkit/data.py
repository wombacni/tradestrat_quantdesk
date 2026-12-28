# ruff: noqa: E501
"""Daily market series for the comparison, cut at the end of the open years on reading.

Stocks end on 2021-12-31, Bitcoin on 2024-12-31. No later row is kept in memory by any function here: the
cut is the first operation on every table. European small and mid-cap indices are in the store and are NOT
offered, because docs/research/next-level/prereg/europe_smallcap_filter.md prepares a test on that market.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts/research/search/portfolio"))

END = pd.Timestamp("2021-12-31")
END_BTC = pd.Timestamp("2024-12-31")
EUROPE = {"Germany", "Britain", "France", "Spain", "Italy", "Netherlands", "Belgium", "Austria",
          "Switzerland", "Sweden", "Norway"}
DIVIDENDS = {"Nasdaq-100": 0.008, "US small caps": 0.013}  # price indices: added per year, from memory


def _bars(symbol: str, end=END) -> pd.DataFrame:
    """Open, high, low, close, volume of one index; high and low only where the source really has them."""
    import lib

    p = lib.EXT if hasattr(lib, "EXT") else lib.STORE / "ext"
    d = pd.read_parquet(p / "index_daily/clean/daily.parquet")
    d = d[(d.index <= end) & (d["symbol"] == symbol)].sort_index()
    d = d[["open", "high", "low", "close", "volume"]].astype(float)
    d = d[d["close"].notna()]
    bad = ~(d["high"] > d["low"])
    d.loc[bad, ["open", "high", "low"]] = np.nan
    d.loc[~(d["volume"] > 0), "volume"] = np.nan
    return d


def frame(ret: pd.Series, rf: pd.Series, bars: pd.DataFrame | None = None) -> pd.DataFrame:
    """The common input of every tool: `close` is the total-return level, `rf` the cash return of the day.

    High, low and open are carried as ratios to the source's own close and applied to the level, so that
    dividends in the level do not disturb the ranges. The close is in every bar's range by construction.
    """
    out = pd.DataFrame({"close": (1 + ret).cumprod(), "ret": ret, "rf": rf})
    for c in ("open", "high", "low", "volume"):
        out[c] = np.nan
    if bars is not None:
        b = bars.reindex(out.index)
        for c in ("open", "high", "low"):
            out[c] = b[c] / b["close"] * out["close"]
        out["volume"] = b["volume"]
    return out


def markets(btc: bool = False) -> dict[str, pd.DataFrame]:
    """US market (July 1926), 27 national indices, Nasdaq-100, US small caps; optionally Bitcoin."""
    import gates_abroad as ga
    import lib

    out = {}
    m = lib.market().dropna()
    out["US market"] = frame(m["mkt"], m["rf"], _bars("^GSPC"))
    names = {v[0]: k for k, v in ga.LOCAL.items()}
    for country, (r, rf, _) in ga.local_set().items():
        out[country] = frame(r, rf, _bars(names[country]))
    for name, sym in (("Nasdaq-100", "^NDX"), ("US small caps", "^RUT")):
        b = _bars(sym)
        r = b["close"].pct_change().dropna() + DIVIDENDS[name] / 252
        out[name] = frame(r, lib.tbill(r.index), b)
    if btc:
        out["Bitcoin"] = bitcoin()
    for name, d in out.items():
        assert d.index[-1] <= (END_BTC if name == "Bitcoin" else END), name
        assert d["close"].notna().all() and d.index.is_monotonic_increasing and d.index.is_unique, name
    return out


def bitcoin() -> pd.DataFrame:
    import lib

    d = pd.read_parquet(lib.STORE / "ext/crypto/clean/bitstamp_daily.parquet")
    d["date"] = pd.to_datetime(d["date"])
    d = d[(d["date"] <= END_BTC) & (d["coin"] == "BTC")].set_index("date").sort_index()
    r = d["close"].astype(float).pct_change().dropna()
    b = d[["open", "high", "low", "close", "volume"]].astype(float)
    b["volume"] = b["volume"].where(b["volume"] > 0)
    return frame(r, pd.Series(0.0, r.index), b)
