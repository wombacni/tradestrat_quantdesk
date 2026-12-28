# ruff: noqa: E501
"""Look-ahead test: the codes of the rows two builds share must not depend on where the panel ends.

    python check_ahead.py discover confirm
"""

import json
import sys

import numpy as np
from dlib import OUT, log

a, b = (OUT / f"codes_{k}" for k in sys.argv[1:3])
za, zb = np.load(a / "_rows.npz"), np.load(b / "_rows.npz")
cols = {n: i for i, n in enumerate(zb["names"].astype(str))}
to = np.array([cols[n] for n in za["names"].astype(str)])
ka, kb = za["di"].astype(np.int64) * 10000 + to[za["sj"]], zb["di"].astype(np.int64) * 10000 + zb["sj"]
n = int((zb["di"] <= za["di"].max()).sum())
ib = np.searchsorted(kb, np.sort(ka))
order = np.argsort(ka)
same_rows = n == len(ka) and np.array_equal(kb[:n], np.sort(ka))
print("rows", len(ka), n, "same rows", same_rows, "same thirds", (za["third"][order] == zb["third"][:n]).mean() if same_rows else None)
bad = []
for f in json.loads((a / "_book.json").read_text())["features"]:
    x, y = np.load(a / f"{f['name']}.npy")[order], np.load(b / f"{f['name']}.npy")[ib]
    d = np.abs(np.where(x == 255, -500, x.astype(int)) - np.where(y == 255, -500, y.astype(int)))
    if (d > 0).any():
        bad.append((f["name"], round(float((d > 0).mean()), 6), int(d.max())))
print(len(bad), "features with any difference", sorted(bad, key=lambda z: -z[1])[:30])
log([dict(idea="AHEAD", variant=f"codes of {sys.argv[1]} against {sys.argv[2]}", period="", kind="check", figure=f"{len(bad)} features differ anywhere; largest share {max([q[1] for q in bad], default=0):.4%}")])
