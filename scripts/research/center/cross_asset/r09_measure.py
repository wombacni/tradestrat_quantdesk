# ruff: noqa: E501, B905
"""Round 9 of cross_asset: how long merit lasts. The measures, on tables of merit by year and rule only.

``m`` is years x rules (NaN where a rule could not be judged); ``family`` names the family of each rule. A family weighs one,
its rules share the weight. ``links`` compares each two years. Nothing here loads a price.
"""

from __future__ import annotations

import warnings

import numpy as np

warnings.filterwarnings("ignore", message="Mean of empty slice|Degrees of freedom")


def weights(there: np.ndarray, family: np.ndarray) -> np.ndarray:
    """Weight of each rule (years x rules): one for a family, shared by those of its rules that are there."""
    w = np.zeros(there.shape)
    for f in np.unique(family):
        k = family == f
        n = there[:, k].sum(1, keepdims=True)
        w[:, k] = np.where(there[:, k], 1.0 / np.maximum(n, 1), 0.0)
    return w


def ranks(m: np.ndarray, family: np.ndarray) -> np.ndarray:
    """Place of each rule in its year, 0 to 1, families counting once; ties share their place."""
    there = np.isfinite(m)
    w = weights(there, family)
    out = np.full(m.shape, np.nan)
    for y in range(len(m)):
        k = there[y]
        if k.any():
            v, a = m[y, k], w[y, k]
            below = (v[None, :] < v[:, None]) @ a
            same = (v[None, :] == v[:, None]) @ a
            out[y, k] = (below + same / 2) / a.sum()
    return out


def links(x: np.ndarray, family: np.ndarray, centre: bool = True, least: int = 6) -> np.ndarray:
    """Years x years. ``centre``: weighted correlation over the rules both years have; else the mean product."""
    there = np.isfinite(x)
    w = weights(there, family)
    both = np.sqrt(w[:, None, :] * w[None, :, :])
    n = (there[:, None, :] & there[None, :, :]).sum(2)
    v = np.where(there, x, 0.0)
    s = both.sum(2)
    s = np.where((n >= least) & (s > 0), s, np.nan)
    ab = np.einsum("ijk,ik,jk->ij", both, v, v) / s
    if not centre:
        return ab
    a = np.einsum("ijk,ik->ij", both, v) / s
    aa = np.einsum("ijk,ik->ij", both, v * v) / s
    return (ab - a * a.T) / np.sqrt((aa - a * a) * (aa.T - a.T * a.T))


def without_family(m: np.ndarray, family: np.ndarray, least: int = 3) -> np.ndarray:
    """Merit less the mean of the rule's own family in the same year; families with fewer than ``least`` rules drop out."""
    out = np.full(m.shape, np.nan)
    for f in np.unique(family):
        k = np.flatnonzero(family == f)
        n = np.isfinite(m[:, k]).sum(1)
        ok = n >= least
        out[np.ix_(ok, k)] = m[np.ix_(ok, k)] - np.nanmean(m[np.ix_(ok, k)], axis=1, keepdims=True)
    return out


def by_start(k: np.ndarray, distances) -> np.ndarray:
    """Start years x distances: link of the year with the year ``d`` later (NaN past the end)."""
    t = len(k)
    out = np.full((t, len(distances)), np.nan)
    for j, d in enumerate(distances):
        if d < t:
            out[: t - d, j] = np.diagonal(k, d)
    return out


def mean_link(u: np.ndarray) -> float:
    """Mean over the years at each distance, then over the distances that have a figure."""
    n = np.isfinite(u).sum(0)
    if not n.any():
        return float("nan")
    return float((np.nansum(u, 0)[n > 0] / n[n > 0]).mean())


