"""The owner's hypothesis, described: does a pattern break in the direction of the impulse?

One table, fixed here before its first run on 27 December 2026. The years 2020 to 2024 were read by
the first engine, by two other crypto tests and by the audit: this describes and proves nothing.

    python scripts/nl/tests_crypto_engine2/direction.py real       # events of all coins
    python scripts/nl/tests_crypto_engine2/direction.py dealt 0    # the same on bars dealt again
    python scripts/nl/tests_crypto_engine2/direction.py walks
    python scripts/nl/tests_crypto_engine2/direction.py table      # direction.csv, and printed
    python scripts/nl/tests_crypto_engine2/direction.py probe      # doubts about one row, below

**Event.** The first bar at which a clean shape stands with nothing missing but the break. It is
found from both sides, so nothing is known yet of the side of the break. Then twenty bars of
silence of the coin. On 4-hour bars every third bar is looked at, on daily ones every bar.

**Impulse**: ``context.impulse``. *Weak, middle, strong*: thirds of its size; *quiet, middle, loud*:
thirds of its volume against the coin's usual one. Limits are the thirds of the real events of all
families of that bar size, used for every baseline too. *His case*: strong and loud.

**Measures**
  first   from the close of the event the price goes two usual ranges in the impulse's direction
          before it goes two against it, within 20 bars (neither: a half). Both goals are equally
          far, so geometry gives 50% wherever the price stands.
  broke   the first close beyond one of the two lines, drawn on, within 40 bars, is on the
          impulse's side. Depends on where the price stands: read it against dealt bars only.
  bp      bought (or sold) in the direction of the break at the close of the bar after it, held
          ten bars, against the other coins of the size class; ``net``: after two fees of 10 bp and
          the half-spreads. Breaks with the impulse only. Coins cannot be sold short here.

**Baselines**
  (a) usual    ``first`` of every bar of the same coin and year, in the same direction
  (b) dealt    the same detector and context on the coins' own bars drawn again (stretches of 20
               or 60 days), and on plain random walks
  (c) pause    the same impulse and an equally long quiet stretch that holds no pattern: for every
               event the five nearest by size and volume of the impulse, length, range and place,
               same direction, year and bar size. A stretch is a pause if since the impulse no
               close went beyond its end, its range is at most the impulse and at most ten usual
               ranges, and the detector saw no shape, not even a borderline one, in the last ten
               bars. **The question that decides: first(event) minus first(pause).**

**Families**: symmetrical triangle; ascending and descending triangle; rectangle; flag (a pause
after a pole); these four together; wedges and channels apart, where the books go by the slope.
The belief *holds* if ``first`` is above (b) and above (c) by twice its error; ``books``: the share
that goes to the side the textbooks expect.

Errors by week (4 hours) or month (daily). After the first look one error was mended, no figure:
that of ``first(event) minus first(pause)`` had left out that few pauses serve many events
(``direction_first_look.csv`` keeps the old one); ``pauses_used`` was added.
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import context as cx  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402
from tests_crypto_engine2.audit import after  # noqa: E402

FOLDER = ck.FOLDER / "direction"
AWAY, WITHIN, ON, QUIET = 2.0, 20, 40, 20
STEP = {"h4": 3, "d1": 1, "walk": 3}
LENGTHS = (12, 16, 22, 30, 40, 55, 75, 100)                    # of the pauses that are tried
FAMILY = {"symmetrical_triangle": "symmetrical triangle", "ascending_triangle": "other triangles",
          "descending_triangle": "other triangles", "rectangle": "rectangle", "flag": "flag",
          "bear_flag": "flag", "falling_wedge": "wedge", "rising_wedge": "wedge",
          "channel_up": "channel", "channel_down": "channel"}
FOUR = ("symmetrical triangle", "other triangles", "rectangle", "flag")
WALKS, WALK_BARS = 120, 5000


# ------------------------------------------------------------------------------------------ events
def first_way(s: d2.Series) -> np.ndarray:
    """1 the price rises ``AWAY`` ranges first, 0 falls first, 0.5 neither; NaN near the end."""
    n, out = len(s), np.full(len(s), 0.5)
    up, down = s.close + AWAY * s.unit, s.close - AWAY * s.unit
    open_ = s.unit > 0
    out[~open_ | (np.arange(n) >= n - WITHIN)] = np.nan
    for k in range(1, WITHIN + 1):
        with np.errstate(invalid="ignore"):
            a = open_[: n - k] & (s.high[k:] >= up[: n - k])
            b = open_[: n - k] & (s.low[k:] <= down[: n - k])
        w = out[: n - k]
        w[a & ~b & np.isfinite(w)], w[b & ~a & np.isfinite(w)] = 1.0, 0.0
        open_[: n - k] &= ~(a | b)
    return out


def breaks(s: d2.Series, t: int, low, high) -> tuple[int, int]:
    """(side, bar) of the first close beyond a line within ``ON`` bars; (0, -1): none. ``low`` and
    ``high``: (bar, log price, slope)."""
    k = np.arange(t + 1, min(t + ON + 1, len(s)))
    room = d2.K["break"]["beyond"] * s.unit[t]
    c = s.close[k]
    up = c > high[1] + high[2] * (k - high[0]) + room
    down = c < low[1] + low[2] * (k - low[0]) - room
    hit = np.flatnonzero(up | down)
    return (0, -1) if not len(hit) else (1 if up[hit[0]] else -1, int(k[hit[0]]))


def ready(shape: d2.Shape) -> bool:
    """Everything is there but the break."""
    return all(x.met or x.key == "close beyond the line" for x in shape.items if x.needed)


def since(t: cx.Tape, q: dict, now: int) -> dict:
    """What lies between the end of the impulse and bar ``now``, the same for shape and pause."""
    s, e = t.s, q["end"]
    h, lo = float(s.high[e + 1: now + 1].max()), float(s.low[e + 1: now + 1].min())
    return {"n": now - e, "range": (h - lo) / s.unit[now], "part": (h - lo) / q["log"],
            "way": q["way"], "size": q["size"], "loud": q["volume"], "push": q["push"],
            "leg_bars": q["bars"], "back": q["retraced_now"], "per_height": q["per_height"]}


def pause(t: cx.Tape, now: int, n: int) -> tuple[dict, tuple, tuple] | None:
    """A quiet stretch of about ``n`` bars after an impulse, and its two level edges."""
    s, best = t.s, None
    for way in (1, -1):
        k = cx.corner(s, now - n, way, now)
        q = cx.impulse(t, k, way, now, np.nan) if now - k > 5 else None
        if q is not None and (best is None or q["log"] > best["log"]):
            best = q
    if best is None or not best["log"] > 0:
        return None
    e, way = best["end"], best["way"]
    c = s.close[e + 1: now + 1]
    if (c > s.high[e]).any() if way > 0 else (c < s.low[e]).any():
        return None
    r = since(t, best, now)
    if r["part"] > 1 or not 2.5 <= r["range"] <= 10:
        return None
    w = slice(e + 1, now + 1)
    return r, (now, float(s.low[w].min()), 0.0), (now, float(s.high[w].max()), 0.0)


def look(t: cx.Tape, use: np.ndarray, step: int, seed) -> tuple[list[dict], list[dict]]:
    """(events, pauses) of one series."""
    s, rng = t.s, np.random.default_rng(seed)
    first, events, pauses = first_way(s), [], []
    sides, silent, seen = (s, s.turned()), -1, -100
    for now in range(d2.K["warm"], len(s) - 1, step):
        if not use[now] or not s.unit[now] > 0:
            continue
        got = []
        for j, side in enumerate(sides):
            c = d2.View(side, now)
            for x in d2.at_bar(c, j == 1, False, ("clean", "borderline"), pauses=True):
                seen = now
                if x.verdict == "clean" and ready(x):
                    got.append((x.quality + d2.K["first"].get(x.name, 0), x, c, j == 1))
        if now <= silent:
            continue
        if got:
            _, x, c, turned = max(got, key=lambda q: q[0])
            call = d2._call(c, x, [], turned, False)
            r = cx.of_call(t, call, full=False)
            q = r["impulse"]
            if q is None:
                continue
            low, high = ((d["b"], d["pb"], (d["pb"] - d["pa"]) / max(d["b"] - d["a"], 1))
                         for d in cx._edges(call))
            if breaks(s, now - 1, low, high)[1] == now:        # broken at this very bar
                continue
            side, bar = breaks(s, now, low, high)
            _, height, _ = cx.anatomy(call)
            whole = cx.impulse(t, q["end"], q["way"], now, height)
            events.append(since(t, whole, now) | {
                "t": now, "name": call.name, "quality": call.quality, "first": first[now],
                "broke": side, "bar": bar, "expects": r["expects"], "class": r["class"],
                "strong": r["strong"], "trend": r["before"]["trend"], "dries": r["dries"]})
            silent = now + QUIET
        elif now - seen > 10:
            p = pause(t, now, int(rng.choice(LENGTHS)))
            if p is not None:
                side, bar = breaks(s, now, p[1], p[2])
                pauses.append(p[0] | {"t": now, "first": first[now], "broke": side, "bar": bar})
    return events, pauses


def usual(first: np.ndarray, use: np.ndarray, year: np.ndarray) -> dict:
    return {int(y): float(np.nanmean(np.where(use & (year == y), first, np.nan)))
            for y in np.unique(year[use]) if np.isfinite(first[use & (year == y)]).any()}


def tapes(size: str, i: int, dealt=None):
    """(row of the first bar, tape, eligible bars) of the stretches of a coin."""
    p = ck.panel(size)
    logs = p.logs if dealt is None else dealt["logs"]
    quote, buy = (np.nan_to_num((p.get(k) if dealt is None else dealt[k])[:, i].astype(float))
                  for k in ("quote", "buy"))
    use = p.get("use")[:, i]
    o, h, lo, c = (x[:, i] for x in logs)
    ok = np.isfinite(o) & np.isfinite(h) & np.isfinite(lo) & np.isfinite(c)
    edge = np.flatnonzero(np.diff(np.r_[False, ok, False].astype(int)))
    for a, b in zip(edge[::2].tolist(), edge[1::2].tolist(), strict=True):
        if b - a > d2.K["warm"] and use[a:b].any():
            w = slice(a, b)
            s = d2.Series.of(o[w], h[w], lo[w], c[w], quote[w] / np.exp(c[w]), logs=True)
            yield a, cx.Tape(s, quote[w], buy[w]), use[w]


_dealt: dict = {}


def dealt_again(size: str, draw: int) -> dict:
    """The audit's dealing (bars drawn with replacement within stretches), with another seed."""
    from tests_crypto_engine2.audit.shuffled import deal

    if (size, draw) not in _dealt:
        x = deal(ck.panel(size), np.random.default_rng([ck.SEED + 21, draw, size == "d1"]))
        with np.errstate(invalid="ignore", divide="ignore"):
            x["logs"] = tuple(np.log(x[k].astype(float)) for k in ("open", "high", "low", "close"))
        _dealt[size, draw] = x
    return _dealt[size, draw]


