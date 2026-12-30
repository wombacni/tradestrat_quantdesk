# ruff: noqa: E501
"""Round cross_asset-r04, preferred shares, the form that buys only a stretched gap. (1) How far one issuer's preferreds
swing against all others, 2015 to 2018 (swing only). (2) Made-up market: gain a case over the sisters, days held, cases at
a time. No outcome of a real case is computed.

    python r04_stretched.py <scratch folder>
"""
from __future__ import annotations

import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from r04_chances import market
from r04_neutral import SHAPES
from r04_preferreds import DESIGN, load


def main(out: Path) -> None:
    t, by = load(out)
    t = t[t.kind == "pfd"]
    m = {}
    for c, g in t.groupby("cik"):
        r = {}
        for n in g.ticker:
            if n in by:
                v = by[n][by[n].index <= DESIGN]
                ok = ((v.close * v.volume).rolling(63, min_periods=21).median() >= 1e5) & v.closeunadj.between(10, 35)
                r[n] = np.log(v.closeadj).diff().clip(-.3, .3).where(ok)
        x = pd.concat(r, axis=1, sort=True) if len(r) >= 2 else None
        if x is not None:
            m[c] = x.mean(axis=1).where(x.notna().sum(axis=1) >= 2)["2015-01-01":]
    z = pd.concat(m, axis=1, sort=True)
    own = z.sub(z.mean(axis=1), axis=0)
    wk = own.groupby(own.index.to_period("W")).sum(min_count=3)
    sd = (wk.std() * sqrt(52) * 100)[wk.count() > 50]
    print("one issuer's preferreds against all others, swing % a year, quartiles over", len(sd), "issuers:", sd.quantile([.25, .5, .75, .9]).round(1).tolist())
    s1 = float(np.sqrt((sd ** 2).mean()))
    print(f"ten issuers at a time: {sd.median() / sqrt(10):.1f} (middle) to {s1 / sqrt(10):.1f}% a year (mean square)")

    rng = np.random.default_rng(6)
    issuers = [2] * 32 + [3] * 14 + [4] * 8 + [6] * 6
    print("\nmade-up market: a series `need` % under the others against its own mean of 126 days is bought a day later, sold at a third of the gap or after 40 sessions")
    for name, f in SHAPES.items():
        for half in (False, True):
            mk = market(f, issuers, 16, rng, half)
            for need in (1.5, 2.5):
                gain, days, n_days = [], [], 0
                for true, noise in mk:
                    seen = true + noise
                    seen = seen - seen.mean(1, keepdims=True)
                    rel = true - true.mean(1, keepdims=True)
                    k = np.cumsum(np.vstack([np.zeros(seen.shape[1]), seen]), 0)
                    dev = np.full(seen.shape, np.nan)
                    dev[126:] = seen[126:] - (k[127:] - k[1:len(seen) - 125]) / 126
                    n_days += len(seen) - 170
                    for j in range(seen.shape[1]):
                        i = 127
                        while i < len(seen) - 43:
                            if dev[i, j] < -need:
                                e = i + 1
                                u = next((q for q in range(e + 1, e + 41) if dev[q - 1, j] > -need / 3), e + 40)
                                gain.append(rel[u, j] - rel[e, j])
                                days.append(u - e)
                                i = u
                            i += 1
                g, d = np.array(gain), np.array(days)
                at = d.sum() / n_days * 60 if n_days else 0
                year = 252 / d.mean()
                print(f"{name:26s} {'half' if half else 'full'} need {need}: gain a case {g.mean():.2f}% (swing {g.std():.2f}), held {d.mean():.0f} sessions, cases a year {len(g) / (n_days / 60 / 252):.0f}, open at a time {at:.0f}; a stake kept busy, % a year after 0.4 a round trip {(g.mean() - .4) * year:+.1f}, after 0.6 {(g.mean() - .6) * year:+.1f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
