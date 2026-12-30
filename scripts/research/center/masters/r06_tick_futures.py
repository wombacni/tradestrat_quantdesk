# ruff: noqa: E501
"""masters-r06: swing and chances of trend on large-tick futures, 2010 to 2021. No mean of any book is printed.

Rule of arXiv 2607.01550, eq. 1 and 2, one day later. One contract per underlying (the most liquid line), half spread
under 0.06 of a day's swing. Each year's mean is taken out before a swing is measured.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies"
sc = pd.read_csv(ROOT / "raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument").SpreadCost
ic = pd.read_csv(ROOT / "raw/carver/csvconfig/instrumentconfig.csv").set_index("Instrument")
SKIP = "mini micro -ICE CNH-onshore EURIBOR-ICE HIGHYIELD CRUDE_ICE GAS-LAST GAS-PEN COTTON2 US10U US20 YENEUR GBPEUR EURCHF MSCIEAFA EURO600 SP400 R1000 BBCOMM ETHANOL SOFR FED EURIBOR DOW EU-BANKS".split()
d = pd.read_parquet(ROOT / "clean/carver_multiple.parquet")
d.columns = [c.lower() for c in d.columns]
mk = next(c for c in ("instrument", "market", "symbol") if c in d.columns)
dt = next((c for c in ("date", "datetime", "day") if c in d.columns), None)
if dt is None:
    d = d.reset_index()
    dt = d.columns[0] if d.columns[0] != mk else d.columns[1]
d[dt] = pd.to_datetime(d[dt]).dt.normalize()
d = d[d[dt] <= "2021-12-31"]
STEPS = sorted({m * 10.0**e for e in range(-9, 3) for m in (1, 2, 2.5, 5)} | {2.0**-k for k in range(0, 9)}, reverse=True)


def tick(p):
    p = p.dropna().abs()
    for b in STEPS:
        if b < p.median() / 20 and ((p / b - (p / b).round()).abs() < 1e-3).mean() > 0.9:
            return b
    return np.nan


w = slice("2010", "2021")
chg, px, info = {}, {}, {}
for m, g in d.groupby(mk):
    if m not in sc.index or m not in ic.index or ic.AssetClass[m] in ("Vol", "Sector") or m in SKIP or any(m.endswith(s) for s in ("mini", "micro", "-mini", "SMALL", "LARGE")):
        continue
    g = g.set_index(dt).sort_index()
    g = g[~g.index.duplicated(keep="last")]
    pv = g.shift(1)
    same = g.price_contract == pv.price_contract
    rolled = ~same & (g.price_contract == pv.forward_contract)
    c = g.price - pv.price.where(same, pv.forward.where(rolled))
    if c[w].count() < 2200:
        continue
    t = tick(g.price[w])
    hv = sc[m] / c[w].std()
    if not 0 < hv < 0.06 or not np.isfinite(t):
        continue
    chg[m], px[m] = c, g.price
    info[m] = dict(cls=ic.AssetClass[m], tick=t, half=sc[m], tick_vol=t / c[w].std(), swing=(c / g.price.shift(1))[w].std() * 252**0.5, rolls=rolled[w].sum() / 12)
tab = pd.DataFrame(info).T.infer_objects()
tab["large"] = tab.tick_vol > tab.tick_vol.median()
print("markets", len(tab))
print(tab.groupby(["cls", "large"]).size().unstack(fill_value=0))
print("step over a day's swing, middle of the half:", tab.groupby("large").tick_vol.median().round(4).to_dict())
print("large:", ", ".join(tab[tab.large].sort_values("tick_vol").index))
print("small:", ", ".join(tab[~tab.large].sort_values("tick_vol").index))
chg = pd.DataFrame(chg)
px = pd.DataFrame(px).ffill()
res = {}
for tau in (5, 10, 20, 50):
    p = chg.fillna(0).cumsum()
    s = p.ewm(com=tau).mean() - p.ewm(com=4 * tau).mean()
    s = (s / s.ewm(com=16 * tau).std()).clip(-2, 2)
    sg = chg.abs().ewm(com=80).mean() * 1.25
    pos = (s / sg).shift(1)  # signal through t-1, filled at the close of t
    for nm, sel in (("large", tab.index[tab.large]), ("small", tab.index[~tab.large]), ("large bonds", tab.index[tab.large & (tab.cls == "Bond")]), ("large others", tab.index[tab.large & (tab.cls != "Bond")]), ("all", tab.index)):
        g = (pos[sel].shift(1) * chg[sel])[w]
        b = g.sum(axis=1)
        b = b - b.groupby(b.index.year).transform("mean")
        tr = pos[sel].diff().abs()[w].fillna(0)
        cost = (tr * tab.half[sel].astype(float)).sum(axis=1).sum() / 12 + (2 * pos[sel].abs()[w].mean() * tab.rolls[sel].astype(float) * tab.half[sel].astype(float)).sum()
        notional = (pos[sel].abs() * px[sel].abs())[w].sum(axis=1).mean()
        res[(tau, nm)] = dict(n=len(sel), swing_per_notional=b.std() * 252**0.5 / notional, cost_ratio=cost / (b.std() * 252**0.5))
        if nm in ("large", "small"):
            res[(tau, nm)]["b"] = b
    L, K = res[(tau, "large")].pop("b"), res[(tau, "small")].pop("b")
    print(f"tau {tau}: link of the halves {L.corr(K):.2f}")
R = pd.DataFrame(res).T
print("swing a year when the average money in the market equals the account; cost as a ratio to swing\n", R.round(3).to_string())