def _coin(job) -> tuple[list, list]:
    size, i, draw = job
    p, out = ck.panel(size), ([], [])
    dealt = None if draw is None else dealt_again(size, draw)
    for a, t, use in tapes(size, i, dealt):
        year = p.year[a: a + len(t.s)]
        base = usual(first_way(t.s), use, year)
        for rows, got in zip(out, look(t, use, STEP[size], [ck.SEED, i, a]), strict=True):
            rows += [r | {"size_": size, "i": i, "row": a + r["t"], "year": int(year[r["t"]]),
                          "base": base.get(int(year[r["t"]]), np.nan),
                          "bar": a + r["bar"] if r["bar"] >= 0 else -1} for r in got]
    return out


def _walk(job) -> tuple[list, list]:
    seed, fat = job
    s = mu.walk(WALK_BARS, seed, fat)
    q = s.volume * np.exp(s.close)
    t = cx.Tape(s, q, q / 2)
    return tuple([r | {"size_": "walk", "i": seed, "row": r["t"], "year": 0, "base": 0.5}
                  for r in rows] for rows in look(t, np.ones(len(s), bool), STEP["walk"], seed))


def collect(name: str, make, jobs) -> None:
    began = time.time()
    with ProcessPoolExecutor(ck.WORKERS) as pool:
        got = list(pool.map(make, jobs, chunksize=2))
    FOLDER.mkdir(parents=True, exist_ok=True)
    for k, what in enumerate(("events", "pauses")):
        f = pd.DataFrame([r for g in got for r in g[k]])
        f.to_parquet(FOLDER / f"{what}_{name}.parquet", index=False)
        print(name, what, len(f), f"{time.time() - began:.0f} s", flush=True)


