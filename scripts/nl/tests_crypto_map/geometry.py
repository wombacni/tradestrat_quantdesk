"""Volume at price in the map: broken levels (events of B5) and the five geometry cells, which are
described and carry no verdict.

Prices are hourly bars in both forms; only the profile differs: 20 days of hourly bars (middle), 48
hours of 5-minute bars (short). A node used at hour h comes from the profile that ended an hour
before, or at the decision itself for ``attract``.

    attract   a node on one side only, 0.5 to 2 median ranges away: is it touched more often than
              the empty mirror point? value per case: 1, 0 or -1
    hold      first touch of a node after 12 hours away: does price close half a range back before
              it closes half a range through, more often than at the mirror point, as far away on
              the other side of the price? Undecided after the level's longest holding time: dropped
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from crypto_base import levels as lv
from crypto_base import stats
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from scipy.ndimage import maximum_filter1d, minimum_filter1d

from . import measure as ms
from .settings import CONFIG, C, Cell, bars, minutes

N, G = CONFIG["nodes"], CONFIG["geometry"]
HIT, SHIFT = 0, 1


@dataclass
class Found:
    """``broken``: way -> (hour rows, coins). ``attract``: hours held -> (rows, coins, value, side).
    ``hold``: (rows, coins, held or not, node or shifted point). ``attract`` also says on which
    side the node lay."""

    broken: dict = field(default_factory=dict)
    attract: dict = field(default_factory=dict)
    hold: tuple = ()


def median_range(b: wd.Bars, hours: int) -> np.ndarray:
    """Day x coin: median log range of stretches of ``hours``, over the last 20 days."""
    n = len(b.times) // hours
    with np.errstate(invalid="ignore", divide="ignore"):
        hi = np.log(np.where(b.traded, b.high, np.nan))[: n * hours].reshape(n, hours, b.n)
        lo = np.log(np.where(b.traded, b.low, np.nan))[: n * hours].reshape(n, hours, b.n)
    some = np.isfinite(hi).any(axis=1)
    r = np.where(some, np.where(np.isfinite(hi), hi, -np.inf).max(axis=1)
                 - np.where(np.isfinite(lo), lo, np.inf).min(axis=1), np.nan)
    per = 24 // hours
    return wd.rolling_median(r, N["range_days"] * per, N["range_days"] * per // 2)[per - 1:: per]


def ahead(x: np.ndarray, hours: int, largest: bool) -> np.ndarray:
    """Largest (smallest) value of the next ``hours`` rows; NaN where they reach past the data."""
    fill = -np.inf if largest else np.inf
    y = np.where(np.isfinite(x), x, fill)
    f = maximum_filter1d if largest else minimum_filter1d
    # window t+1 .. t+hours
    got = f(y, hours, axis=0, origin=-(hours // 2) if hours % 2 else -(hours // 2) + 0,
            mode="constant", cval=fill)
    out = np.full(x.shape, np.nan)
    out[:-1] = got[1:]
    out[len(x) - hours:] = np.nan
    return out


def scan(b: wd.Bars, u: wd.Universe, form: str, start, fine=None, without=None, seed: int = 1,
         geometry: bool = True) -> Found:
    """All cases of one form. ``fine``: source of 5-minute bars (short form). ``without``: rows x
    coins that must not take part (Bitcoin in the months of its zero-fee offer)."""
    k, five = N[form], C["B5"]
    window, per_hour = k["window_hours"], 1 if form == "middle" else 12
    size = median_range(b, k["range_hours"])
    held = [minutes(h) // 60 for h in G["attract"][form]]
    with np.errstate(invalid="ignore", divide="ignore"):
        close = np.log(b.level.astype(float))
        high, low = np.log(b.high.astype(float)), np.log(b.low.astype(float))
    far = {h: (ahead(high, h, True), ahead(low, h, False)) for h in held} if geometry else {}
    rng = np.random.default_rng([BASE["seed"], seed])
    broken = {"up": [], "down": []}
    attract, hold = {h: [] for h in held}, []
    first = max(int(np.searchsorted(b.times, np.datetime64(start), side="left")) // 24,
                window // 24 + 1)
    cols_all = np.arange(b.n) if fine is None else np.asarray(fine.cols)
    for d in range(first, len(b.times) // 24):
        # the day whose hours are 24 d .. 24 d + 23; what holds for it was known at row 24 d - 1
        t0, use = 24 * d - 1, u.eligible[d - 1].copy()
        if without is not None:
            use &= ~without[t0]
        width = size[d - 1] * N["bucket"]
        cols = cols_all[use[cols_all] & (width[cols_all] > 1e-5)]
        if not len(cols):
            continue
        if fine is None:
            s = slice(t0 + 1 - window, t0 + 25)
            h, lo, q = b.high[s][:, cols], b.low[s][:, cols], b.quote[s][:, cols]
        else:
            t = fine.load((t0 + 1 - window) * 12, (t0 + 25) * 12)
            at = np.searchsorted(cols_all, cols)
            h, lo, q = (t[x][:, at] for x in ("high", "low", "quote"))
        w = width[cols].astype(float)
        profile, edge = lv.day_profiles(h, lo, q, w, window * per_hour, per_hour)
        node = lv.nodes(profile, N["factor"])                       # hour 0..24 x coin x bucket
        centre = lv.centres(edge, w, profile.shape[2])              # coin x bucket
        c = close[t0 - five["side_hours"]: t0 + 25][:, cols]        # 24 before, then 0..24
        _broken(broken, node, centre, c, w, t0, cols, five)
        if geometry:
            _attract(attract, node, centre, c[five["side_hours"]:], size[d - 1, cols], far, t0,
                     cols, form)
            _hold(hold, node[0], centre, high, low, close, size[d - 1, cols], t0, cols, form, rng)

    def joined(parts, k):
        return tuple(np.concatenate(x) for x in zip(*parts, strict=True)) if parts else tuple(
            np.zeros(0, dtype=int) for _ in range(k))
    return Found({k: joined(v, 2) for k, v in broken.items()},
                 {k: joined(v, 4) for k, v in attract.items()}, joined(hold, 4))


def _broken(out, node, centre, c, w, t0, cols, five) -> None:
    """First hourly close beyond a node by one bucket, after at least 12 of 24 hours on its other
    side; the node stood in the profile that ended an hour before."""
    n = five["side_hours"]
    for way, sign in (("up", 1.0), ("down", -1.0)):
        x, at = sign * c, sign * centre
        with np.errstate(invalid="ignore"):
            before = (x[:, :, None] < at[None]).astype(np.int16)    # on the other side
            total = np.concatenate([np.zeros((1, *before.shape[1:]), np.int16),
                                    np.cumsum(before, axis=0, dtype=np.int16)])
            other = total[n + 1: n + 25] - total[1: 25]             # of the 24 closes before
            line = at + w[:, None]
            now = x[n + 1: n + 25, :, None] > line[None]
            just = x[n: n + 24, :, None] <= line[None]
        hit = (node[:24] & now & just & (other >= five["side_least"])).any(axis=2)
        h, j = np.nonzero(hit)
        out[way].append((t0 + 1 + h, cols[j]))


def _attract(out, node, centre, c, size, far, t0, cols, form) -> None:
    step = 4 if form == "middle" else 1
    hours = np.arange(0, 24, step)
    away = (centre[None] - c[hours][:, :, None]) / size[None, :, None]
    near = (np.abs(away) >= G["attract"]["near"]) & (np.abs(away) <= G["attract"]["far"])
    n = node[hours] & near
    up, down = (n & (away > 0)), (n & (away < 0))
    one = up.any(axis=2) ^ down.any(axis=2)
    dist = np.where(n, np.abs(away), np.inf).min(axis=2)            # the nearest of them
    h, j = np.nonzero(one & np.isfinite(c[hours]))
    if not len(h):
        return
    rows, gap = t0 + hours[h], dist[h, j] * size[j]
    side = np.where(up.any(axis=2)[h, j], 1.0, -1.0)
    here = c[hours[h], j]
    for hold, (top, bottom) in far.items():
        hi, lo = top[rows, cols[j]] - here, here - bottom[rows, cols[j]]
        with np.errstate(invalid="ignore"):
            above, below = (hi >= gap).astype(float), (lo >= gap).astype(float)
        value = np.where(np.isfinite(hi) & np.isfinite(lo), side * (above - below), np.nan)
        out[hold].append((rows, cols[j], value, side))


def _hold(out, node, centre, high, low, close, size, t0, cols, form, rng) -> None:
    k = G["hold"]
    away, limit = k["away_hours"], k["limit_hours"][form]
    j, b = np.nonzero(node)
    if not len(j) or t0 + 24 + limit >= len(close):
        return
    level = centre[j, b]
    if k["compare"] == "mirror":                         # as far away, on the other side of price
        moved = 2 * close[t0, cols[j]] - level
    else:
        sign = np.where(rng.random(len(j)) < 0.5, 1.0, -1.0)
        moved = level + sign * rng.uniform(*k["shift"], len(j)) * size[j]
    j, level = np.r_[j, j], np.r_[level, moved]
    kind = np.r_[np.zeros(len(moved), dtype=int), np.ones(len(moved), dtype=int)]
    span = slice(t0 + 1 - away, t0 + 25)
    with np.errstate(invalid="ignore"):
        touch = (low[span][:, cols[j]] <= level) & (high[span][:, cols[j]] >= level)
    c = np.concatenate([np.zeros((1, len(j)), int), np.cumsum(touch, axis=0)])
    fresh = touch[away:] & (c[away:-1] - c[:-1 - away] == 0)
    some = fresh.any(axis=0)
    if not some.any():
        return
    j, level, kind = j[some], level[some], kind[some]
    at = t0 + 1 + np.argmax(fresh[:, some], axis=0)
    side = np.sign(close[at - 1, cols[j]] - level)                  # where price came from
    path = close[at[None, :] + np.arange(limit)[:, None], cols[j][None, :]]
    x = side * (path - level) / size[j]
    with np.errstate(invalid="ignore"):
        back, through = x >= k["half_range"], x <= -k["half_range"]
    first = [np.where(m.any(axis=0), np.argmax(m, axis=0), limit + 1) for m in (back, through)]
    known = (np.minimum(*first) <= limit) & (side != 0)
    out.append((at[known], cols[j][known], (first[0] < first[1])[known].astype(float),
                kind[known]))


# ---------------------------------------------------------------------------------- tests
def signed(clock: ms.Clock, unit: np.ndarray, value: np.ndarray, arm=None) -> stats.Sample:
    """Placebo by symmetry: node and mirror (or node and comparison point) change places in a random
    half of the units, all cases of a unit together. Mean 0."""
    s = clock.sample()
    s.pooled = G["pool_cases"]
    for k in (0, 1) if arm is not None else (0,):
        at = np.ones(len(value), dtype=bool) if arm is None else arm == k
        s.add(unit[at], value[at], k)
    w = s.weights()
    side = np.array([1.0, -1.0 if s.arms == 2 else 0.0])
    whole = np.maximum(w.sum(axis=0), 1)
    mean = s.s.sum(axis=0) / np.maximum(s.n.sum(axis=0), 1) if s.pooled else np.array(
        [_mean_of(s, k) for k in (0, 1)])
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where(s.n > 0, s.s / s.n, 0.0)
    # what each unit adds to the estimate, about zero for one arm, about the common mean for two
    centre = np.zeros(2) if s.arms == 1 else np.full(2, mean.mean())
    adds = ((x - centre) * w / whole * side).sum(axis=1)
    s.given = (0.0, float(np.sqrt((adds**2).sum())))
    return s


def _mean_of(s: stats.Sample, k: int) -> float:
    w = s.weights()[:, k]
    x = np.divide(s.s[:, k], s.n[:, k], out=np.zeros(s.size), where=s.n[:, k] > 0)
    return float((x * w).sum() / max(w.sum(), 1))


def tests(b: wd.Bars, found: Found, cells: list[Cell], cls: np.ndarray) -> dict[str, ms.Result]:
    """The geometry cells of one level. Units: the day (short), the week (middle)."""
    out = {}
    for c in cells:
        if c.of["what"] == "attract":
            hours = bars(f"{c.h * b_minutes(c)}m", "middle")
            rows, cols, value, side = found.attract[hours]
            arm = None
            if G["attract"]["balance"] and len(rows):       # nodes above and below in equal parts
                arm = np.where(side > 0, 0, 1)
                value = np.where(side > 0, value, -np.asarray(value)) / 2
        else:
            rows, cols, value, arm = found.hold
        if not len(rows):
            out[c.name] = ms.Result(c, [ms.Clock(b.times[:1], c.level).sample()])
            continue
        clock = ms.Clock(b.times[rows], c.level)
        s = signed(clock, clock.unit, np.asarray(value, dtype=float), arm)
        g = cls[np.maximum(wd.day_of(rows, 60), 0), cols]
        for a in (0, 1):
            at = np.ones(len(rows), dtype=bool) if arm is None else arm == a
            for k in range(3):
                mine = at & (g == k)
                s.add_class(clock.unit[mine], np.asarray(value, dtype=float)[mine], a, k)
            if arm is None:
                break
        out[c.name] = ms.Result(c, [s])
    return out


def b_minutes(c: Cell) -> int:
    return BASE["levels"][c.level]["bar"]
