"""Block 0 (plan, section 2): the two hints of the first map on 2019 to 2021, nothing else."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
from tests_x_rs_onset_map import build, core, stats
from tests_x_rs_onset_map.outcomes import Outcomes

from .evaluate import placebo_p
from .panel import CONFIG, Panel

SPEC = CONFIG["confirm"]


def _two(study, cells: dict, ok: np.ndarray, table: np.ndarray) -> dict[str, np.ndarray]:
    name = SPEC["contrast"]
    _, first = build.contrast_series(study, cells[name], cells[cells[name].base], table, ok)
    level = cells[SPEC["level"]]
    value = table[level.t, level.i]
    use = ok[level.t]
    _, second = stats.month_means(value[use], study.f.month[level.t[use]])
    return {name: first, SPEC["level"]: second}


def run(panel: Panel, runs: int = CONFIG["placebo_runs"]) -> dict:
    data = panel.data.cut(f"{CONFIG['last_year']}-12-31")
    f = core.Features(data)
    h = SPEC["horizon"]
    wanted = {SPEC["contrast"], "D_63_base", SPEC["level"]}
    first = int(data.days.searchsorted(pd.Timestamp(SPEC["first"])))
    ok = np.arange(len(data.days)) + 1 + h <= len(data.days) - 1
    ok[:first] = False
    kept = []
    for cell in core.cells(f):
        if cell.name in wanted:            # only these years and cells ever meet an outcome
            use = cell.t >= first
            cell.t, cell.i = cell.t[use], cell.i[use]
            kept.append(cell)
    f.max_cache.clear()
    table = Outcomes(f, [h], beside=False).e2[h].astype(float)
    study = SimpleNamespace(f=f, cells=kept)
    real = _two(study, {c.name: c for c in kept}, ok, table)
    drawn = {k: np.full(runs, np.nan) for k in real}
    for k in range(runs):
        rng = np.random.default_rng([CONFIG["seed"], 1, k])
        moved = _two(study, {c.name: c for c in build.placebo_events(study, rng)}, ok, table)
        for name, series in moved.items():
            drawn[name][k] = series.mean() if len(series) else np.nan
    out = {}
    for name, series in real.items():
        got = stats.estimate(series, stats.block_length(h))
        p = placebo_p(got["mean"], drawn[name])[0]
        word = "open" if p > SPEC["p"] else "confirmed" if got["mean"] > 0 else "contradicted"
        out[name] = {"reading": "e2", "horizon": h, "mean": got["mean"], "low": got["low"],
                     "high": got["high"], "months": got["months"], "p": p, "verdict": word}
    return {"from": SPEC["first"], "to": str(data.days[-1].date()), "placebo_runs": runs,
            "tests": out}
