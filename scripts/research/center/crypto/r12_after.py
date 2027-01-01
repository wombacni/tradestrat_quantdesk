# ruff: noqa: E402, E501
"""crypto-r12, after the figures of r12_split.py were seen: explanation only, changes no line.

1 eight hours of New York's clock drawn by lot, 100 draws: does any set of hours last as well?
2 one day's signal by a second way, from the raw table, without r12_signal's sums.
No link with the whole gain of a later week here either."""

from __future__ import annotations

import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_signal as s
import r12_split as split


def second_way(w: s.World, day: str) -> float:
    """Largest difference over the day's coins between the signal and a plain recomputation."""
    at = pd.Timestamp(day)
    d = w.days.get_loc(at)
    base = s.PANEL.parents[3] / "crypto_base/dev"
    raw = np.load(base / "um_60/close.npy", mmap_mode="r")
    first = int((at - pd.Timestamp("2020-01-01")) / pd.Timedelta(hours=1)) - 168
    america, sig = np.zeros(len(raw)), w.signal()[d]
    for j in range(first, first + 168):
        start = (pd.Timestamp("2020-01-01") + pd.Timedelta(hours=j)).tz_localize("UTC")
        if 9 <= start.astimezone(ZoneInfo("America/New_York")).hour < 17:
            america += np.log(np.asarray(raw[:, j], float) / np.asarray(raw[:, j - 1], float))
    whole = np.log(np.asarray(raw[:, first + 167], float) / np.asarray(raw[:, first - 1], float))
    g = np.isfinite(sig) & np.isfinite(america) & np.isfinite(whole)
    unit = w.sd[d, g] * np.sqrt(7)
    frame = pd.DataFrame({"one": 1 / unit, "beta": w.beta[d, g] / unit, "w": np.clip(whole[g] / unit, -5, 5)})
    y = np.clip(america[g] / unit, -5, 5)
    x = frame.to_numpy()
    mine = y - x @ np.linalg.pinv(x) @ y
    print(f"  {day}: coins {g.sum()} of {np.isfinite(sig).sum()}, largest difference {np.abs(mine - sig[g]).max():.2e}")


def main() -> None:
    w = s.load()
    year = w.days.year.to_numpy()
    clock = s.new_york(w.hours)
    early, late = np.isin(year, (2021, 2022)), np.isin(year, (2023, 2024))
    america = split.link(w.signal(), split.later(w.signal(), 7))
    rng = np.random.default_rng(12)
    got = []
    for _ in range(100):
        mask = np.isin(clock, rng.choice(24, 8, replace=False))
        x = s.by_day(w.week(w.gain * mask), w.whole, w.beta, w.sd, w.ok)
        r = split.link(x, split.later(x, 7))
        got.append((np.nanmean(r[early]), np.nanmean(r[late])))
    got = np.array(got)
    for k, (name, mine) in enumerate((("2021-22", np.nanmean(america[early])), ("2023-24", np.nanmean(america[late])))):
        q = np.percentile(got[:, k], [5, 50, 95])
        print(f"1 eight hours by lot, {name}: 5th {q[0]:+.3f}, middle {q[1]:+.3f}, 95th {q[2]:+.3f}; America {mine:+.3f}, above it {(got[:, k] > mine).sum()} of 100")
    print("2 the signal by a second way, from the raw table")
    for day in ("2021-03-17", "2021-11-10", "2022-10-05", "2023-07-19", "2024-12-11"):
        second_way(w, day)


if __name__ == "__main__":
    main()
