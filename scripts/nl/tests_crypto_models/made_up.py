"""Made-up markets for this test: those of ``crypto_base.fake`` with both markets and bars of five
minutes, and the planted effects of the plan's section 7.

    strength   the best fifth by 28 days gains so much a day (planted by the shared maker)
    meet       coins with heavy buying AND a falling price over 24 hours gain on the next day. The
               gain is centred over both features, so that neither has an effect of its own
    shape      the last 24 hourly returns zigzag: their signs alternate more often than those of
               four coins in five. No column holds that
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import fake
from crypto_base.world import World

OWN = ("meet", "shape")


class Planter(fake.Maker):
    """The shared maker with one more pass for the effects of this test. Hourly bars only."""

    def __init__(self, seed: int, own: dict, **more):
        self.planted = own
        super().__init__(seed, 60, **more)

    def _levels(self) -> None:
        super()._levels()
        months = range(len(self.cuts) - 1)
        parts = [self.returns(m) for m in months]
        r, z = (np.concatenate(x) for x in zip(*parts, strict=True))
        d = len(self.days)
        share = np.concatenate([self._share(m, z[self.stretch(m)], 0) for m in months])
        extra = np.zeros_like(r)
        live = (np.arange(d)[:, None] > self.born) & (np.arange(d)[:, None] < self.dead)
        flips = np.zeros(r.shape, dtype=np.float32)
        flips[1:] = np.sign(z[1:]) != np.sign(z[:-1])

        def day(x):
            return x.reshape(d, 24, self.n).sum(axis=1)
        bought, moved, zigzag = day(share), day(r), day(flips)
        for t in range(1, d - 1):
            cols = np.flatnonzero(live[t] & live[t - 1])
            if len(cols) < 20:
                continue
            gain = np.zeros(self.n)
            if "meet" in self.planted:
                a, b = bought[t - 1, cols], moved[t - 1, cols]
                gain[cols] += self.planted["meet"] * meeting(a, b)
            if "shape" in self.planted:
                top = cols[np.argsort(-zigzag[t - 1, cols], kind="stable")[: len(cols) // 5]]
                gain[top] += self.planted["shape"]
            extra[24 * t: 24 * t + 24] += (gain / 24).astype(np.float32)
        self.extra = extra
        self._pass()


def meeting(bought: np.ndarray, moved: np.ndarray) -> np.ndarray:
    """1 where buying is in the top half and the move in the bottom half, or the other way round, -1
    else: neither feature alone says anything."""
    a, b = (np.argsort(np.argsort(x)) >= len(x) / 2 for x in (bought, moved))
    return np.where(a != b, 1.0, -1.0)


class Side:
    """The spot side of a maker as a source of 5-minute bars."""

    def __init__(self, maker: fake.Maker):
        self.maker, self.cols = maker, maker.cols
        self.times, self.names = maker.times, maker.names

    @property
    def hs_day(self) -> np.ndarray:
        return self.maker.hs_day

    def load(self, first: int, stop: int) -> dict:
        return self.maker.load(first, stop, "spot")


def expected(g, h: int) -> np.ndarray:
    """What every coin of a market without a planted effect earns on average from fill to fill, by
    construction: beta times the drift of the market. Decisions x coins. A forecast scored against
    this shows the bias of a reading without the luck of one history."""
    k = g.w.notes["maker"]
    f = np.expm1(k.drift * k.beta * h / 24)
    return np.where(np.isfinite(g.f[h]), f[None, :], np.nan).astype(np.float32)


def world(seed: int, minutes: int = 5, effects: dict | None = None, **more) -> World:
    """Spot and perpetuals with 5-minute bars (``minutes`` 5), or hourly bars alone (60), which the
    planted effects need."""
    effects = dict(effects or {})
    own = {k: effects.pop(k) for k in OWN if k in effects}
    if own:
        if minutes != 60:
            raise ValueError("effects are planted on hourly bars only")
        k = Planter(seed, own, **more)
    elif effects or minutes == 60:
        return fake.world(seed, 60, effects=effects, **more)
    else:
        k = fake.Maker(seed, minutes, **more)
    assets = fake.assets_of(k)
    spot, um = fake.hourly(k, "spot"), fake.hourly(k, "um")
    for b in (spot, um):
        b.names = [f"SYN{i:03d}" for i in range(k.n)]
    years = sorted(set(k.days.year))
    rng = np.random.default_rng([seed, 9])
    drawn = {int(y): np.isin(np.arange(k.n), rng.choice(k.n, int(0.75 * k.n), replace=False))
             for y in years}
    fine = minutes < 60
    return World(spot, um, assets, pd.Series(0.00005, index=k.days),
                 pd.Series(1.0, index=k.days), drawn, short=k if fine else None,
                 fine_spot=Side(k) if fine else None, notes={"maker": k})
