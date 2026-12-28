# ruff: noqa: E501, B007, B023
"""Skeptic, plan cr_fall_goes_on: beta of the pair while held, from centred daily moves of fall_plan.py (2022 to 2024). Slopes only, no mean printed."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

C = pd.read_pickle(Path(os.environ["TMPDIR"]) / "fall_cases_centred.pkl")
for nm, g in (("all", C), ("without the five collapses", C[~C.five])):
    x, h, m = (np.concatenate(g[k].tolist()) for k in ("sx", "sh", "m"))
    k = np.isfinite(x) & np.isfinite(h) & np.isfinite(m)
    x, h, m = x[k], h[k], m[k]
    for cap in (9, .3):
        a, b, y = (np.clip(v, -cap, cap) for v in (x, h, m))
        S = lambda v, w=slice(None): round(float(np.polyfit(y[w], v[w], 1)[0]), 2)  # noqa: E731
        print(nm, "| moves cut at", cap, "| slope to the mean coin: fallen", S(a), "five", S(b), "| on falling days", S(a, y < 0), S(b, y < 0), "| on rising days", S(a, y > 0), S(b, y > 0),
              "| share of the pair's variance from the mean coin", round(float(np.corrcoef(b - a, y)[0, 1] ** 2), 2), "| deviation a day, fallen", round(a.std(), 3), "five", round(b.std(), 3), "pair", round((b - a).std(), 3))
