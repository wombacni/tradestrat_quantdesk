# ruff: noqa: E501
"""ml_setting_persistence, part 3: worlds whose truth is known.

(a) `Planted`: the demeaned real books with a random sign for every calendar year, common to all units, plus a planted true
    return after costs: a level common to all settings and a ranking between them. Only what comes through the gate is used.
(b) `random_prices`: made-up daily returns with the calendars, gaps, member counts, volatility and correlations of the
    real groups, no predictability, pushed through books.py like real prices.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from books import YEAR, build_units

SHAPES = {"smooth": None, "slope": np.linspace(-1, 1, 7), "1 month bad": np.array([-1.0, 0, 0, 0, 0, 0, 0]),
          "1 and 3 bad": np.array([-1.0, -1, 0, 0, 0, 0, 0]), "one good": np.array([0, 0, 0, 0, 1.0, 0, 0])}


class Planted:
    """spread: true standard deviation between settings; length: years until a new ranking is drawn (0: never);
    shared: one ranking for all units; only: spread in this family alone; level: true Sharpe of the rule; calm: instead of the
    real fluctuations even noise, nearly the same for all settings and another in each unit (only to walk the path of section 4
    that wants a small error); fixed: one ranking drawn once and the same in every world. Spread and level are Sharpe ratios: a setting's planted return a year is its
    Sharpe ratio times the volatility its own series really has (1.0 to 1.3, since the past volatility used for equal risk
    falls short of the later one)."""

    def __init__(self, units, count, spread=0.0, length=0, shared=False, shape="smooth", level=0.3, only=None, calm=False, fixed=False, seed=1):
        if not all(u.blind for u in units):
            raise ValueError("planted worlds are built on demeaned books only")
        rng = np.random.default_rng(seed)
        self.units, self.calm = units, calm
        self.first = min(u.months[0].year for u in units)
        self.span = max(u.months[-1].year for u in units) - self.first + 1
        self.sign = rng.choice([-1.0, 1.0], (count, self.span))
        rank = self._ranking(rng, count, length, shared, shape, only)
        if fixed:
            rank = [np.broadcast_to(z[:1], z.shape) for z in rank]
        self.true = [(level + spread * z) * (u.gross.std(0) * YEAR)
                     for u, z in zip(units, rank, strict=True)]

    def _ranking(self, rng, count, length, shared, shape, only):
        """worlds x calendar years x settings per unit, mean zero over settings; variance over settings one on average."""
        k = self.units[0].gross.shape[1]
        corr = [np.corrcoef(u.gross.T) for u in self.units]
        if SHAPES[shape] is not None:
            z = SHAPES[shape] - SHAPES[shape].mean()
            z = z / np.sqrt((z ** 2).sum() / (k - 1))
            return [np.broadcast_to(z * (only in (None, u.family)), (count, self.span, k)) for u in self.units]
        n = self.span // length + 2 if length else 1
        root = np.linalg.cholesky(np.mean(corr, 0) + 1e-6 * np.eye(k))
        common, start = rng.standard_normal((count, n, k)) @ root.T, rng.integers(0, max(length, 1), count)
        out = []
        for c in corr:
            if shared:
                z, at = common, start
            else:
                z = rng.standard_normal((count, n, k)) @ np.linalg.cholesky(c + 1e-6 * np.eye(k)).T
                at = rng.integers(0, max(length, 1), count)
            z = z - z.mean(2, keepdims=True)
            spell = (np.arange(self.span)[None] + at[:, None]) // length if length else np.zeros((count, self.span), int)
            out.append(np.take_along_axis(z, spell[..., None], 1))
        size = [(z[:, u.months[0].year - self.first:] ** 2).sum(2).mean(1) / (k - 1) for z, u in zip(out, self.units, strict=True)]
        size = np.sqrt(np.mean(size, 0))[:, None, None]
        return [z / size * (only in (None, u.family)) for z, u in zip(out, self.units, strict=True)]

    def truth(self, i) -> np.ndarray:
        """True monthly return before costs, worlds x months x settings: after its own costs each setting earns what was planted."""
        u = self.units[i]
        return self.true[i][:, np.asarray(u.months.year) - self.first] / 12 + u.bps / 1e4 * u.trades.own

    def gross(self, i) -> np.ndarray:
        u = self.units[i]
        at = np.asarray(u.months.year) - self.first
        if self.calm:
            rng = np.random.default_rng(1000 + i)
            shape = (len(self.sign), *u.gross.shape)
            return (rng.standard_normal((*shape[:2], 1)) + 0.05 * rng.standard_normal(shape)) / YEAR + self.truth(i)
        return u.gross * self.sign[:, at, None] + self.truth(i)

    def __iter__(self):
        return (self.gross(i) for i in range(len(self.units)))


def random_prices(shape: dict, rng, drift: float = 0.0) -> dict:
    """group -> daily returns; correlated inside a group like the real ones, fat tails (t with 5 degrees), every member drifting with this Sharpe ratio."""
    out = {}
    for g, s in shape.items():
        days, members = s["has"].shape
        t = rng.standard_t(5, (days, members)) / np.sqrt(5 / 3) @ s["root"].T
        r = s["vol"] * (t + drift / np.sqrt(252))
        out[g] = pd.DataFrame(np.maximum(r, -0.9), s["has"].index, s["has"].columns).where(s["has"])
    out["industries_excess"] = out["industries"]
    return out


def random_units(shape: dict, cfg: dict, seed: int, drift: float = 0.0, long_only: bool = False, bps: float | None = None):
    return build_units(random_prices(shape, np.random.default_rng(seed), drift), cfg, long_only, bps)
