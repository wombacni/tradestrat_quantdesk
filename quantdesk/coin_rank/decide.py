"""Steps 1 to 5 of the rule for the decisions of a day, by the frozen functions, and the file in
which each decision is kept: written once, before the week it speaks of is over, and never computed
again.

``decisions/<date>T<hour>.csv``: one row for each coin of step 1 with the three forecasts, the
perpetual, the final score and the side (1 best fifth, -1 worst, 0 none; empty: no perpetual that
may be traded). The first line says which models, which tables and when.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .frozen import ev, ft, rd, states, wi
from .pull import CFG
from .window import Inputs

H = pd.Timedelta(hours=1)
MODELS = ("M0", "M1", "M2")
FIELDS = ("coin", "perpetual", *MODELS, "score", "side")


class NoModel(RuntimeError):
    """The models of a year are not there, or their file fails a check."""


class Models:
    """The kept models by year: ``<folder>/<year>/states.npz``; ``sum.txt`` beside it holds the
    file's sha256."""

    def __init__(self, folder: Path, made_up: bool = False):
        self.folder, self.made_up, self.have = folder, made_up, {}

    def of(self, t: pd.Timestamp) -> states.States:
        year = t.year
        if year not in self.have:
            f = self.folder / str(year) / "states.npz"
            total = f.with_name("sum.txt")
            if not f.exists():
                raise NoModel(f"the models of {year} are not there yet")
            if not total.exists():
                raise NoModel(f"the models of {year} came without their sum")
            try:
                s = states.load(f, None if self.made_up else year, total.read_text().split()[0],
                                self.made_up)
            except (states.BadStates, OSError, ValueError, KeyError, IndexError) as exc:
                raise NoModel(f"the file of the models of {year} fails a check") from exc
            self.have[year] = s
        s = self.have[year]
        if not self.made_up and t < pd.Timestamp(s.header["first_decision"]):
            raise NoModel(f"the models of {year} may not be used yet")
        return s


@dataclass
class Decision:
    time: pd.Timestamp
    rows: list                                         # dicts of FIELDS
    note: dict


def forecasts(p: Inputs, s: states.States) -> dict[str, np.ndarray]:
    """Every row of the inputs through the kept models, on the processor."""
    from tests_crypto_models import models as md

    if list(p.t.names) != list(s.header["inputs"]):
        raise NoModel("the models were made for other inputs")
    tape = md.Tape(p.g, p.t, md.pick_device("cpu"))
    try:
        return s.over_tape(p.t.x, tape, np.arange(len(p.t.m)))
    except (states.BadStates, RuntimeError, KeyError) as exc:
        raise NoModel(f"the models of {s.header['year']} do not run: {type(exc).__name__}") from exc


def score(z: dict, use: np.ndarray, vol: np.ndarray, beta: np.ndarray, time: pd.Timestamp
          ) -> np.ndarray:
    """Steps 2 and 3 for one decision (1 x coins). Equal scores go in a random order drawn from the
    time of the decision alone; the read drew one order for all its decisions at once."""
    order = np.random.default_rng([ev.BASE["seed"], int(time.timestamp())]).permutation(
        use.shape[1])
    mix = np.mean([ft.ranks(z[m], use) for m in MODELS], axis=0)
    v, b = ft.ranks(vol, use), ft.ranks(beta, use)
    got = ev.neutral(mix[:, order], use[:, order], [x[:, order] for x in (v, v * v, b)])
    out = np.empty(got.shape, dtype=np.float32)
    out[:, order] = got
    return out


def choose(p: Inputs, z: dict[str, np.ndarray], wanted: list, note: dict) -> list[Decision]:
    """The decisions ``wanted`` (times). ``z``: forecasts in the rows of the inputs."""
    g, um, out = p.g, p.w.um, []
    table = {m: p.t.spread(z[m], g.use.shape).astype(np.float32) for m in MODELS}
    pick = np.where(g.use, wi.picked(p.w, g.rows), -1)
    spread = wi.at_pick(um.hs.T, pick, g.rows)
    step4 = g.use & (pick >= 0) & np.isfinite(spread)
    for t in wanted:
        k = np.flatnonzero(g.times == t)
        if not len(k):                                 # the exchange stood still
            out.append(Decision(t, [], note | {"empty": "the exchange stood still"}))
            continue
        d = {m: v[k] for m, v in table.items()}
        s = score(d, g.use[k], g.vol[k], g.beta[k], t)
        top, low = rd.outer(np.where(step4[k], s, np.nan), step4[k])
        k, rows = int(k[0]), []
        for i in np.flatnonzero(g.use[k]):
            ok = step4[k, i]
            rows.append({"coin": g.b.names[i], "perpetual": um.names[pick[k, i]] if ok else "",
                         **{m: d[m][0, i] for m in MODELS}, "score": s[0, i],
                         "side": int(top[0, i]) - int(low[0, i]) if ok else ""})
        out.append(Decision(t, rows, note))
    return out


# --------------------------------------------------------------------------------------- files
def file_of(folder: Path, t: pd.Timestamp) -> Path:
    return folder / f"{t:%Y-%m-%dT%H}.csv"


def write(folder: Path, d: Decision) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    out = file_of(folder, d.time)
    if out.exists():
        raise FileExistsError(out.name)
    part = out.with_suffix(".part")
    with open(part, "w", newline="", encoding="utf-8") as f:
        f.write(f"# {json.dumps(d.note, ensure_ascii=False)}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for r in d.rows:
            w.writerow([str(r[k]) for k in FIELDS])
    part.replace(out)
    return out


def read(folder: Path, t: pd.Timestamp) -> Decision:
    with open(file_of(folder, t), newline="", encoding="utf-8") as f:
        note = json.loads(f.readline()[1:])
        rows = [r | {k: np.float32(r[k]) for k in (*MODELS, "score")}
                | {"side": int(r["side"]) if r["side"] else None} for r in csv.DictReader(f)]
    return Decision(t, rows, note)


def times(first: pd.Timestamp, last: pd.Timestamp) -> pd.DatetimeIndex:
    return pd.date_range(first, last, freq="4h")


def first_decision() -> pd.Timestamp:
    """The oldest of the 42 decisions whose parts still live after the first fill."""
    return pd.Timestamp(CFG["start"]) - 7 * pd.Timedelta(days=1) + 4 * H
