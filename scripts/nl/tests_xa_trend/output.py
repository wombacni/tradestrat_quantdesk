"""A stage as files.

Daily series, weights and contributions of every stage go to ``private_folder()`` (the main
checkout's data/store/nl_results/xa_trend/, never committed); only JSON statistics go to
``repo_folder()`` (results/xa_trend/, public).

``<name>_daily.parquet``: date, series, the daily columns. ``<name>_held.parquet``: date, series,
kind ("held": weights at the start of the day as the engine gives them; "order": signal rows,
dated F-1), one column per instrument. With these two, ``_contributions.parquet``,
``_base.parquet`` and ``_meta.json`` the statistics can be computed again without reading data.
``<name>_monthly.csv``: months of the grid average, the static mix, 60/40 and the base alone.
"""

from __future__ import annotations

import json
from pathlib import Path

import common
import pandas as pd
from bench import registry

from quantdesk.validation import json_safe

from .stages import CANDIDATE, Stage

DAILY = ("net", "net_2x", "gross", "excess", "excess_2x", "rf", "exposure", "turnover", "cost",
         "pre")


def daily_table(stage: Stage) -> pd.DataFrame:
    parts = [d[list(DAILY)].rename_axis("date").reset_index().assign(series=s)
             for s, d in stage.daily.items()]
    out = pd.concat(parts, ignore_index=True)
    return out[["date", "series", *DAILY]]


def weight_table(stage: Stage) -> pd.DataFrame:
    parts = [frame.rename_axis("date").reset_index().assign(series=s, kind=kind)
             for kind, frames in (("held", stage.held), ("order", stage.orders))
             for s, frame in frames.items()]
    out = pd.concat(parts, ignore_index=True)
    first = ["date", "series", "kind"]
    return out[first + [c for c in out.columns if c not in first]]


def contribution_table(stage: Stage) -> pd.DataFrame:
    return pd.concat(
        [pd.DataFrame({"series": s, "instrument": c.index, "contribution": c.to_numpy()})
         for s, c in stage.contributions.items()], ignore_index=True)


def monthly_table(stage: Stage) -> pd.DataFrame:
    """Per calendar month the compounded excess and net return of the grid average, the static
    mix, 60/40 and the base alone (SPY; futures: the SP500 future). Compounded from the daily
    series, excess as in ``stats.year_table``; a month cut by the period counts what it holds."""
    labels = {"average": "average", "static": "static", "60_40": "60_40",
              "base_tbill": stage.base_name.lower()}
    columns = {}
    for series, label in labels.items():
        daily = stage.daily[series]
        month = daily.index.to_period("M")
        for kind in ("excess", "net"):
            columns[f"{label}_{kind}"] = (1.0 + daily[kind]).groupby(month).prod() - 1.0
    return pd.DataFrame(columns).rename_axis("month")


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(json_safe(data), indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")


def save_stage(stage: Stage, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    stem = folder / stage.name
    daily_table(stage).to_parquet(f"{stem}_daily.parquet", index=False)
    weight_table(stage).to_parquet(f"{stem}_held.parquet", index=False)
    contribution_table(stage).to_parquet(f"{stem}_contributions.parquet", index=False)
    stage.base_excess.rename("base").rename_axis("date").reset_index().to_parquet(
        f"{stem}_base.parquet", index=False)
    monthly_table(stage).to_csv(f"{stem}_monthly.csv")
    write_json(Path(f"{stem}_meta.json"), {
        "name": stage.name, "ppy": stage.ppy, "grid": stage.grid, "base_name": stage.base_name,
        "cells": stage.cells, "static_of": stage.static_of, "diagnostics": stage.diagnostics})


def load_stage(name: str, folder: Path) -> Stage:
    """The stage that :func:`save_stage` wrote."""
    stem = folder / name
    meta = json.loads(Path(f"{stem}_meta.json").read_text(encoding="utf-8"))
    stage = Stage(meta["name"], meta["ppy"], meta["grid"], meta["base_name"],
                  cells=meta["cells"], static_of=meta["static_of"],
                  diagnostics=meta["diagnostics"])
    daily = pd.read_parquet(f"{stem}_daily.parquet")
    for series, part in daily.groupby("series", sort=False):
        stage.daily[series] = part.set_index("date")[list(DAILY)]
    weights = pd.read_parquet(f"{stem}_held.parquet")
    for (series, kind), part in weights.groupby(["series", "kind"], sort=False):
        frame = part.drop(columns=["series", "kind"]).set_index("date").dropna(axis=1, how="all")
        (stage.held if kind == "held" else stage.orders)[series] = frame
    for series, part in pd.read_parquet(f"{stem}_contributions.parquet").groupby(
            "series", sort=False):
        stage.contributions[series] = part.set_index("instrument")["contribution"]
    stage.base_excess = pd.read_parquet(f"{stem}_base.parquet").set_index("date")["base"].rename(
        stage.base_name)
    return stage


def repo_folder() -> Path:
    """Committed results: JSON statistics only."""
    return registry.research_dir() / "results" / CANDIDATE


def private_folder() -> Path:
    """Series, weights and contributions: data/store/nl_results/xa_trend/ of the main checkout,
    beside data/store/ext, never committed."""
    return common.ext_root().parent / "nl_results" / CANDIDATE


def read_summary(folder: Path, name: str) -> dict | None:
    path = folder / f"{name}_stats.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
