# ruff: noqa: E501
"""Breadth and calendar rules (SW01 to SW05, SW10). Position decided on the close of t, filled at the
close of t+1, first return t+2; idle money in T-bills; 5 bp a side on the fund."""

import sys
import warnings

import numpy as np
import pandas as pd
from lib import END, OUT, STORE, Data, blocks, cagr, log, loss, nw, rates, roll, sharpe

warnings.filterwarnings("ignore")
d = Data()
EW = pd.Series(d.eq, d.days)


def etf(ticker):
    f = pd.read_parquet(STORE / "ext/etf_daily/clean/daily.parquet", columns=["adj_close", "ticker", "date"],
                        filters=[("ticker", "==", ticker), ("date", "<=", pd.Timestamp(END))])
    r = f.reset_index().set_index("date")["adj_close"].sort_index().pct_change().iloc[1:]
    assert r.index[-1] <= pd.Timestamp(END)
    return r


def french(name):
    f = pd.read_parquet(STORE / f"ext/french/clean/{name}.parquet",
                        filters=[("date", "<=", pd.Timestamp(END))])
    return f.set_index("series", append=True)["value"].unstack()


def timed(pos: pd.Series, r: pd.Series, bps: float = 5.0, rf: pd.Series | None = None) -> pd.DataFrame:
    """``pos``: share of money wanted on the close of t. Day x (net, held, r, rf)."""
    rf = pd.Series(rates(r.index), r.index) if rf is None else rf.reindex(r.index)
    held = pos.reindex(r.index).ffill().fillna(0.0).shift(2).fillna(0.0)
    cost = held.diff().abs().fillna(0.0) * bps * 1e-4
    return pd.DataFrame({"net": held * r + (1 - held) * rf - cost, "held": held, "r": r, "rf": rf})


def weekly(sig: pd.Series, weekday: int) -> pd.Series:
    """Decisions on the last session before the week's fill day only, kept in between."""
    ix = sig.index
    mon = ix - pd.to_timedelta(ix.weekday, unit="D")
    i = pd.Series(range(len(ix)), ix)[ix.weekday <= weekday].groupby(mon[ix.weekday <= weekday]).max()
    keep = (i.to_numpy() - 1).clip(0)
    out = pd.Series(np.nan, ix)
    out.iloc[keep] = sig.iloc[keep].astype(float)
    return out.ffill()


def hold(sig: pd.Series, n: int) -> pd.Series:
    """In overlapping parts of 1/n for n days after each signal day."""
    return sig.astype(float).rolling(n, min_periods=1).mean()


def report(idea, variant, x: pd.DataFrame, start, stop=END, kind="screen", more=""):
    x = x.loc[start:stop]
    e, m = x["net"] - x["rf"], x["r"] - x["rf"]
    same = x["held"].mean()
    act = e - same * m                                   # against the fund at the same average share
    se = blocks(act.to_numpy(), x.index)
    a, t, b = nw(e, m.to_numpy()[:, None])
    k = x["held"] > 0
    y = act.groupby(x.index.year).sum()
    half = len(x) // 2
    ep = int(((x["held"] > 0) & (x["held"].shift().fillna(0) == 0)).sum())
    bp = (x["held"] * m).sum() / max(x["held"].sum(), 1e-9) * 1e4
    fig = (f"net {cagr(x.net):.1%} against {cagr(x.r):.1%} held, share in {same:.0%} ({int(k.sum())} days, {ep} "
           f"entries); {bp:.1f} bp a day held against {m.mean() * 1e4:.1f}; Sharpe {sharpe(x.net, x.rf):.2f} "
           f"against {sharpe(x.r, x.rf):.2f}; loss {loss(x.net):.0%} against {loss(x.r):.0%}; over the same average "
           f"share {act.mean() * 252:+.1%} (t {act.mean() * 252 / se:.1f}, detectable {2.8 * se:.1%}); alpha "
           f"{a:+.1%} (t {t:.1f}); halves {act.iloc[:half].mean() * 252:+.1%} {act.iloc[half:].mean() * 252:+.1%}; years up "
           f"{int((y > 0).sum())}/{int((y != 0).sum())}; without 2008 and 2020 "
           f"{act[~x.index.year.isin([2008, 2020])].mean() * 252:+.1%}{more}")
    log(idea, variant, f"{x.index[0].date()} to {x.index[-1].date()}", fig, kind)
    return act


def mean_weekdays(sig, r, start, stop=END):
    xs = [timed(weekly(sig, w), r).loc[start:stop] for w in range(5)]
    x = sum(xs) / 5
    s = [((y.net - y.rf) - y.held.mean() * (y.r - y.rf)).mean() * 252 for y in xs]
    return x, f"; weekdays {min(s):+.1%} to {max(s):+.1%}"


