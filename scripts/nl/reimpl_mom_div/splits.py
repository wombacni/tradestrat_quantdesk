"""The split factor inside the store's volume, so that traded dollar volume can be rebuilt (C11).

The store (Yahoo) gives ``close`` (split and dividend adjusted), ``close_raw`` (as traded =
split-only close x product of later split ratios) and ``volume`` multiplied by those ratios.
Traded dollar volume of day t = close_raw x volume / factor(t), factor(t) = product of all split
ratios after t up to the end of the file. Yahoo records many spin-offs as splits and adjusts the
volume by them too, sometimes on top of a dividend adjustment on the same day.

Steps of close_raw/close mark candidate dates. Which ratio belongs to a date is read from the
volume: a traded volume is a whole number of round lots, so volume / factor must be one. That
identifies the factor to about six digits.

``close`` and ``close_raw`` are used over the whole file (the factor depends on later splits);
``volume`` only up to the end of the development period.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import numpy as np

LOT = 100
MIN_STEP = 0.0005         # steps of raw/adjusted smaller than this are never splits
SPLIT_LIKE = (0.996, 1.015)  # outside this range a step may carry a split
MIN_DAYS = 10             # volume days needed to judge a segment
WINDOW = 250              # volume days used, the latest of the segment
ACCEPT = 0.75             # share of round-lot days that confirms a factor
MAX_TOL = 25.0            # shares; with a wider tolerance than this the test is weak
SAME = 1e-5               # factors closer than this are one and the same


@dataclass
class SplitResult:
    factor: np.ndarray            # per development row
    events: list[dict]            # rows with a ratio other than 1
    unresolved: list[dict]        # segments the volume could not confirm


def lot_share(volume: np.ndarray, factors: np.ndarray) -> np.ndarray:
    """Per factor, the share of days whose volume / factor is a whole number of lots."""
    ulp = np.spacing(volume.astype(np.float32)).astype(float)
    out = np.empty(len(factors))
    for a in range(0, len(factors), 2000):
        s = factors[a:a + 2000, None]
        x = volume[None, :] / s
        tol = (1.0 + ulp[None, :] / 2.0) / s                # integer rounding and float32
        # big reverse splits (1:50): allow plain rounding only, or everything would pass
        tight = (0.501 + ulp[None, :] / 2.0) / s
        tol = np.where(tol > MAX_TOL, tight, tol)
        out[a:a + 2000] = (np.abs(x - LOT * np.round(x / LOT)) <= tol).mean(axis=1)
    return out


def refine(volume: np.ndarray, factor: float) -> float:
    """Least-squares factor given the lot counts implied by a close starting value."""
    for _ in range(3):
        lots = np.round(volume / (LOT * factor))
        near = (np.abs(volume / factor - LOT * lots) < 30) & (lots > 0)
        if near.sum() < 3:
            break
        factor = float((volume[near] * lots[near]).sum() / (LOT * (lots[near] ** 2).sum()))
    return factor


def exact_rationals(x: np.ndarray) -> np.ndarray:
    """Remove float noise: a value next to a tidy rational is that rational."""
    out = np.array(x, dtype=float)
    done = np.zeros(out.shape, dtype=bool)
    for q in (*range(1, 26), 40, 50, 100, 200, 250, 500, 1000, 10000):
        near = np.round(out * q) / q
        slack = 6e-7 * np.maximum(near, 1e-9) if q <= 100 else 6e-7    # fine grids: stricter
        hit = ~done & (near > 0) & (np.abs(out - near) < slack)
        out[hit] = near[hit]
        done |= hit
    return out


def split_like(step: float) -> bool:
    """A large step, or a smaller one that is exactly a two or three digit number."""
    if not SPLIT_LIKE[0] <= step <= SPLIT_LIKE[1]:
        return True
    return abs(step - 1.0) >= 0.0049 and abs(step - round(step, 3)) < 6e-7


def ratios_near(step: float, decimals: int = 3, max_den: int = 25) -> np.ndarray:
    """Candidate split ratios of one step: the step itself, simple fractions and short decimals
    from step/1.7 (the rest then being a dividend-type adjustment) to the step."""
    lo, hi = step / 1.7, step * 1.0003
    unit = 10 ** decimals
    out = [np.array([step]), np.arange(np.ceil(lo * unit), np.floor(hi * unit) + 1) / unit]
    for q in range(1, max_den + 1):
        out.append(np.arange(np.ceil(lo * q), np.floor(hi * q) + 1) / q)
    for num in (1000, 10000):                            # "10000 : 4798" style ratios
        out.append(num / np.arange(max(np.floor(num / hi), 1), np.ceil(num / lo) + 1))
    vals = np.unique(np.concatenate(out))
    vals = vals[vals <= hi]
    return vals[(vals > 0) & (np.abs(vals - 1.0) > 1e-9)]


def snap(step: float) -> float:
    """Fallback without volume evidence: a large step close to a simple number is a split."""
    if SPLIT_LIKE[0] <= step <= 1.02:
        return 1.0
    for q in (1, 2, 3, 4, 5, 8, 10, 20, 25, 1000):
        r = round(step * q) / q
        if r > 0 and abs(r / step - 1.0) < 2e-5:
            return r
    return 1.0


def _solve(volume: np.ndarray, after: float, steps: list[float]) -> tuple[list[float], float]:
    """Ratios of the pending events such that the segment before them passes the lot test.

    A factor that is too small by a whole number also passes (lots stay round), so the answer is
    the **largest** passing factor among the candidates the steps allow. Returns (ratios in the
    order of ``steps``, share); if nothing passes, the best share.
    """
    ones = [1.0] * len(steps)
    best = {"ratios": ones, "product": 1.0,
            "share": float(lot_share(volume, np.array([after]))[0])}

    def take(candidates: list[list[float]]) -> None:
        if not candidates:
            return
        candidates = exact_rationals(np.array(candidates)).tolist()
        prods = np.array(candidates).prod(axis=1)
        factors = after * prods
        if len(factors) <= 100:          # fit each factor to the volumes before judging it
            fitted = np.array([refine(volume, float(x)) for x in factors])
            factors = np.where(np.abs(fitted / factors - 1.0) < SAME, fitted, factors)
        share = lot_share(volume, factors)
        share[(0.5 / factors) > MAX_TOL * 1.001] = 0.0       # below 0.02: untestable
        ok = np.flatnonzero(share >= ACCEPT)
        if len(ok):                                   # largest passing factor, then best share
            top = ok[prods[ok] >= prods[ok].max() * (1.0 - SAME)]
            k = int(top[np.argmax(share[top])])
            better = (best["share"] < ACCEPT or prods[k] > best["product"] * (1 + SAME)
                      or (prods[k] >= best["product"] * (1 - SAME) and share[k] > best["share"]))
        else:                                         # record how close it came, nothing else
            if best["share"] < ACCEPT:
                best["share"] = max(best["share"], float(share.max()))
            return
        if better:
            best.update(ratios=list(candidates[k]), product=float(prods[k]),
                        share=float(share[k]))

    def vary(i: int, ratios: np.ndarray) -> list[list[float]]:
        base = best["ratios"]
        return [[r if j == i else base[j] for j in range(len(steps))]
                for r in np.concatenate([[1.0], ratios])]

    def exact(i: int, g: float) -> float:
        """The ratio of event ``i`` near its step ``g``, fitted to the volumes."""
        rest = after * np.prod([r for j, r in enumerate(best["ratios"]) if j != i])
        r = refine(volume, float(rest * g)) / rest
        return float(r) if abs(r / g - 1.0) < 1e-4 else 1.0

    like = [i for i, g in enumerate(steps) if split_like(g)]
    if like:
        keep = like[:8]                               # whole steps and short ratios, together
        options = [sorted({1.0, *exact_rationals(np.array(
            [steps[i], exact(i, steps[i])])).tolist()}) for i in keep]
        rows = []
        for pick in product(*options):
            row = ones.copy()
            for i, r in zip(keep, pick, strict=True):
                row[i] = r
            rows.append(row)
        for a in range(0, len(rows), 4000):
            take(rows[a:a + 4000])
        for _ in range(2):                            # refine one event at a time
            for i in like:
                take(vary(i, ratios_near(steps[i])))
    if best["share"] < ACCEPT:                        # finer ratios, then small steps
        for decimals in (4, 5):
            for i in like:
                take(vary(i, ratios_near(steps[i], decimals=decimals, max_den=100)))
            if best["share"] >= ACCEPT:
                break
    if best["share"] < ACCEPT:
        for i, g in enumerate(steps):
            lo, hi = sorted((1.0, float(g)))
            small = np.arange(np.ceil(lo * 1e5), np.floor(hi * 1e5) + 1) / 1e5
            take(vary(i, np.concatenate([[g, round(float(g), 3), round(float(g), 4),
                                          exact(i, g)], small[:20000]])))
            if best["share"] >= ACCEPT:
                break
    return best["ratios"], best["share"]


def split_factor(dates: np.ndarray, close: np.ndarray, close_raw: np.ndarray,
                 volume: np.ndarray) -> SplitResult:
    """``dates``, ``close``, ``close_raw``: the whole file. ``volume``: its first rows only (the
    development period). Returns the factor for those rows."""
    n, n_dev = len(close), len(volume)
    f = close_raw / close
    step = np.ones(n)
    step[1:] = f[:-1] / f[1:]
    events = [int(t) for t in np.flatnonzero(np.abs(step - 1.0) > MIN_STEP)]
    bounds = [0, *events]
    factor = np.ones(n)
    used: list[dict] = []
    unresolved: list[dict] = []
    current = 1.0                                 # factor of the latest segment
    pending: list[int] = []                       # events, latest first

    def days(a: int, b: int) -> np.ndarray:
        v = volume[a:min(b, n_dev)]
        return v[v > 0][-WINDOW:]

    last = bounds[-1]
    v = days(last, n)
    if len(v) >= MIN_DAYS and (s := float(lot_share(v, np.array([1.0]))[0])) < ACCEPT:
        unresolved.append({"from": dates[last], "to": dates[n_dev - 1], "share": s,
                           "factor": 1.0, "note": "after the last step"})
    for k in range(len(events) - 1, -1, -1):
        t, start = events[k], bounds[k]
        pending.append(t)
        v = days(start, t)
        if len(v) < MIN_DAYS and not (start == 0 and len(v) >= 3):
            continue                              # judged together with an earlier segment
        steps = [float(step[p]) for p in pending]
        ratios, share = _solve(v, current, steps)
        # ratios such as 1.0027455 are beyond the candidate lists: fit the factor itself
        product_ = current * float(np.prod(ratios))
        fitted = refine(v, product_)
        fitted_share = float(lot_share(v, np.array([fitted]))[0])
        tweak = 1.0
        if abs(fitted / product_ - 1.0) < SAME and fitted_share >= max(share, ACCEPT):
            tweak, share = fitted / product_, fitted_share
        if share < ACCEPT:
            ratios = [snap(g) for g in steps]
            unresolved.append({"from": dates[start], "to": dates[t - 1], "share": share,
                               "factor": current * float(np.prod(ratios)),
                               "note": "steps " + " ".join(f"{g:.5f}" for g in steps)})
        for i, p in enumerate(pending):           # assign segment by segment, latest first
            if ratios[i] != 1.0:
                used.append({"date": dates[p], "ratio": ratios[i], "step": steps[i],
                             "confirmed": share >= ACCEPT})
            current *= ratios[i] * (tweak if i == len(pending) - 1 else 1.0)
            factor[bounds[events.index(p)]:p] = current
        pending = []
    for p in pending:                             # too little volume at the start of the file
        r = snap(float(step[p]))
        if r != 1.0:
            used.append({"date": dates[p], "ratio": r, "step": float(step[p]),
                         "confirmed": False})
        current *= r
        factor[bounds[events.index(p)]:p] = current
    return SplitResult(factor[:n_dev], used, unresolved)
