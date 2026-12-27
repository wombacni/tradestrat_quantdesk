# ruff: noqa: E501
"""Second pass, checks added after the tables (marked so in trials.csv): the published advantage at the size mix of the SW14 c names,
pooled size gradient, smallest fifth at the turnover of its neighbour, own group against the published size fifths, filter code
against pf_stagger, and what the locked years could show (arithmetic on errors measured to 2021, no locked data)."""

import pandas as pd
from lib import log
from p2_bridge import fr
from p2_losses import cagr, dd, exposure
from p2_published import boot, load

MIX = {1: 0.16, 2: 0.48, 3: 0.29, 4: 0.07}      # p2_bridge.py, share of SW14 c names by published fifth

t, mkt, rf, n = load("us")
for h in ("vw", "ew"):
    a = {k: t[h, k]["win"] - t[h, k]["group"] for k in range(1, 6)}
    mix = sum(MIX[k] * a[k] for k in MIX).dropna()
    out = []
    for p, q in (("1963", "1993"), ("1994", "2009"), ("2010", "2016"), ("2010", "2021"), ("2017", "2021"), ("1994", "2021")):
        m, tt, lo, hi, se = boot(mix.loc[p:q])
        out.append(f"{p}-{q} {m:+.1f} (t {tt:.1f}, {lo:+.1f} to {hi:+.1f})")
    log("P2 check", f"us, {h}: published winners less own group at the size mix of the SW14 c names, gross, points a year", "1963 to 2021", "; ".join(out), "check, added")
    out = []
    for k in (1, 2):
        for p, q in (("1927", "2021"), ("1963", "2021"), ("1994", "2021")):
            m, tt, lo, hi, _ = boot((a[k] - a[5]).dropna().loc[p:q])
            out.append(f"fifth {k} less 5, {p}-{q} {m:+.1f} (t {tt:.1f})")
    log("P2 check", f"us, {h}: is the advantage larger in small companies, pooled", "1927 to 2021", "; ".join(out), "check, added")
    out = [f"{p}-{q} {a[1].loc[p:q].mean() * 1200 - 2 * 4.0 * c / 100:+.1f}" for p, q, c in (("1963", "1993", 250), ("1994", "2009", 120), ("2010", "2021", 60))]
    log("P2 check", f"us, {h}: smallest fifth net at a turnover of 4.0 instead of 6.1", "1963 to 2021", "; ".join(out), "check, added")
s = fr("portfolios_formed_on_me__vw_returns_monthly")
c = [x for x in s.columns if "20" in x or "Qnt" in x]
print(c)
for k, name in ((1, "Lo 20"), (2, "Qnt 2"), (5, "Hi 20")):
    if name in s:
        z = pd.concat([t["vw", k]["group"], s[name]], axis=1).loc["1963":].dropna()
        print("own group against published size fifth", k, "correlation", round(z.corr().iloc[0, 1], 4), "points a year", round((z.iloc[:, 0] - z.iloc[:, 1]).mean() * 1200, 2))
f = fr("f-f_research_data_factors_daily__factors_daily")
w = fr("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1928-11-01":]
e = exposure(f["Mkt-RF"] + f["RF"]).reindex(w.index).fillna(1.0)
r = e * w + (1 - e) * f["RF"].reindex(w.index) - e.diff().abs().fillna(0) * 1e-3
print(f"pf_stagger S1 on the top tenth again: {cagr(r):.1%}, {dd(r):.0%} (area portfolio: 14.5%, -62%)")
for what, te, nets in (("SW14 c, 95 names", 0.106, (1.0, 1.7, 2.3)), ("published fifth 2", 0.072, (1.3, 2.9))):
    for net in nets:
        print(f"{what}: tracking {te:.1%}, {net} points a year, 60 months: expected t {net / 100 / te * 5 ** 0.5:.2f}; years for 80% power {(2.8 * te * 100 / net) ** 2:.0f}")