def share_above(level, ok, n):
    m = roll(level, n)
    k = ok & np.isfinite(m)
    return (k & (level > m)).sum(1) / np.maximum(k.sum(1), 1)


def sw01():
    b10 = pd.Series(share_above(d.level, d.ok, 10), d.days)
    lev = (1 + EW).cumprod()
    up = lev > lev.rolling(200).mean()
    iwm, st = etf("IWM"), "2016-10-24"
    for v, cut in (("a 11% or fewer, 3 days, IWM", 1 / 9), ("b 20% or fewer, 3 days, IWM", 0.2)):
        s = (b10 <= cut) & up
        report("SW01", v, timed(hold(s, 3), iwm), st, more=f"; signal days {int(s[st:].sum())}")
    s = ((b10 <= 1 / 9) & up).rolling(5).max() > 0
    x, w = mean_weekdays(s, iwm, st)
    report("SW01", "c weekly, washed in the last 5 days, IWM", x, st, more=w)


def sw02():
    up = np.where(d.ok, d.raw > 0, False).sum(1) / np.maximum((d.ok & (d.raw != 0)).sum(1), 1)
    z = pd.Series(up, d.days).rolling(10).mean()
    thrust = (z > 0.615) & (z.shift(1) <= 0.615) & (z.rolling(10).min() < 0.40)
    print("thrust days", [str(t.date()) for t in thrust.index[thrust]])
    n = f"; thrusts {int(thrust.sum())}"
    iwm = etf("IWM")
    report("SW02", "a held 21 sessions, IWM", timed((thrust.rolling(21).max() > 0).astype(float), iwm), "2016-02-01", more=n)
    q = thrust.rolling(63, min_periods=1).max() > 0
    report("SW02", "b held 63 sessions, IWM", timed(q.astype(float), iwm), "2016-02-01", more=n)
    lev = (1 + EW).cumprod()
    x, w = mean_weekdays((lev > lev.rolling(200).mean()) | q, iwm, "2016-10-24")
    report("SW02", "c weekly gate: 200-day mean or thrust, IWM", x, "2016-10-24", more=w)


def sw03():
    lev = (1 + EW).cumprod()
    under = lev < lev.rolling(200).mean()
    few = pd.Series(share_above(d.level, d.ok, 200), d.days) < 0.4
    iwm = etf("IWM")
    for v, out in (("a index under its 200-day mean (plain)", under), ("b share under 40%", few), ("c both", under & few)):
        x, w = mean_weekdays(~out, iwm, "2016-10-24")
        report("SW03", v, x, "2016-10-24", more=w)


def washed(level: pd.DataFrame, market: pd.Series, cut: float) -> pd.Series:
    m = level.rolling(10).mean()
    k = level.notna() & m.notna()
    share = ((level < m) & k).sum(axis=1) / k.sum(axis=1).clip(lower=1)
    lev = (1 + market).cumprod()
    return (share >= cut) & (lev > lev.rolling(200).mean()) & (k.sum(axis=1) > 20)


def ff():
    f = french("f-f_research_data_factors_daily__factors_daily")
    return f["Mkt-RF"] + f["RF"], f["RF"]


def sw04():
    ind = french("49_industry_portfolios_daily__vw_returns_daily")
    level = (1 + ind).cumprod()
    mk, rf = ff()
    s = washed(level, mk, 8 / 9)
    g = french("25_portfolios_5x5_daily__vw_returns_daily")
    small = g[[c for c in g.columns if c.startswith(("SMALL", "ME1", "ME2"))]].mean(axis=1)
    pos = hold(s, 3)
    report("SW04", "a 49 industries, market held", timed(pos, mk, rf=rf), "1927-07-01", "1998-12-31", more=f"; signal days {int(s['1927-07':'1998'].sum())}")
    report("SW04", "b 49 industries, small companies held", timed(pos, small, rf=rf), "1927-07-01", "1998-12-31")
    for a, b in (("1927-07-01", "1949-12-31"), ("1950-01-01", "1974-12-31"), ("1975-01-01", "1998-12-31"), ("1999-01-01", END)):
        report("SW04", f"a by period {a[:4]}", timed(pos, mk, rf=rf), a, b, kind="check")


