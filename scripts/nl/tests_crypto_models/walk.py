"""Walk-forward: which outcomes a fit may see, the choices of January, the three schedules, and the
shelf on which every finished fit is kept with its forecasts.

A fit whose first test decision is row T sees an outcome only if everything it needs was known 24
hours before T. Inside that window the last fifth of the days makes the choices, behind the same
gap, and the fit is then made on all of it. January chooses for the whole year.

    yearly      the fits of January, used until December
    quarterly   ridge and trees in full, the network in full with two seeds
    monthly     ridge and trees in full, the network goes on from its weights
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from . import models as md
from .features import GROUPS, Grid, Table
from .settings import CONFIG, HOURS, fit_state

W, TABLES = CONFIG["walk"], ("M0", "M1")
MIXED = (*GROUPS, "bars")                     # groups that are dealt again for the importance


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


# ------------------------------------------------------------------------------------- shelf
class Shelf:
    """Finished fits by name. The folder's name holds a code of the code, the settings and the data,
    so an interrupted run goes on and an edited one starts afresh. None: keep nothing."""

    def __init__(self, folder: Path | None, data: str):
        self.folder = None if folder is None else Path(folder) / f"{fit_state()[:10]}_{data}"
        if self.folder is not None:
            self.folder.mkdir(parents=True, exist_ok=True)
        self.made = self.found = 0

    def keep(self, name: str, make) -> dict:
        """What ``make`` returns: arrays, states of networks and plain settings by name."""
        path = None if self.folder is None else self.folder / f"{name}.pt"
        if path is not None and path.exists():
            self.found += 1
            return _numpy(torch.load(path, weights_only=True))
        began = time.time()
        got = make() | {"seconds": time.time() - began}
        self.made += 1
        if path is not None:
            part = path.with_suffix(".part")
            torch.save(_torch(got), part)
            part.replace(path)
        return got


def _torch(x):
    if isinstance(x, dict):
        return {k: _torch(v) for k, v in x.items()}
    return torch.from_numpy(x) if isinstance(x, np.ndarray) else x


def _numpy(x):
    if isinstance(x, dict):
        return {k: (v if k == "state" else _numpy(v)) for k, v in x.items()}
    return x.numpy() if isinstance(x, torch.Tensor) else x


# ------------------------------------------------------------------------------ what may be seen
class Window:
    """Rows of the table a fit may see, by holding time."""

    def __init__(self, g: Grid, t: Table):
        self.g, self.t = g, t
        self.row = g.rows[t.m]
        self.known = np.column_stack([g.known[h][t.m] for h in HOURS])
        self.has = np.column_stack([np.isfinite(t.y[h]) for h in HOURS])
        self.day = g.day[t.m]

    def seen(self, first: int) -> np.ndarray:
        """Rows x holding times: outcomes known at least the gap before row ``first``."""
        return self.has & (self.known + W["gap_hours"] <= first)

    def split(self, first: int) -> tuple[np.ndarray, np.ndarray, int]:
        """(seen by the early part, seen by the choosing part, first row of the choosing part)."""
        whole = self.seen(first)
        days = np.unique(self.day[whole.any(axis=1)])
        if len(days) < 10:
            raise ValueError("fewer than ten training days")
        cut = int(days[-max(int(round(len(days) * W["choosing"])), 1)])
        start = 24 * cut + 23
        late = whole & (self.row >= start)[:, None]
        return self.seen(start) & (self.row < start)[:, None], late, start


def periods(g: Grid, months: int) -> list[tuple[int, int]]:
    """(first decision, first decision after) of every test period of so many calendar months."""
    t = g.times
    at = np.flatnonzero(t >= pd.Timestamp(W["first_test"]))
    if not len(at):
        return []
    key = (t[at].year * 12 + t[at].month - 1).to_numpy() // months
    first = at[np.r_[True, np.diff(key) != 0]]
    return list(zip(first.tolist(), [*first[1:].tolist(), len(t)], strict=True))


# -------------------------------------------------------------------------------------- the walk
@dataclass
class Forecasts:
    """``z[schedule][model]``: rows of the table x holding times, NaN off the test period. Networks:
    the mean over the seeds; ``seeds`` has them one by one. ``mixed[model][group]``: forecasts of
    January's fits with one group of inputs dealt among the coins of the moment, at 00:00 UTC."""

    z: dict = field(default_factory=dict)
    seeds: dict = field(default_factory=dict)
    mixed: dict = field(default_factory=dict)
    log: list = field(default_factory=list)
    states: dict = field(default_factory=dict)       # (kind, first test month) -> state of seed 1


