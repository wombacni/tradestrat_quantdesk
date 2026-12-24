"""Dress rehearsal of a one-time read: the real reader code on made-up prices, under the real rules.

A read of locked data is spent the moment it is recorded. Six tests of December 2026 had a fault
that only the locked rules bring out (a comparison row whose params are no cell of the frozen grid,
a wrong purpose); three of them stopped after the read was recorded. ``rehearse`` runs the same
function on a panel that differs from the locked one in its prices only: same kind, dates,
periods per year, grid and execution, so every check of the engine is the real one. Registry rows
go to a throw-away folder. Nothing is read, nothing is recorded.

    rows = rehearse.rehearse("my_id", run)                  # the locked period
    rows = rehearse.rehearse("my_id", run, "early")         # a replication set

``run(panel)`` is the function that will get the real panel. It must take its data from the panel:
what it loads by itself is loaded in the rehearsal too.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from . import guard, prereg, registry
from .panel import SYNTHETIC_PREFIX, Panel

FREQUENCY = {252: "B", 365: "D", 12: "BME"}


class RehearsalFailed(RuntimeError):
    """The read would fail or record something wrong. Nothing was read."""


def _the_set(pre, name: str | None) -> tuple[dict, str]:
    """Arguments of the panel exactly as ``guard`` sets them for the read."""
    if name is None:
        return {"kind": "locked", "dataset": pre.dataset, "start": pre.locked_start,
                "end": pre.locked_end, "ppy": pre.ppy, "grid": dict(pre.grid),
                "execution": pre.execution}, "locked"
    sets = {r.name: r for r in pre.replication}
    if name not in sets:
        raise RehearsalFailed(f"no replication set {name!r}; pre-registered: {sorted(sets)}")
    one = sets[name]
    return {"kind": "replication", "dataset": one.dataset, "start": one.start, "end": one.end,
            "ppy": one.ppy, "grid": dict(one.grid), "execution": one.execution,
            "evaluate_from": one.evaluate_from}, "replication"


def made_up(pre, name: str | None = None, names: int = 8, years_before: int = 3,
            seed: int = 0) -> dict:
    """Random prices over the period of the read and some years before it, in the form a
    ``fetch`` returns. Pass your own dict to ``rehearse`` when the rule needs extras."""
    args, _ = _the_set(pre, name)
    start = pd.Timestamp(args["start"]) - pd.DateOffset(years=years_before)
    days = pd.date_range(start, pd.Timestamp(args["end"]), freq=FREQUENCY[args["ppy"]])
    rng = np.random.default_rng(seed)
    step = 0.16 / np.sqrt(args["ppy"])
    moves = rng.normal(0.06 / args["ppy"], step, (len(days), names))
    prices = pd.DataFrame(100 * np.exp(moves.cumsum(axis=0)), index=days,
                          columns=[f"{SYNTHETIC_PREFIX}{i}" for i in range(names)])
    return {"prices": prices, "rf": pd.Series(0.02 / args["ppy"], index=days)}


@contextmanager
def _throw_away_root(prereg_id: str):
    """A project root with this pre-registration and an empty registry."""
    old = os.environ.get("QUANTDESK_NL_ROOT")
    source = prereg.prereg_dir()
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "docs" / "research" / "next-level" / "prereg"
        target.mkdir(parents=True)
        for f in (f"{prereg_id}.md", prereg.frozen_path().name):
            shutil.copy(source / f, target / f)
        os.environ["QUANTDESK_NL_ROOT"] = tmp
        try:
            yield
        finally:
            if old is None:
                del os.environ["QUANTDESK_NL_ROOT"]
            else:
                os.environ["QUANTDESK_NL_ROOT"] = old


def rehearse(prereg_id: str, run: Callable[[Panel], object], name: str | None = None,
             data: dict | None = None) -> pd.DataFrame:
    """Run ``run`` under the rules of the read; returns the registry rows it would write.

    ``data``: made-up data like a ``fetch`` returns, instrument names starting with "SYN".
    Raises :class:`RehearsalFailed` if the run stops, or if it writes no row."""
    pre, _ = prereg.require_frozen(prereg_id)
    args, purpose = _the_set(pre, name)
    data = made_up(pre, name) if data is None else data
    real = [c for c in data["prices"].columns if not str(c).startswith(SYNTHETIC_PREFIX)]
    if real:
        raise RehearsalFailed(f"a rehearsal takes made-up prices only (names starting with "
                              f"{SYNTHETIC_PREFIX!r}), got {real[:3]}")
    with _throw_away_root(prereg_id):
        try:
            run(guard._build(pre, data, **args))
        except Exception as exc:
            raise RehearsalFailed(f"{prereg_id}, {purpose} rules on made-up data: "
                                  f"{type(exc).__name__}: {exc}") from exc
        rows = registry.read()
    if rows.empty:
        raise RehearsalFailed(f"{prereg_id}: the run wrote no registry row")
    return rows