def sw04c():
    c = pd.read_parquet(STORE / "daily_wide/close.parquet")
    spy = etf("SPY")
    c = c.loc["1999-06-01":END].astype(float).reindex(spy.loc["1999-06-01":].index)   # US sessions only
    assert c.index[-1] <= pd.Timestamp(END)
    m = pd.read_csv(STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"])
    on = pd.DataFrame(False, c.index, sorted(set(m.ticker) & set(c.columns)))
    for r in m.itertuples():
        if r.ticker in on.columns:
            on.loc[r.start: r.end if pd.notna(r.end) else None, r.ticker] = True
    level = c[on.columns].where(lambda x: x > 0)
    mean = level.rolling(10).mean()
    k = on & level.notna() & mean.notna()
    share = ((level < mean) & k).sum(axis=1) / k.sum(axis=1).clip(lower=1)
    lev = (1 + spy).cumprod()
    s = (share.reindex(spy.index) >= 8 / 9) & (lev > lev.rolling(200).mean())
    n = f"; signal days {int(s['2000':].sum())}, members with a price {k.sum(axis=1)['2000':].iloc[[0, -1]].tolist()}"
    report("SW04", "c S&P 500 members, SPY held", timed(hold(s, 3), spy), "2000-01-03", more=n)
    x = timed(hold(s, 3), spy)
    report("SW04", "c by period 2000", x, "2000-01-03", "2010-12-31", kind="check")
    report("SW04", "c by period 2011", x, "2011-01-01", kind="check")
    share.to_frame("below10").to_parquet(OUT / "sp500_below10.parquet")


def sw05():
    p = pd.read_parquet(STORE / "ext/cboe_putcall/clean/putcall_daily.parquet").reset_index()
    p = p[p["product"] == "equity"].drop_duplicates("date").set_index("date")["pc_ratio"].astype(float).sort_index()
    m = p.rolling(5).mean()
    rk = m.rolling(252).rank(pct=True)
    iwm, spy = etf("IWM"), etf("SPY")
    rk = rk.reindex(spy.index).loc[:"2019-10-04"]
    for v, sig, r in (("a top tenth, IWM", rk >= .9, iwm), ("b out in the bottom tenth, IWM", rk > .1, iwm), ("c top tenth, SPY", rk >= .9, spy)):
        x, w = mean_weekdays(sig, r, "2004-11-01", "2019-10-04")
        report("SW05", v, x, "2004-11-01", "2019-10-04", more=w)


def turn(ix: pd.DatetimeIndex) -> pd.Series:
    """True on the last session of a month and the first three of the next (known from the calendar)."""
    mth = pd.Series(ix.year * 12 + ix.month, ix)
    no = mth.groupby(mth).cumcount()
    last = mth != mth.shift(-1)
    last.iloc[-1] = False
    return (no < 3) | last


def sw10():
    iwm, spy = etf("IWM"), etf("SPY")
    mk, rf = ff()
    g = french("25_portfolios_5x5_daily__vw_returns_daily")
    small = g[[c for c in g.columns if c.startswith(("SMALL", "ME1"))]].mean(axis=1)

    def one(v, r, r0, a, b, idle):
        t = turn(r.index)
        held = t.astype(float)
        cost = held.diff().abs().fillna(0) * 5e-4
        x = pd.DataFrame({"net": held * r + (1 - held) * idle - cost, "held": held, "r": r, "rf": idle})
        y = r[a:b] * 1e4
        more = f"; {y[t[a:b]].mean():.1f} bp a day in the window, {y[~t[a:b]].mean():.1f} outside"
        report("SW10", v, x, a, b, more=more, kind=r0)
    one("a IWM", iwm, "screen", "2000-06-01", END, pd.Series(rates(iwm.index), iwm.index))
    q = (iwm - spy.reindex(iwm.index)).dropna()
    one("b IWM less SPY", q, "screen", "2000-06-01", END, q * 0)
    one("c smallest fifth, published", small, "screen", "1927-07-01", "1999-12-31", rf.reindex(small.index))
    for a, b in (("1927-07-01", "1962-12-31"), ("1963-01-01", "1986-12-31"), ("1987-01-01", "1999-12-31"), ("2000-01-01", END)):
        one(f"c by period {a[:4]}", small, "check", a, b, rf.reindex(small.index))


def note():
    log("SW04", "c S&P 500 members, first run", "2000 to 2021", "VOID: the wide table holds foreign sessions, so most 10-day means "
        "were empty (63 signal days instead of the true number); run again on US sessions", "void")
    log("SW01-SW05", "weekday range in the first run", "-", "VOID: the range over weekdays was taken over the fund's whole history, not the "
        "test period; all other figures of those rows stand; repeated rows follow", "void")


for name in sys.argv[1:]:
    globals()[name]()
