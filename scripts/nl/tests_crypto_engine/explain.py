"""Records for the viewer: how the engine reads single charts of coins.

Written to the store only (``nl_results/crypto_engine/explain/``): the archive's terms forbid
passing its prices on. Layout and fields: ``EXPLAIN.md``, copied beside the records.
``records/<id>.json`` holds nothing that was not known at the close of bar t but the ids of the
neighbours; what happened later is in ``later/<id>.json`` alone.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from tests_chart_patterns import targets as tg
from tests_chart_patterns.explain import in_force, neighbours, number
from tests_chart_patterns.levels import F
from tests_chart_patterns.models import HEADS, OUTPUTS, predict, to_probabilities

from . import shapes
from .inputs import exits
from .learn import HEAD, test_rows
from .nets import ENGINE, MINUS
from .settings import CONFIG, PARENT, groups
from .study import LEVELS, Study

X = CONFIG["explain"]
README = Path(__file__).with_name("EXPLAIN.md")
BAR_SIDE, FINE_SIDE = slice(8, 11), 7                       # channels that hold the balance
FORMING = [*shapes.SHAPES, "in_range"]


def coin(name: str) -> str:
    """BTCUSDT/BTC/0 -> BTCUSDT; a later life of the same ticker keeps its number."""
    parts = name.split("/")
    return parts[0] if len(parts) < 3 or parts[2] == "0" else f"{parts[0]}-{parts[2]}"


def stamp(s: Study, t: int) -> str:
    return f"{s.days[t]:%Y-%m-%d %H:%M}"


def key(s: Study, t: int, i: int) -> str:
    return f"{s.spec.name}_{s.days[t]:%Y%m%d%H}_{coin(s.market.bars.names[i])}"


def choose(s: Study, up: np.ndarray) -> dict:
    """(t, i) -> why: a random sample of the used test bars, the engine's highest and lowest
    P(exit upward) among coins in a range, and as many signals of every pattern."""
    rng, rows = np.random.default_rng(PARENT["seed"]), test_rows(s.days)
    t, i = np.nonzero(s.world.use[rows])
    t = rows[t]
    if not len(t):
        return {}
    k = np.sort(rng.choice(len(t), min(X["sample"], len(t)), replace=False))
    why: dict = {(int(a), int(b)): ["sample"] for a, b in zip(t[k], i[k], strict=True)}
    v = np.where(s.range.length[t, i] > 0, up[t, i], np.nan)
    order = np.argsort(v, kind="stable")
    order = order[np.isfinite(v[order])]
    for word, part in (("bottom", order[: X["extremes"]]), ("top", order[-X["extremes"]:])):
        for j in part:
            why.setdefault((int(t[j]), int(i[j])), []).append(f"engine {word}")
    names = [*shapes.SHAPES, *LEVELS]
    each = max(1, X["signals"] // len(names))
    for n in names:
        a, b = np.nonzero(s.events[n][rows[0]: rows[-1] + 1])
        for j in np.sort(rng.choice(len(a), min(each, len(a)), replace=False)):
            if s.world.use[a[j] + rows[0], b[j]]:
                why.setdefault((int(a[j] + rows[0]), int(b[j])), []).append(f"signal {n}")
    return why


# ----------------------------------------------------------------------------------- one chart
def usual(s: Study, t: int, i: int) -> float:
    """Mean volume of the 60 bars to t."""
    return float(np.nanmean(s.chart.volume[max(0, t - 59): t + 1, i])) or 1.0


def bars(s: Study, rows: slice, t: int, i: int) -> dict:
    c, now, size = s.chart, s.chart.close[t, i], usual(s, t, i)
    return {"dates": [f"{x:%Y-%m-%d %H:%M}" for x in s.days[rows]],
            **{k: number(getattr(c, k)[rows, i] / now) for k in ("open", "high", "low", "close")},
            "volume": number(c.volume[rows, i] / size, 3),
            # bought minus sold, in the units of the volume
            "net": number(c.volume[rows, i] / size * (2 * c.share[rows, i] - 1), 3)}


def split_profile(s: Study, t: int, i: int) -> dict:
    """Volume by price of the last 20 bars, bought and sold apart: from the finest bars, cut again
    for this one chart."""
    c, m, per = s.chart, s.market, s.chart.per
    n, buckets, width = F["sessions"], F["buckets"], F["width"] * s.span[t, i]
    none = {"bucket_width": number(width), "bought": [0.0] * buckets, "sold": [0.0] * buckets}
    if m.at is None or m.at[i] < 0 or t < n - 1 or not width > 0:
        return none
    stop = int(m.source.times.get_loc(s.days[t])) + 1
    tab = m.source.load(stop - n * per, stop)
    h, lo, cl, q, b = (np.asarray(tab[k][:, m.at[i]], dtype=float)
                       for k in ("high", "low", "close", "quote", "buy"))
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.floor(np.log((h + lo + cl) / 3 / c.close[t, i]) / width) + buckets // 2
        units = np.where(q > 0, q / cl, 0.0)
        part = np.where(q > 0, b / q, 0.5)
    ok = np.isfinite(k) & (k >= 0) & (k < buckets)
    total = max(np.nansum(units), 1e-30)

    def share(w):
        return number(np.bincount(k[ok].astype(int), weights=(units * w)[ok], minlength=buckets)
                      / total)
    return {"bucket_width": number(width), "bought": share(part), "sold": share(1 - part)}


def positioning(s: Study, um, rows: slice, i: int) -> dict | None:
    """Open interest (last value 1) of the coin's perpetual at each bar's end, and the funding paid
    in the bar, or in the last 8 hours where the bar is shorter than the time between payments."""
    if um is None:
        return None
    j = um.bars.col(s.market.bars.asset[i])
    if j < 0:
        return None
    at = um.bars.times.get_indexer(s.days[rows])
    if (at < 0).all():
        return None
    h, days = max(s.spec.hours, 8), len(at)
    funding = np.full(days, np.nan)
    for k, a in enumerate(at):
        if a >= h - 1 and um.bars.funding is not None:
            funding[k] = np.nansum(um.bars.funding[a - h + 1: a + 1, j])
    out = {"funding": number(funding, 6)}
    if "oi" in um.bars.more:
        oi = np.where(at >= 0, um.bars.more["oi"][np.maximum(at, 0), j], np.nan)
        last = oi[np.isfinite(oi)]
        out["open_interest"] = number(oi / last[-1] if len(last) else oi, 4)
    return out


def fired(s: Study, t: int, i: int, back: int = 20) -> list[dict]:
    """Every signal of the last 21 bars with its anchor points."""
    out, first = [], max(0, t - back)
    for n in (*shapes.SHAPES, *LEVELS):
        for a in np.flatnonzero(s.hits[n][first: t + 1, i]) + first:
            own = shapes.anchors(s.chart, n, int(a), i, float(s.k[a, i])) \
                if n in shapes.SHAPES and np.isfinite(s.k[a, i]) else {"signal": int(a)}
            out.append({"rule": n, "day": stamp(s, a),
                        "anchors": {k: stamp(s, v) for k, v in own.items()}})
    return out


def record(s: Study, t: int, i: int, why: list, um=None) -> dict:
    """The part of a record that needs no network."""
    c, now, size = s.chart, s.chart.close[t, i], usual(s, t, i)
    rows, last = slice(max(0, t - X["bars"] + 1), t + 1), slice(t - 9, t + 1)
    z, r = s.zones, s.range
    return {"id": key(s, t, i), "day": stamp(s, t), "size": s.spec.name,
            "stock": coin(s.market.bars.names[i]), "why": why, "daily": bars(s, rows, t, i),
            "positioning": positioning(s, um, rows, i),
            "half_hours": {"dates": [stamp(s, a) for a in range(t - 9, t + 1)],
                           "minutes": s.spec.fine,
                           **{k: number(getattr(c, f"h_{k}")[last, i] / now)
                              for k in ("high", "low", "close")},
                           "volume": number(c.h_volume[last, i] / size * s.spec.k, 3),
                           "share": number(c.h_share[last, i], 3)},
            "zones": [{"side": "resistance" if z.side[t, i, k] > 0 else "support",
                       "low": number(np.exp(z.low[t, i, k]) / now),
                       "high": number(np.exp(z.high[t, i, k]) / now)}
                      for k in range(z.low.shape[2]) if z.side[t, i, k]],
            "range": {"in_range": bool(r.length[t, i] > 0), "length": int(r.length[t, i]),
                      "top": number(r.top[t, i] / now), "bottom": number(r.bottom[t, i] / now)},
            "profile": split_profile(s, t, i), "patterns": fired(s, t, i)}


def importance(reader, net, tape, t: int, i: int) -> dict:
    """Gradient times input of the log-odds up against down, a number per bar: all channels but the
    balance, and the balance (the new strip) apart. The inputs end at t."""
    net.eval()
    tt, ii = (torch.tensor([v], device=tape.where) for v in (t, i))
    x = [v.detach().clone().requires_grad_(True) for v in reader.inputs(tape, tt, ii)]
    out = net(*x)[0]
    (out[HEADS] - out[HEADS + 1]).backward()
    day, fine = ((v.grad * v).detach()[0].cpu().numpy() for v in x[:2])
    side, fine_side = day[BAR_SIDE].sum(axis=0), fine[FINE_SIDE]
    rest, fine_rest = day.sum(axis=0) - side, fine.sum(axis=0) - fine_side
    top = max(np.abs(rest).max(), np.abs(side).max(), 1e-12)
    top2 = max(np.abs(fine_rest).max(), np.abs(fine_side).max(), 1e-12)
    return {"daily": number(rest / top, 3), "daily_balance": number(side / top, 3),
            "half_hours": number((fine_rest / top2).reshape(10, -1), 3),
            "half_hours_balance": number((fine_side / top2).reshape(10, -1), 3)}


def probabilities(reader, stretches: list, s: Study, cells: list) -> dict:
    """Forecasts of single coin-bars, each with the networks in force on that bar."""
    out = {}
    for a, b, own in stretches:
        some = [c for c in cells if a <= c[0] < b and s.world.use[c]]
        if some:
            t, i = np.array(some).T
            p = sum(to_probabilities(predict(reader, n, s.world.tape, t, i)) for n in own.values())
            out |= dict(zip(some, p / len(own), strict=True))
    return out


def told(p: np.ndarray) -> dict:
    v = dict(zip(OUTPUTS, p, strict=True))
    return {"exit": {k: number(v[f"exit_{k}"], 3) for k in ("up", "down", "none")},
            "moves": {k: number(v[k], 3) for k in tg.MOVES},
            "returns": {k: number(v[k], 3) for k in tg.RETURNS},
            "formation": {q: {str(h): number(v[f"{q}_{h}"], 4) for h in tg.FORM["windows"]}
                          for q in FORMING}}


def built_up(s: Study, build: dict, t: int, i: int) -> dict:
    past, rows = [build.get((a, i)) for a in range(t - X["build_up"], t + 1)], range(
        t - X["build_up"], t + 1)

    def of(name, digits):
        k = OUTPUTS.index(name)
        return [None if v is None else number(v[k], digits) for v in past]
    return {"dates": [stamp(s, a) for a in rows], "exit_up": of("exit_up", 3),
            "formation": {q: of(f"{q}_{HEAD}", 4) for q in FORMING}}


def thumb(s: Study, t: int, i: int) -> dict:
    """Bars of a neighbour in whole numbers: thousandths of its own last close, tenths of its usual
    volume."""
    rows = slice(max(0, t - X["bars"] + 1), t + 1)

    def whole(x):
        return [int(round(v)) if np.isfinite(v) else None for v in x.tolist()]
    c = s.chart
    return {k: whole(getattr(c, k)[rows, i].astype(float) / c.close[t, i] * 1000)
            for k in ("open", "high", "low", "close")} | {
                "volume": whole(c.volume[rows, i].astype(float) / usual(s, t, i) * 10)}


def later(s: Study, t: int, i: int) -> dict:
    """What followed: 21 bars, the exit from the band frozen at t, returns, the next signals."""
    n = min(X["after"], len(s.days) - 1 - t)
    rows = slice(t + 1, t + 1 + n)
    if "exits" not in s.cache:
        s.cache["exits"] = exits(s.chart, s.range)
    kind, when = (x[t, i] for x in s.cache["exits"])
    known, inside, done = np.isfinite(kind), s.range.length[t, i] > 0, {}
    for q in shapes.SHAPES:
        hit = np.flatnonzero(s.hits[q][rows, i])
        done[q] = stamp(s, t + 1 + hit[0]) if len(hit) else None
    hit = np.flatnonzero(s.range.length[rows, i] > 0)
    done["in_range"] = None if inside or not len(hit) else stamp(s, t + 1 + hit[0])
    left = stamp(s, t + when) if known and when else None
    out = {str(h): {"f": number(s.frame.f(h)[t, i]), "e1": number(s.frame.e1(h)[t, i]),
                    "eb": number(s.frame.eb(h)[t, i])} for h in tg.HORIZONS}
    return {"id": key(s, t, i), **bars(s, rows, t, i),
            "exit": {"kind": ("up", "down", "none")[int(kind)] if known else None, "day": left},
            "range_ends": left if inside else None, "outcome": out, "completed": done}


def near_charts(x: np.ndarray, t: np.ndarray, i: np.ndarray, at: int) -> np.ndarray:
    """The parent's neighbours without later windows of the same coin whose bars show what followed
    this one: that is told on request only."""
    ahead = t - t[at]
    keep = np.flatnonzero((i != i[at]) | (ahead <= 0) | (ahead >= X["bars"] + X["after"]))
    return keep[neighbours(x[keep], t[keep], i[keep], int(np.searchsorted(keep, at)))]


# ------------------------------------------------------------------------------------- writing
def begin(folder: Path) -> None:
    from .viewer import build

    build.refuse_repository(folder, folder / "viewer.html")
    for sub in ("records", "later"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
        for old in (folder / sub).glob("*.json"):
            old.unlink()
    (folder / "README.md").write_text(README.read_text())


def write(studies: dict, engine: dict, minus: dict, folder: Path, spaces: dict, um=None) -> dict:
    """``engine``, ``minus``: bar size -> forecast. ``spaces``: bar size -> (embedding, t, i) of
    test windows, in which neighbours are looked for."""
    begin(folder)
    index, near_by = [], {}
    for size, s in studies.items():
        up = engine[size].z.column(OUTPUTS.index("exit_up"))
        why = choose(s, up)
        cells = sorted({(a, i) for t, i in why for a in range(t - X["build_up"], t + 1) if a >= 0})
        build = probabilities(ENGINE, engine[size].nets, s, cells)
        blind = probabilities(MINUS, minus[size].nets, s, sorted(why))
        space = spaces.get(size)
        where = {} if space is None else {(int(a), int(b)): j for j, (a, b) in enumerate(
            zip(space[1], space[2], strict=True))}
        for (t, i), reason in sorted(why.items()):
            one = record(s, t, i, reason, um)
            if (t, i) in build:
                one["engine"] = told(build[t, i])
                one["build_up"] = built_up(s, build, t, i)
                net = next(iter(in_force(engine[size].nets, t).values()))
                one["importance"] = {"engine": importance(ENGINE, net, s.world.tape, t, i)}
            if (t, i) in blind:
                one["without_balance"] = told(blind[t, i])
            if (t, i) in where:
                near = near_charts(*space, where[t, i])
                one["neighbours"] = [key(s, space[1][j], space[2][j]) for j in near]
                near_by |= {k: (size, int(space[1][j]), int(space[2][j]))
                            for k, j in zip(one["neighbours"], near, strict=True)}
            (folder / "records" / f"{one['id']}.json").write_text(json.dumps(one))
            (folder / "later" / f"{one['id']}.json").write_text(json.dumps(later(s, t, i)))
            index.append({k: one[k] for k in ("id", "day", "size", "stock", "why")})
    (folder / "index.json").write_text(json.dumps(index))
    (folder / "thumbs.json").write_text(json.dumps(
        {k: thumb(studies[v[0]], *v[1:]) for k, v in sorted(near_by.items())},
        separators=(",", ":")))
    return {"records": len(index), "folder": str(folder)}


# ------------------------------------------------------------------- what the engine tells apart
def embedding(s: Study, stretches: list, most: int) -> tuple | None:
    """(standardised inner numbers, t, i) of a random part of the used test bars, all by the first
    network of the first test year."""
    if not stretches:
        return None
    rows = test_rows(s.days)
    t, i = np.nonzero(s.world.use[rows])
    t = rows[t]
    k = np.sort(np.random.default_rng(PARENT["seed"]).choice(len(t), min(most, len(t)),
                                                             replace=False))
    t, i, net, out = t[k], i[k], next(iter(stretches[0][2].values())), []
    net.eval()
    with torch.no_grad():
        for a in range(0, len(t), 2048):
            tt, ii = (torch.as_tensor(v[a: a + 2048], device=s.world.tape.where) for v in (t, i))
            out.append(net.embed(*ENGINE.inputs(s.world.tape, tt, ii)).float().cpu().numpy())
    x = np.concatenate(out)
    return (x - x.mean(0)) / np.maximum(x.std(0), 1e-6), t, i


def clusters(s: Study, space: tuple) -> list[dict]:
    """Twelve groups of charts with their average shape and balance. A description: no outcome is
    looked at (the test of clusters sits in crypto_models)."""
    from sklearn.cluster import KMeans
    from tests_chart_patterns.describe import shape_of
    from tests_chart_patterns.patterns import windows

    x, t, i = space
    k = min(CONFIG["cluster"]["k"], max(len(x) // 10, 1))
    label = KMeans(k, n_init=4, random_state=PARENT["seed"]).fit_predict(x)
    balance, out = 2 * s.chart.share - 1, []
    for c in range(k):
        m = label == c
        side = np.nanmean(windows(balance, t[m], i[m], 60, 0), axis=0)
        recent = {g: float(np.mean([s.groups[g][max(0, a - 4): a + 1, b].any()
                                    for a, b in zip(t[m], i[m], strict=True)])) for g in groups()}
        out.append({"cluster": c, "size": s.spec.name, "share": float(m.mean()),
                    **shape_of(s, t[m], i[m]), "balance": number(side, 4),
                    "running_balance": number(np.cumsum(side), 4),
                    "in_range": float((s.range.length[t[m], i[m]] > 0).mean()), "groups": recent})
    return out
