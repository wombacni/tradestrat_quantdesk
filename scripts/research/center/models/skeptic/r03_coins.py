# ruff: noqa: E501
"""Skeptic, models-r03: caches the seen days by coin of the fully paid form (2022 to 2024, 2025 to November 2026) with the
lead's own function, and counts the coins of step 4 by month. No figure of a new form, nothing after 30 November 2026."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r03_looks as lk  # noqa: E402

lk.st.give_memory_back()
lk.st.quiet()
keep = {}
steps = lk.vb.steps


def noted(*a):
    s = steps(*a)
    keep["n"] = pd.Series(s.step4.sum(1), s.times)
    return s


lk.vb.steps = noted
each, turn, split = lk.contributions()
np.savez(sys.argv[1], each=each, turn=turn, split=split)
n = keep["n"]
print(n.groupby(n.index.to_period("M")).agg(["min", "median"]).T.to_string())
print("days", len(each), "split", split)
