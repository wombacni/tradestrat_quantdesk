"""What the three run scripts share: the frozen settings, the grid run, the paths, the files.

Timing is the bench's lag 1 (see ``rule``). Every run on a panel from the guard writes its registry
rows by itself (``engine.run_grid``); nothing here computes a return outside the engine.
"""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from bench import engine, registry, validate

from quantdesk.validation import json_safe

from . import rule

ROOT = Path(__file__).resolve().parents[3]
TEAM, CANDIDATE, HYPOTHESIS = "T1", "muni_cef_january", "H1"
#: delisting return of a fund whose series ends while held; the other assumption for robustness
DELISTING = {"*": -0.30}
DELISTING_OTHER = {"*": 0.0}
#: the replication sets after clarification C9 (team 1B's counts; the code derives its own)
EXPECTED_JANUARIES = {"dev": 12, "locked": 7, "single_state_funds": 17,
                      "national_funds_before_mub": 6}
SUBSETS = (("hedged", "hedge", 1.0), ("last_session", "entry", "last_session"))


def costs_of(pre) -> engine.Costs:
    """The front matter's costs with the financing floor of protocol amendment A1."""
    return engine.Costs(
        bps=pre.costs["bps"], borrow_bps=pre.costs["borrow_bps"],
        financing_spread=max(engine.FINANCING_FLOOR, pre.costs["financing_spread"]))


def state_funds(pre) -> list[str]:
    """The fund list of the replication set, read from its dataset text."""
    one = next(r for r in pre.replication if r.name == "single_state_funds")
    return [t.strip() for t in one.dataset.split(":", 1)[1].split(",")]


def results_dir(pre) -> Path:
    folder = registry.research_dir() / "results" / pre.id
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def code_state() -> dict:
    """Commit and uncommitted files of the code that ran."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None

    folders = ["scripts/nl/tests_muni_cef_january", "scripts/nl/bench",
               "config/research/muni_cef_january.yaml", "scripts/nl/data/loaders_muni_cef.py"]
    status = git("status", "--porcelain", "--", *folders)
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": status.splitlines() if status else []}


def run_cells(panel, pre, grid: dict, purpose: str, delisting: dict, params: dict | None = None,
              note: str = "", signal=rule.signal) -> engine.GridResult:
    """All cells of ``grid`` through the engine: lag 1, a missing price holds the position."""
    info = engine.RunInfo(team=TEAM, candidate=pre.id, hypothesis_id=HYPOTHESIS, purpose=purpose,
                          params=params or {}, note=note)
    return engine.run_grid(panel, signal, grid, costs_of(pre), cash=pre.cash, info=info,
                           lag=pre.lag, missing="hold", delisting=delisting)


def paths_of(grid_result) -> dict[str, pd.DataFrame]:
    """Daily frames: the grid average, the hedged cells, the ``last_session`` cells (each as
    equal sub-accounts) and every single cell."""
    out = {"grid_average": grid_result.average.daily}
    for name, key, value in SUBSETS:
        keep = [i for i, cell in enumerate(grid_result.cells) if cell[key] == value]
        if keep:
            out[name] = engine.collect([grid_result.cells[i] for i in keep],
                                       [grid_result.results[i] for i in keep]).average.daily
    for cell, result in zip(grid_result.cells, grid_result.results, strict=True):
        out[engine.combo_key(cell)] = result.daily
    return out


def headline_of(grid_result) -> validate.Headline:
    """The grid average as the path the tier check reads (also for a replication set, whose grid
    is smaller than the pre-registered one)."""
    first = grid_result.results[0]
    settings = {**first.diagnostics["settings"], "cells": len(grid_result.cells)}
    daily = grid_result.average.daily[list(validate.DAILY_COLUMNS)].copy()
    return validate.Headline("grid_average", daily, None, settings, first.dataset, first.ppy,
                             first.diagnostics["settings"]["lag"], first.info.candidate)


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(json_safe(obj), indent=1) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def stamp(pre) -> dict:
    return {"candidate": pre.id, "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "prereg_sha256": pre.sha256, "terms_sha256": pre.terms_sha256, "code": code_state()}


def save_paths(folder: Path, stem: str, grid_result) -> None:
    """``<stem>_daily.csv`` (every path, every engine column) and ``<stem>_headline.json``. Saved
    before any statistic, so that a one-time read is not lost if a statistic fails."""
    paths = paths_of(grid_result)
    frame = pd.concat({name: daily for name, daily in paths.items()}, names=["path", "date"])
    frame.to_csv(folder / f"{stem}_daily.csv")
    head = headline_of(grid_result)
    write_json(folder / f"{stem}_headline.json",
               {"settings": head.settings, "dataset": head.dataset, "ppy": head.ppy,
                "lag": head.lag, "candidate": head.candidate})


def load_headline(folder: Path, stem: str) -> validate.Headline:
    """The grid-average path of a saved run, for ``tier.from_results`` without a new read."""
    meta = read_json(folder / f"{stem}_headline.json")
    table = pd.read_csv(folder / f"{stem}_daily.csv", parse_dates=["date"])
    daily = table[table["path"] == "grid_average"].set_index("date")
    return validate.Headline("grid_average", daily[list(validate.DAILY_COLUMNS)], None,
                             meta["settings"], meta["dataset"], meta["ppy"], meta["lag"],
                             meta["candidate"])


def evaluated(grid_result, panel) -> dict:
    """Skipped orders, missing prices, delistings and unfilled rows from the first evaluated day
    on (warm-up entries are left out; they are never part of a result)."""
    start = str(grid_result.average.daily.index[0].date())
    keys = ("skipped_orders", "missing_prices", "delistings", "unfilled")
    out = {}
    for key in keys:
        items = grid_result.average.diagnostics.get(key, [])
        out[key] = [i for i in items if i.get("date", i.get("decision_date", "")) >= start]
    out["n_warmup_skipped_orders"] = sum(
        i["date"] < start for i in grid_result.average.diagnostics.get("skipped_orders", []))
    out["eval_start"], out["eval_end"] = start, str(panel.eval_end.date())
    out["skipped_orders_empty"] = not out["skipped_orders"]  # a condition of the review
    return out


def ends_inside(prices: pd.DataFrame) -> list[str]:
    """Instruments whose series stops more than the engine's gap before the end of the panel:
    only these can have a delisting return."""
    out = []
    for name, column in prices.items():
        last = column.last_valid_index()
        if last is None:
            continue
        if len(prices.index) - 1 - prices.index.get_loc(last) > engine.END_GAP_DAYS:
            out.append(name)
    return out


def plain_grid(grid: dict) -> dict:
    """A grid with plain lists (for the registry's JSON)."""
    return {k: list(v) for k, v in grid.items()}