def run(draw: int | None, sizes=("d1", "h4")) -> None:
    for size in sizes:
        coins = np.flatnonzero(ck.panel(size).get("use").any(axis=0))
        collect(f"{size}_{'real' if draw is None else f'dealt{draw}'}", _coin,
                [(size, int(i), draw) for i in coins])


# ------------------------------------------------------------------------------------------- table
def load(what: str, name: str) -> pd.DataFrame:
    """Events or pauses with the measures turned into the impulse's direction."""
    files = sorted(FOLDER.glob(f"{what}_{name}*.parquet"))
    f = pd.concat([pd.read_parquet(p).assign(draw=k) for k, p in enumerate(files)],
                  ignore_index=True)
    f = f[np.isfinite(f["first"]) & (f["size"] > 0) & (f["loud"] > 0)].reset_index(drop=True)
    up = f["way"] > 0
    f["with"] = np.where(up, f["first"], 1 - f["first"])
    f["usual"] = np.where(up, f["base"], 1 - f["base"])
    f["on"] = np.where(f["broke"] == 0, np.nan, (f["broke"] == f["way"]).astype(float))
    if "expects" in f:
        e = f["expects"]
        f["books"] = np.where(e == 0, np.nan, np.where(e > 0, f["first"], 1 - f["first"]))
        f["family"] = f["name"].map(FAMILY)
    return f


