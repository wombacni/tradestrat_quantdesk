"""Walk-forward: networks fitted in full each January and updated each month, the plain numbers
fitted again each month.

A fit made at row r uses the answer of bar t only if its last price lies before r (the parent's
``rows_before``; the longest answer, the move after an exit, reaches 31 bars). The test bars of a
month begin at r. In January the learning rate and the epochs are chosen on the last 15% of the
window, behind the same gap. The 1-hour networks of the pre-training stop at the same January.
"""

from __future__ import annotations

import gc
import warnings
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from tests_chart_patterns import models as m
from tests_chart_patterns import targets as tg
from tests_chart_patterns import walk
from tests_chart_patterns.settings import CONFIG as PARENT

from . import nets as en
from .inputs import FIRST_FORMED, IDLE, SIGNED_NUMBERS, Cells
from .settings import CONFIG, code_state
from .study import World

W, FIT = CONFIG["walk"], m.FIT
GAP = int(tg.REACH.max())                                   # 31 bars
EXIT = walk.EXIT
UP = m.OUTPUTS.index("exit_up")
FEW = UP + 3                                                # returns and exit come first
HEAD = PARENT["formation"]["headline"]
FORMED = len(m.OUTPUTS) - len(tg.FORMED)                    # first formation output
HEADLINE = [k for k, n in enumerate(tg.FORMED) if n.endswith(f"_{HEAD}") and k not in IDLE]


class Shelf(walk.Shelf):
    """The parent's shelf of finished fits under this test's own hash of code, settings and data."""

    def __init__(self, folder, data: str = ""):
        super().__init__(folder)
        self.key = f"{code_state()[:10]}{'_' + data.split('@')[-1] if data else ''}"

    def has(self, name: str) -> bool:
        path = self.path(name)
        return path is not None and path.exists()


# ------------------------------------------------------------------------------------ the dates
def begins(days: pd.DatetimeIndex, year: int, month: int = 1) -> int:
    """First bar that ends at or after the month's first midnight: its signal belongs to it."""
    return int(days.searchsorted(pd.Timestamp(year=year, month=month, day=1)))


def months(days: pd.DatetimeIndex, year: int) -> list[tuple[int, int]]:
    cuts = [begins(days, year, k) for k in range(1, 13)] + [begins(days, year + 1)]
    return [(a, b) for a, b in zip(cuts, cuts[1:], strict=False) if b > a]


def test_rows(days: pd.DatetimeIndex) -> np.ndarray:
    first, last = W["test_years"][0], W["test_years"][-1]
    return np.arange(begins(days, first), begins(days, last + 1))


test_rows.__test__ = False


def start_of(w: World) -> int:
    some = np.flatnonzero(w.use.any(axis=1))
    return int(some[0]) if len(some) else 0


def month_rows(w: World, first: int, before: int, stop: int, seed: int) -> m.Rows:
    """Rows of the update at ``stop`` when the last fit was made at ``before``: every bar with an
    answer that has become known since, and three times as many drawn from the bars before."""
    cut = max(first, before - GAP)
    new = walk.rows_before(w.y, w.use, cut, stop)
    t, i = np.nonzero(w.use[first:cut])
    rng = np.random.default_rng([seed, stop])
    k = rng.choice(len(t), min(len(t), W["update"]["old"] * len(new.t)), replace=False)
    t, i = t[k] + first, i[k]
    return m.Rows(np.r_[new.t, t], np.r_[new.i, i], np.concatenate([new.y, w.y[t, i]]))


# --------------------------------------------------------------------------------- the networks
@dataclass
class Forecast:
    """``z``: outputs of the used test bars, mean over the seeds. ``first``: returns and exit alone,
    over the first seeds, as many as the engine without signed volume has. ``nets``: per stretch
    (first row, row after the last, :class:`Kept`)."""

    z: Cells
    first: Cells
    log: list
    nets: list


class Kept(Mapping):
    """Networks by seed off the chip: on the shelf's disk, or in the main memory where there is no
    shelf. One is loaded when it is asked for."""

    def __init__(self, reader: en.Reader, small, where):
        self.how, self.own = (reader, small, where), {}

    def keep(self, seed: int, net, shelf, name: str, key: int = 0) -> None:
        """``name``, ``key``: where the shelf holds it."""
        self.own[seed] = (shelf, name, key) if shelf.has(name) else {
            k: v.detach().to("cpu", copy=True) for k, v in net.state_dict().items()}

    def __getitem__(self, seed: int):
        (reader, small, where), state = self.how, self.own[seed]
        if isinstance(state, tuple):
            shelf, name, key = state
            state = shelf.get(name)["nets"][key]
        net = reader.net(small)
        net.load_state_dict(state)
        return net.to(where)

    def __iter__(self):
        return iter(self.own)

    def __len__(self) -> int:
        return len(self.own)


