"""What the checklist says at a bar: the label of a recognition network and the figures of the
simple models.

At the close of bar t both sides are read with every judged candidate. The label is the best clean
shape (complete before forming, then by quality, as the engine names it), its stage, and a second
reading. A bar whose best shape is only borderline is half that and half "nothing". A bar without
either is "nothing"; one where the checklist looked at a shape and rejected it counts more, because
these are the windows a loose rule would call.

``next``: the first clean pattern that is complete within the next 20 bars. It uses later bars and
is a target only.
"""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
import pandas as pd
from tests_crypto_engine2 import coins as ck
from tests_crypto_engine2 import context as cx
from tests_crypto_engine2 import detect2 as d2
from tests_crypto_engine2 import direction as dr
from tests_crypto_engine2 import fast, seeing

from .settings import FAMILY, FAMILY_OF, NAMES, NOTHING, SEED, TRAIN_END, L, d2_first

fast.switch_on()
GRADE = {"dropped": 1, "borderline": 2, "clean": 3}
EACH = ("grade", "quality", "met", "margin", "least", "side", "broken")     # figures of a family
FIGURES = [f"{f}: {k}" for f in FAMILY for k in EACH]


@dataclass
class Read:
    """One bar: name and stage (numbers), quality, second name, verdict (0 nothing, 1 rejected,
    2 borderline, 3 clean) and the figures."""

    name: int
    stage: int
    quality: float
    second: int
    verdict: int
    figures: np.ndarray


def sides_of(s: d2.Series) -> tuple:
    return tuple((x, fast.Plain(x)) for x in (s, s.turned()))


def candidates(sides: tuple, t: int) -> list[tuple]:
    """(own name, turned, broken at this bar, shape) of every judged candidate at bar t."""
    out, leaves = [], d2.K["break"]["leaves"]
    with np.errstate(all="ignore"):
        for j, (side, plain) in enumerate(sides):
            fresh = side.close[t] > side.high[t - leaves: t].max()
            for x in d2.propose(fast.View(side, t, plain), False):
                own = d2.mirrored(x.name) if j else x.name
                if own not in FAMILY_OF or (x.complete and not fresh):
                    continue
                out.append((own, j, bool(x.complete), x))
    return out


def read_bar(sides: tuple, t: int) -> Read:
    got, f = candidates(sides, t), np.zeros((len(FAMILY), len(EACH)), dtype=np.float32)
    best: dict = {3: [], 2: []}
    order: dict = {}
    for own, turned, broken, x in got:
        verdict, q = x.verdict, x.quality
        rank = (GRADE[verdict], broken, q)
        j = FAMILY_OF[own]
        if rank > order.get(j, (0,)):
            order[j] = rank
            need = [min(i.margin, 1.0) for i in x.items if i.needed and not (i.open_ and not i.met)]
            f[j] = (GRADE[verdict], q / 100, sum(i.met for i in x.items if i.needed) / max(sum(
                i.needed for i in x.items), 1), float(np.mean(need)) if need else 0.0,
                min(need, default=0.0), -1 if turned else 1, broken)
        if verdict != "dropped" and (broken or d2.shown(x)):
            best[GRADE[verdict]].append((broken, q + d2_first(x.name), own, turned, x))
    for grade in (3, 2):
        if best[grade]:
            row = sorted(best[grade], key=lambda r: (-r[0], -r[1], r[2]))
            broken, _, own, turned, x = row[0]
            stage = (4 if turned else 3) if broken else 2 if dr.ready(x) else 1
            other = next((r[2] for r in row[1:] if r[2] != own), None)
            return Read(NAMES.index(own), stage, x.quality, NOTHING if other is None else
                        NAMES.index(other), grade, f.ravel())
    return Read(NOTHING, 0, 0.0, NOTHING, 1 if got else 0, f.ravel())


# ------------------------------------------------------------------------------------ many bars
def poked(s: d2.Series) -> np.ndarray:
    """Bars that close beyond the three bars before, up or down: only these can break a pattern.
    The bar itself says so, hence reading all of them favours no label."""
    n, k = d2.K["break"]["leaves"], len(s)
    out = np.zeros(k, dtype=bool)
    if k > n:
        high, low = (np.lib.stride_tricks.sliding_window_view(x, n)[:-1] for x in (s.high, s.low))
        out[n:] = (s.close[n:] > high.max(1)) | (s.close[n:] < low.min(1))
    return out


def rows_of(s: d2.Series, use: np.ndarray, step: int, begin: int = 0, some: int = 1
            ) -> pd.DataFrame:
    """Every ``step``-th bar, and those that close beyond the three before (all, or every
    ``some``-th bar if it is one)."""
    sides, poke, out, figures = sides_of(s), poked(s), [], []
    first = max(d2.K["warm"], begin)
    for t in range(first, len(s)):
        k = t - first
        if (k % step == 0 or (poke[t] and k % some == 0)) and use[t] and s.unit[t] > 0:
            r = read_bar(sides, t)
            out.append((t, r.name, r.stage, r.quality, r.second, r.verdict, poke[t]))
            figures.append(r.figures)
    f = pd.DataFrame(out, columns=["t", "name", "stage", "quality", "second", "verdict", "poke"])
    return f.assign(figures=figures)


def completed(s: d2.Series, use: np.ndarray) -> list[tuple[int, int, int, int]]:
    """(bar, name, side, first bar) of the clean patterns that are complete, as the engine calls
    them (one break, one name, ten bars of silence)."""
    return [(c.t, NAMES.index(c.name), c.side, c.start) for c in d2.scan(s, use)]


