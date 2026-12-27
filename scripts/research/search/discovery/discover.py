# ruff: noqa: E501
"""Stage 1, DISCOVER only: single features, pairs, models on the true outcomes. Needs the passed noise gate (OUT/noise_ok).

    python discover.py singles | models | pairs
"""

import itertools
import json
import sys

import numpy as np
import pandas as pd
from dlib import DISCOVER, HORIZONS, LEVELS, OUT, TOP, Judge, bh, log
from plan import FIRST_MONTH, LEADS, MODEL_P, PAIRS, RATE
from work import matrix, model_scores, month_list, pair_code, singles, slim, stage

assert (OUT / "noise_ok").exists(), "noise gate first"
p, folder, feats = stage("discover")
j = Judge(p, DISCOVER)
true = {h: None for h in HORIZONS}
PERIOD = "2016-04 to 2018-12"


def show(d):
    return d.drop(columns=[c for c in ("by", "set") if c in d]).round({"mean": 1, "t": 2, "p": 5, "names": 0}).to_string(index=False)


if sys.argv[1] == "singles":
    d = singles(j, folder, feats, {"true": true})
    d["passed"] = bh(d["p"], RATE)
    d.to_pickle(OUT / "discover_singles.pkl")
    d.drop(columns=["by", "set"]).round({"mean": 2, "t": 3, "p": 6, "names": 1}).to_csv("discover_singles.csv", index=False)
    log([dict(idea="D1", variant=f"{r.feature}, {r.end} tenth, {r.h} sessions", period=PERIOD, kind="screen", figure=f"{r.mean:+.1f} bp net of list before cost (t {r.t:.2f}, p {r.p:.4f}, {r.months} months)") for r in d.itertuples() if len(sys.argv) < 3 or r.family == sys.argv[2]])      # a rerun logs only the family that changed
    q = d.dropna(subset=["p"])
    print("rules", len(q), "passed", int(d["passed"].sum()), "features", d[d["passed"]]["feature"].nunique(), "; p<0.05", round((q["p"] < 0.05).mean(), 4), "p<0.01", round((q["p"] < 0.01).mean(), 4), "p<0.001", round((q["p"] < 0.001).mean(), 4))
    print(show(d.sort_values("p").head(60)))
    print(d.groupby(["family", "h"])["p"].apply(lambda x: (x < 0.05).mean()).unstack().round(3))
elif sys.argv[1] == "models":
    y = {h: j.f[h][1] for h in HORIZONS}
    slim(p)
    s = model_scores(p, matrix(folder, feats), y, month_list(FIRST_MONTH, "2018-12"))
    rows = []
    for (m, h), v in s.items():
        c = p.code(v.astype(float))
        np.save(OUT / f"score_discover_{m}_{h}.npy", v)
        r = j.stat(j.cohorts((c >= TOP) & (c < LEVELS), h)[0])
        b = j.stat(j.cohorts(c < 25, h)[0])
        rows.append(dict(model=m, h=h, passed=bool(r["p"] < MODEL_P), bottom=b["mean"], bottom_t=b["t"], **r))
        log([dict(idea="D3", variant=f"{m}, {h} sessions, top tenth", period="2017-01 to 2018-12", kind="screen", figure=f"{r['mean']:+.1f} bp net of list before cost (t {r['t']:.2f}, p {r['p']:.4f}, {r['months']} months); bottom tenth {b['mean']:+.1f} (t {b['t']:.2f})")])
    d = pd.DataFrame(rows)
    d.to_pickle(OUT / "discover_models.pkl")
    print(show(d))
else:
    d = pd.read_pickle(OUT / "discover_singles.pkl")
    best = d[d["passed"]].sort_values("p").drop_duplicates("feature").head(8)
    cand = [("fixed", n, a, b) for n, a, b in PAIRS]
    cand += [("found", f"{a.feature} {a.end} + {b.feature} {b.end}", (a.feature, a.end), (b.feature, b.end)) for a, b in itertools.combinations(best.itertuples(), 2)]
    rows = []
    key = d.set_index(["feature", "end", "h"])["mean"]
    word = {"high": "top", "low": "bottom", "top": "top", "bottom": "bottom"}
    for kind, n, a, b in cand:
        c = pair_code(p, folder, a, b)
        for h in HORIZONS:
            r = j.stat(j.cohorts((c >= TOP) & (c < LEVELS), h)[0])
            pa, pb = key[a[0], word[a[1]], h], key[b[0], word[b[1]], h]
            rows.append(dict(kind=kind, pair=n, a=json.dumps(a), b=json.dumps(b), h=h, part_a=pa, part_b=pb, **r))
            log([dict(idea="D2", variant=f"{kind}: {n}, {h} sessions", period=PERIOD, kind="screen", figure=f"{r['mean']:+.1f} bp (t {r['t']:.2f}, p {r['p']:.4f}); parts {pa:+.1f}, {pb:+.1f}")])
    d = pd.DataFrame(rows)
    d["bh"] = bh(d["p"], RATE)
    d["passed"] = d["bh"] & (d["mean"] > d[["part_a", "part_b"]].max(axis=1))
    d.to_pickle(OUT / "discover_pairs.pkl")
    d.drop(columns=["by"]).round({"mean": 2, "t": 3, "p": 6, "part_a": 2, "part_b": 2}).to_csv("discover_pairs.csv", index=False)
    print(len(d), "pair rules,", int(d["bh"].sum()), "under the line,", int(d["passed"].sum()), "go on")
    print(show(d.drop(columns=["a", "b"]).sort_values("p").head(25)))
assert LEADS == 20
