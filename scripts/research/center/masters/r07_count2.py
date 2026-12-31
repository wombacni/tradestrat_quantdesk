# ruff: noqa: E501
"""masters-r07: can the new markets with a large step be made to decide the claim? Three ways to a smaller error, no return shown.

(1) thin markets let in, (2) every class the same stake, (3) the stakes with the smallest error there is (looks at the whole
sample's co-movement, so an upper bound no plan can reach). Means of each year are out before anything is measured.
"""
import numpy as np
import pandas as pd
from r07_count import DAYS, FIRST, REPEAT, SOURCE, YEARS, books, chance, load, noyear, signal

chg, px, tk, info = load()
info = info[info.step.notna() & ~info.index.isin(["HIGHYIELD"])]
mid = info[info.source & (info.half_spread < 0.06) & (info.still < 0.10)].step.median()
g, sg = books(chg[info.index])
g = g[FIRST:]
yrs = YEARS
pos = pd.DataFrame({m: (lambda x: x[0] / x[1])(signal(chg[m].dropna())) for m in info.index}).reindex(chg.index).ffill(limit=5)[FIRST:]
e = g.apply(noyear).fillna(0)
on = (g.notna().groupby(g.index.year).transform("mean") > 0.5).astype(float)
Ls = [m for m in SOURCE if m in info.index and info.step[m] > mid and info.half_spread[m] < 0.06 and info.still[m] < 0.10]
muL = 1.05 * noyear((e[Ls] * on[Ls].div(on[Ls].sum(axis=1), axis=0)).sum(axis=1)).std() * DAYS**0.5
print(f"source's size carried over: {muL:.2f} a year per market in its own swings; middle step {mid:.4f}")
for nm, hs, st in (("cheap and moving, as counted", 0.06, 0.10), ("the same without the four that repeat a source market", 0.06, 0.10), ("half spread up to a tenth of a day's swing", 0.10, 0.15), ("everything with a price", 9, 0.5)):
    ix = [m for m in info.index if not info.source[m] and info.step[m] > mid and info.half_spread[m] < hs and info.still[m] < st]
    if "repeat" in nm:
        ix = [m for m in ix if m not in REPEAT]
    cls = info.cls[ix].replace({"Sector": "Equity"})
    n1 = on[ix].div(on[ix].sum(axis=1).clip(lower=1), axis=0)
    ncl = on[ix].T.groupby(cls).transform("sum").T
    n2 = on[ix] / ncl.clip(lower=1)
    n2 = n2.div(n2.sum(axis=1).clip(lower=1e-9), axis=0)
    C = e[ix].cov() + np.eye(len(ix)) * 1e-6
    v = np.linalg.solve(C.to_numpy(), np.ones(len(ix))).clip(0)
    n3 = on[ix] * (v / v.sum())
    cost = (pos[ix].diff().abs().sum() / yrs * info.half_spread[ix].astype(float) * chg[ix][FIRST:].std()).astype(float)
    print(f"\n{nm}: {len(ix)} markets, {dict(cls.value_counts())}; cost of trading a year {cost.mean():.2f} (middle {cost.median():.2f}) beside a gain of {muL:.2f}, before the change of contract; days without a move, middle {info.still[ix].median():.0%}")
    print("  ", ", ".join(ix))
    for w, n in (("same stake each", n1), ("same stake each class", n2), ("smallest error in hindsight", n3)):
        x = (n * e[ix]).sum(axis=1)
        err = noyear(x).std() * DAYS**0.5 / yrs**0.5
        size = muL * n.sum(axis=1).mean()
        c = float((n.mean() * cost).sum())
        print(f"   {w:30s} error {err:.2f}  chance {chance(size, err):4.0%}  half {chance(size / 2, err):4.0%}  after costs {chance(size - c, err):4.0%}  half {chance(size / 2 - c, err):4.0%}")
