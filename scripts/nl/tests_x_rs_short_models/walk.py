"""Walk-forward: which rows a fit may see, the fits of every test period, the forecasts.

A fit for a test period that begins on session T sees a row only if its outcome (the close of
t+1+H) is at least H + 2 sessions before T. Inside that window the last fifth of the days chooses
settings and stopping, with the same gap before it. M3+ needs M3's output on its own training
rows: it is cross-fitted (each fifth of the days forecast by a network that did not see it or its
neighbours), so M2 never reads a forecast of a network that was trained on the same row.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import models as md
from .features import Sample, day_rank
from .settings import CONFIG

W, WARM = CONFIG["walk"], CONFIG["warm"]
MODELS = ("M0", "M1", "M2", "M3", "M3+")
NETS = ("M2", "M3", "M3+")


def reach(h: int) -> int:
    """Sessions from a signal to the first session a fit on it may forecast."""
    return 1 + h + h + W["extra_gap"]


def training_rows(s: Sample, h: int, first_session: int) -> np.ndarray:
    return np.flatnonzero((s.row + reach(h) <= first_session) & np.isfinite(s.y[h]))


def day_blocks(s: Sample, rows: np.ndarray) -> list[np.ndarray]:
    """The training days in equal, contiguous blocks (their sessions)."""
    return np.array_split(np.unique(s.row[rows]), W["blocks"])


def split(s: Sample, h: int, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rows that fit, rows that choose): the last block chooses, the same gap before it."""
    first = day_blocks(s, rows)[-1][0]
    return rows[s.row[rows] + reach(h) <= first], rows[s.row[rows] >= first]