def release() -> None:
    gc.collect()
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()


def pretrain(readers: list, make, where, shelf=None, small=None, say=print) -> dict:
    """Name of the reader -> year -> 1-hour networks of the window that ends with the year before.
    ``readers``: (reader, seeds). ``make`` cuts the 1-hour charts; they are not cut where every
    network is on the shelf, and freed when this returns: nothing else needs them."""
    shelf, hourly, out = shelf or Shelf(None), None, {}
    for reader, seeds in readers:
        for year in W["test_years"]:
            kept = out.setdefault(reader.name, {}).setdefault(year, Kept(reader, small, where))
            for s in seeds[: W["pretrain_seeds"]]:          # O13: later seeds start there too
                name, net = f"{reader.name}_h1_{year}_s{s}", None
                if not shelf.has(name):
                    hourly = make() if hourly is None else hourly
                    fit, check = walk.split(hourly.y, hourly.use, start_of(hourly),
                                            begins(hourly.days, year))
                    net, info = walk.shelved_fit(
                        shelf, name, reader, where, small,
                        lambda s=s, r=reader, f=fit, c=check, tape=hourly.tape: m.train(
                            r, tape, f, c, PARENT["pretrain"]["rate"], s, small=small,
                            most_epochs=small["most_epochs"] if small else W["pretrain_epochs"]))
                    say(f"  {name}: {info['epochs']} epochs")
                kept.keep(s, net, shelf, name)
    del hourly
    release()
    return out


def january(reader, w: World, size: str, year: int, seeds, starts, shelf, small, say) -> tuple:
    a, name = begins(w.days, year), f"{reader.name}_{size}_{year}"
    nets, log = walk.shelved_nets(
        shelf, name, reader, seeds, w.tape.where, small,
        lambda: walk.fit_nets(reader, w, start_of(w), a, seeds, starts, small, None, shelf, name))
    say(f"  {name}: {sum(x['epochs'] for x in log)} epochs in {len(log)} fits")
    return nets, log


def through_the_year(reader, w: World, size: str, year: int, nets: dict, log: list, out: Forecast,
                     shelf, small, say) -> None:
    """Forecasts of one test year; before each later month the networks take in the last one."""
    rate = [x["rate"] for x in log if not x.get("grid")] or [min(log, key=lambda x: x["loss"])
                                                            ["rate"]]
    first, stretches = start_of(w), months(w.days, year)
    places = {s: (f"{reader.name}_{size}_{year}", s) for s in nets}
    scale = en.entropy(m.rates(walk.split(w.y, w.use, first, stretches[0][0])[0].y))
    moves = not small or small.get("updates", True)
    few = len(W["seeds_minus"]) if not small else len(small["seeds_minus"])
    for k, (a, b) in enumerate(stretches):
        if k and moves:
            before, new = stretches[k - 1][0], {}
            rows = None
            for s, net in nets.items():
                def make(s=s, net=net, before=before, a=a):
                    nonlocal rows
                    rows = month_rows(w, first, before, a, 1) if rows is None else rows
                    return en.update(reader, net, w.tape, rows, scale,
                                     rate[0] * W["update"]["rate"], s)
                places[s] = f"{reader.name}_{size}_{year}u{k + 1:02d}_s{s}", 0
                new[s], info = walk.shelved_fit(shelf, places[s][0], reader, w.tape.where, small,
                                                make)
            nets = new
        t, i = np.nonzero(w.use[a:b])
        t, total = t + a, 0.0
        if not len(t):
            continue
        for n, net in enumerate(nets.values(), 1):
            total = total + m.to_probabilities(m.predict(reader, net, w.tape, t, i))
            if n == min(few, len(nets)):
                out.first.fill(t, i, total[:, :FEW] / n)
        out.z.fill(t, i, total / len(nets))
        kept = Kept(reader, small, w.tape.where)
        for s, net in nets.items():
            kept.keep(s, net, shelf, *places[s])
        out.nets.append((a, b, kept))
    out.log.append({"size": size, "year": year, "fits": log})
    say(f"  {reader.name} {size} {year}: forecasts done")


def empty(w: World) -> Forecast:
    use, rows = np.zeros_like(w.use), test_rows(w.days)
    use[rows] = w.use[rows]
    return Forecast(Cells(use, len(m.OUTPUTS)), Cells(use, FEW), [], [])


