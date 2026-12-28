# ruff: noqa: E501
"""Skeptic, plan cr_fall_goes_on: how often do the conditions of step 1 and of the read hold when a known effect is added to the CENTRED cases of fall_plan.py?
Falls (one coin, all its settings together) are drawn whole within their year; a drawn fall keeps its date. For the read, falls of 2024 are drawn at 1.47 and 1.86 times
their number (the plan's estimate of cases in 2025 and 2026). Made-up effects only; the rule's own mean was taken out and is never printed."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

C = pd.read_pickle(Path(os.environ["TMPDIR"]) / "fall_cases_centred.pkl")
START = pd.Timestamp("2022-01-01")
C["d"] = (C.t - START).dt.days
C["y"] = C.t.dt.year
hold = C.pnl.map(len).to_numpy()
for _, w in C.groupby(["si", "y"]).groups.items():                                          # centred within each year too: the first version was not, and its
    M = np.vstack(C.pnl[w])                                                                 # trial run let 2024 be seen against the three-year mean (see the note)
    M = (M - M.mean(axis=0)) * (len(M) / max(len(M) - 1, 1)) ** .5
    for k, v in zip(w, M, strict=True):
        C.at[k, "pnl"] = v
assert abs(np.mean([v.sum() for v in C.pnl[C.y == 2024]])) < 1e-9
rng = np.random.default_rng(7)
groups = {f: g.index.to_numpy() for f, g in C.groupby("fall")}
year = {f: int(C.y[g[0]]) for f, g in groups.items()}
five = {f: bool(C.five[g[0]]) for f, g in groups.items()}
pos = {k: i for i, k in enumerate(C.index)}
pn = [np.asarray(x) for x in C.pnl]
day, sett = C.d.to_numpy(), C.si.to_numpy()
at = {f: [pos[k] for k in g] for f, g in groups.items()}
first = {f: int(day[v[0]]) for f, v in at.items()}


def nw(x, lags=14):
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return x.mean() / (max(s, 1e-18) ** .5 / len(x))


def book(draw, eff, D, shift=None):
    """daily money by setting; and by drawn fall."""
    G, F, one = np.zeros((D, 18)), np.zeros((len(draw), D), dtype=np.float32), []
    for a, f in enumerate(draw):
        mv = 0 if shift is None else shift[a]
        for i in at[f]:
            v = .1 * (pn[i] + eff / hold[i])
            d = day[i] + mv
            e = min(d + len(v), D)
            if d < 0 or d >= D:
                continue
            G[d:e, sett[i]] += v[: e - d]
            F[a, d:e] += v[: e - d] / 18
            one.append(v.sum() / 18)
    return G, F, np.array(one)


def step1(eff, n=1500):
    D = 1096
    names = {y: [f for f in groups if year[f] == y] for y in (2022, 2023, 2024)}
    H = []
    for _ in range(n):
        draw = [f for y in names for f in rng.choice(names[y], len(names[y]))]
        jit = rng.integers(-90, 91, len(draw))
        lo = np.array([{2022: 0, 2023: 365, 2024: 730}[year[f]] for f in draw])
        base = np.array([first[f] for f in draw])
        jit = np.clip(base + jit, lo, lo + 355) - base                                   # falls of a year move within it, so that they do not all stay stacked
        G, F, one = book(draw, eff, D, jit)
        b = G.mean(axis=1)
        eq = b.cumsum()
        byf = F.sum(axis=1)
        H.append([nw(b) > 1.645, (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min() >= -.25, byf[[not five[f] for f in draw]].sum() > 0,
                  b.sum() - np.sort(one)[-3:].sum() > 0, b.sum() - np.sort(byf)[-3:].sum() > 0, b[730:].sum() > 0, (G.sum(axis=0) > 0).sum() >= 12, b.sum() > 0])
    H = np.array(H)
    k = ["interval above zero", "largest loss", "without the five", "without three best cases (one setting each)", "without three best falls (all settings)", "2024", "12 of 18", "money above zero"]
    print(f"effect a case {eff:.1%}:", {a: round(float(v), 2) for a, v in zip(k, H.mean(axis=0), strict=True)}, "| all (cases counted by setting)", round(float(H[:, [0, 1, 2, 3, 5, 6]].all(axis=1).mean()), 2), "| all (whole falls)", round(float(H[:, [0, 1, 2, 4, 5, 6]].all(axis=1).mean()), 2),
          "| all but the interval", round(float(H[:, [1, 2, 4, 5, 6, 7]].all(axis=1).mean()), 2), flush=True)
    print("      fails alone:", {k[j]: round(float((~H[:, j] & np.delete(H[:, [0, 1, 2, 4, 5, 6]], [0, 1, 2, 4, 5, 6].index(j), axis=1).all(axis=1)).mean()), 2) for j in (0, 1, 2, 4, 5, 6)})


def read(eff, n=1500):
    D = 723
    pool = [f for f in groups if year[f] == 2024]
    H, S = [], []
    for _ in range(n):
        draw = list(rng.choice(pool, int(round(1.47 * len(pool))))) + list(rng.choice(pool, int(round(1.86 * len(pool)))))
        n1 = int(round(1.47 * len(pool)))
        base = np.array([first[f] for f in draw])
        where = np.r_[rng.integers(0, 360, n1), rng.integers(365, 716, len(draw) - n1)]
        G, F, one = book(draw, eff, D, where - base)
        b = G.mean(axis=1)
        eq = b.cumsum()
        byf = F.sum(axis=1)
        fort = np.add.reduceat(b, np.arange(0, D, 14))
        t = nw(b)
        S.append((b.mean() * 365, b.std() * 365**.5))
        H.append([t > 1.645, b.sum() > .0, b.sum() - np.sort(byf)[-3:].sum() > 0, b.sum() - fort.max() > 0, (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min() >= -.35])
    H, S = np.array(H), np.array(S)
    print(f"read, effect {eff:.1%}: gain a year {S[:, 0].mean():.1%}, spread of it {S[:, 0].std():.1%}, deviation a year {S[:, 1].mean():.1%} | p at most 0.05 {H[:, 0].mean():.2f}, above zero {H[:, 1].mean():.2f}, without three best falls {H[:, 2].mean():.2f}, without best fortnight {H[:, 3].mean():.2f}, loss within 35% {H[:, 4].mean():.2f} | SHOWN {H.all(axis=1).mean():.2f}")


for e in (0, .009, .018, .027, .045):
    step1(e)
for e in (0, .009, .018, .027, .045):
    read(e)