def unit(f: pd.DataFrame, size: str) -> np.ndarray:
    if size == "walk":
        return f["i"].to_numpy()
    d = ck.panel(size).days[f["row"].to_numpy()]
    u = np.asarray((d - pd.Timestamp("1970-01-05")).days // 7) if size == "h4" else np.asarray(
        d.year * 12 + d.month)
    return u + 100_000 * f["draw"].to_numpy()                  # draws are apart from each other


def matched(e: pd.DataFrame, p: pd.DataFrame, k: int = 5) -> tuple[np.ndarray, np.ndarray, dict,
                                                                   np.ndarray]:
    """(mean ``with`` and ``on`` of the nearest pauses of every event, their balance, which)."""
    cols = ["size", "loud", "n", "range", "back"]

    def z(f):
        x = f[cols].to_numpy(float).copy()
        x[:, :4] = np.log(np.maximum(x[:, :4], 1e-3))
        return x
    a, b = z(e), z(p)
    a, b = np.clip(a, *np.nanpercentile(a, [1, 99], axis=0)), b
    sd = a.std(axis=0)
    out, brk, gap = np.full(len(e), np.nan), np.full(len(e), np.nan), np.full((len(e), 5), np.nan)
    who = np.full((len(e), k), -1)
    pw, po = p["with"].to_numpy(), p["on"].to_numpy()
    keys = ["way", "year", "draw"]
    there = p.groupby(keys).indices
    for key, own in e.groupby(keys).indices.items():
        q = there.get(key)
        if q is None or len(q) < 10 * k:
            continue
        for m in np.array_split(own, max(1, len(own) // 200)):
            d = (((a[m, None, :] - b[None, q, :]) / sd) ** 2).sum(axis=2)
            near = q[np.argpartition(d, k, axis=1)[:, :k]]
            out[m], who[m] = pw[near].mean(axis=1), near
            with np.errstate(all="ignore"):
                n = np.isfinite(po[near]).sum(axis=1)
                brk[m] = np.where(n > 0, np.nansum(po[near], axis=1) / np.maximum(n, 1), np.nan)
            gap[m] = (a[m] - b[near].mean(axis=1)) / sd
    return out, brk, dict(zip(cols, np.nanmean(gap, axis=0).round(2).tolist(), strict=True)), who


def apart(a, ua, who, pw, up) -> tuple[float, float, int]:
    """(events less their pauses, its error, pauses used). Both the events and the pauses are drawn
    anew by week: a pause that serves many events counts with all of them."""
    a, ok = np.asarray(a, float), who[:, 0] >= 0
    if ok.sum() < 30:
        return np.nan, np.nan, 0
    a, ua, who = a[ok], np.asarray(ua)[ok], who[ok]
    w = np.bincount(who.ravel(), minlength=len(pw)) / who.size
    x, y = a.mean(), float(w @ pw)
    units = np.r_[ua, up]
    part = np.r_[(a - x) / len(a), -w * (pw - y)]
    s = np.bincount(np.unique(units, return_inverse=True)[1], weights=part)
    return float(x - y), float(np.sqrt((s ** 2).sum())), int((w > 0).sum())


def mean(v, u) -> tuple[float, float, int]:
    return after.estimate(np.asarray(v, float), np.asarray(u))


def cuts(f: pd.DataFrame) -> dict:
    return {k: np.nanquantile(f[k], [1 / 3, 2 / 3]) for k in ("size", "loud")}


def groups(f: pd.DataFrame, c: dict) -> dict:
    s, v = np.digitize(f["size"], c["size"]), np.digitize(f["loud"], c["loud"])
    return {"all": s >= 0, "weak": s == 0, "middle": s == 1, "strong": s == 2, "quiet": v == 0,
            "usual volume": v == 1, "loud": v == 2, "his case": (s == 2) & (v == 2),
            "his case, down": (s == 2) & (v == 2) & (f["way"] < 0),
            "his case, up": (s == 2) & (v == 2) & (f["way"] > 0)}


def money(size: str) -> tuple[np.ndarray, np.ndarray]:
    _, rel, cost = after.moves(ck.panel(size))
    return 1e4 * rel, 1e4 * cost


def table() -> pd.DataFrame:
    rows, balance, walk = [], [], load("events", "walk")
    walk_pause = load("pauses", "walk")
    for size in ("h4", "d1"):
        real, dealt = load("events", f"{size}_real"), load("events", f"{size}_dealt")
        p, dp = load("pauses", f"{size}_real"), load("pauses", f"{size}_dealt")
        c = cuts(real)
        rel, cost = money(size)
        near = {}
        for f, q, who in ((real, p, "real"), (dealt, dp, "dealt"), (walk, walk_pause, "walk")):
            f["pause"], f["pause_on"], b, near[who] = matched(f, q)
            balance.append({"bars": size, "who": who, "pauses": len(q)} | b)
        served = {"real": (p["with"].to_numpy(), unit(p, size)),
                  "dealt": (dp["with"].to_numpy(), unit(dp, size))}
        t, i = real["bar"].to_numpy(), real["i"].to_numpy()
        ok = (t >= 0) & (real["on"] == 1)
        real["bp"] = np.where(ok, real["broke"] * rel[t, i], np.nan)
        real["net"] = real["bp"] - np.where(ok, cost[t, i], np.nan)
        g = [(f, groups(f, c), unit(f, s)) for f, s in ((real, size), (dealt, size),
                                                        (walk, "walk"))]
        for name in ("four together", *dict.fromkeys(FAMILY.values())):
            own = [f["family"].isin(FOUR) if name == "four together" else f["family"] == name
                   for f, _, _ in g]
            for cell in g[0][1]:
                (a, b, w), (ua, ub, uw) = (
                    [f[m & h[cell]] for (f, h, _), m in zip(g, own, strict=True)],
                    [u[m & h[cell]] for (_, h, u), m in zip(g, own, strict=True)])
                r = {"bars": size, "family": name, "impulse": cell, "events": len(a)}
                for key, x, u in (
                        ("first", a["with"], ua), ("usual", a["usual"], ua),
                        ("dealt", b["with"], ub), ("walk", w["with"], uw),
                        ("over_usual", a["with"] - a["usual"], ua),
                        ("pause", a["pause"], ua), ("over_pause", a["with"] - a["pause"], ua),
                        ("dealt_over_pause", b["with"] - b["pause"], ub),
                        ("broke", a["on"], ua), ("dealt_broke", b["on"], ub),
                        ("walk_broke", w["on"], uw),
                        ("books", a["books"], ua), ("dealt_books", b["books"], ub),
                        ("bp", a["bp"], ua), ("net", a["net"], ua)):
                    r[key], r[f"{key}_error"], n = mean(x, u)
                    if key in ("broke", "books", "bp", "over_pause"):
                        r[f"{key}_n"] = n
                for key, x, u, who, m in (
                        ("over_pause", a["with"], ua, "real", own[0] & g[0][1][cell]),
                        ("dealt_over_pause", b["with"], ub, "dealt", own[1] & g[1][1][cell])):
                    r[key], r[f"{key}_error"], n = apart(x, u, near[who][m.to_numpy()],
                                                         *served[who])
                    if who == "real":
                        r["pauses_used"] = n
                by = (a["with"] - a["pause"]).groupby(a["year"]).mean()
                r["years_over_pause"] = int((by > 0).sum())
                rows.append(r)
    f = pd.DataFrame(rows)
    f.to_csv(FOLDER / "direction.csv", index=False)
    pd.DataFrame(balance).to_csv(FOLDER / "balance.csv", index=False)
    return f


def probe(size: str = "h4") -> pd.DataFrame:
    """Added after the table was seen, to doubt what stood out in it (his case, downward). It can
    weaken a row and not make one. Coins fall together: ``week`` is the event against all bars of
    all eligible coins of the same week, in the same direction; then the same row without the three
    weeks that hold most events, by year, and against pauses of the same week."""
    real, p, rows = load("events", f"{size}_real"), load("pauses", f"{size}_real"), []
    panel, c = ck.panel(size), cuts(real)
    way = np.full(panel.get("use").shape, np.nan, dtype=np.float32)
    for i in np.flatnonzero(panel.get("use").any(axis=0)):
        for a, t, use in tapes(size, int(i)):
            way[a: a + len(t.s), i] = np.where(use, first_way(t.s), np.nan)
    block = pd.DataFrame({"way": np.nansum(way, axis=1), "n": np.isfinite(way).sum(axis=1)})
    block["unit"] = unit(pd.DataFrame({"row": np.arange(len(way)), "draw": 0}), size)
    b = block.groupby("unit").sum()
    up = (b["way"] / b["n"]).to_dict()
    for f in (real, p):
        f["unit"] = unit(f, size)
        u = f["unit"].map(up)
        f["over_week"] = f["with"] - np.where(f["way"] > 0, u, 1 - u)
    g, h = groups(real, c), groups(p, c)
    for name in ("four together", *FOUR):
        own = real["family"].isin(FOUR) if name == "four together" else real["family"] == name
        for cell in ("all", "his case", "his case, down", "his case, up"):
            e = real[own & g[cell]]
            many = e["unit"].value_counts()
            less = e[~e["unit"].isin(many.index[:3])]
            q = p[h[cell]]
            r = {"family": name, "impulse": cell, "events": len(e), "weeks": len(many),
                 "in_three_weeks": many[:3].sum() / max(len(e), 1)}
            r["first"], r["first_error"], _ = mean(e["with"], e["unit"])
            r["over_week"], r["over_week_error"], _ = mean(e["over_week"], e["unit"])
            r["pause_over_week"], r["pause_over_week_error"], r["pauses"] = mean(
                q["over_week"], q["unit"])
            r["without_three"], r["without_three_error"], _ = mean(less["with"], less["unit"])
            r["week_without_three"], r["week_without_three_error"], _ = mean(less["over_week"],
                                                                             less["unit"])
            for y, own_year in e.groupby("year"):
                r[f"y{y}"] = own_year["with"].mean()
                r[f"n{y}"] = len(own_year)
            rows.append(r)
    f = pd.DataFrame(rows)
    f.to_csv(FOLDER / "probe.csv", index=False)
    return f


def show(f: pd.DataFrame) -> None:
    plain = ("bars", "family", "impulse", "events", "years_over_pause", "pauses_used")
    pct = [k for k in f.columns if k not in plain and not k.startswith(("bp", "net"))
           and not k.endswith("_n")]
    g = f.copy()
    g[pct] = (100 * g[pct]).round(1)
    pd.set_option("display.width", 250)
    print(g[["bars", "family", "impulse", "events", "first", "first_error", "usual", "dealt",
             "dealt_error", "walk", "pause", "over_pause", "over_pause_error", "dealt_over_pause",
             "pauses_used", "years_over_pause"]].to_string())
    print(g[["bars", "family", "impulse", "broke_n", "broke", "broke_error", "dealt_broke",
             "walk_broke", "books_n", "books", "books_error", "dealt_books", "bp_n", "bp",
             "bp_error", "net", "net_error"]].round(1).to_string())
    print(pd.read_csv(FOLDER / "balance.csv").to_string())


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "real":
        run(None)
    elif what == "dealt":
        run(int(sys.argv[2]), tuple(sys.argv[3:]) or ("d1", "h4"))
    elif what == "probe":
        pd.set_option("display.width", 250)
        print(probe().round(3).T.to_string())
    elif what == "walks":
        collect("walk", _walk, [(7000 + s, bool(s % 2)) for s in range(WALKS)])
    else:
        show(table())
