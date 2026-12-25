"""Walk-forward: which sessions a fit may see, the readers, their forecasts.

A fit for the test sessions from row r uses column c of day t only if its last price lies before r:
t + reach(c) < r, and for returns over H sessions t <= r - (H + 2). Inside that window the last 15%
of the sessions choose the learning rate (or the penalty) and stop the training; between the two
parts the same rule holds. No fit is ever judged on what stopped it.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from tests_x_rs_short_map.settings import CONFIG as SISTER

from . import models as m
from . import targets as tg
from .pictures import Tape
from .settings import CONFIG

W, FIT = CONFIG["walk"], CONFIG["fit"]
EXIT = tg.COLUMNS.index("exit")


@dataclass
class World:
    """All tables of one universe. ``y``: day x stock x columns (``targets.COLUMNS``); ``x``: the
    plain numbers of L0; ``more``: those E0 adds; ``half``: enough half-hours for L3."""

    days: pd.DatetimeIndex
    use: np.ndarray
    y: np.ndarray
    x: np.ndarray
    tape: Tape
    more: np.ndarray | None = None
    half: np.ndarray | None = None
    notes: dict = field(default_factory=dict)


def test_rows(days: pd.DatetimeIndex) -> np.ndarray:
    """Every fifth session, on the sister map's grid, from the first test year."""
    first = int(days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    rows = np.arange(first, len(days), W["step"])
    return rows[days[rows] >= pd.Timestamp(W["first_test"])]


def periods(days: pd.DatetimeIndex, months: int) -> list[tuple[int, int]]:
    """(first row, row after the last) of each stretch between two refits."""
    first = int(days.searchsorted(pd.Timestamp(W["first_test"])))
    n = (days.year * 12 + days.month - 1).to_numpy() // months
    cuts = [first, *(first + 1 + np.flatnonzero(np.diff(n[first:]) > 0)), len(days)]
    return [(int(a), int(b)) for a, b in zip(cuts, cuts[1:], strict=False) if b > a]


def rows_before(y: np.ndarray, use: np.ndarray, first: int, stop: int,
                step: int = 1) -> m.Rows:
    """Samples of the sessions first .. stop-1 with every answer that needs a price of row
    ``stop`` or later taken out."""
    t, i = np.nonzero(use[first:stop:step])
    t = first + t * step
    z = y[t, i].copy()
    for c in range(z.shape[1]):
        z[t + tg.REACH[c] >= stop, c] = np.nan
    keep = np.isfinite(z).any(axis=1)
    return m.Rows(t[keep], i[keep], z[keep])


def split(y: np.ndarray, use: np.ndarray, first: int, stop: int) -> tuple[m.Rows, m.Rows]:
    """(training rows, checking rows) of the window first .. stop-1. ``stop``: first test row."""
    last = stop - 1 - int(tg.REACH[:len(CONFIG["horizons"])].min())      # last usable session
    check = last + 1 - int(round((last + 1 - first) * FIT["validation"]))
    return (rows_before(y, use, first, check),
            rows_before(y, use, check, stop, FIT["validation_stride"]))


def fit_nets(reader: m.Reader, w: World, first: int, stop: int, seeds: list, starts: dict | None,
             small: dict | None = None, use: np.ndarray | None = None,
             keep: Shelf | None = None, name: str = "") -> tuple[dict, list]:
    """One network per seed. The learning rate is chosen with the first seed. ``keep``: every
    single fit is stored under ``name`` as soon as it is finished."""
    fit, check = split(w.y, w.use if use is None else use, first, stop)
    factor = CONFIG["pretrain"]["fine_tune_factor"] if starts else 1.0
    rates = small["rates"] if small else FIT["rates"]
    kwargs = {"small": small, "most_epochs": small["most_epochs"] if small else None}
    nets, log = {}, []

    def one(rate, seed):
        return shelved_fit(keep, f"{name}_s{seed}_r{rate}", reader, w.tape.where, small,
                           lambda: m.train(reader, w.tape, fit, check, rate * factor, seed,
                                           starts[seed] if starts else None, **kwargs))

    tried = [(r, *one(r, seeds[0])) for r in rates]
    rate, nets[seeds[0]], _ = min(tried, key=lambda x: x[2]["loss"])
    log += [x[2] | {"grid": True} for x in tried]
    for s in seeds[1:]:
        nets[s], info = one(rate, s)
        log.append(info)
    return nets, log


def pretrain(reader: m.Reader, w: World, seeds: list, say=print, small=None,
             keep: Shelf | None = None, name: str = "") -> dict:
    """Networks trained on the S&P 500 members alone, all years, the last 15% to stop."""
    fit, check = split(w.y, w.use, 0, len(w.days))
    out = {}
    for s in seeds:
        out[s], info = shelved_fit(
            keep, f"{name}_s{s}", reader, w.tape.where, small,
            lambda s=s: m.train(reader, w.tape, fit, check, CONFIG["pretrain"]["rate"], s,
                                small=small, most_epochs=small["most_epochs"] if small else None))
        say(f"  pre-trained {reader.name} seed {s}: {info['epochs']} epochs")
    return out


# ---------------------------------------------------------------------------------- the store
FIT_FILES = ("models.py", "pictures.py", "targets.py", "walk.py", "levels.py", "patterns.py",
             "library.py", "data.py", "study.py")
CHECK_FILES = (*FIT_FILES, "evaluate.py", "books.py", "fake.py", "run_patterns.py")
# what is taken over from the sister map: universe, outcomes, statistics, made-up panels, costs
SISTER_FILES = ("data.py", "measures.py", "evaluate.py", "fake.py")


def code_key(files: tuple = FIT_FILES, data: str = "") -> str:
    """Hash of the config and the code. The data versions are left out of it and come in through
    ``data``, so that writing the version of the minute archive leaves the noise check valid."""
    here = Path(__file__).resolve().parent
    own = {k: v for k, v in CONFIG.items() if k not in ("minute_version", "data_versions")}
    text = data.encode() + json.dumps(own, sort_keys=True, default=str).encode()
    sister = here.parent / "tests_x_rs_short_map"
    own = {k: v for k, v in SISTER.items() if k not in ("minute_version", "data_versions")}
    text += json.dumps(own, sort_keys=True, default=str).encode()
    paths = [*(here / f for f in files), *(sister / f for f in SISTER_FILES)]
    return hashlib.sha256(text + b"".join(p.read_bytes() for p in paths)).hexdigest()[:10]


class Shelf:
    """Finished fits by name in a private folder, so that a stopped run goes on where it was. The
    name holds a hash of the config, the code of the readers and the data; None: keep nothing."""

    def __init__(self, folder: Path | None, data: str = ""):
        self.folder, self.key = folder, code_key(FIT_FILES, data)
        if folder is not None:
            folder.mkdir(parents=True, exist_ok=True)

    def path(self, name: str) -> Path | None:
        return None if self.folder is None else self.folder / f"{name}_{self.key}.pt"

    def get(self, name: str):
        p = self.path(name)
        return None if p is None or not p.exists() else torch.load(p, weights_only=True)

    def put(self, name: str, what) -> None:
        if self.folder is not None:
            part = self.path(name).with_suffix(".part")
            torch.save(what, part)
            part.replace(self.path(name))

    def drop(self, start: str) -> None:
        if self.folder is not None:
            for p in self.folder.glob(f"{start}*_{self.key}.pt"):
                p.unlink()


def shelved_fit(shelf: Shelf | None, name: str, reader: m.Reader, where, small, make):
    """One network and its log, from the shelf if this very fit was finished before."""
    if shelf is None:
        return make()
    nets, log = shelved_nets(shelf, name, reader, [0], where, small,
                             lambda: (lambda net, info: ({0: net}, info))(*make()))
    return nets[0], log


def shelved_nets(shelf: Shelf, name: str, reader: m.Reader, seeds, where, small, make):
    got = shelf.get(name)
    if got is None:
        nets, log = make()
        shelf.put(name, {"nets": {s: {k: v.cpu() for k, v in n.state_dict().items()}
                                  for s, n in nets.items()}, "log": json.dumps(log)})
        shelf.drop(f"{name}_s")                             # its single fits, now in this file
        return nets, log
    nets = {}
    for s in seeds:
        nets[s] = reader.net(small).to(where)
        nets[s].load_state_dict(got["nets"][s])
    return nets, json.loads(got["log"])


# ------------------------------------------------------------------------------- the forecasts
@dataclass
class Forecast:
    """``z``: day x stock x outputs, mean over the seeds, NaN off the test rows. ``nets``: per
    refit (first row, row after the last, {seed: net})."""

    z: np.ndarray
    log: list
    nets: list


def seen_by(kind: str, w: World) -> np.ndarray:
    """The stock-days a model is fitted and read on. L3, the engine and its baselines only where
    there are enough half-hour bars: whether a stock has any must not become a signal."""
    return w.use & w.half if kind in ("half_hour", "engine") else w.use


def learn(reader: m.Reader, w: World, months: int, seeds: list, shelf: Shelf,
          starts: dict | None = None, tag: str = "", small: dict | None = None,
          say=print) -> Forecast:
    rows = test_rows(w.days)
    use = seen_by(reader.kind, w)
    z = np.full((*w.use.shape, reader.outputs), np.nan, dtype=np.float32)
    logs, kept = [], []
    begin = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    for a, b in periods(w.days, months):
        name = f"{reader.name}{tag}_{w.days[a]:%Y%m}_{months}"
        nets, log = shelved_nets(
            shelf, name, reader, seeds, w.tape.where, small,
            lambda a=a, name=name: fit_nets(reader, w, begin, a, seeds, starts, small, use,
                                            shelf, name))
        own = rows[(rows >= a) & (rows < b)]
        t, i = np.nonzero(use[own])
        t = own[t]
        z[t, i] = forecast(reader, nets, w.tape, t, i)
        logs.append({"from": str(w.days[a].date()), "fits": log})
        kept.append((a, b, nets))
        say(f"  {name}: {sum(x['epochs'] for x in log)} epochs in {len(log)} fits")
    return Forecast(z, logs, kept)


def forecast(reader: m.Reader, nets: dict, tape: Tape, t, i) -> np.ndarray:
    out = 0
    for net in nets.values():
        z = m.predict(reader, net, tape, t, i)
        out = out + (m.to_probabilities(z) if reader.kind == "engine" else z)
    return out / len(nets)


def linear(w: World, months: int) -> Forecast:
    """L0: the ridge on the six plain numbers."""
    rows, k = test_rows(w.days), len(CONFIG["horizons"])
    z = np.full((*w.use.shape, k), np.nan, dtype=np.float32)
    begin, logs = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"]))), []
    for a, b in periods(w.days, months):
        weights, info = m.ridge(w.x, *split(w.y, w.use, begin, a), list(range(k)))
        own = rows[(rows >= a) & (rows < b)]
        t, i = np.nonzero(w.use[own])
        t = own[t]
        z[t, i] = np.column_stack([w.x[t, i], np.ones(len(t))]) @ weights
        logs.append({"from": str(w.days[a].date()), "chosen": info,
                     "weights": weights.tolist()})
    return Forecast(z, logs, [])


def engine_baseline(w: World, months: int) -> Forecast:
    """E0: ridge (returns, moves) and logistic regression (exit, formation) on plain numbers, on
    every fifth session of the window."""
    use = seen_by("engine", w)
    x = np.concatenate([w.x, w.more], axis=2)
    rows, n_ret = test_rows(w.days), len(CONFIG["horizons"])
    z = np.full((*w.use.shape, len(m.OUTPUTS)), np.nan, dtype=np.float32)
    begin, logs = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"]))), []
    linear_columns = [*range(n_ret), *range(EXIT + 1, EXIT + 1 + len(tg.MOVES))]
    first_formed = EXIT + 1 + len(tg.MOVES)
    for a, b in periods(w.days, months):
        fit, check = split(w.y, use, begin, a)
        k = fit.t % FIT["stride"] == 0
        fit = m.Rows(fit.t[k], fit.i[k], fit.y[k])
        weights, info = m.ridge(x, fit, check, linear_columns)
        own = rows[(rows >= a) & (rows < b)]
        t, i = np.nonzero(use[own])
        t = own[t]
        xx = x[t, i].astype(float)
        out = np.full((len(t), len(m.OUTPUTS)), np.nan)
        got = np.column_stack([xx, np.ones(len(t))]) @ weights
        out[:, :n_ret] = got[:, :n_ret]
        out[:, n_ret + 3: n_ret + 3 + len(tg.MOVES)] = got[:, n_ret:]
        out[:, n_ret: n_ret + 3] = m.logistic(x, fit, check, EXIT, [0, 1, 2])(xx)
        for j in range(len(tg.FORMED)):
            p = m.logistic(x, fit, check, first_formed + j, [0, 1])(xx)[:, 1]
            out[:, n_ret + 3 + len(tg.MOVES) + j] = p
        z[t, i] = out
        logs.append({"from": str(w.days[a].date()), "chosen": info})
    return Forecast(z, logs, [])


def boosted_forecast(w: World, months: int, x: np.ndarray, kind: str = "daily") -> Forecast:
    """The curved learner of the noise check at real size: 5-session returns from plain numbers."""
    use, rows = seen_by(kind, w), test_rows(w.days)
    z = np.full((*w.use.shape, len(CONFIG["horizons"])), np.nan, dtype=np.float32)
    begin = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    for a, b in periods(w.days, months):
        fit, check = split(w.y, use, begin, a)
        k = fit.t % FIT["stride"] == 0
        f = m.boosted_returns(x, m.Rows(fit.t[k], fit.i[k], fit.y[k]), check, [0])
        own = rows[(rows >= a) & (rows < b)]
        t, i = np.nonzero(use[own])
        z[own[t], i, 0] = f(x[own[t], i].astype(float))[:, 0]
    return Forecast(z, [], [])


def curved_baseline(w: World, months: int, names: list) -> Forecast:
    """The curved E0: boosted trees on exactly the numbers of E0, for the exit and for ``names``
    among the formation columns. What it gains on E0 is curvature of known numbers, no sight of
    the chart."""
    use, x = seen_by("engine", w), np.concatenate([w.x, w.more], axis=2)
    rows, z = test_rows(w.days), np.full((*w.use.shape, len(m.OUTPUTS)), np.nan, dtype=np.float32)
    begin, logs = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"]))), []
    for a, b in periods(w.days, months):
        fit, check = split(w.y, use, begin, a)
        k = fit.t % FIT["stride"] == 0
        fit = m.Rows(fit.t[k], fit.i[k], fit.y[k])
        own = rows[(rows >= a) & (rows < b)]
        t, i = np.nonzero(use[own])
        t = own[t]
        for name in ("exit", *names):
            classes = [0, 1, 2] if name == "exit" else [0, 1]
            p = m.boosted(x, fit, check, tg.COLUMNS.index(name), classes)(x[t, i].astype(float))
            if name == "exit":
                at = m.OUTPUTS.index("exit_up")
                z[t, i, at: at + 3] = p
            else:
                z[t, i, m.OUTPUTS.index(name)] = p[:, 1]
        logs.append({"from": str(w.days[a].date())})
    return Forecast(z, logs, [])


def base_rates(w: World, months: int = 12) -> list[dict]:
    """Per refit: how often each question was answered yes in the training part, and which
    patterns are too rare to learn."""
    begin, out = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"]))), []
    for a, _ in periods(w.days, months):
        y = split(w.y, seen_by("engine", w), begin, a)[0].y
        e, f = y[:, EXIT], y[:, -len(tg.FORMED):]
        yes = np.nansum(f, axis=0)
        out.append({"from": str(w.days[a].date()), "rows": len(y),
                    "exit": {k: float((e == j).sum() / max(np.isfinite(e).sum(), 1))
                             for j, k in enumerate(("up", "down", "none"))},
                    "formed": {n: {"yes": int(c), "rate": float(r)}
                               for n, c, r in zip(tg.FORMED, yes, m.rates(y), strict=True)},
                    "not_learnable": [n for n, c in zip(tg.FORMED, yes, strict=True)
                                      if c < CONFIG["formation"]["least_events"]]})
    return out
