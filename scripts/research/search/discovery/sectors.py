# ruff: noqa: E501
"""Description, not a selection: the same top tenths against the mean of their own list AND sector.   python sectors.py [final]"""

import sys

import numpy as np
import pandas as pd
from confirm import code_of
from dlib import CONFIRM, DISCOVER, FINAL, LEVELS, OUT, TOP, Judge, log
from work import stage

last = len(sys.argv) > 1
assert not last or (OUT / "final.pkl").exists()
p, folder, _ = stage("final" if last else "confirm")
rows = pd.read_pickle(OUT / "confirm_books.pkl").drop_duplicates("name").to_dict("records")
g = p.g_list * 16 + p.sec[p.di, p.sj] + 1
for per, span in ([("FINAL", FINAL)] if last else [("DISCOVER", DISCOVER), ("CONFIRM", CONFIRM)]):
    j = Judge(p, span)
    raw, _ = j.f[21]
    y = raw - p.group_mean(np.where(j.use[21], raw, np.nan), g)
    for r in rows:
        c = code_of(p, folder, r, "x")
        m = (c >= TOP) & (c < LEVELS)
        a, b = j.stat(j.cohorts(m, 21)[0]), j.stat(j.cohorts(m, 21, y)[0])
        fig = f"against the list {a['mean']:+.1f} bp (t {a['t']:.2f}), against list and sector {b['mean']:+.1f} (t {b['t']:.2f})"
        print(per, r["name"], fig)
        log([dict(idea="C4", variant=f"{r['name']}, sector check", period=per, kind="check", figure=fig)])
