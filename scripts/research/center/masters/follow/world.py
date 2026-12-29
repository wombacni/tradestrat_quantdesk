"""Made-up worlds for `ma_gmx_follow`: prices, funding and rows as the files have them.

Prices are seeded walks without a drift unless one is asked for. Accounts have places, coins, a
usual holding time and a leaning to one side; with skill `p` a share of them takes the side of the
coming move with probability p. Nothing here is taken from a real account.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from follow import first_bar
from load import Changes, Market, changes_from, market_from
from rules import DAY, STEP, WAIT, ZERO, Calendar, markets

NAMES = sorted(set(markets().contract))


@dataclass(frozen=True)
class Plan:
    """Counts of accounts over all months; hours are the middle ones."""

    slow: int = 3600  # usually hold for a day or longer
    fast: int = 1200  # hours only: busy, and dropped by the holding rule
    casual: int = 600  # a handful of positions, never busy
    skilled: float = 0.0  # share of the slow ones
    p: float = 0.5  # chance that a skilled one takes the side that will win
    p_rest: float = 0.5  # the same for the other slow ones
    spread: float = 0.0  # instead: each slow one has a chance of its own, scattered so around 0.5
    drift: float = 0.0  # of every coin, a year
    funding: float = 0.0001
    swing: float = 1.0  # times the usual scatter of the coins


def walk(cal: Calendar, plan: Plan, seed: int) -> dict[str, tuple]:
    """Bars and funding of every contract, in the form `market_from` asks for."""
    rng = np.random.default_rng((seed, 1))
    n = cal.last_bar
    bar = (DAY * 365) ** -0.5 * plan.swing
    common = rng.standard_normal(n, dtype=np.float32)
    k, stamp = np.arange(1, n + 1), np.arange(DAY // 3, n + 1, DAY // 3)

    def column(name):
        own = np.random.default_rng((seed, 2, NAMES.index(name)))
        if name == "BTCUSDT":
            step = 0.5 * common
        else:
            step = 0.5 * common + own.uniform(0.35, 0.8) * own.standard_normal(n, np.float32)
        step = step * bar
        log = np.cumsum(step, dtype=np.float64) - np.cumsum(step.astype(float) ** 2) / 2
        price = 10 ** own.uniform(-1, 3) * np.exp(log + plan.drift * k / (DAY * 365))
        rate = plan.funding + 0.0001 * own.standard_normal(len(stamp))
        return k, price, np.ones(n), stamp, rate

    return column


def made_market(cal: Calendar, plan: Plan, seed: int) -> Market:
    return market_from(cal, NAMES, walk(cal, plan, seed))


def rows(cal: Calendar, plan: Plan, seed: int, mk: Market) -> pd.DataFrame:
    """Position changes of all accounts, columns and types of the files, in order of time."""
    rng = np.random.default_rng((seed, 3))
    n = plan.slow + plan.fast + plan.casual
    kind = np.repeat([0, 1, 2], [plan.slow, plan.fast, plan.casual])
    span = cal.days * 86400
    begins = rng.uniform(-0.15, 0.97, n) * span
    life = np.where(kind == 2, 20, 40 + rng.exponential(170, n)) * 86400
    middle, wide = np.log([75, 1.5, 6])[kind], np.array([0.7, 0.8, 1.0])[kind]
    hours = np.exp(rng.normal(middle, wide))
    gap = np.where(kind == 2, 100, hours * rng.uniform(0.2, 1.5, n) + 4)
    slots = rng.choice([1, 2, 3], n, p=[0.55, 0.3, 0.15])
    longs = np.where(rng.random(n) < 0.15, rng.choice([0.02, 0.98], n), rng.beta(5, 3, n))
    skilled = (kind == 0) & (rng.random(n) < plan.skilled)
    chance = np.where(skilled, plan.p, np.where(kind == 0, plan.p_rest, 0.5))

    if plan.spread:
        own = 0.5 + plan.spread * np.random.default_rng((seed, 5)).standard_normal(n)
        chance = np.where(kind == 0, own.clip(0.05, 0.95), 0.5)

    who = np.repeat(np.arange(n), slots)
    many = np.maximum(3, (1.3 * life / 3600 / (hours + gap)).astype(int))[who]
    many = np.where(kind[who] == 2, 2, many)
    a = np.repeat(who, many)
    first = np.repeat(np.cumsum(many) - many, many)
    hold = np.maximum(hours[a] * np.exp(rng.normal(0, 0.7, len(a))) * 3600, 90)
    idle = rng.exponential(gap[a]) * 3600 + 5
    total = np.cumsum(hold + idle)
    before = np.r_[0.0, total][first]
    opened = begins[a] + total - before - hold
    ok = (opened > 0) & (opened < np.minimum(begins[a] + life[a], span - 1))
    a, hold, opened = a[ok], hold[ok], opened[ok]
    opened = ZERO + opened.astype(np.int64)
    closed = opened + hold.astype(np.int64)

    listed = markets()
    main = [int(np.flatnonzero(listed.contract == c)[0]) for c in ("BTCUSDT", "ETHUSDT", "SOLUSDT")]
    market = np.where(
        rng.random(len(a)) < 0.7,
        rng.choice(main, len(a), p=[0.45, 0.35, 0.2]),
        rng.integers(0, len(listed), len(a)),
    )
    coin = np.array([NAMES.index(c) for c in listed.contract])[market]
    e = np.minimum(first_bar(opened, WAIT), cal.last_bar)
    x = np.minimum(first_bar(closed, WAIT), cal.last_bar)
    move = mk.close[x, coin] - mk.close[e, coin]
    side = np.where(rng.random(len(a)) < longs[a], 1, -1)
    knows = chance[a] != 0.5
    right = np.where(rng.random(len(a)) < chance[a], 1, -1) * np.where(move >= 0, 1, -1)
    side = np.where(knows, right, side)

    usd = np.exp(rng.normal(np.log(6000), 1.3, len(a)))
    twice = rng.random(len(a)) < 0.25  # adds once more
    part = rng.random(len(a)) < 0.25  # sells a part before the end
    cut = rng.uniform(0.1, 0.45, len(a)) * usd
    second = opened + (0.3 * hold).astype(np.int64)
    third = opened + (0.7 * hold).astype(np.int64)
    zero = rng.random(len(a)) < 0.2  # collateral only
    parts = [
        (np.arange(len(a)), opened, np.ones(len(a), bool), np.where(twice, usd / 2, usd)),
        (np.flatnonzero(twice), second[twice], np.ones(twice.sum(), bool), usd[twice] / 2),
        (np.flatnonzero(zero), second[zero], np.ones(zero.sum(), bool), np.zeros(zero.sum())),
        (np.flatnonzero(part), third[part], np.zeros(part.sum(), bool), cut[part]),
        (np.arange(len(a)), closed, np.zeros(len(a), bool), usd - np.where(part, cut, 0)),
    ]
    i, t, up, size = (np.concatenate(v) for v in zip(*parts, strict=True))
    ok = t < ZERO + span
    order = np.flatnonzero(ok)[np.argsort(t[ok], kind="stable")]
    i, t = i[order], t[order]
    number = np.random.default_rng((seed, 4)).permutation(n) * 1_000_003 + 17
    return pd.DataFrame(
        {
            "account": number[a[i]],
            "block": (t - ZERO) * 4 + 100_000_000,
            "timestamp": t,
            "market": pd.Categorical.from_codes(market[i], categories=listed.market),
            "isLong": side[i] > 0,
            "type": pd.Categorical.from_codes(up[order].astype(int), ["decrease", "increase"]),
            "sizeDeltaUsd": size[order],
        }
    )


def by_month(t: pd.DataFrame, cal: Calendar):
    """The rows as the files hold them, one table a month."""
    edge = [(cal.months[0] + m).start_time.timestamp() for m in range(len(cal.months) + 1)]
    at = np.searchsorted(t.timestamp.to_numpy(), edge)
    for m, month in enumerate(cal.months):
        yield str(month), t.iloc[at[m] : at[m + 1]]


def made_up(cal: Calendar, plan: Plan, seed: int) -> tuple[Changes, Market]:
    mk = made_market(cal, plan, seed)
    t = rows(cal, plan, seed, mk)
    return changes_from(x for _, x in by_month(t, cal)), mk


def quarter_hour(seconds: int) -> int:
    """Bar that ends at or after a time; for hand-made cases."""
    return -((ZERO - seconds) // STEP)
