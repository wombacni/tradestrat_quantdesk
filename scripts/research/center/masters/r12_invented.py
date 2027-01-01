"""masters-r12: the bench tried on invented goods, before any real return is read.

World ``none``: prices are luck, funds chase the price. World ``price``: part of every week's move
comes back, positions say nothing beyond it. World ``hurry``: only the part of the move made by
funds' buying comes back. The bench must find nothing in the first, blame the price in the second
and the positions in the third.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_lab as lab


def world(kind: str, seed: int, goods: int = 16, size: float = 0.15) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2001-01-01", "2011-12-31")
    tuesdays = days[days.day_of_week == 1]
    at = days.get_indexer(tuesdays)
    out = []
    for g in range(goods):
        x = rng.standard_normal(len(days)) * 0.015
        push = np.zeros(len(days))  # what the funds' buying adds on each day
        week = np.zeros(len(tuesdays))
        for i in range(1, len(tuesdays)):
            a, b = at[i - 1] + 1, at[i]
            own = x[a : b + 1].sum()
            week[i] = 0.5 * own / 0.034 + rng.standard_normal()
            made = 0.012 * week[i]
            push[a : b + 1] += made / 5
            back = {"none": 0.0, "price": size * (own + made), "hurry": 3 * size * made}[kind]
            push[b + 1 : b + 16] -= back / 15
        r = pd.Series(np.expm1(x + push), index=days)
        r[~pd.Series(days.year, index=days).duplicated()] = np.nan
        c = pd.DataFrame(0.0, index=tuesdays, columns=[f"{w}_short" for w, _ in lab.CLASSES])
        c["market_code"], c["available"] = "A", tuesdays + pd.Timedelta(days=3)
        c["open_interest"], c["nonrept_long"] = 1e5, 0.0
        c["comm_long"], c["noncomm_long"] = -np.cumsum(week) * 3e3, np.cumsum(week) * 3e3
        out.append(lab.rows(f"G{g}", r, c))
    return pd.concat(out)


if __name__ == "__main__":
    for kind in ("none", "price", "hurry"):
        t = []
        for seed in range(12):
            s = lab.slopes(lab.prepared(world(kind, seed)), "d1_10_s", ["q_s", "past_s"])
            t.append([*s.slope, *s.t])
        m = np.mean(t, axis=0)
        print(
            f"{kind:6s} slope q {m[0]:+.3f} (t {m[2]:+.1f})  slope past {m[1]:+.3f} (t {m[3]:+.1f})"
        )