def next_name(t: np.ndarray, done: list, n: int, within: int = L["next"]) -> np.ndarray:
    """Name of the first pattern complete after bar t and within so many bars; NOTHING if none;
    -1 where the stretch ends before that is known."""
    at = np.array([d[0] for d in done], dtype=int)
    name = np.array([d[1] for d in done], dtype=int)
    k = np.searchsorted(at, t, side="right")
    hit = k < len(at)
    out = np.full(len(t), NOTHING)
    ok = np.flatnonzero(hit)
    ok = ok[at[k[ok]] - t[ok] <= within]
    out[ok] = name[k[ok]]
    out[(t + within >= n) & (out == NOTHING)] = -1
    return out


# ------------------------------------------------------------------------- coins of the archive
def last_row(size: str, end) -> int:
    """Number of bars that ended by the end of the day ``end``."""
    days = ck.panel(size).days
    return int(days.searchsorted(pd.Timestamp(end) + pd.Timedelta(days=1), side="right"))


def tapes_to(size: str, i: int, end, dealt: int = 0):
    """(row of the first bar, tape, eligible bars) of the stretches of a coin, cut at ``end``: a
    later bar is not in the tape at all. ``dealt``: 0 the real bars, 1 the audit's dealt twin, from
    2 on further draws of the bars up to ``end``."""
    if dealt > 1:
        for a, t, use in tapes_to(size, i, end):
            yield a, seeing.dealt_tape(t, np.random.default_rng([SEED, i, a, dealt])), use
        return
    stop, p = last_row(size, end), ck.panel(size)
    kind = "shuffled" if dealt else ""
    for a, s, use in ck.pieces(size, i, kind):
        b = min(len(s), stop - a)
        if b <= d2.K["warm"] or not use[:b].any():
            continue
        w, q = slice(a, a + b), ck.panel(size, kind)
        quote, buy = (np.nan_to_num(q.get(k)[w, i].astype(float)) for k in ("quote", "buy"))
        late = None if dealt else np.nan_to_num(p.get("late")[w, i].astype(float))
        t = cx.Tape(d2.Series.of(*(x[:b] for x in (s.open, s.high, s.low, s.close, s.volume)),
                                 logs=True), quote, buy, late)
        yield a, t, use[:b]


def _coin(job) -> tuple:
    size, i, dealt, end, step, begin, some = job
    out = []
    for a, t, use in tapes_to(size, i, end, dealt):
        f = rows_of(t.s, use, step, begin - a, some)
        done = completed(t.s, use)
        if len(f):
            f["next"] = next_name(f["t"].to_numpy(), done, len(t.s))
        out.append((dict(size=size, i=i, dealt=dealt, row=a), t, f, done))
    return tuple(out)


@dataclass
class Sheet:
    """Labelled bars of many stretches. ``rows``: one row a bar; ``at``: its number in
    ``tracks``."""

    rows: pd.DataFrame
    figures: np.ndarray
    tapes: list
    meta: list
    done: list


def sheet(coins, sizes=("h4", "d1"), end=TRAIN_END, dealt=(0,), processes: int = 3,
          begin=None, step: dict | None = None, some: dict | None = None, say=print) -> Sheet:
    """Labels of every coin of ``coins``: function of the coin's number. ``step``, ``some``: see
    ``rows_of``; for further dealt draws, where many charts teach more than many bars of one."""
    began, jobs = time.time(), []
    for size in sizes:
        first = 0 if begin is None else last_row(size, pd.Timestamp(begin) - pd.Timedelta(days=1))
        use = ck.panel(size).get("use")[: last_row(size, end)]
        for i in np.flatnonzero(use[first:].any(axis=0)):
            if coins(int(i)):
                jobs += [(size, int(i), d, end, (step or L["stride"])[size], first,
                          (some or {}).get(size, 1)) for d in dealt]
    rows, tapes, meta, done, n = [], [], [], [], 0
    with ProcessPoolExecutor(processes) as pool:
        for k, part in enumerate(pool.map(_coin, jobs, chunksize=2), 1):
            for m, t, f, d in part:
                f = f.assign(piece=len(tapes), at=n + f["t"], size=m["size"], i=m["i"],
                             dealt=m["dealt"] > 0, draw=int(m["dealt"]), row=m["row"] + f["t"])
                rows.append(f)
                tapes.append(t)
                meta.append(m)
                done.append(d)
                n += len(t.s)
            if say and k % 100 == 0:
                say(f"  {k} of {len(jobs)} coins read, {time.time() - began:.0f} s")
    f = pd.concat([r for r in rows if len(r)], ignore_index=True)
    x = np.stack(f.pop("figures").to_numpy()) if len(f) else np.zeros((0, len(FIGURES)))
    f["day"] = [ck.panel(s).days[r] for s, r in zip(f["size"], f["row"], strict=True)]
    return Sheet(f, x.astype(np.float32), tapes, meta, done)


def together(sheets: list[Sheet]) -> Sheet:
    rows, n, m = [], 0, 0
    for s in sheets:
        rows.append(s.rows.assign(piece=s.rows["piece"] + m, at=s.rows["at"] + n))
        n, m = n + sum(len(t.s) for t in s.tapes), m + len(s.tapes)
    return Sheet(pd.concat(rows, ignore_index=True), np.concatenate([s.figures for s in sheets]),
                 *([x for s in sheets for x in getattr(s, k)] for k in ("tapes", "meta", "done")))
