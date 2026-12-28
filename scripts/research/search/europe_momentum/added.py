# ruff: noqa: E501
"""Checks added AFTER the first tables were seen (marked 'added' in trials.csv): how much of the gap between the two data sets is design,
years behind the effect, and what the unread years 2022 on could show."""

import numpy as np
import pandas as pd
from common import CUT, EXT, JKP, MOM, PERIODS, PLAN, boot, ecb, french, log, sorted_books
from losses import books
from scipy.stats import norm


def main():
    m = lambda x: x.set_axis(x.index.to_period("M"))  # noqa: E731
    d = pd.read_parquet(EXT / JKP, columns=["location", "name", "date", "ret"], filters=[("name", "==", MOM), ("location", "==", "usa"), ("date", "<=", CUT)])
    us = m(d.set_index("date")["ret"])
    f = french("f-f_momentum_factor__factors_monthly")
    f = m(f[f.columns[0]])
    for a, b in PERIODS:
        g = (us - f).loc[a:b].dropna()
        v = boot(g)
        log("EM3", "US: JKP less French momentum factor (design difference without countries)", f"{a}-{b}", f"{v[0]:+.1f} points (t {v[1]:.1f}); JKP US {boot(us.loc[a:b])[0]:+.1f}", "added")
        print(a, b, "US design gap", round(v[0], 1), round(v[1], 1), "JKP US", [round(q, 1) for q in boot(us.loc[a:b])[:2]])
    bk = sorted_books("europe_")
    for k in (2, 3):
        x = bk["vw", k]["win"] - bk["vw", k]["group"]
        y = x.groupby(x.index.year).sum() * 100
        z = y.loc[2000:]
        t = ", ".join(f"{i}: {q:+.0f}" for i, q in z.items())
        w = (1 + bk["vw", k]["win"]).cumprod() / (1 + bk["vw", k]["group"]).cumprod()
        w = w.loc["2000":]
        log("EM1", f"Europe fifth {k} by year", "2000-2021", f"{t}; worst run behind the group {(w / w.cummax() - 1).min():.0%}", "added")
        print(k, t, "worst relative", round((w / w.cummax() - 1).min(), 2))
        s = x.loc["2010":].std(ddof=1) * 12**0.5 * 100
        e = s / (58 / 12) ** 0.5
        for true in (8.0, 5.0, 3.0):
            p = 1 - norm.cdf(1.645 - true / e)
            print(f"  2022-01 to 2026-10: tracking {s:.1f}, error {e:.1f}; true {true}: expected t {true / e:.1f}, chance of t over 1.65 {p:.0%}")
            log("EM8", f"power, fifth {k}", "58 unread months", f"true advantage {true}: expected t {true / e:.1f}, chance {p:.0%}", "added")


def more():
    """Europe less US, paired; and the last six years without 2020 (the year table shows one very large year)."""
    e, u = sorted_books("europe_"), sorted_books("")
    for k in (2, 3):
        a = e["vw", k]["win"] - e["vw", k]["group"]
        b = (u["vw", k]["win"] - u["vw", k]["group"]).reindex(a.index)
        t = "; ".join(f"{p}-{q} {v[0]:+.1f} (t {v[1]:.1f})" for p, q in [("1990", "2009"), ("2010", "2021")] for v in [boot((a - b).loc[p:q])])
        log("EM4", f"fifth {k}: advantage in Europe less advantage in the US", "to 2021", t, "added")
        print(k, "Europe less US", t)
        for p in ("2010", "2016"):
            x = a.loc[p:]
            v = boot(x[x.index.year != 2020])
            log("EM1", f"Europe fifth {k} without 2020", f"{p}-2021", f"{v[0]:+.1f} (t {v[1]:.1f}, {v[2]:+.1f} to {v[3]:+.1f})", "added")
            print(k, p, "without 2020", [round(z, 1) for z in v[:4]])


def formed_daily():
    """The loss table uses portfolios formed daily. How far do they flatter against the monthly ones? Euro, after cost, month ends."""
    x, usd = sorted_books("europe_"), ecb()["USD"].resample("ME").last().pct_change()
    for k in (2, 3):
        day = (1 + books(k)[0]).resample("ME").prod() - 1
        side = pd.Series([(45 if k == 2 else 20) if y < 2010 else PLAN["costs"]["half_spread"]["central"][k] for y in x["vw", k].index.year], x["vw", k].index)
        m = x["vw", k].copy()
        m.index = m.index.to_period("M").to_timestamp("M").normalize()
        side.index = m.index
        e = (1 + m).div(1 + usd.reindex(m.index), axis=0) - 1
        win = e["win"] - 2 * PLAN["costs"]["turnover"][k] * (side + PLAN["costs"]["fee"]) / 1e4 / 12
        for a in ("2000", "2010"):
            r = {"monthly formed": win.loc[a:], "daily formed": day.loc[a:, "winners"], "group monthly": e["group"].loc[a:] - 0.003 / 12, "group daily": day.loc[a:, "small fund"]}
            t = "; ".join(f"{n} {np.exp(np.log1p(v).mean() * 12) - 1:.1%}, loss {((1 + v).cumprod() / (1 + v).cumprod().cummax() - 1).min():.0%}" for n, v in r.items())
            log("EM6", f"fifth {k}, monthly against daily formation, euro, net, month ends", f"{a}-2021", t, "added")
            print(k, a, t)


if __name__ == "__main__":
    main()
    more()
    formed_daily()
