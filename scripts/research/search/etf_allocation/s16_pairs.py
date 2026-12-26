# ruff: noqa: E501
"""Part e: the unchanged growth/value switch (100 days, weekly, lag 1) on other pairs and other countries.

Abroad only the value factor (value minus growth) is daily. The switch's return over half and half is half the
growth-minus-value return with the sign of the trend, so the test is that active return, 5 bp a side on what is moved."""
import numpy as np
import pandas as pd
from lib import (
    DEV_END,
    bill,
    french_market,
    loaders,
    prices,
    rebalance_days,
    report,
    simulate,
    trial,
)
from s11_style2 import LG, LV, share
from s14_sceptic import nw

US = [("IWF", "IWD"), ("IVW", "IVE"), ("VUG", "VTV"), ("IUSG", "IUSV"), ("SPYG", "SPYV"), ("ILCG", "PWV"), ("IWY", "IWX"), ("MGK", "MGV"), ("SCHG", "SCHV"), ("VONG", "VONV"), ("RPG", "RPV"),
      ("IWP", "IWS"), ("IJK", "IJJ"), ("VOT", "VOE"), ("IWO", "IWN"), ("IJT", "IJS"), ("VBK", "VBR"), ("SLYG", "SLYV"), ("RZG", "RZV")]
p = prices(sorted({t for q in US for t in q} | {"EFG", "EFV"}))
r = p.pct_change(fill_method=None)
rf = bill(p.index)


def pair(a, b, ra, rb, f, log=True, st=None):
    s = share(ra, rb).dropna().loc[st:]
    x, _, _ = simulate(pd.DataFrame({"A": s, "B": 1 - s}).where(rebalance_days(s.index, "W")), pd.DataFrame({"A": ra, "B": rb}).loc[s.index], f)
    h = .5 * ra + .5 * rb
    o = report(f"{a}/{b}", x, f, h, quiet=True)
    act = (x - h.reindex(x.index)).rename(f"{a}/{b}")
    if log:
        trial("EA34", f"sceptic pair {a}/{b}" + (f" from {st}" if st else ""), o, "unchanged rule, against half and half")
    return o, act


A = {}
print("US pairs, own start; then the common days from 2004-08")
for a, b in [*US, ("EFG", "EFV")]:
    o, act = pair(a, b, r[a], r[b], rf)
    c = act.loc["2004-08-01":]
    al, t = nw(c.to_numpy(), np.empty((len(c), 0)))
    al0, t0 = nw(act.to_numpy(), np.empty((len(act), 0)))
    A[f"{a}/{b}"] = act
    print(f"  {a}/{b} {o['start'][:7]} {o['ret']:.1%} against {o['b_ret']:.1%}, SR {o['sr']:.2f}/{o['b_sr']:.2f}, active {al0[0]:+.1%} t {t0[0]:.1f}; from 2004-08 {al[0]:+.1%} t {t[0]:.1f}; ahead {o['years_ahead']}")
F = pd.DataFrame(A)
big = F[[f"{a}/{b}" for a, b in US[:11]]]
sm = F[[f"{a}/{b}" for a, b in US[11:]]]
fr = french_market()
_, act = pair("French large G", "V", LG, LV, fr["rf"], st="2000-01-01")
_, act0 = pair("French large G", "V", LG, LV, fr["rf"], log=False)
for nm, z in [("large pairs, mean", big.mean(axis=1)), ("mid and small pairs, mean", sm.mean(axis=1)), ("large pairs from 2004-08", big.loc["2004-08-01":].mean(axis=1)), ("large pairs from 2009-07", big.loc["2009-07-01":].mean(axis=1)), ("French corner from 2000", act), ("French corner from 2004-08", act.loc["2004-08-01":]), ("French corner 2009-07 on", act.loc["2009-07-01":]), ("French corner 1927 to 1962", act0.loc[:"1962"]), ("French corner 1963 to 1999", act0.loc["1963":"1999"])]:
    z = z.dropna()
    c, t = nw(z.to_numpy(), np.empty((len(z), 0)))
    print(f"  {nm:28s} active {c[0]:+.1%} a year, t {t[0]:.1f}")
print("  active by year, IWF/IWD, VUG/VTV, French:", {y: tuple(round(float(v) * 100, 1) for v in g) for y, g in pd.concat([A["IWF/IWD"], A["VUG/VTV"], act], axis=1, sort=True).groupby(lambda d: d.year).sum().loc[2004:].iterrows()})
print("  correlation of the growth minus value return: IWF-IWD with VUG-VTV", round((r.IWF - r.IWD).corr(r.VUG - r.VTV), 2), "with French", round((r.IWF - r.IWD).corr((LG - LV).reindex(r.index)), 2), "; share of days on the same side:", round(float((share(r.IWF, r.IWD).reindex(share(r.VUG, r.VTV).dropna().index) == share(r.VUG, r.VTV).dropna()).loc["2004-08":].mean()), 2))


