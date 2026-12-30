# ruff: noqa: E501
"""Round cross_asset-r04: the planned headline (a) on made-up markets with the measured shape: a change needs the other
line at least 2% cheaper on two sessions running, filled a session later. How often the drop line on four years lets it
through, and how often three more years then show it. Also a yardstick: PFF, SPY and a plain mix (funds, no rule).

    python r04_plan_power.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from r04_chances import market

SHAPES = {"measured, last price": {"noise": .073, "pull": {2: .152, 10: .865, 80: 3.65, 160: .36}, "stay": 1.1 ** 2 / 252},
          "busiest lines": {"noise": .0, "pull": {2: .026, 40: 2.31, 80: .81}, "stay": 3.1 ** 2 / 252}}


def lead(mk: list, need: float, look: int = 126) -> tuple[np.ndarray, np.ndarray, float]:
    gross, hits, days = [], [], 0
    for true, noise in mk:
        seen = true + noise
        n = len(seen)
        c = np.cumsum(np.vstack([np.zeros(seen.shape[1]), seen]), 0)
        dev = np.full(seen.shape, np.nan)
        dev[look:] = seen[look:] - (c[look + 1:] - c[1:n - look + 1]) / look
        r = np.diff(true, axis=0)
        held, y, k = 0, np.zeros(n), np.zeros(n)
        for t in range(260, n - 1):
            s, s0 = dev[t - 1], dev[t - 2]
            b = int(np.argmin(s))
            if s[held] - s[b] > need and s0[held] - s0[b] > need:
                held = b
                k[t + 1] = 1
            y[t + 1] = r[t, held] - r[t].mean()
        gross.append(y[261:])
        hits.append(k[261:])
        days += n - 261
    return np.mean(gross, 0), np.mean(hits, 0), np.sum(hits) / days * 252


def main() -> None:
    f = pq.ParquetFile(Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean/funds.parquet")
    parts = []
    for g in range(f.num_row_groups):
        x = f.read_row_group(g, columns=["ticker", "date", "closeadj"])
        parts.append(x.filter(pc.and_(pc.is_in(x["ticker"], value_set=pa.array(["PFF", "SPY", "IEF"])), pc.less_equal(x["date"], pd.Timestamp("2021-12-31").date()))).to_pandas())
    x = pd.concat(parts)
    x["date"] = pd.to_datetime(x.date)
    r = x.pivot(index="date", columns="ticker", values="closeadj").pct_change()
    r["mix 60/40"] = .6 * r.SPY + .4 * r.IEF
    for a, b in (("2015", "2018"), ("2019", "2021")):
        q = r[a:b]
        w = (1 + q).cumprod()
        print(a, b, {k: f"{100 * (w[k].iloc[-1] ** (252 / len(q)) - 1):.1f}% a year, largest loss {100 * (w[k] / w[k].cummax() - 1).min():.0f}%" for k in ("PFF", "mix 60/40", "SPY")})
    rng = np.random.default_rng(8)
    issuers = [2] * 30 + [3] * 14 + [4] * 8 + [6] * 6
    shared = .5  # % a year of swing the issuers share, beside the made-up market's own
    for name, shape in SHAPES.items():
        for half in (False, True):
            res = []
            for _ in range(60):
                g, k, n = lead(market(shape, issuers, 7.2, rng, half), 2.0)
                e = rng.normal(0, shared / sqrt(252), len(g))
                one = {}
                for cost in (.4, .7):
                    y = g + e - cost * k
                    a, b = y[:1008], y[1008:1764]
                    one[cost] = (a.mean() * 252, b.mean() * 252, b.mean() / (b.std() / sqrt(len(b))))
                res.append((n, *one[.4], *one[.7]))
            z = np.array(res)
            gate = (z[:, 1] > .5) & (z[:, 4] > 0)
            print(f"{name:22s} {'half' if half else 'full'}: {z[:, 0].mean():.1f} changes a year; lead after 0.4% {z[:, 1].mean():+.2f}, after 0.7% {z[:, 4].mean():+.2f} points a year | passes the line of 2015 to 2018 {gate.mean():.0%} | then seen in 2019 to 2021 {(gate & (z[:, 3] > 1.645)).mean():.0%}")


if __name__ == "__main__":
    main()
