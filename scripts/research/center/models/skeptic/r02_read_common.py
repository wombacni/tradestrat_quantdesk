# ruff: noqa: E501
"""What the skeptic's scripts on the read share: the pieces of r02_read_build.py and a few small measures."""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

for k in ("week_rank", "week_rank_v2"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / k))
import v2_engine as ve  # noqa: E402, F401
import v2_run as vr  # noqa: E402, F401
import v2_settings as v2  # noqa: E402, F401
import wr_engine as we  # noqa: E402, F401
import wr_settings as st  # noqa: E402, F401
from bench import stats  # noqa: E402, F401
from crypto_base import readings as rd  # noqa: E402, F401
from tests_crypto_models.search import correlation  # noqa: E402, F401

SPAN = {"read": ("2025-01-08", "2026-11-30"), "check": ("2022-01-08", "2024-12-31")}


class Built:
    """``get(name)``: one stored piece. ``on``: the judged days."""

    def __init__(self, folder, which):
        self.folder, self.which, self.have = Path(folder) / which, which, {}
        self.a, self.z = (pd.Timestamp(x) for x in SPAN[which])

    def get(self, name):
        if name not in self.have:
            with (self.folder / f"{name}.pkl").open("rb") as f:
                self.have[name] = pickle.load(f)
        return self.have[name]

    def book(self, form="stakes"):
        return self.get(form)["book"]

    def on(self, b):
        return np.asarray((b.days >= self.a) & (b.days <= self.z))

    def assets(self):
        return self.get("coins")["um"]["asset"].to_numpy()

    def by_coin(self, form="stakes"):
        """Days x assets, net, on the equity at the start of the day."""
        b = self.book(form)
        on = self.on(b)
        return pd.DataFrame(b.by_coin()[on], b.days[on], self.assets()).T.groupby(level=0).sum().T

    def sides(self, form="stakes"):
        """Days x (long parts, short parts) before costs, over the day's first equity."""
        b = self.book(form)
        on = self.on(b)
        x = (b.price + b.funding)[on] / b.equity[:-1][on, None, None]
        return x, b.days[on]


def sr(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1) * 365**0.5)


def weeks(x):
    key = x.index.normalize() - pd.to_timedelta(x.index.day_of_week, "D")
    g = x.groupby(key)
    return g.sum()[(g.size() == 7).to_numpy()]


def blocks(n, draws, size, seed=20261229):
    """Rows of a bootstrap that draws blocks of ``size`` weeks, wrapped round."""
    rng = np.random.default_rng(seed)
    start = rng.integers(0, n, (draws, -(-n // size)))
    return ((start[:, :, None] + np.arange(size)).reshape(draws, -1)[:, :n]) % n
