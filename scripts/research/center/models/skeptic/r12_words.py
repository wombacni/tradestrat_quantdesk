"""Skeptic, models-r12: do the words of section 7 fire when they are true? Invented funding on the
real list of coins (who was traded enough in which quarter), eight drawn quarters.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from r12_groups import EXACT, panel  # noqa: E402

LEVEL = dict(zip("ETH ADA XTZ ATOM NEAR KAVA AVAX DOT KSM".split(),
                 (4, 4, 6, 15, 10, 15, 9, 15, 15), strict=True))
TIMES = 1500


def word(b, s):
    lo, hi = b - 2 * s, b + 2 * s
    if hi < 0:
        return "no word: all below 0"
    if lo > 1:
        return "no word: all above 1"
    if lo <= 1 <= hi and lo > 0.5:
        return "all"
    if lo <= 0 <= hi and hi < 0.5:
        return "nothing"
    if lo > 0 and hi < 1:
        return "a part"
    return "cannot be told"


def design(x, quarters, flag=False):
    x = x[x.quarter.isin(quarters)]
    d = (x.quarter.to_numpy()[:, None] == np.array(quarters)).astype(float)
    r = x.r.to_numpy()
    cols = [r, (r > 0).astype(float)] if flag else [r]
    m = np.c_[np.stack(cols, 1), d]
    return x, m, np.linalg.pinv(m.T @ m)


def fit(x, m, inv, y, coin):
    c = inv @ m.T @ y
    e = y - m @ c
    g = coin.max() + 1
    s = np.zeros((g, m.shape[1]))
    np.add.at(s, coin, m * e[:, None])
    v = inv @ (s.T @ s) @ inv * g / (g - 1)
    return -c[0], np.sqrt(v[0, 0])


def run(x, b, rng, zero_sd=5.5, group=0.0, endo=0.0, err=0.0, flag=False, rows=None):
    got = []
    quarters = sorted(x.quarter.unique())
    for _ in range(TIMES):
        pick = [quarters[i + rng.integers(2)] for i in range(0, 16, 2)]
        z, m, inv = design(x, pick, flag)
        coin = np.unique(z.asset, return_inverse=True)[1]
        pays = z.r.to_numpy() > 0
        g = coin.max() + 1
        p = np.zeros(g, bool)
        p[coin[pays]] = True
        own = rng.standard_normal(g) * np.where(p, 5.5, zero_sd)
        true = z.r.to_numpy() * (1 + endo * own[coin] / 5.5)  # hot coin: fewer locked, higher rate
        seen = np.where(pays, np.maximum(true * (1 + err * rng.standard_normal(g)[coin]), 0), 0)
        y = -b * true + own[coin] + rng.normal(0, 8, len(z))
        y = y + group * rng.standard_normal() * pays
        m = m.copy()
        m[:, 0] = seen
        inv = np.linalg.pinv(m.T @ m)
        got.append(fit(z, m, inv, y, coin))
    return np.array(got)


def line(name, d, b):
    w = [word(*k) for k in d]
    share = {k: w.count(k) / len(w) for k in sorted(set(w))}
    off = float(np.mean(np.abs(d[:, 0] - b) > 2 * d[:, 1]))
    print(f"{name:<46} b={b:.1f}: mean {d[:, 0].mean():5.2f}, scatter {d[:, 0].std():.2f}, error "
          f"said {np.median(d[:, 1]):.2f}, truth outside {off:.2f} |",
          ", ".join(f"{k} {v:.2f}" for k, v in share.items()), flush=True)


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    a = panel()
    a = a[(a.kind == "zero") | a.asset.isin(EXACT)].copy()
    a["r"] = a.asset.map(LEVEL).fillna(0.0)
    a = a[~((a.asset == "ETH") & (a.quarter < "2022Q4"))]  # its rate starts September 2022
    a = a[~((a.asset == "KAVA") & (a.quarter < "2022Q1"))]
    print("words when the error is known and exact (normal draw):")
    for s in (0.10, 0.15, 0.17, 0.20, 0.25):
        for b in (0.0, 0.5, 1.0):
            w = [word(k, s) for k in rng.normal(b, s, 20000)]
            print(f"  error {s:.2f}, truth {b:.1f}:", ", ".join(
                f"{k} {w.count(k) / len(w):.2f}" for k in sorted(set(w))))
    n = a[a.r > 0].groupby("asset").r.first().to_numpy()
    r = np.r_[n, np.zeros(a[a.r == 0].asset.nunique())]
    inside = ((n - n.mean()) ** 2).sum()
    print(f"\nspread of reward that is payers against the rest: "
          f"{1 - inside / ((r - r.mean()) ** 2).sum():.2f}; one point of funding between the "
          f"groups moves b by {n.sum() * (1 - len(n) / len(r)) / ((r - r.mean()) ** 2).sum():.3f}")
    for err in (0.1, 0.2, 0.3):
        v, e2 = ((r - r.mean()) ** 2).sum(), ((err * n) ** 2).sum()
        vi = inside
        print(f"error of {err:.0%} in the rate: b x {v / (v + e2):.3f} with zeros, "
              f"x {vi / (vi + e2):.3f} among payers")
    for b in (0.0, 0.5, 1.0):
        line("as planned, nine payers", run(a, b, rng), b)
        line("coins paying nobody scatter 11, not 5.5", run(a, b, rng, zero_sd=11), b)
        line("payers share a level of their own (sd 5)", run(a, b, rng, group=5), b)
        line("the same, with a yes/no line for payers", run(a, b, rng, group=5, flag=True), b)
        line("hot coin locks less (rate +20% per sd)", run(a, b, rng, endo=0.2), b)
        line("rate wrong by 20%", run(a, b, rng, err=0.2), b)
