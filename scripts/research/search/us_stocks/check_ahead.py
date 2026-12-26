"""Look-ahead check of the common code: destroy everything after a month and compare the scores
up to it; every filing used must have been accepted before the signal day."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from batch5 import score
from engine import OUT, Sample

warnings.filterwarnings("ignore")
f = pd.read_parquet(OUT / "funda.parquet", columns=["date", "accepted", "dei_day", "period"])
print("filings accepted on or after the signal day:", int((f["accepted"] >= f["date"]).sum()),
      "cover counts:", int((f["dei_day"] >= f["date"]).sum()))
s = Sample("S")
full = score(s)
cut = 30
t = Sample("S")
day = t.rows[cut]
for k in ("close", "price", "dollars", "filled", "ret", "dv63"):
    v = np.array(getattr(t, k))
    v[day + 2:] = 9.0 if k == "ret" else np.nan        # the fill day only says if a stock trades
    setattr(t, k, v)
ff = t.funda
ff = ff[ff["date"] <= s.dates[cut]]
t.__dict__["funda"] = ff
short = score(t)
same = [np.array_equal(x[: cut + 1], y[: cut + 1], equal_nan=True)
        for x, y in zip(full, short, strict=True)]
print("scores to month", cut, "unchanged when everything later is destroyed:", same)
