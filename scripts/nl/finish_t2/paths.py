"""Saved paths of rb_core and xa_trend in one form. Nothing here runs a strategy or calls the
guard. Names: "average" (grid average), "cell:<params as JSON>", and the benchmarks by name."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import common
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import registry

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

STAGES = {"rb_core": {"dev": "dev", "locked": "locked", "us_before_etfs": "us_before_etfs",
                      "uk": "uk"},
          "xa_trend": {"dev": "dev", "locked": "locked",
                       "futures_before_etfs": "replication_futures_before_etfs",
                       "futures_many_markets": "replication_futures_many_markets"}}
#: the benchmark of criterion 3, and the series used as "SPY" (total or excess, no costs)
BENCHMARK = {"rb_core": "60_40", "xa_trend": "static"}


@dataclass
class Saved:
    daily: dict[str, pd.DataFrame]
    held: dict[str, pd.DataFrame]
    orders: dict[str, pd.DataFrame]
    base_excess: pd.Series


def daily_dir(candidate: str) -> Path:
    return common.ext_root().parent / "nl_results" / candidate


def results_dir(candidate: str) -> Path:
    return registry.research_dir() / "results" / candidate


def tbill(index: pd.DatetimeIndex) -> pd.Series:
    """DTB3 of the store, after its end the copy of ext/fx_rates (equal on common dates)."""
    stored = quant_store.read_rates(common.ext_root().parent)
    newer = xa.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    both = stored.index.intersection(newer.index)
    if stored.empty or not np.allclose(stored[both], newer[both], rtol=0, atol=1e-9):
        raise ValueError("the two copies of DTB3 differ, or the store has none")
    return tbill_daily(pd.concat([stored, newer[newer.index > stored.index[-1]]]), index)


def _with_positions(daily: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    count = pd.Series(np.count_nonzero(held.fillna(0.0).to_numpy(), axis=1), index=held.index)
    return daily.assign(n_pos=count.reindex(daily.index).fillna(0.0).astype(float))


def _frame(part: pd.DataFrame, drop: list[str]) -> pd.DataFrame:
    out = part.drop(columns=drop).set_index("date").rename_axis(None)
    return out.dropna(axis=1, how="all")


def _rb_name(book: str, cell: str) -> str:
    if book == "rule":
        return "average" if cell == "average" else f"cell:{cell}"
    if book == "no_gold":
        return "no_gold" if cell == "average" else f"no_gold:{cell}"
    return book.removeprefix("bench_")


def _load_rb(folder: Path, stem: str) -> Saved:
    daily, held, orders = {}, {}, {}
    weights = pd.read_parquet(folder / f"{stem}_weights.parquet")
    for (book, cell, kind), part in weights.groupby(["book", "cell", "kind"], sort=False):
        target = held if kind == "held" else orders
        target[_rb_name(book, cell)] = _frame(part, ["book", "cell", "kind"])
    table = pd.read_parquet(folder / f"{stem}_daily.parquet")
    for (book, cell), part in table.groupby(["book", "cell"], sort=False):
        name = _rb_name(book, cell)
        daily[name] = _with_positions(_frame(part, ["book", "cell"]), held[name])
    base = pd.read_parquet(folder / f"{stem}_stock_leg.parquet").set_index("date")["excess"]
    return Saved(daily, held, orders, base.rename_axis(None))


def _load_xa(folder: Path, stem: str) -> Saved:
    daily, held, orders = {}, {}, {}
    weights = pd.read_parquet(folder / f"{stem}_held.parquet")
    for (series, kind), part in weights.groupby(["series", "kind"], sort=False):
        (held if kind == "held" else orders)[series] = _frame(part, ["series", "kind"])
    for series, part in pd.read_parquet(folder / f"{stem}_daily.parquet").groupby(
            "series", sort=False):
        daily[series] = _with_positions(_frame(part, ["series"]), held[series])
    base = pd.read_parquet(folder / f"{stem}_base.parquet").set_index("date")["base"]
    return Saved(daily, held, orders, base.rename_axis(None))


def load(candidate: str, stage: str) -> Saved:
    """``stage``: "dev", "locked" or the name of a replication set."""
    reader = {"rb_core": _load_rb, "xa_trend": _load_xa}[candidate]
    return reader(daily_dir(candidate), STAGES[candidate][stage])


def cells_of(saved: Saved) -> list[dict]:
    return [json.loads(name.removeprefix("cell:")) for name in saved.daily
            if name.startswith("cell:")]
