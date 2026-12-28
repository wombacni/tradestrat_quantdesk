# ruff: noqa: E501
"""Is merely HAVING a value of a feature a signal? Mean net return of all rows with a value, by feature (DISCOVER only).
A family whose covered stocks beat their list may have been collected with hindsight."""

import numpy as np
import pandas as pd
from dlib import DISCOVER, Judge, log
from work import stage

p, folder, feats = stage("discover")
j = Judge(p, DISCOVER)
seen, rows = {}, []
for f in feats:
    m = np.load(folder / f"{f['name']}.npy") != 255
    key = m.tobytes().__hash__()
    if m.mean() > 0.995:
        continue
    if key not in seen:
        # only days on which the feature exists for part of the stocks
        seen[key] = j.stat(j.cohorts(m, 21)[0])
    s = seen[key]
    rows.append(dict(name=f["name"], family=f["family"], filled=m.mean(), mean=s["mean"], t=s["t"], months=s["months"]))
d = pd.DataFrame(rows)
print(len(d), "features with gaps,", len(seen), "different patterns")
print(d.sort_values("t", ascending=False).round(2).head(60).to_string(index=False))
print(d.sort_values("t").round(2).head(12).to_string(index=False))
print(d.groupby("family")[["mean", "t"]].agg(["median", "max"]).round(1))
log([dict(idea="COVER", variant=f"having a value at all, {len(seen)} patterns of gaps, 21 sessions", period="2016-04 to 2018-12", kind="check", figure="; ".join(f"{k}: median {g['mean'].median():+.1f} bp (t {g['t'].median():.1f})" for k, g in d.groupby("family")))])
