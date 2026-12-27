"""Run 1 (tables with unadjusted token swaps) against run 2, and the statistics of the checks,
copied from the working folder into the result folder (tables of statistics, no prices)."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from common import WORK

FOLDER = Path(__file__).resolve().parents[3] / "docs/research/next-level/results/crypto_map"
FILES = ("sorts", "events", "trend_tests", "trend_markets", "holding", "holding_by_year", "adds",
         "adds_frail", "long_books", "sides")


def power(t: pd.DataFrame) -> pd.DataFrame:
    """The plan's line for "no power" read with the run's own ``found_with_80``: more than 0.2% a
    day inside the family for a sort or basket, 1% (to 3 days) or 2% (longer) for an event."""
    days = t["horizon"] / t["level"].map({"short": 288, "middle": 24, "long": 1})
    event = t["family"].isin(["B3", "B3L", "B5", "K3", "K5", "P1", "P2", "P3"])
    line = np.where(event, np.where(days <= 3, 100, 200), 20 * days)
    need = t["found_with_80"] * 1e4 * 1.5176            # 80% power as the first of 154
    return t.assign(needed_bp=need, line_bp=line, over_the_line=~(need <= line))[
        ["cell", "needed_bp", "line_bp", "over_the_line"]]


def main() -> None:
    a, b = (pd.read_csv(p / "tests.csv").set_index("cell")
            for p in (FOLDER / "run1_2026-12-27", FOLDER))
    t = pd.DataFrame({f"{k}_run{n}": x[k] for k in ("estimate", "p", "in_set", "steady", "verdict",
                                                    "found_with_80") for n, x in ((1, a), (2, b))})
    for c in ("estimate", "found_with_80"):
        for n in (1, 2):
            t[f"{c}_run{n}"] *= 1e4
    out = FOLDER / "recheck"
    out.mkdir(exist_ok=True)
    t.loc[b.index].to_csv(out / "run1_against_run2.csv")
    power(b.reset_index().query("control == 'price' and level != 'short'")).to_csv(
        out / "power.csv", index=False)
    for f in FILES:
        shutil.copyfile(WORK / f"{f}.csv", out / f"{f}.csv")


if __name__ == "__main__":
    main()
