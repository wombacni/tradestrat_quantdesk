# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev25 second look, fixed before running: the long-only rule B of batch3.newsy unchanged (market unless the corrected signal
is in the lowest third of its own past), with daily data and lag 1 (trade at the close of the month's first session), 5 and
10 bp a side; beside it the plain rule (12-month return above T-bills). Then the slope in four other regions (French,
1990-2021): replication."""
import glob

import evlib as e
import numpy as np
import pandas as pd


def load(name):
    d = pd.read_parquet(glob.glob(str(e.STORE / f"ext/french/clean/{name}.parquet"))[0])
    d = d.pivot_table(index=d.index, columns="series", values="value")
    d.index = pd.to_datetime(d.index)
    return d[d.index <= e.CUT]


def signal(m):
    nw = m.index.month.isin([1, 4, 7, 10])
    sig = m[nw].rolling(4).sum().reindex(m.index).ffill()    # known at the end of this month, for the next
    sig.index = m.index + 1
    z = (sig - sig.expanding(60).mean()) / sig.expanding(60).std()
    z = z.where(~z.index.month.isin([1, 4, 7, 10]), -z).dropna()
    return z


d = load("f-f_research_data_factors_daily__factors_daily")
x, rf = d["Mkt-RF"], d["RF"]
r = x + rf
m = (1 + r).groupby(pd.PeriodIndex(r.index, freq="M")).prod() - 1
z = signal(m)
hold = z.expanding(60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True) > 1 / 3
per = pd.PeriodIndex(r.index, freq="M")
first = ~pd.Series(per).duplicated().to_numpy()


def daily(p):
    v = pd.Series(per).map(p).astype(float).to_numpy().copy()
    v[first] = np.nan                                          # the first session still carries last month's position
    return pd.Series(v, index=r.index).ffill()


t12 = ((1 + r).cumprod().groupby(per).last().pct_change(12) > (1 + rf).cumprod().groupby(per).last().pct_change(12))
t12.index = t12.index + 1
rules = {"newsy rule": daily(hold), "plain 12-month trend": daily(t12), "both agree or half": (daily(hold) + daily(t12)) / 2}
if __name__ == "__main__":
    for lo, hi in (("1937", "2021"), ("1937", "1969"), ("1970", "1999"), ("2000", "2021")):
        print(lo, hi)
        for nm, p in rules.items():
            q = p[lo:hi].fillna(0)
            y, f = r[lo:hi], rf[lo:hi]
            tr = q.diff().abs().fillna(0)
            for c in (5, 10):
                n = q * y + (1 - q) * f - tr * c / 1e4
                ex = n - f
                eq, em = (1 + n).cumprod(), (1 + y).cumprod()
                al, ta, be = e.ols_alpha(ex.to_numpy(), (y - f).to_numpy()[:, None])
                if c == 5:
                    a5 = f"{(eq.iloc[-1]**(252/len(eq))-1)*100:.1f}% Sharpe {ex.mean()/ex.std()*252**.5:.2f} dd {(eq/eq.cummax()-1).min()*100:.0f} alpha {al*100:.1f} t {ta:.2f}"
                else:
                    a5 += f"; 2x {ex.mean()/ex.std()*252**.5:.2f}"
            txt = (f"exposure {q.mean():.2f} {a5}; market {(em.iloc[-1]**(252/len(em))-1)*100:.1f}% {(y-f).mean()/y.std()*252**.5:.2f} dd "
                   f"{(em/em.cummax()-1).min()*100:.0f}; switches {tr.sum()/len(q)*252:.1f}/y")
            print("  ", nm, txt)
            e.log("ev25", nm + " daily lag 1", f"{lo}-{hi}", txt)
    for nm in ("europe_3_factors", "japan_3_factors", "asia_pacific_ex_japan_3_factors", "north_america_3_factors"):
        try:
            q = load(nm + "__factors_monthly")
        except IndexError:
            print("no", nm)
            continue
        y = q["Mkt-RF"]
        y.index = pd.PeriodIndex(y.index, freq="M")
        f = q["RF"].to_numpy()
        sg = signal(pd.Series(y.to_numpy() + f, index=y.index)).reindex(y.index).dropna()
        b = y.reindex(sg.index)
        c = np.corrcoef(sg, b)[0, 1]
        txt = f"{sg.index[0]}..{sg.index[-1]} corr {c:.2f} t {c*np.sqrt(len(b)-2)/np.sqrt(1-c*c):.2f} timing Sharpe {(sg*b).mean()/(sg*b).std()*12**.5:.2f}"
        print(nm, txt)
        e.log("ev25", "replication slope " + nm, "1990-2021", txt)
