# ruff: noqa: E501
"""Skeptic, models-r03: does the frozen verdict program run on days of 2027 with other dates alone? Made-up days, no market data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "week_rank_v2"), str(HERE)]
import r03_bounds as rb  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_verdict as vv  # noqa: E402

cfg = v2.config()
x = pd.Series(np.random.default_rng(1).normal(6e-4, 7e-3, 358), pd.date_range("2027-01-08", "2027-12-31"))
coin = pd.Series([x.sum()], ["made up"])
try:
    vv.figures(x, x, coin, cfg)
    print("runs with other dates alone")
except ValueError as e:
    print("other dates alone:", e)
cfg["read"]["left_out"] = []
f = vv.figures(x, x, coin, cfg)
print("with left_out emptied it runs; it asks p <=", cfg["read"]["p"], "and knows no limit on t:", vv.verdict(f, 1.26, cfg), round(f["p"], 3))
print("p of 2.373 and 1.678:", t.sf(2.373, 357).round(5), t.sf(1.678, 723).round(5), "; of 2.37 and 1.68:", t.sf(2.37, 357).round(5), t.sf(1.68, 723).round(5))
for n in (358 + 15, 450, 600):                               # the archive ends after the first look
    rb.F = 358 / n
    print("last look after", n, "days, joint error", round(rb.joint(2.373, 1.678), 4))
