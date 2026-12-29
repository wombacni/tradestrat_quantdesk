"""Checker: part B with the lead's choices switched on one by one, on the checker's own data."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r03_checker_b as B  # noqa: E402


def show(p: pd.DataFrame) -> pd.DataFrame:
    """Per-day figures averaged over days, a day with no next one counted as nought."""
    days = pd.date_range(p.day.min(), p.day.max(), freq="7D")
    G = p.pivot(index="day", columns="coin", values="gap").reindex(days)
    g = G.where(p.pivot(index="day", columns="coin", values="count").reindex(days).eq(True))
    before = g.shift(1)
    old = before.abs().rank(axis=1, ascending=False, method="first") <= 5
    wide = g.abs() > 20
    still = wide & (G.shift(-1).abs() > 20) & (np.sign(G.shift(-1)) == np.sign(G))
    t = pd.DataFrame({
        "mid_of_day": g.abs().median(axis=1),
        "next5": (G * np.sign(before)).where(old).mean(axis=1),
        "stay20": still.sum(axis=1) / wide.sum(axis=1).replace(0, np.nan),
        "coins": g.count(axis=1)})
    half = t.index.year.astype(str) + np.where(t.index.month <= 6, "H1", "H2")
    return pd.concat([t.groupby(t.index.year.astype(str)).mean(), t.groupby(half).mean()]).T


def main() -> None:
    pd.options.display.float_format = "{:.3f}".format
    print("his choices, my data, ended contracts dropped")
    q, _ = B.build(need_full=False)
    print(show(q).to_string())
    daily = B.bn.daily

    def with_flat(coin: str, first: str, last: str, close: bool = True) -> pd.DataFrame:
        k = daily(coin, first, last, close)
        k["usd"] = k.usd.clip(lower=1e-9)  # keep the flat bars of ended contracts
        return k

    B.bn.daily = with_flat
    q, _ = B.build(need_full=False)
    B.bn.daily = daily
    print("\nflat bars of ended contracts kept")
    print(show(q).to_string())


if __name__ == "__main__":
    main()