def drawn_years(t: int, block: int, draws: int, rng) -> np.ndarray:
    """Draws x t start years in blocks that run on round the end; the same table serves every ground."""
    first = rng.integers(0, t, (draws, -(-t // block)))
    return ((first[:, :, None] + np.arange(block)) % t).reshape(draws, -1)[:, :t]


def boot(u: np.ndarray, picks: np.ndarray) -> np.ndarray:
    """``mean_link`` for every row of ``picks``."""
    v, ok = np.where(np.isfinite(u), u, 0.0), np.isfinite(u)
    n = ok[picks].sum(1)
    s = v[picks].sum(1)
    has = n > 0
    return np.where(has, s / np.maximum(n, 1), 0.0).sum(1) / np.maximum(has.sum(1), 1)


def chance_flipped(k: np.ndarray, distances, draws: int, rng) -> float:
    """Chance of a mean link this high if no merit lasts: each year's whole table keeps or changes its sign by lot."""
    seen = mean_link(by_start(k, distances))
    s = rng.choice([-1.0, 1.0], (draws, len(k)))
    fake = np.array([mean_link(by_start(k * np.outer(a, a), distances)) for a in s])
    return float((1 + (fake >= seen).sum()) / (1 + draws))


def shuffled(k: np.ndarray, distances, draws: int, rng) -> np.ndarray:
    """Mean link with the years in random order: what a level that never changes gives by itself."""
    t = len(k)
    return np.array(
        [
            mean_link(by_start(k[np.ix_(p, p)], distances))
            for p in (rng.permutation(t) for _ in range(draws))
        ]
    )


def follow(
    past_from: np.ndarray, pays: np.ndarray, family: np.ndarray, years: int, least: int
) -> dict[str, np.ndarray]:
    """What the past would have picked. Row y uses ``past_from`` of the ``years`` years before y and ``pays`` of y only.

    best: mean of the third of the rules with the best past; plus: of all with a past above zero; all: of all rules.
    """
    t = len(pays)
    out = {n: np.full(t, np.nan) for n in ("best", "plus", "all")}
    for y in range(least, t):
        h = past_from[max(0, y - years) : y]
        n = np.isfinite(h).sum(0)
        past = np.where(n >= least, np.nansum(h, 0) / np.maximum(n, 1), np.nan)
        ok = np.isfinite(past) & np.isfinite(pays[y])
        if ok.sum() < 6:
            continue
        past, now, fam = past[ok], pays[y, ok], family[ok]
        w = weights(np.ones((1, ok.sum()), bool), fam)[0]
        place = ranks(past[None, :], fam)[0]
        out["all"][y] = np.average(now, weights=w)
        out["best"][y] = (
            np.average(now[place > 2 / 3], weights=w[place > 2 / 3])
            if (place > 2 / 3).any()
            else np.nan
        )
        if (past > 0).any():
            out["plus"][y] = np.average(now[past > 0], weights=w[past > 0])
    return out


def half_life(near_to_far: np.ndarray, distances) -> tuple[float, float, float]:
    """Level, moving part and half-life (years) of the curve level + moving * 0.5 ** (d / half-life), least squares."""
    d = np.asarray(distances, float)
    best = (np.inf, 0.0, 0.0, np.nan)
    for h in np.arange(0.5, 10.01, 0.25):
        x = np.column_stack([np.ones(len(d)), 0.5 ** (d / h)])
        c, *_ = np.linalg.lstsq(x, near_to_far, rcond=None)
        e = float(((near_to_far - x @ c) ** 2).sum())
        if e < best[0]:
            best = (e, float(c[0]), float(c[1]), float(h))
    return best[1:]


def pieces(x: np.ndarray, family: np.ndarray, distances, least: int = 6) -> np.ndarray:
    """Sums of the weighted correlation, family by family: 6 x families x start years x distances (NaN where no link exists).

    From these the link of any drawn mix of families follows without going back to the rules."""
    there = np.isfinite(x)
    w = weights(there, family)
    v = np.where(there, x, 0.0)
    names = np.unique(family)
    out = np.full((6, len(names), len(x), len(distances)), np.nan)
    for j, dist in enumerate(distances):
        t = len(x) - dist
        if t < 1:
            continue
        b = np.sqrt(w[:t] * w[dist:])
        p, q = v[:t], v[dist:]
        few = (there[:t] & there[dist:]).sum(1) < least
        for i, f in enumerate(names):
            k = family == f
            for m, z in enumerate((1.0, p * q, p, q, p * p, q * q)):
                a = (b * z)[:, k].sum(1)
                a[few] = np.nan
                out[m, i, :t, j] = a
    return out


def drawn_links(places: list[np.ndarray], picks: np.ndarray, mixes: np.ndarray) -> np.ndarray:
    """Mean link of a ground for each draw of years (``picks``) and families (``mixes``: draws x families, how often each)."""
    k = []
    for q in places:
        s, ab, a, b, aa, bb = np.einsum("df,mfyj->mdyj", mixes.astype(float), q)
        with np.errstate(all="ignore"):
            s = np.where(s > 0, s, np.nan)
            va, vb = aa / s - (a / s) ** 2, bb / s - (b / s) ** 2
            c = np.where((va > 1e-12) & (vb > 1e-12), (ab / s - a * b / s ** 2) / np.sqrt(va * vb), np.nan)
        k.append(c)
    with np.errstate(all="ignore"):
        k = np.nanmean(k, axis=0)                                    # draws x start years x distances
    k = np.take_along_axis(k, picks[:, :, None], axis=1)
    with np.errstate(all="ignore"):
        return np.nanmean(np.nanmean(k, axis=1), axis=1)


def drawn_mixes(families: int, draws: int, rng) -> np.ndarray:
    return rng.multinomial(families, np.full(families, 1 / families), draws)


def spread_error(x: np.ndarray) -> float:
    """Scatter of draws, by the middle 68% (a draw of one family alone can be wild)."""
    a, b = np.nanpercentile(x, [16, 84])
    return float((b - a) / 2)


def differ(grounds: list[list[np.ndarray]], picks: np.ndarray, mixes: np.ndarray) -> tuple[float, float, np.ndarray]:
    """Spread of the grounds' mean links, and the chance of a spread this wide if all had one link. Each draw takes the same
    years and the same families on every ground: a difference must not hang on a few years or on one family."""
    one = np.ones((1, mixes.shape[1]), int)
    every = np.arange(picks.shape[1])[None, :]
    seen = np.array([drawn_links(g, every, one)[0] for g in grounds])
    b = np.column_stack([drawn_links(g, picks, mixes) for g in grounds])
    b = b[np.isfinite(b).all(1)]
    wide = (b - b.mean(0)).std(1, ddof=1)
    return float(seen.std(ddof=1)), float((1 + (wide >= seen.std(ddof=1)).sum()) / (1 + len(wide))), seen


def rank_link(a: np.ndarray, b: np.ndarray) -> float:
    """Spearman over grounds."""
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])
