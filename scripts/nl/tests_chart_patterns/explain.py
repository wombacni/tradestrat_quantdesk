"""Records for a viewer: how the readers and the engine see single charts.

Written to the store only (``nl_results/chart_patterns/explain/``): the bars are licensed. Layout
and fields: ``EXPLAIN.md``, copied into the folder as its README. ``records/<id>.json`` holds
nothing that was not known at the close of t but the ids of the neighbours, whose bars are in
``thumbs.json``; what happened later is in ``later/<id>.json`` alone.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from . import library, patterns
from . import targets as tg
from .data import K
from .models import HEADS, OUTPUTS, Reader
from .settings import CONFIG
from .study import SHAPES_AND_LEVELS, Study
from .walk import World, forecast, seen_by, test_rows

X, HALF = CONFIG["explain"], CONFIG["half_hours"]
README = Path(__file__).with_name("EXPLAIN.md").read_text()


def number(x, digits: int = 5):
    """Nested lists of rounded numbers, null for what is missing."""
    if isinstance(x, (list, tuple)):
        return [number(v, digits) for v in x]
    if isinstance(x, np.ndarray):
        return number(x.tolist(), digits)
    if x is None or not np.isfinite(x):
        return None
    return round(float(x), digits)


def key(s: Study, t: int, i: int) -> str:
    return f"{s.panel.days[t]:%Y%m%d}_{s.panel.names[i].replace('/', '-')}"


def anchors(b, name: str, t: int, i: int) -> dict:
    where = library if name in CONFIG["rules"]["library"] else patterns
    return where.anchors(b, name, t, i)


def choose(s: Study, w: World, z: dict) -> dict:
    """(t, i) -> why. A seeded sample of the test windows, each model's 50 highest and lowest
    forecasts, and up to 8 signals of every pattern."""
    rng = np.random.default_rng(CONFIG["seed"])
    rows = test_rows(w.days)
    t, i = np.nonzero(w.use[rows])
    t = rows[t]
    k = np.sort(rng.choice(len(t), min(X["sample"], len(t)), replace=False))
    why: dict = {(int(a), int(b)): ["sample"] for a, b in zip(t[k], i[k], strict=True)}
    for name, x in z.items():
        v = np.where(np.isfinite(x[t, i]), x[t, i], np.nan)
        order = np.argsort(v, kind="stable")
        order = order[np.isfinite(v[order])]
        for word, part in (("bottom", order[: X["extremes"]]), ("top", order[-X["extremes"]:])):
            for j in part:
                why.setdefault((int(t[j]), int(i[j])), []).append(f"{name} {word}")
    each, fired = X["signals"] // len(tg.SHAPES), []         # evenly, so that rare patterns show
    for n in tg.SHAPES:
        a, b = np.nonzero(s.events[n][rows[0]:])
        some = np.sort(rng.choice(len(a), min(each, len(a)), replace=False))
        fired += [(int(a[j] + rows[0]), int(b[j]), n) for j in some]
    for a, b, n in fired:
        why.setdefault((a, b), []).append(f"signal {n}")
    return why


def importance(reader: Reader, net, tape, t: int, i: int) -> dict:
    """Gradient times input per bar. The inputs are gathered for (t, i) alone and end at t."""
    net.eval()
    tt, ii = (torch.tensor([v], device=tape.where) for v in (t, i))
    x = [v.detach().clone().requires_grad_(True) for v in reader.inputs(tape, tt, ii)]
    out = net(*x)[0]
    (out[HEADS] - out[HEADS + 1] if reader.kind == "engine" else out[0]).backward()

    def bars(v, shape):
        g = (v.grad * v).detach().sum(1 if v.dim() == 3 else (1, 2))[0].cpu().numpy()
        g = g.reshape(shape) if shape[-1] == K else g.reshape(shape[0], -1).sum(1)
        return number(g / max(np.abs(g).max(), 1e-12), 3)

    half = (HALF["sessions"], K)
    if reader.kind.startswith("picture"):
        return {"daily": bars(x[0], (CONFIG["picture"][reader.kind.split("_")[1]]["days"],))}
    if reader.kind == "daily":
        return {"daily": bars(x[0], (CONFIG["sequence"]["days"],))}
    if reader.kind == "half_hour":
        return {"half_hours": bars(x[0], half)}
    return {"daily": bars(x[0], (CONFIG["sequence"]["days"],)), "half_hours": bars(x[1], half)}


def in_force(nets: list, t: int):
    return next((n for a, b, n in nets if a <= t < b), None)


def probabilities(reader: Reader, nets: list, w: World, cells: list) -> dict:
    """Engine forecasts of single stock-days, each with the fit in force on that day."""
    out, use = {}, seen_by(reader.kind, w)
    for a, b, own in nets:
        some = [c for c in cells if a <= c[0] < b and use[c]]
        if some:
            t, i = np.array(some).T
            out |= dict(zip(some, forecast(reader, own, w.tape, t, i), strict=True))
    return out


def neighbours(x: np.ndarray, t: np.ndarray, i: np.ndarray, at: int) -> np.ndarray:
    """The nearest windows; the same stock only from 60 sessions away."""
    d = ((x - x[at]) ** 2).sum(1)
    d[(i == i[at]) & (np.abs(t - t[at]) < X["neighbour_gap"])] = np.inf
    return np.argsort(d, kind="stable")[: X["neighbours"]]


def record(s: Study, w: World, t: int, i: int, why: list) -> dict:
    """The part of a record that needs no network."""
    b, now = s.bars, s.bars.close[t, i]
    d, n = slice(max(0, t - X["daily_bars"] + 1), t + 1), HALF["sessions"]
    dates = [str(x.date()) for x in s.panel.days]
    usual = np.nanmean(b.volume[max(0, t - 59): t + 1, i])
    out = {"id": key(s, t, i), "day": dates[t], "stock": s.panel.names[i], "why": why,
           "daily": {"dates": dates[d], **{k: number(getattr(b, k)[d, i] / now)
                                           for k in ("open", "high", "low", "close")},
                     "volume": number(b.volume[d, i] / usual, 3)}}
    if b.h_close is not None:
        h = slice(t - n + 1, t + 1)
        out["half_hours"] = {"dates": dates[h],
                             **{k: number(getattr(b, f"h_{k}")[h, i] / now)
                                for k in ("high", "low", "close")},
                             "volume": number(b.h_volume[h, i] / usual * K, 3)}
    z = s.zones
    out["zones"] = [{"side": "resistance" if z.side[t, i, k] > 0 else "support",
                     "low": number(np.exp(z.low[t, i, k]) / now),
                     "high": number(np.exp(z.high[t, i, k]) / now)}
                    for k in range(z.low.shape[2]) if z.side[t, i, k]]
    r = s.range
    out["range"] = {"in_range": bool(r.length[t, i] > 0), "length": int(r.length[t, i]),
                    "top": number(r.top[t, i] / now), "bottom": number(r.bottom[t, i] / now)}
    out["profile"] = {"bucket_width": number(CONFIG["profile"]["width"] * s.span[t, i]),
                      "share": number(s.volume_at[t, i])}
    fired = []
    for name in SHAPES_AND_LEVELS:
        for a in np.flatnonzero(s.hits[name][max(0, t - 20): t + 1, i]) + max(0, t - 20):
            own = anchors(b, name, int(a), i) if name in tg.SHAPES else {"signal": int(a)}
            fired.append({"rule": name, "day": dates[a],
                          "anchors": {k: dates[v] for k, v in own.items()}})
    out["patterns"] = fired
    return out


def thumb(s: Study, t: int, i: int) -> dict:
    """Daily bars of a neighbour for a small picture, in whole numbers: open, high, low and close in
    thousandths of the close of its own day, volume in tenths of its 60-session mean."""
    b, d = s.bars, slice(max(0, t - X["thumb_bars"] + 1), t + 1)

    def whole(x):
        return [int(round(v)) if np.isfinite(v) else None for v in x.tolist()]
    usual = np.nanmean(b.volume[max(0, t - 59): t + 1, i])
    return {k: whole(getattr(b, k)[d, i] / b.close[t, i] * 1000)
            for k in ("open", "high", "low", "close")} | {
                "volume": whole(b.volume[d, i] / usual * 10)}


def later(s: Study, w: World, t: int, i: int) -> dict:
    now, n = s.bars.close[t, i], min(X["after"], len(s.panel.days) - 1 - t)
    d = slice(t + 1, t + 1 + n)
    kind, when = tg.exits(s.level[t: t + CONFIG["exit"]["cap"] + 1, i: i + 1],
                          tg.Range(*(x[t: t + CONFIG["exit"]["cap"] + 1, i: i + 1] for x in
                                     (s.range.length, s.range.top, s.range.bottom))),
                          s.panel.end_row[i: i + 1] - t)
    dates = [str(x.date()) for x in s.panel.days]
    known = np.isfinite(kind[0, 0])
    done = {}
    for name in tg.SHAPES:
        hit = np.flatnonzero(s.hits[name][d, i])
        done[name] = dates[t + 1 + hit[0]] if len(hit) else None
    # a range is a state, not a signal: when the next one forms, or when this one ends
    inside, left = s.range.length[t, i] > 0, dates[t + when[0, 0]] if known and when[0, 0] else None
    hit = np.flatnonzero(s.range.length[d, i] > 0)
    done["in_range"] = None if inside or not len(hit) else dates[t + 1 + hit[0]]
    usual = np.nanmean(s.bars.volume[max(0, t - 59): t + 1, i])
    return {"id": key(s, t, i), "dates": dates[d],
            **{k: number(getattr(s.bars, k)[d, i] / now) for k in ("open", "high", "low", "close")},
            "volume": number(s.bars.volume[d, i] / usual, 3),
            "exit": {"kind": ("up", "down", "none")[int(kind[0, 0])] if known else None,
                     "day": left},
            "range_ends": left if inside else None,
            "outcome": {str(h): {"f": number(s.readings["f", h][t, i]),
                                 "e1": number(s.readings["e1", h][t, i])}
                        for h in CONFIG["horizons"]},
            "completed": done}


def write(s: Study, w: World, folder: Path, readers: dict, engine: tuple | None,
          space: tuple | None) -> dict:
    """``readers``: name -> (Reader, Forecast); ``engine``: the same for the engine; ``space``:
    (embedding, t, i) of the test windows."""
    for sub in ("records", "later"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
        for old in (folder / sub).glob("*.json"):
            old.unlink()
    (folder / "README.md").write_text(README)
    score = {n: f.z[:, :, 0] for n, (_, f) in readers.items()}
    if engine:
        up = OUTPUTS.index("exit_up")
        score["engine"] = np.where(s.range.length > 0, engine[1].z[:, :, up], np.nan)
    why = choose(s, w, score)
    build = {}
    if engine:
        cells = sorted({(a, i) for t, i in why for a in range(t - X["build_up"], t + 1) if a >= 0})
        build = probabilities(engine[0], engine[1].nets, w, cells)
    where = {} if space is None else {(int(a), int(b)): j for j, (a, b) in
                                      enumerate(zip(space[1], space[2], strict=True))}
    ranks = {n: [tg.ranked(f.z[:, :, h], w.use) / np.sqrt(12) + 0.5 for h in range(HEADS)]
             for n, (_, f) in readers.items()}
    index, near_by = [], {}
    for (t, i), reason in sorted(why.items()):
        one = record(s, w, t, i, reason)
        one["forecasts"] = {n: {tg.RETURNS[h]: number(r[h][t, i], 3) for h in range(HEADS)}
                            for n, r in ranks.items()}
        one["importance"] = {}
        for n, (reader, f) in readers.items():
            nets = in_force(f.nets, t)
            if nets and (reader.kind != "half_hour" or w.half[t, i]):
                one["importance"][n] = importance(reader, next(iter(nets.values())), w.tape, t, i)
        if engine and (t, i) in build:
            p = dict(zip(OUTPUTS, build[t, i], strict=True))
            one["engine"] = {
                "exit": {k: number(p[f"exit_{k}"], 3) for k in ("up", "down", "none")},
                "moves": {k: number(p[k], 3) for k in tg.MOVES},
                "returns": {k: number(p[k], 3) for k in tg.RETURNS},
                "formation": {q: {str(v): number(p[f"{q}_{v}"], 4)
                                  for v in CONFIG["formation"]["windows"]} for q in tg.FORMING}}
            past = [build.get((a, i)) for a in range(t - X["build_up"], t + 1)]
            head = CONFIG["formation"]["headline"]
            one["build_up"] = {
                "dates": [str(s.panel.days[a].date()) for a in range(t - X["build_up"], t + 1)],
                "exit_up": [None if v is None else number(v[OUTPUTS.index("exit_up")], 3)
                            for v in past],
                "formation": {q: [None if v is None else
                                  number(v[OUTPUTS.index(f"{q}_{head}")], 4) for v in past]
                              for q in tg.FORMING}}
            one["importance"]["engine"] = importance(
                engine[0], next(iter(in_force(engine[1].nets, t).values())), w.tape, t, i)
        if (t, i) in where:
            near = neighbours(*space, where[t, i])
            one["neighbours"] = [key(s, space[1][j], space[2][j]) for j in near]
            near_by |= {k: (int(space[1][j]), int(space[2][j]))
                        for k, j in zip(one["neighbours"], near, strict=True)}
        (folder / "records" / f"{one['id']}.json").write_text(json.dumps(one))
        (folder / "later" / f"{one['id']}.json").write_text(json.dumps(later(s, w, t, i)))
        index.append({k: one[k] for k in ("id", "day", "stock", "why")})
    (folder / "index.json").write_text(json.dumps(index))
    (folder / "thumbs.json").write_text(json.dumps(
        {k: thumb(s, *v) for k, v in sorted(near_by.items())}, separators=(",", ":")))
    return {"records": len(index), "folder": str(folder)}
