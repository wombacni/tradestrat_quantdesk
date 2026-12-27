# ruff: noqa: E501
"""Daily breadth tables of index members, cut at 2021-12-31. Cached in the scratch folder (no prices are written to the repo).
`daily` store: survivors and whatever dead names Yahoo still serves (S&P 500: 53% of members priced in 2005, 89% in 2021).
`us_panel`: all members, dead included, 2016 on."""

import bg
import numpy as np
import pandas as pd


def measures(close: pd.DataFrame, member: pd.DataFrame) -> pd.DataFrame:
    """One row a day: shares of priced members below/above their own means, highs less lows, advancers."""
    out = {}
    for n in (10, 50, 200):
        m = close.rolling(n, min_periods=n).mean()
        ok = member & m.notna() & close.notna()
        out[f"below{n}"] = ((close < m) & ok).sum(axis=1) / ok.sum(axis=1).replace(0, np.nan)
        out[f"n{n}"] = ok.sum(axis=1)
    hi, lo = close.rolling(252, min_periods=252).max(), close.rolling(252, min_periods=252).min()
    ok = member & hi.notna() & close.notna()
    k = ok.sum(axis=1).replace(0, np.nan)
    out["nhnl"] = (((close >= hi) & ok).sum(axis=1) - ((close <= lo) & ok).sum(axis=1)) / k
    d = close.diff()
    ok = member & d.notna()
    up, dn = ((d > 0) & ok).sum(axis=1), ((d < 0) & ok).sum(axis=1)
    out["advfrac"] = up / (up + dn).replace(0, np.nan)
    out["adnet"] = (up - dn) / ok.sum(axis=1).replace(0, np.nan)
    return pd.DataFrame(out)


def daily_members(name: str) -> pd.DataFrame:
    """name: sp500 or ndx100, from the daily store (survivors)."""
    p = bg.SCR / f"breadth_{name}.parquet"
    if p.exists():
        return pd.read_parquet(p)
    m = pd.read_csv(bg.STORE / f"meta/{name}_membership.csv", parse_dates=["start", "end"])
    cols = {}
    for t in m.ticker.unique():
        f = bg.STORE / "daily" / f"{t}.parquet"
        if f.exists():
            s = pd.read_parquet(f, columns=["close"])["close"]
            cols[t] = s[s.index <= bg.END]
    days = bg.etf(tick=["SPY"]).loc["2000-01-03":].index
    c = pd.DataFrame(cols).reindex(days)
    mem = pd.DataFrame(False, days, c.columns)
    for r in m.itertuples():
        if r.ticker in mem.columns:
            z = bg.END + pd.Timedelta(days=1) if pd.isna(r.end) else r.end
            mem.loc[(days >= r.start) & (days < z), r.ticker] = True
    out = measures(c, mem)
    out["listed"] = 0
    for r in m.itertuples():
        z = bg.END + pd.Timedelta(days=1) if pd.isna(r.end) else r.end
        out.loc[(days >= r.start) & (days < z), "listed"] += 1
    if name == "ndx100":
        out = out[out.listed >= 90]
    assert out.index.max() <= bg.END
    out.to_parquet(p)
    return out


def panel_members(universe: str) -> pd.DataFrame:
    """From the checked panel with the dead companies, 2016-2021."""
    from quantdesk import us_panel

    p = bg.SCR / f"breadth_panel_{universe}.parquet"
    if p.exists():
        return pd.read_parquet(p)
    pan = us_panel.load("r1000" if universe == "sp500" else universe, start="2017-01-03", end="2021-12-31", lookback=252)
    assert pan.close.index.max() <= bg.END
    member = pan.member
    if universe == "sp500":
        # the panel has no S&P 500 list of its own: the Russell 1000 columns, masked by meta/sp500_membership
        m = pd.read_csv(bg.STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"])
        days, base = pan.close.index, pan.close.columns.str.split("@").str[0]
        member = pd.DataFrame(False, days, pan.close.columns)
        for r in m.itertuples():
            z = bg.END + pd.Timedelta(days=1) if pd.isna(r.end) else r.end
            member.loc[(days >= r.start) & (days < z), base == r.ticker] = True
        member &= pan.close.notna()
    out = measures(pan.close, member)
    out = out[out.n10 > 0.8 * out.n10.median()]
    out.to_parquet(p)
    return out