@dataclass
class Fitted:
    """The models of one test period. ``end``: the first session they may forecast."""

    h: int
    end: int
    rows: np.ndarray
    settings: dict
    ridge: object = None
    trees: object = None
    nets: dict = field(default_factory=dict)
    seconds: dict = field(default_factory=dict)


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def cross_fitted(s: Sample, data: md.Inputs, h: int, rows: np.ndarray, setting: dict,
                 last: np.ndarray, last_rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rows, M3's output ranked by day) for every eligible row of the training days. ``last``:
    the forecast of the last block by the network that chose the passes."""
    at, out = [last_rows], [last]
    for k, days in enumerate(day_blocks(s, rows)[:-1]):
        inside = np.flatnonzero((s.row >= days[0]) & (s.row <= days[-1]))
        far = rows[(s.row[rows] + reach(h) <= days[0]) | (s.row[rows] >= days[-1] + reach(h))]
        net = md.fit_nets("M3", data, s.y[h], far, setting, 1, first_seed=100 + k)
        at.append(inside)
        out.append(md.average(net, inside))
    at, out = np.concatenate(at), np.concatenate(out)
    order = np.argsort(at)
    return at[order], day_rank(out[order], s.row[at[order]])


def fit(s: Sample, data: md.Inputs, h: int, end: int, seeds: int, which=MODELS) -> Fitted:
    y, rows = s.y[h], training_rows(s, h, end)
    early, late = split(s, h, rows)
    got = Fitted(h, end, rows, {})
    clock = time.time()

    def done(name):
        nonlocal clock
        got.seconds[name] = time.time() - clock
        clock = time.time()

    if "M0" in which:
        got.settings["M0"] = md.choose_ridge(s, y, early, late)
        got.ridge = md.fit_ridge(s.x[rows], y[rows], got.settings["M0"]["penalty"])
        done("M0")
    if "M1" in which:
        c = got.settings["M1"] = md.choose_trees(s, y, early, late)
        got.trees = md.fit_trees(md.tree_inputs(s, rows), y[rows], c, c["rounds"])
        done("M1")
    if "M2" in which:
        got.settings["M2"], _ = md.choose_net("M2", data, y, early, late)
        got.nets["M2"] = md.fit_nets("M2", data, y, rows, got.settings["M2"], seeds)
        done("M2")
    if "M3" in which or "M3+" in which:
        inside = np.flatnonzero((s.row >= s.row[late].min()) & (s.row <= s.row[rows].max()))
        c, last = md.choose_net("M3", data, y, early, late, apply=inside)
        got.settings["M3"] = c
        got.nets["M3"] = md.fit_nets("M3", data, y, rows, c, seeds)
        done("M3")
        if "M3+" in which:
            data.set_extra(*cross_fitted(s, data, h, rows, c, last, inside))
            got.settings["M3+"], _ = md.choose_net("M3+", data, y, early, late)
            got.nets["M3+"] = md.fit_nets("M3+", data, y, rows, got.settings["M3+"], seeds)
            done("M3+")
    return got


def add_m3(s: Sample, data: md.Inputs, m3: list, rows: np.ndarray) -> None:
    """M3's output for M3+ on rows (whole days) that this M3 has not been trained on."""
    if len(rows):
        data.set_extra(rows, day_rank(md.average(m3, rows), s.row[rows]))


def forecast(s: Sample, data: md.Inputs, got: Fitted, rows: np.ndarray) -> dict[str, np.ndarray]:
    if len(rows) and s.row[rows].min() < got.end:
        raise ValueError("a forecast for a session before the end of the fit's gap")
    out = {}
    if got.ridge is not None:
        out["M0"] = got.ridge(s.x[rows])
    if got.trees is not None:
        out["M1"] = got.trees.predict(md.tree_inputs(s, rows)) if len(rows) else np.zeros(0)
    if "M3+" in got.nets:
        add_m3(s, data, got.nets["M3"], rows)
    return out | {k: md.average(n, rows) for k, n in got.nets.items()}


def tables_again(s: Sample, old: Fitted, end: int) -> Fitted:
    """Ridge and trees fitted again on all rows allowed at ``end``, with the settings of January."""
    y, rows = s.y[old.h], training_rows(s, old.h, end)
    new = Fitted(old.h, end, rows, old.settings)
    if old.ridge is not None:
        new.ridge = md.fit_ridge(s.x[rows], y[rows], old.settings["M0"]["penalty"])
    if old.trees is not None:
        c = old.settings["M1"]
        new.trees = md.fit_trees(md.tree_inputs(s, rows), y[rows], c, c["rounds"])
    return new


def fresh_rows(s: Sample, data: md.Inputs, old: Fitted, new: Fitted) -> np.ndarray:
    """The training rows ``old`` did not have. M3+ gets, for their days, the forecast of the M3 in
    ``old``: made before that M3 or a later one is trained on them."""
    fresh = np.setdiff1d(new.rows, old.rows)
    if "M3+" in old.nets and len(fresh):
        days = (s.row >= s.row[fresh].min()) & (s.row <= s.row[fresh].max())
        add_m3(s, data, old.nets["M3"], np.flatnonzero(days))
    return fresh


def refit(s: Sample, data: md.Inputs, january: Fitted, end: int, seeds: int) -> Fitted:
    """The quarterly fit: everything from scratch on all rows, with the choices of January."""
    clock = time.time()
    new = tables_again(s, january, end)
    fresh_rows(s, data, january, new)
    for kind in january.nets:
        new.nets[kind] = md.fit_nets(kind, data, s.y[new.h], new.rows, january.settings[kind],
                                     seeds)
    new.seconds["refit"] = time.time() - clock
    return new


def refresh(s: Sample, data: md.Inputs, old: Fitted, end: int, rng: np.random.Generator) -> Fitted:
    """The monthly update: ridge and trees fitted again, networks one short pass on the rows that
    are new and some old ones, from the weights they have."""
    clock = time.time()
    new = tables_again(s, old, end)
    fresh = fresh_rows(s, data, old, new)
    few = min(len(old.rows), WARM["old_rows"] * len(fresh))
    mix = np.concatenate([fresh, rng.choice(old.rows, few, replace=False)])
    for kind, nets in old.nets.items():
        new.nets[kind] = [n.copy() for n in nets]
        for k, n in enumerate(new.nets[kind]):
            # own dropout draws for each update: else they hang on whatever ran before this one
            md.torch.manual_seed(CONFIG["seed"] + 1000 * end + 100 * NETS.index(kind) + k)
            for _ in range(WARM["passes"] if len(mix) else 0):
                n.one_pass(mix, s.y[new.h], WARM["rate"])
    new.seconds["update"] = time.time() - clock
    return new


def periods(s: Sample, months: int) -> list[tuple[int, int]]:
    """(first session, first session after) of every test period of so many calendar months."""
    days = s.days[s.days >= pd.Timestamp(W["first_test"])]
    key = (days.year * 12 + days.month - 1) // months
    first = np.flatnonzero(np.r_[True, np.diff(key) != 0]) + s.days.get_loc(days[0])
    return list(zip(first.tolist(), [*first[1:].tolist(), len(s.days)], strict=True))


def walk(s: Sample, h: int, schedules=("yearly",), seeds: int | None = None, which=MODELS,
         device: str | None = None, talk: bool = True) -> tuple[dict, list]:
    """({schedule: {model: forecast per row of the sample, NaN outside the test}}, fit log).
    Every year starts with January's full fit; the other schedules go on from it."""
    seeds = seeds or CONFIG["seeds"]
    data = md.Inputs(s, md.pick_device(device))
    out: dict[str, dict] = {name: {} for name in schedules}
    log: list = []

    def use(schedule, got, a, b, fitted=True):
        rows = np.flatnonzero((s.row >= a) & (s.row < b))
        for k, v in forecast(s, data, got, rows).items():
            out[schedule].setdefault(k, np.full(len(s), np.nan))[rows] = v
        if fitted:
            log.append({"schedule": schedule, "h": h, "first_test": str(s.days[a].date()),
                        "rows": len(got.rows), "settings": got.settings, "seconds": got.seconds})
            if talk:
                say(f"H {h} {schedule} {s.days[a].date()} rows {len(got.rows)} "
                    f"{ {k: round(v, 1) for k, v in got.seconds.items()} }")

    for start, stop in periods(s, W["schedules"]["yearly"]):
        january = fit(s, data, h, start, seeds, which)
        use("yearly", january, start, stop)
        for name in schedules:
            if name == "yearly":
                continue
            got, rng = january, np.random.default_rng([CONFIG["seed"], start])
            for a, b in periods(s, W["schedules"][name]):
                if start <= a < stop:
                    if a > start:
                        got = (refit(s, data, january, a, seeds) if name == "quarterly"
                               else refresh(s, data, got, a, rng))
                    use(name, got, a, b, fitted=a > start)
    return out, log