class Walk:
    def __init__(self, g: Grid, t: Table, shelf: Shelf, which=("M0", "M1", "M2"),
                 schedules=tuple(W["schedules"]), seeds: int | None = None,
                 device: str | None = None, talk: bool = True, importance: bool = True):
        self.g, self.t, self.shelf, self.which = g, t, shelf, tuple(which)
        self.schedules, self.importance = tuple(schedules), importance
        self.seeds, self.talk = seeds or CONFIG["seeds"], talk
        self.window = Window(g, t)
        self.nets = [k for k in self.which if k in md.NETS]
        self.tape = md.Tape(g, t, md.pick_device(device), "M2" in self.nets) if self.nets else None
        self.out = Forecasts()
        self.dealt = _dealt(t) if importance else None

    # ------------------------------------------------------------------------------- helpers
    def last_row(self, b: int) -> int:
        return int(self.g.rows[b - 1])

    def test_rows(self, a: int, b: int) -> np.ndarray:
        return np.flatnonzero((self.t.m >= a) & (self.t.m < b))

    def put(self, schedule: str, model: str, rows: np.ndarray, z: np.ndarray, column=None,
            seed: int | None = None) -> None:
        home = self.out.z if seed is None else self.out.seeds
        key = model if seed is None else (model, seed)
        table = home.setdefault(schedule, {}).setdefault(
            key, np.full((len(self.t.m), len(HOURS)), np.nan, dtype=np.float32))
        if column is None:
            table[rows] = z
        else:
            table[rows, column] = z

    def note(self, schedule, model, a, got, n) -> None:
        self.out.log.append({"schedule": schedule, "model": model,
                             "first_test": str(self.g.times[a].date()), "rows": int(n),
                             "setting": json.dumps(got.get("setting", {})),
                             "seconds": round(float(got["seconds"]), 1)})
        if self.talk and (schedule != "in the year" or got["seconds"] > 20):
            say(f"{schedule} {model} {self.g.times[a].date()} rows {n} "
                f"{got.get('setting', '')} {got['seconds']:.0f} s")

    # ------------------------------------------------------------------------- ridge and trees
    def table_choice(self, model: str, h: int, january: int) -> dict:
        c, first = HOURS.index(h), int(self.g.rows[january])

        def make():
            early, late, _ = self.window.split(first)
            choose = md.choose_ridge if model == "M0" else md.choose_trees
            return {"setting": choose(self.t.x, self.t.y[h], np.flatnonzero(early[:, c]),
                                      np.flatnonzero(late[:, c]))}
        return self.shelf.keep(f"choice_{model}_{h}_{first}", make)["setting"]

    def table_fit(self, model: str, h: int, setting: dict, a: int, b: int, january: bool) -> dict:
        """The fit whose first test decision is ``a``, with its forecasts up to ``b``."""
        c, first, rows = HOURS.index(h), int(self.g.rows[a]), self.test_rows(a, b)

        def make():
            own = np.flatnonzero(self.window.seen(first)[:, c])
            x, y = self.t.x[own], self.t.y[h][own]
            fitted = md.fit_ridge(x, y, setting["penalty"]) if model == "M0" else md.fit_trees(
                x, y, setting)

            def tell(z):
                return fitted(z) if len(z) else np.zeros(0)
            out = {"z": tell(self.t.x[rows]).astype(np.float32), "setting": setting, "n": len(own)}
            if january and self.importance:
                out["mixed"] = {}
                for group in GROUPS:
                    out["mixed"][group] = tell(self.mix(group, rows)[1]["x"]).astype(np.float32)
            return out
        return self.shelf.keep(f"fit_{model}_{h}_{first}_{self.last_row(b)}"
                               f"{'_j' if january and self.importance else ''}", make)

    def mix(self, group: str, rows: np.ndarray) -> tuple[np.ndarray, dict]:
        """(midnight rows of the test period, inputs with this group from another coin)."""
        k = rows[self.g.midnight[self.t.m[rows]]]
        cols = np.array([j for j, name in enumerate(self.t.groups) if name == group or (
            name == "marks" and group == "positioning")], dtype=int)
        other = self.dealt[k]
        x = self.t.x[k].copy()
        x[:, cols] = self.t.x[other][:, cols]
        return k, {"x": x, "columns": cols.tolist(), "rows": other, "bars": group == "bars"}

    # ------------------------------------------------------------------------------- networks
    def net_choice(self, kind: str, january: int) -> dict:
        first = int(self.g.rows[january])

        def make():
            early, late, _ = self.window.split(first)
            return {"setting": md.choose_net(
                kind, self.tape, self.t.m, np.flatnonzero(early.any(axis=1)), early,
                np.flatnonzero(late.any(axis=1)), late)}
        return self.shelf.keep(f"choice_{kind}_{first}", make)["setting"]

    def net_fit(self, kind: str, setting: dict, seed: int, a: int, b: int, january: bool) -> dict:
        first, rows = int(self.g.rows[a]), self.test_rows(a, b)

        def make():
            seen = self.window.seen(first)
            own = np.flatnonzero(seen.any(axis=1))
            net = md.fit_net(kind, self.tape, self.t.m, own, seen, setting, seed)
            out = {"z": md.predict(kind, net.net, self.tape, rows), "state": net.state(),
                   "setting": setting, "n": len(own)}
            if january and self.importance and seed == 1:
                out["mixed"] = {}
                for group in MIXED if kind == "M2" else GROUPS:
                    k, m = self.mix(group, rows)
                    out["mixed"][group] = md.predict(kind, net.net, self.tape, k, mix=m)
            return out
        return self.shelf.keep(f"fit_{kind}_s{seed}_{first}_{self.last_row(b)}"
                               f"{'_j' if january and self.importance else ''}", make)

    def net_update(self, kind: str, setting: dict, seed: int, before: dict, last: int, a: int,
                   b: int) -> dict:
        """``last``: first test decision of the fit it goes on from."""
        first, rows = int(self.g.rows[a]), self.test_rows(a, b)

        def make():
            seen, old = self.window.seen(first), self.window.seen(int(self.g.rows[last]))
            fresh = np.flatnonzero((seen & ~old).any(axis=1))
            done = np.setdiff1d(np.flatnonzero(old.any(axis=1)), fresh)
            net = md.update_net(kind, self.tape, before["state"], setting, seed, first, fresh, done,
                                seen)
            return {"z": md.predict(kind, net.net, self.tape, rows), "state": net.state(),
                    "setting": setting, "n": len(fresh)}
        return self.shelf.keep(f"update_{kind}_s{seed}_{first}_{self.last_row(b)}", make)

    # --------------------------------------------------------------------------- the schedules
    def run(self) -> Forecasts:
        years = periods(self.g, W["schedules"]["yearly"])
        for start, stop in years:
            for model in (m for m in self.which if m in TABLES):
                for c, h in enumerate(HOURS):
                    setting = self.table_choice(model, h, start)
                    self._table_year(model, h, c, setting, start, stop)
            for kind in self.nets:
                self._net_year(kind, self.net_choice(kind, start), start, stop)
        return self._finish()

    def _table_year(self, model, h, c, setting, start, stop) -> None:
        """One fit for every decision at which some schedule fits again, whatever its schedule."""
        spans = [(name, a, b) for name in dict.fromkeys(("yearly", *self.schedules))
                 for a, b in periods(self.g, W["schedules"][name]) if start <= a < stop]
        for first in sorted({a for _, a, _ in spans}):
            last = max(b for _, a, b in spans if a == first)
            got = self.table_fit(model, h, setting, first, last, first == start)
            rows = self.test_rows(first, last)
            for name, a, b in spans:
                if a == first:
                    own = self.t.m[rows] < b
                    self.put(name, model, rows[own], got["z"][own], c)
            if first == start:
                self._keep_mixed(model, got, rows, c)
            self.note("yearly" if first == start else "in the year", f"{model} {h}h", first, got,
                      got["n"])

    def _keep_mixed(self, model, got, rows, column=None) -> None:
        k = rows[self.g.midnight[self.t.m[rows]]]
        for group, z in got.get("mixed", {}).items():
            table = self.out.mixed.setdefault(model, {}).setdefault(
                group, np.full((len(self.t.m), len(HOURS)), np.nan, dtype=np.float32))
            if column is None:
                table[k] = z
            else:
                table[k, column] = z

    def _net_year(self, kind, setting, start, stop) -> None:
        wanted = [s for s in self.schedules if s != "yearly" and (
            kind == "M2" or s in CONFIG["dense"]["schedules"])]
        rows = self.test_rows(start, stop)
        first = {}
        for seed in range(1, self.seeds + 1):
            got = first[seed] = self.net_fit(kind, setting, seed, start, stop, True)
            self.put("yearly", kind, rows, got["z"], seed=seed)
            self.note("yearly", f"{kind} seed {seed}", start, got, got["n"])
            if seed == 1:
                self._keep_mixed(kind, got, rows)
                self.out.states[kind, str(self.g.times[start].date())[:7]] = got["state"]
        for name in wanted:
            spans = [p for p in periods(self.g, W["schedules"][name]) if start <= p[0] < stop]
            many = self.seeds if name == "monthly" else min(CONFIG["seeds_quarterly"], self.seeds)
            for seed in range(1, many + 1):
                before, last = first[seed], start
                for a, b in spans:
                    own = self.test_rows(a, b)
                    if a == start:
                        self.put(name, kind, own, before["z"][np.isin(rows, own)], seed=seed)
                        continue
                    if name == "monthly":
                        got = self.net_update(kind, setting, seed, before, last, a, b)
                        before, last = got, a
                    else:
                        got = self.net_fit(kind, setting, seed, a, b, False)
                    self.put(name, kind, own, got["z"], seed=seed)
                    self.note(name, f"{kind} seed {seed}", a, got, got["n"])

    def _finish(self) -> Forecasts:
        for schedule, own in self.out.seeds.items():
            for kind in {k for k, _ in own}:
                every = [z for (k, _), z in own.items() if k == kind]
                self.out.z.setdefault(schedule, {})[kind] = np.mean(every, axis=0)
        return self.out


def _dealt(t: Table) -> np.ndarray:
    """For every row another row of the same decision (a seeded deal of the coins)."""
    rng = np.random.default_rng(1)
    order = np.lexsort((rng.random(len(t.m)), t.m))
    out = np.empty(len(t.m), dtype=int)
    out[np.arange(len(t.m))] = order                       # rows of a decision stand together
    return out


def same_seeds(f: Forecasts, kind: str, seeds: int) -> np.ndarray | None:
    """The yearly forecast from the first ``seeds`` seeds only."""
    own = f.seeds.get("yearly", {})
    every = [own[kind, s] for s in range(1, seeds + 1) if (kind, s) in own]
    return np.mean(every, axis=0) if every else None