def factor(nm, v, st=None, log=True):
    """Active return of the switch from a daily value-minus-growth return ``v``."""
    v = v.dropna().loc[:DEV_END]
    z = (1 - v).cumprod()  # growth over value
    s = (z > z.rolling(100).mean()).astype(float).where(z.rolling(100).mean().notna()).dropna()
    s = s.where(rebalance_days(s.index, "W")).ffill().dropna()
    pos = (s - .5).shift(2).dropna()  # decided t, filled t+1, earns from t+2
    act = pos * -v.reindex(pos.index) - 2 * pos.diff().abs().fillna(0) * 5e-4
    act = act.loc[st:]
    c, t = nw(act.to_numpy(), np.empty((len(act), 0)))
    if log:
        trial("EA34", f"sceptic {nm}", dict(start=str(act.index[0].date()), end=str(act.index[-1].date()), alpha=c[0], t=t[0]), "active return of the unchanged switch on a value factor")
    return act.rename(nm), c[0], t[0]


print("value factors, active return of the switch")
w = loaders.french_us_factors("daily", "ff3")["hml"]
R = {}
for nm, s in [("US French HML 1927", w), ("US French HML 1990", w.loc["1990-02":])] + [(f"{g} French", loaders.french_intl_factors(g, "daily", "ff3")["hml"]) for g in ("developed_ex_us", "europe", "japan", "asia_pacific_ex_japan")]:
    act, c, t = factor(nm, s)
    R[nm] = act
    sub = [nw(act.loc[a:z].to_numpy(), np.empty((len(act.loc[a:z]), 0))) for a, z in [("1990", "2000"), ("2001", "2010"), ("2011", "2021")]]
    print(f"  {nm:32s} {act.index[0].date()} {c:+.1%} t {t:.1f} | 1990s, 2000s, 2010s " + " ".join(f"{q[0][0]:+.1%} ({q[1][0]:.1f})" for q in sub))
z = pd.DataFrame(R)[["europe French", "japan French", "asia_pacific_ex_japan French"]].dropna().mean(axis=1)
c, t = nw(z.to_numpy(), np.empty((len(z), 0)))
print(f"  mean of the three regions outside the US {c[0]:+.1%} t {t[0]:.1f}; from 2005 {nw(z.loc['2005':].to_numpy(), np.empty((len(z.loc['2005':]), 0)))}")
j = loaders.load_jkp("all_countries_all_themes_daily_vw_cap", name="value", end=DEV_END)
C = {}
for g, d in j.groupby("location"):
    d = d["ret"]
    if g != "usa" and len(d) > 5000:
        act, c, t = factor(f"JKP value {g}", d.loc["1990":], log=False)
        C[g] = (c, t, act)
t_ = pd.DataFrame({g: v[:2] for g, v in C.items()}, index=["active", "t"]).T
m = pd.concat([v[2] for v in C.values()], axis=1, sort=True).loc["1995":].mean(axis=1)
c, t = nw(m.to_numpy(), np.empty((len(m), 0)))
dev = [g for g in ("gbr", "deu", "fra", "ita", "esp", "nld", "che", "swe", "jpn", "aus", "hkg", "sgp", "can", "bel", "nor", "dnk", "fin", "aut") if g in C]
md = pd.concat([C[g][2] for g in dev], axis=1, sort=True).loc["1995":].mean(axis=1)
cd, td = nw(md.to_numpy(), np.empty((len(md), 0)))
print(f"  JKP: {len(C)} countries, positive {int((t_.active > 0).sum())}, t above 2: {int((t_.t > 2).sum())}, below -2: {int((t_.t < -2).sum())}; equal mix from 1995 {c[0]:+.1%} t {t[0]:.1f}; {len(dev)} developed {cd[0]:+.1%} t {td[0]:.1f}, positive {int((t_.loc[dev].active > 0).sum())}; developed from 2005 {nw(md.loc['2005':].to_numpy(), np.empty((len(md.loc['2005':]), 0)))}")
print("  developed:", t_.loc[dev].round(3).T.to_dict())
trial("EA34", f"sceptic JKP value, {len(C)} countries, equal mix", dict(start="1995-01-01", end=DEV_END, alpha=c[0], t=t[0]), f"{int((t_.active > 0).sum())} of {len(C)} positive")
trial("EA34", f"sceptic JKP value, {len(dev)} developed", dict(start="1995-01-01", end=DEV_END, alpha=cd[0], t=td[0]), "active return of the unchanged switch")
u = loaders.load_jkp("all_countries_all_themes_daily_vw_cap", name="value", location="usa", end=DEV_END)["ret"]
print("  JKP usa 1927, 1990, 2005:", [tuple(round(float(q), 3) for q in factor("JKP value usa", u, st)[1:]) for st in ("1927", "1990", "2005")])
