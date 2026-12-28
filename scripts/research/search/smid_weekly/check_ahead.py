# ruff: noqa: E501
"""Look-ahead test: the picks of every stock rule must be the same when all later days are cut away."""

import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
sys.argv = ["run_stocks.py", "none"]
import run_stocks as rs  # noqa: E402
from lib import Data  # noqa: E402

CUT = [700, 1100, 1400]
RULES = ["sw06", "sw13", "sw14", "sw08", "sw09", "sw07", "sw11", "sw12"]
got: dict = {}


def run(data, cut, days):
    rs.d = data
    rs.k = len(data.inds)
    rs.screen = lambda d, i, v, pick, *a: got.setdefault((i, v), {}).update({(cut, t): pick(t) for t in days})
    for r in RULES:
        getattr(rs, r)()


full = Data()
run(full, 0, [c - 1 for c in CUT])
for c in CUT:
    run(Data(cut=c), c, [c - 1])
for key, v in got.items():
    same = [np.array_equal(v[(0, c - 1)] > 0, v[(c, c - 1)] > 0) for c in CUT]
    print(key, same, [int((v[(c, c - 1)] > 0).sum()) for c in CUT])
    assert all(same), key
