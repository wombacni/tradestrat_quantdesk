# ruff: noqa: E501
"""The last build starts later (memory): its codes for January to June 2020 must equal those of the second stage."""
import json

import numpy as np
import pandas as pd
from dlib import OUT, log

t = {}
for s in ("confirm", "final"):
    z = np.load(OUT / f"codes_{s}" / "_rows.npz")
    d = pd.DatetimeIndex(z["days"])[z["di"]]
    m = (d >= "2020-01-02") & (d <= "2020-06-30")
    t[s] = (m, pd.MultiIndex.from_arrays([d[m], z["names"].astype(str)[z["sj"][m]]]))
i = t["final"][1].get_indexer(t["confirm"][1])
bad = {}
for f in json.loads((OUT / "codes_final" / "_book.json").read_text())["features"]:
    a, b = (np.load(OUT / f"codes_{s}" / f"{f['name']}.npy")[t[s][0]] for s in ("confirm", "final"))
    bad[f["name"]] = float((a != b[i]).mean())
fig = f"rows {len(t['confirm'][1])} and {len(t['final'][1])}, missing {(i < 0).sum()}; share of differing codes {bad}"
print(fig)
log([dict(idea="AHEAD", variant="windowed build against the second stage, 2020 H1", period="", kind="check", figure=fig)])
a, b = t["confirm"][1], t["final"][1]
print("only in confirm", a[i < 0].get_level_values(1).value_counts().to_dict(), "only in final", b.difference(a).get_level_values(1).value_counts().to_dict())
