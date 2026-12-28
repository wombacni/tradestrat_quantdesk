# ruff: noqa  (exploratory search code)
"""IS01: the tables of the catalogue entry."""
import numpy as np, pandas as pd
from lib import *

x = pd.read_parquet(SCR / "orb_sel.parquet"); x["third_dv"] = pd.cut(x.dv20 / 1e6, [0, 50, 200, 1e9], labels=["<50M", "50-200M", ">200M"]); x["pr"] = pd.cut(x.rawprev, [5, 20, 60, 1e9], labels=["5-20", "20-60", ">60"])
com = 2 * .0035 / x.rawprev * 1e4; cent = 2 * .01 / x.rawprev * 1e4 + com
F = {"A": ("orb_in_A", "orb_out_A", "orb_kx_A", 0, "PB"), "Am": ("orb_in_A", "out_Am", "kx_Am", 0, "PB"), "Aw": ("orb_in_A", "orb_out_Aw", "orb_kx_Aw", 0, "PB"), "S": ("orb_in_A", "out_S", "kx_Am", 0, "PB"),
     "B": ("orb_in_B", "orb_out_B", "orb_kx_B", 1, "PB"), "B2": ("orb_in_B2", "orb_out_B2", "orb_kx_B2", 2, "PB"), "C": ("orb_in_C", "orb_out_C", "orb_kx_C", 1, "PC")}
def go(v, name, side=None, cost=None, log=True, sub=None, show=True):
    y = x if side is None else x[x.orb_side == side]
    if sub is not None: y = y[sub.reindex(y.index)]
    a, b, k, off, p = F[v]; s = y.orb_side.astype(float)
    kin, kx = np.clip(y.orb_k + off, 5, 385), np.minimum(y[k], 385)
    return report("IS01", name, y, s, y[a], y[b], kin, kx, placebo=None, note=f"random entry on all selected days {np.nanmean(y[p]):.1f} (t {ct(y[p], y.date)[1]:.1f})", cost=None if cost is None else cost.reindex(y.index), log=log, show=show)
if __name__ == "__main__":
    print("entry bar touches the stop", x.touch[x.orb_k < 390].mean().round(3), "of these unclear", (x.amb.sum() / x.touch.sum()).round(2))
    for v, n in (("A", "paper fill, stop from the next bar"), ("Am", "paper fill, stop in the entry bar where the bar shows it"), ("Aw", "paper fill, stop in the entry bar if touched"), ("S", "as Am, stopped at the next bar's open")):
        for c, cn in ((com, "commission"), (cent, "commission and 1 cent a side"), (None, "half-spread")):
            go(v, f"A {n}, {cn}, long+short", cost=c)
    for v in ("Am", "B", "B2", "C"):
        for sd, l in ((1, "long"), (-1, "short")):
            go(v, f"{'A ' if v == 'Am' else ''}{v} {l}, half-spread", side=sd)
    go("B", "B long+short, commission", cost=com)
    print("--- B long by group (cuts of the same look)")
    for c in ("third_dv", "pr", "grp", "earn"):
        for l in pd.Series(x[c].unique()).dropna().sort_values():
            o = go("B", "", side=1, sub=x[c] == l, log=False, show=False)[0]; o2 = go("Am", "", side=1, sub=x[c] == l, log=False, show=False)[0]
            print(c, l, {k: o[k] for k in ("n_year", "gross", "t", "cost", "net")}, "paper fill (Am)", {k: o2[k] for k in ("gross", "cost", "net")})
    days = days_all()
    print("--- the paper's sizing: 1% at risk, at most 20% of equity each")
    for v in ("A", "Am", "Aw", "B"):
        for c, cn in ((com, "commission"), (cent, "commission+1 cent"), (None, "half-spread")):
            a, b, k, off, _ = F[v]; y = x[x[a].notna()]
            cc = c.reindex(y.index) if c is not None else pd.Series(half(y, np.clip(y.orb_k + off, 5, 385)) + half(y, np.minimum(y[k], 385)), y.index)
            r = y.orb_side * (y[b] / y[a] - 1) - cc / 1e4; w = np.minimum(.01 / (.1 * y.atr / y[a]), .2)
            q = (w * r).astype(float).groupby(y.date).sum().reindex(days, fill_value=0); e = (1 + q).cumprod(); al = "/".join(str(round(100 * float(z))) for z in q.groupby(q.index.year).sum())
            f = dict(ann=round(q.mean() * 25200, 1), vol=round(q.std() * 1587, 1), sharpe=round(q.mean() / q.std() * 252**.5, 2), total=round(100 * (e.iloc[-1] - 1)), dd=round(100 * (e / e.cummax() - 1).min(), 1), by_year=al)
            print(v, cn, f); write("IS01", f"paper sizing (gross up to 4), {v}, {cn}", f)
