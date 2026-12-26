"""Everything known and asked about one market at one bar size, computed once."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from tests_chart_patterns import levels as lv
from tests_chart_patterns import patterns as pt
from tests_chart_patterns import targets as tg

from . import inputs, shapes
from .charts import Chart, Frame, Market, chart, days_of, profile, usable, zero_fee
from .fake import accumulated
from .settings import CONFIG, Spec, groups

LEVELS = CONFIG["rules"]["V"]


@dataclass
class World:
    """What the parent's walk reads: ``y`` (:class:`inputs.Cells` over ``targets.COLUMNS``), ``x``
    and ``more`` (plain numbers), ``use`` and the tape."""

    days: pd.DatetimeIndex
    use: np.ndarray
    y: inputs.Cells
    x: np.ndarray | None
    tape: inputs.Tape
    more: np.ndarray | None


@dataclass
class Study:
    """``hits``: every signal, bars x coins. ``events``: those that count (used coin-bar, silence of
    10 bars). ``groups``: the same for "any member fires". ``marks``: the three conditions of R2, 1
    first arm, 0 second, -1 neither. ``no_btc``: Bitcoin in its zero-fee months."""

    spec: Spec
    chart: Chart
    market: Market
    use: np.ndarray
    k: np.ndarray
    hits: dict
    events: dict
    groups: dict
    marks: dict
    no_btc: np.ndarray
    range: tg.Range
    zones: lv.Zones
    volume_at: np.ndarray
    span: np.ndarray
    frame: Frame | None = None
    world: World | None = None
    cache: dict = field(default_factory=dict)

    @property
    def days(self) -> pd.DatetimeIndex:
        return self.chart.days

    @property
    def bars(self) -> Chart:                                # the name the parent's functions use
        return self.chart


def own_third(share: np.ndarray, n: int, part: float) -> np.ndarray:
    """1 where the bar's share lies in the top part of the coin's own ``n`` bars before it, 0 in the
    bottom part, -1 between or unknown."""
    before = pd.DataFrame(share).shift(1).rolling(n, min_periods=n)
    top, low = before.quantile(1 - part).to_numpy(), before.quantile(part).to_numpy()
    with np.errstate(invalid="ignore"):
        return np.where(share > top, 1, np.where(share < low, 0, -1)).astype(np.int8)


def marks(c: Chart) -> dict[str, np.ndarray]:
    r = CONFIG["rules"]["R2"]
    with np.errstate(invalid="ignore"):
        built = accumulated(c, r["accumulation"]["bars"])
        known = pt.before(c.volume, pt.VOLUME["usual"], "mean") > 0
        side = np.where(built > 0, 1, np.where(built < 0, 0, -1)).astype(np.int8)
    share = np.where(c.quote > 0, c.share, np.nan)
    return {"buying": own_third(share, r["buying"]["own_past"], r["buying"]["share"]),
            "accumulation": side,
            "surge": np.where(known, pt.confirmed_by_volume(c), -1).astype(np.int8)}


def level_signals(c: Chart, z: lv.Zones, volume_at: np.ndarray) -> dict[str, np.ndarray]:
    got = {**lv.level_signals(c, z), **lv.profile_signals(c, volume_at),
           "break_down": shapes.break_down(c, z)}
    return {k: got[k] for k in LEVELS}


def prepare(m: Market, spec: Spec, learn: bool = True, rules: bool = True, stop=None, where=None,
            processes: int = 1, end: str = "last_close", first=None) -> Study:
    """``learn``: with the engine's inputs and answers. ``rules``: with the readings and the level
    signals (not for the charts of the pre-training)."""
    c = chart(m, spec, stop, fine=learn, prices=True)
    use, day = usable(c, m, first), np.maximum(days_of(c, m), 0)
    k = shapes.stretch(c)
    hits = shapes.one_by_one(c, use, processes)
    volume_at, zones = profile(c, use), lv.zones(c, use)
    c.typ = c.units = None                                  # large, and used up
    span, rng, no_btc = lv.median_range(c), tg.in_range(c), zero_fee(c, m)
    s = Study(spec, c, m, use, k, hits, {}, {}, {}, no_btc, rng, zones, volume_at, span)
    if rules:
        hits |= level_signals(c, zones, volume_at)
        volume = CONFIG["rules"]["on_volume"]
        s.events = {n: pt.cooled(v & (use & ~no_btc if n in volume else use))
                    for n, v in hits.items()}
        s.groups = {g: pt.cooled(np.logical_or.reduce([hits[n] for n in own if n != "in_range"])
                                 & use) for g, own in groups().items()}
        s.marks, s.frame = marks(c), Frame(c, m, use, end)
    if learn:
        x = tg.plain_numbers(c, use).astype(np.float32)
        bal = inputs.balances(c, rng)
        more = tg.range_numbers(c, rng, span, bal, volume_at, use)
        read = use & ~no_btc                                # O10
        tape = inputs.Tape(c, zones, volume_at, span, x, more, rng, bal, where)
        y = inputs.answers(c, read, m.u.cls[day], rng, hits)
        # the pre-training needs the plain numbers on the tape only
        s.world = World(c.days, read, y, x if rules else None, tape, more if rules else None)
    return s


def perpetual(s: Study, um: Market) -> tuple[Frame, np.ndarray]:
    """The perpetuals of the same coins on the same bars: (their frame, their column for every spot
    coin, -1 for none). For the engine's picks only, as description: the rules are read on the
    perpetuals' own charts instead."""
    from .charts import cut

    bar = cut(um.bars, s.spec.hours, s.spec.shift)
    one = Chart(bar.times, bar.open, bar.high, bar.low, bar.close, bar.quote, bar.close,
                spec=s.spec, bar=bar)
    use = um.u.eligible[np.maximum(days_of(one, um), 0)]
    col = np.array([um.bars.col(a) for a in s.market.bars.asset])
    return Frame(one, um, use), col


def on_perpetual(s: Study, um: Market, h: int) -> np.ndarray:
    """f of the perpetual of each spot coin, funding deducted, on the rows of the spot chart."""
    frame, col = perpetual(s, um)
    row = frame.b.times.get_indexer(s.days)
    out = np.full(s.use.shape, np.nan, dtype=np.float32)
    ok, have = row >= 0, col >= 0
    out[np.ix_(ok, have)] = frame.f(h)[row[ok]][:, col[have]]
    return out


def one_hour_later(s: Study, h: int) -> np.ndarray:
    """f when the order is due one hour after the signal bar, not a whole bar later: the open of the
    hourly bar that starts then (the base's middle form)."""
    b = s.market.bars
    out = rd.Outcomes(b, "middle")
    row = b.times.get_indexer(s.days)
    return out.fills.forward(out.form.offset, h * s.spec.hours, out.paid_from)[row]
