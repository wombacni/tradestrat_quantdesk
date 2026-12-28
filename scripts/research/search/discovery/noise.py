# ruff: noqa: E501
"""Noise check at real size: the whole search on shuffled outcomes. Prints no figure of the true outcomes.

    python noise.py singles | models_A | models_B
"""

import sys

import numpy as np
import pandas as pd
from dlib import DISCOVER, HORIZONS, LEVELS, OUT, TOP, Judge, bh, log
from plan import FIRST_MONTH, RATE
from work import matrix, model_scores, month_list, shuffled_a, shuffled_b, singles, slim, stage

p, folder, feats = stage("discover")
j = Judge(p, DISCOVER)
what = sys.argv[1]
if what == "singles":
    ys = {}
    for r in range(10):
        ys[f"A{r}"], ys[f"B{r}"] = shuffled_a(p, j, np.random.default_rng(100 + r)), shuffled_b(p, j, np.random.default_rng(200 + r))
        for k in (f"A{r}", f"B{r}"):
            ys[k] = {h: v.astype(np.float32) for h, v in ys[k].items()}
    d = singles(j, folder, feats, ys, "noise")
    d.drop(columns="by").to_parquet(OUT / "noise_singles.parquet")
    d["kind"] = d["set"].str[0]
    rows = []
    for s, g in d.groupby("set"):
        q = g.dropna(subset=["p"])
        rows.append(dict(set=s, tests=len(q), u05=(q["p"] < 0.05).mean(), u01=(q["p"] < 0.01).mean(), u001=(q["p"] < 0.001).mean(), found=int(bh(q["p"], RATE).sum()), best_t=q["t"].max(), mean=q["mean"].abs().mean()))
    s = pd.DataFrame(rows)
    print(s.round(4).to_string())
    print(d.groupby(["kind", "h"])["p"].apply(lambda x: (x < 0.05).mean()).round(4))
    for k, g in s.groupby(s["set"].str[0]):
        log([dict(idea="NOISE", variant=f"single features, shuffle {k}, 10 runs", period="2016-04 to 2018-12", kind="noise check",
                  figure=f"{g['tests'].iloc[0]} rules a run; p<0.05 {g['u05'].mean():.1%}, p<0.01 {g['u01'].mean():.2%}; runs with a BH find {(g['found'] > 0).sum()} of 10; best t {g['best_t'].median():.1f} (median), {g['best_t'].max():.1f} (max)")])
else:
    kind = what[-1]
    y = (shuffled_a if kind == "A" else shuffled_b)(p, j, np.random.default_rng(300))
    slim(p)
    x = matrix(folder, feats)
    s = model_scores(p, x, y, month_list(FIRST_MONTH, "2018-12"))
    for (m, h), v in s.items():
        c = p.code(v.astype(float))
        r = j.stat(j.cohorts((c >= TOP) & (c < LEVELS), h, y[h])[0])
        print(m, h, {k: (round(z, 3) if k != "by" else None) for k, z in r.items()})
        log([dict(idea="NOISE", variant=f"model {m}, {h} sessions, shuffle {kind}", period="2017-01 to 2018-12", kind="noise check", figure=f"top tenth {r['mean']:+.1f} bp (t {r['t']:.2f}, {r['months']} months)")])
assert HORIZONS == (5, 21)
