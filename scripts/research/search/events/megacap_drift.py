# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev06 replication on years the first screen did not use: 2009-07 to 2015-12, daily store (S&P 500 members of the day,
survivors only: 65-79% of members have prices, more among the 100 most traded). Same rule as ev06 A and B: reaction of
the first session with the news at least 5% away from the equal weight of the members, bought one close later, held 20.
Also the 2016-2021 events again on this data, and the spread up minus down in both halves."""
import evlib as e
import numpy as np
import pandas as pd
from batch1 import earn

W = e.STORE / "daily_wide"
c = pd.read_parquet(W / "close.parquet").loc["2008-06-01":"2021-12-31"]
v = pd.read_parquet(W / "volume.parquet").reindex_like(c)
raw = pd.read_parquet(W / "close_raw.parquet").reindex_like(c)
assert c.index[-1] <= e.CUT
m = pd.read_csv(e.STORE / "meta/sp500_membership.csv")
mem = pd.DataFrame(False, index=c.index, columns=c.columns)
for r in m.itertuples():
    if r.ticker in mem:
        mem.loc[r.start:(r.end if isinstance(r.end, str) else None), r.ticker] = True
keep = mem.any()
c, v, raw, mem = (x.loc[:, keep] for x in (c, v, raw, mem))
r = c.pct_change(fill_method=None).where(mem | mem.shift(-1, fill_value=False))
ew = r.where(mem.shift(1, fill_value=False)).clip(-.9, 3).mean(axis=1)
spy = pd.read_parquet(e.STORE / "daily/SPY.parquet")
spy = spy.set_index("date")["close"] if "date" in spy else spy["close"]
spy = spy.pct_change().reindex(c.index).fillna(0)
beta = r.rolling(252, min_periods=120).cov(spy).div(spy.rolling(252, min_periods=120).var(), axis=0).shift(1)
dv = (raw * v).rolling(60, min_periods=40).median().where(mem).rank(axis=1, ascending=False)
x = earn().query("day >= '2009-07-01'")
x = x[x["ticker"].isin(c.columns)].drop_duplicates(["ticker", "day"])
x["r0"] = c.index.searchsorted(pd.to_datetime(x["first_tradeable_session"]))
x = x[x["r0"] + 22 < len(c)]
j = c.columns.get_indexer(x["ticker"])
ab = r.sub(ew, axis=0).to_numpy()
x["ab"], x["rk"], x["b"] = ab[x["r0"], j], dv.to_numpy()[x["r0"], j], beta.to_numpy()[x["r0"], j]
x["j"] = j
R, E, S = r.fillna(0).to_numpy(), ew.fillna(0).to_numpy(), spy.to_numpy()


def fwd(q, a, z):
    f = lambda y, i, k: np.prod(1 + (y[i + a:i + z + 1, k] if k is not None else y[i + a:i + z + 1])) - 1  # noqa: E731
    s = np.array([f(R, i, k) for i, k in zip(q["r0"], q["j"])])
    m_ = np.array([f(E, i, None) for i in q["r0"]])
    p = np.array([f(S, i, None) for i in q["r0"]])
    return s - m_, s - q["b"].to_numpy() * p


def line(name, y, months):
    y = pd.Series(np.asarray(y) * 1e4, index=months).dropna()
    g = (y - y.mean()).groupby(level=0).sum()
    t = y.mean() / (np.sqrt((g ** 2).sum()) / len(y))
    print(f"  {name:58s} n {len(y):5d} mean {y.mean():7.1f} bp t {t:5.2f} median {y.median():7.1f}")
    return f"n {len(y)} mean {y.mean():.1f} bp t {t:.2f}"


for per, lo, hi in (("2009-2015", "2009-07-01", "2015-12-31"), ("2016-2021", "2016-01-01", "2021-12-31")):
    q0 = x[(x["day"] >= lo) & (x["day"] <= hi)]
    for nm, sel in (("top 100", q0["rk"] <= 100), ("rank 101-500", q0["rk"] > 100)):
        for side, g in (("up >= 5%", q0[sel & (q0["ab"] >= .05)]), ("down <= -5%", q0[sel & (q0["ab"] <= -.05)])):
            mo = pd.PeriodIndex(c.index[g["r0"]], freq="M")
            a1, a2 = fwd(g, 2, 21)
            s1 = line(f"{per} {nm} {side} vs EW, 20 sessions, lag 1", a1, mo)
            s2 = line(f"{per} {nm} {side} vs beta x SPY", a2, mo)
            e.log("ev06", f"replication {nm} {side} hold 20 (vs EW / vs beta x SPY)", per, s1 + " / " + s2)
