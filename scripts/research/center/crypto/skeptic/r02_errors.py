# ruff: noqa: E501
"""Skeptic, crypto-r02: error and chance to pass for cr_new_perp_short, on the lead's centred cases (centred again here in every subgroup).

Usage: r02_errors.py <centred.pkl>. Prints scatter, errors and chances for effects that are ADDED; no mean, sign or share of a real outcome.
"""
import pickle
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as student

rng = np.random.default_rng(20261230)
DRAWS, COST = 4000, 0.0033
N = pickle.load(open(sys.argv[1], "rb"))["new"].sort_values("t").reset_index(drop=True)


def centre(d: pd.DataFrame, cols=("hedged", "less_placebo", "placebo")) -> pd.DataFrame:
    d = d.copy()
    for c in cols:
        d[c] = d[c] - d.groupby([d.y, d.kind])[c].transform("mean")
    return d


def block(d: pd.DataFrame, how: str) -> np.ndarray:
    day = (d.t - pd.Timestamp("2020-12-28")).dt.days.to_numpy()          # a Monday
    if how == "month":
        return d.t.dt.year.to_numpy() * 12 + d.t.dt.month.to_numpy()
    k, s = {"week": (7, 0), "two weeks": (14, 0), "two weeks, other phase": (14, 7), "four weeks": (28, 0)}[how]
    return (day + s) // k


def error(x: np.ndarray, g: np.ndarray) -> float:
    z = pd.Series(x).groupby(g).sum()
    return float(np.sqrt((z ** 2).sum() * len(z) / (len(z) - 1)) / len(x))


def overlap(d: pd.DataFrame, col: str) -> float:
    """Error with every pair of cases whose weeks overlap, weighted by the share of days in common."""
    x, day = d[col].to_numpy(), (d.t - d.t.min()).dt.days.to_numpy()
    w = np.clip(1 - np.abs(day[:, None] - day[None, :]) / 7, 0, None)
    return float(np.sqrt(max(x @ w @ x, 0)) / len(x))


parts = {"all": N, "2023 and 2024": N[N.y >= 2023], "new coins": N[N.kind == "new"], "new coins 2023 and 2024": N[(N.kind == "new") & (N.y >= 2023)]}
for nm, d in parts.items():
    d = centre(d)
    e = {h: error(d.hedged.to_numpy(), block(d, h)) for h in ("week", "two weeks", "two weeks, other phase", "four weeks", "month")}
    print(f"{nm:26s} n {len(d):3d} deviation {d.hedged.std():.1%} | alone {d.hedged.std() / len(d) ** .5:.2%} | " + ", ".join(f"{k} {v:.2%}" for k, v in e.items()) + f" | overlapping pairs {overlap(d, 'hedged'):.2%}")
d = centre(N)
print("deviation by year", d.groupby("y").hedged.std().map("{:.0%}".format).to_dict())
x = d.hedged.abs().to_numpy()
print(f"share of the squared scatter from the five and the twenty farthest cases: {np.sort(x ** 2)[-5:].sum() / (x ** 2).sum():.0%}, {np.sort(x ** 2)[-20:].sum() / (x ** 2).sum():.0%}")


def pieces(d: pd.DataFrame, how: str) -> list:
    return [(z[["hedged", "less_placebo"]].to_numpy(), z.wk.to_numpy()) for _, z in d.assign(wk=block(d, "week")).groupby(block(d, how))]


def draw(p: list, n: int):
    out, g, size, k = [], [], 0, 0
    while size < n:
        x, w = p[rng.integers(len(p))]
        out.append(x)
        g.append(np.unique(w, return_inverse=True)[1] + k)
        k = g[-1].max() + 1
        size += len(x)
    return np.concatenate(out), np.concatenate(g)


def shown(x: np.ndarray, g: np.ndarray) -> bool:
    n = g.max() + 1
    e = np.sqrt((np.bincount(g, weights=x - x.mean()) ** 2).sum() * n / (n - 1)) / len(x)
    return x.mean() / e >= student.ppf(.95, n - 1)


print("\nChance that the read says SHOWN (t with G-1, factor G/(G-1)); cases drawn in whole weeks or whole months, error always by week")
for nm, how in (("2023 and 2024", "week"), ("2023 and 2024", "month"), ("new coins 2023 and 2024", "week"), ("new coins 2023 and 2024", "month"), ("all", "month")):
    p = pieces(centre(parts[nm]), how)
    for n in (265, 210):
        for f in (1.0, 1.25):
            r = []
            for gross in (.039, .033, .0195, .0165, COST):
                r.append(np.mean([shown(f * x[:, 0] + gross - COST, g) for x, g in (draw(p, n) for _ in range(1500))]))
            print(f"  {nm:24s} by {how:5s} n {n} scatter x{f:<4}: gross 3.9, 3.3, 1.95, 1.65, costs only: " + "  ".join(f"{100 * v:3.0f}" for v in r))

print("\nStep 1 if the same coins four weeks later have a part of the effect as well (scatter of all cases, whole weeks)")
p = pieces(centre(N), "week")
late = pieces(centre(parts["2023 and 2024"]), "week")
for gross in (.039, .0195):
    for part in (0, .5, 1):
        k = np.zeros(3)
        for _ in range(DRAWS):
            x, _g = draw(p, 288)
            ok = (x[:, 0].mean() + gross - COST > 0) and (np.nanmean(x[:, 1]) + gross * (1 - part) > 0)
            y, g = draw(late, 265)
            s = shown(y[:, 0] + gross - COST, g)
            k += [ok, s, ok and s]
        print(f"  gross {gross:.2%}, of it on days 30 to 37 {part:.0%}: step 1 {100 * k[0] / DRAWS:.0f}, both {100 * k[2] / DRAWS:.0f}")

print("\nThe name of a SHOWN: the effect is wholly one of young coins (lead over the same coins later truly zero)")
for gross in (.039, .06):
    a = b_ = 0
    for _ in range(DRAWS):
        y, g = draw(late, 265)
        if shown(y[:, 0] + gross - COST, g):
            a += 1
            b_ += np.nanmean(y[:, 1]) > 0
    print(f"  gross {gross:.1%}: among the SHOWN the lead is above zero all the same in {100 * b_ / a:.0f} of 100")

print("\nOne crash week with no effect elsewhere (net zero): eight cases of one week get so much on top")
for add in (0, .2, .4, .6):
    r = []
    for _ in range(DRAWS):
        y, g = draw(late, 257)
        z = y[:8, 0] * 0 + rng.choice(y[:, 0], 8) + add
        r.append(shown(np.r_[y[:, 0], z], np.r_[g, np.full(8, g.max() + 1)]))
    print(f"  +{add:.0%}: SHOWN in {100 * np.mean(r):.0f} of 100")