def networks(reader: en.Reader, begun: dict | None, worlds: dict, seeds: list, shelf=None,
             small=None, say=print) -> dict:
    """Bar size -> forecast. ``begun``: the pre-trained networks by year (:func:`pretrain`). The
    4-hour networks start from those of the same window, the daily ones from the 4-hour ones as
    fitted in the same January."""
    out, shelf = {size: empty(w) for size, w in worlds.items()}, shelf or Shelf(None)
    for year in W["test_years"]:
        starts = None
        if begun is not None:
            own = list(begun[year])
            starts = {s: begun[year][own[k % len(own)]] for k, s in enumerate(seeds)}
        for size, w in worlds.items():
            nets, log = january(reader, w, size, year, seeds, starts, shelf, small, say)
            through_the_year(reader, w, size, year, nets, log, out[size], shelf, small, say)
            starts = nets
        del nets, starts
        release()
    return out


# ---------------------------------------------------------------------------- the plain numbers
def numbers(w: World, signed: bool = True) -> np.ndarray:
    more = w.more
    if not signed:
        more = more.copy()
        more[:, :, SIGNED_NUMBERS] = 0
    return np.concatenate([w.x, more], axis=2)


def _logit(c: float) -> LogisticRegression:
    return LogisticRegression(C=c, solver="newton-cholesky", max_iter=100)


def plain(w: World, signed: bool = True, columns: list | None = None, trees: bool = False,
          narrow: bool = False) -> Cells:
    """E0 (``signed`` False: E0-minus): logistic regression on the plain numbers for the exit and
    ``columns`` of the formation head, on every fifth bar. The strength is chosen each January on
    the end of the window, then the regression is fitted every month on all that is known.
    ``trees``: the parent's boosted trees instead, fitted each January. ``narrow``: keep the outputs
    up to the exit only (E0-minus is read on nothing else)."""
    x, first, rows = numbers(w, signed), start_of(w), test_rows(w.days)
    use = np.zeros_like(w.use)
    use[rows] = w.use[rows]
    out, every = Cells(use, FEW if narrow else len(m.OUTPUTS)), FIT["stride"]
    asked = [(EXIT, UP, [0, 1, 2]), *((FIRST_FORMED + k, FORMED + k, [0, 1])
                                      for k in (HEADLINE if columns is None else columns))]
    for year in W["test_years"]:
        stretches = months(w.days, year)
        fit, check = walk.split(w.y, w.use, first, stretches[0][0])
        k = fit.t % every == 0
        fit = m.Rows(fit.t[k], fit.i[k], fit.y[k])
        if trees:
            t, i = np.nonzero(w.use[stretches[0][0]: stretches[-1][1]])
            t = t + stretches[0][0]
            for column, at, classes in asked:
                p = m.boosted(x, fit, check, column, classes)(x[t, i].astype(float))
                _put(out, t, i, at, p, classes)
            continue
        strength = {}
        for a, b in stretches:
            known = walk.rows_before(w.y, w.use, first, a, 1)
            k = known.t % every == 0
            known = m.Rows(known.t[k], known.i[k], known.y[k])
            t, i = np.nonzero(w.use[a:b])
            t = t + a
            if not len(t):
                continue
            xx = x[t, i].astype(float)
            for column, at, classes in asked:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    if column not in strength:
                        strength[column] = best_strength(x, fit, check, column, classes)
                    f = m.choose_model(x, known, check, column, classes, [_logit(strength[column])])
                _put(out, t, i, at, f(xx), classes)
    return out


def best_strength(x, fit, check, column: int, classes: list) -> float:
    """The strength with the smallest log loss on the end of the window."""
    y = check.y[:, column]
    ok = np.isfinite(y)
    z, found = x[check.t[ok], check.i[ok]].astype(float), []
    for c in PARENT["logistic"]["strengths"]:
        p = m.choose_model(x, fit, check, column, classes, [_logit(c)])(z)
        p = p[np.arange(len(p)), y[ok].astype(int)] if len(p) else np.ones(1)
        found.append((float(-np.log(np.maximum(p, 1e-9)).mean()), c))
    return min(found)[1]


def _put(out: Cells, t, i, at: int, p: np.ndarray, classes: list) -> None:
    row = out.place[t, i]
    if len(classes) == 3:
        out.data[row, at: at + 3] = p
    else:
        out.data[row, at] = p[:, 1]


def rare(w: World) -> list[str]:
    """Patterns with fewer than 300 positive coin-bars in the training part of some window."""
    out = {tg.FORMED[k] for k in IDLE}
    for year in W["test_years"]:
        y = walk.split(w.y, w.use, start_of(w), begins(w.days, year))[0].y[:, FIRST_FORMED:]
        count = np.nansum(y, axis=0)
        out |= {n for n, c in zip(tg.FORMED, count, strict=True)
                if c < PARENT["formation"]["least_events"]}
    return sorted(out)
