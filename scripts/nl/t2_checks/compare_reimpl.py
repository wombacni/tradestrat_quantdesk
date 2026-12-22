"""Criterion 9 for team T2: the developer's development run against the blind re-implementation.

    <python> scripts/nl/t2_checks/compare_reimpl.py rb_core|xa_trend

Reads stored files only; writes ``results/<id>/reimplementation.json``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl" / "data"), str(ROOT)]
import common  # noqa: E402

RESULTS = ROOT / "docs" / "research" / "next-level" / "results"


def daily_dir(candidate: str) -> Path:
    return common.ext_root().parent / "nl_results" / candidate


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def rb_core_pairs(mine: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series]]:
    table = pd.read_parquet(daily_dir("rb_core") / "dev_daily.parquet")
    out = {}
    for (book, cell), part in table.groupby(["book", "cell"]):
        if book == "rule" and cell != "average":
            keys = json.loads(cell)
            name = f"{keys['assets']}_{keys['vol']}"
        elif book == "rule":
            name = "grid_average"
        elif book == "bench_60_40":
            name = "60_40"
        else:
            continue
        out[name] = part.set_index("date")["excess"]
    return {k: (v, column_of(mine, k)) for k, v in out.items()}


def xa_trend_pairs(mine: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series]]:
    table = pd.read_parquet(daily_dir("xa_trend") / "dev_daily.parquet")
    out = {}
    for series, part in table.groupby("series"):
        if series.startswith("cell:"):
            keys = json.loads(series.removeprefix("cell:"))
            name = f"{keys['rule']}_{keys['speed']}_{keys['universe']}"
        elif series in ("average", "static"):
            name = series
        else:
            continue
        out[name] = part.set_index("date")["excess"]
    return {k: (v, column_of(mine, k)) for k, v in out.items()}


def column_of(table: pd.DataFrame, name: str) -> pd.Series:
    """The excess column of ``name`` in the re-implementation's flat or two-level table."""
    for column in table.columns:
        text = "_".join(column) if isinstance(column, tuple) else str(column)
        if "excess" in text and text.replace("excess", "").strip("_.:/ ") == name:
            return table[column]
    raise KeyError(f"{name}: not in {list(table.columns)}")


def compare(pairs: dict) -> dict:
    out = {}
    for name, (dev, other) in pairs.items():
        if not dev.index.equals(pd.DatetimeIndex(other.index)):
            raise ValueError(f"{name}: different days")
        gap = np.abs(dev.to_numpy() - other.to_numpy())
        out[name] = {"sharpe_developer": sharpe(dev), "sharpe_reimplementation": sharpe(other),
                     "sharpe_gap": abs(sharpe(dev) - sharpe(other)),
                     "correlation": float(np.corrcoef(dev, other)[0, 1]),
                     "largest_daily_gap": float(gap.max())}
    return out


def main(candidate: str) -> None:
    mine = pd.read_parquet(daily_dir(candidate) / "reimpl_dev.parquet")
    pairs = {"rb_core": rb_core_pairs, "xa_trend": xa_trend_pairs}[candidate](mine)
    out = compare(pairs)
    path = RESULTS / candidate / "reimplementation.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(pd.DataFrame(out).T.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
