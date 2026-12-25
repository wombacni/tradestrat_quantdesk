"""Everything known and asked about one universe, computed once: bars, signals, readings, world."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from tests_x_rs_short_map import data as sister
from tests_x_rs_short_map import evaluate as ev
from tests_x_rs_short_map import measures as ms

from . import data, levels, library, patterns, targets
from .pictures import Tape
from .settings import CONFIG
from .walk import World

RULES = CONFIG["rules"]
SHAPES_AND_LEVELS = [k for g in ("shapes", "candles", "library", "levels", "control")
                     for k in RULES[g]]


@dataclass
class Study:
    """``hits``: every signal of a rule, day x stock. ``events``: those that count (eligible stock,
    development days, cool-down). ``groups``: the same for "any member of the group fires".
    ``readings``: (name, H) -> day x stock; f, e1, e2, e_vol, and e1c, e_volc: e1 and e_vol among
    the stock-days with enough half-hour bars only (every reading of L3 and the engine)."""

    panel: sister.Panel
    bars: data.Bars
    hits: dict
    events: dict
    groups: dict
    by_volume: np.ndarray
    by_candle: np.ndarray
    readings: dict
    level: np.ndarray
    range: targets.Range
    zones: levels.Zones
    volume_at: np.ndarray
    span: np.ndarray
    vol: np.ndarray
    ret21: np.ndarray
    month: np.ndarray
    first: int
    world: World | None = None


def detect(b: data.Bars, z: levels.Zones, volume_at: np.ndarray) -> dict:
    return patterns.shapes(b) | library.detect(b) | levels.signals(b, z, volume_at)


def prepare(panel: sister.Panel, extra: dict, minutes: dict | None, learn: bool = True,
            where=None) -> Study:
    b = data.bars_of(panel, extra, minutes)
    use = panel.eligible
    zones, volume_at = levels.zones(b, use), levels.profile(b, use)
    hits = detect(b, zones, volume_at)
    first = int(panel.days.searchsorted(np.datetime64(CONFIG["first_signal"])))
    dev = use.copy()
    dev[:first] = False
    events = {k: patterns.cooled(v & dev) for k, v in hits.items()}
    groups = {g: patterns.cooled(np.logical_or.reduce([hits[k] for k in own if k != "in_range"])
                                 & dev) for g, own in CONFIG["groups"].items()}
    level, f = targets.outcomes(panel)
    vol, ret21 = targets.own_volatility(b), targets.returns_to(b, 21)
    fifth = ms.groups_of(ret21, use, 5)
    volgroup = ms.groups_of(vol, use, CONFIG["readings"]["volatility_groups"])
    readings = {}
    for h, x in f.items():
        readings["f", h] = x
        for name, group in (("e1", panel.third), ("e2", fifth), ("e_vol", volgroup)):
            readings[name, h] = ev.against(x, use, group)
    month = (panel.days.year * 12 + panel.days.month).to_numpy()
    span, rng = levels.median_range(b), targets.in_range(b)
    s = Study(panel, b, hits, events, groups, patterns.confirmed_by_volume(b),
              patterns.confirmed_by_candle(b), readings, level, rng, zones, volume_at, span, vol,
              ret21, month, first)
    if learn:
        bal = targets.balance(b)
        x = targets.plain_numbers(b, use)
        more = targets.range_numbers(b, rng, span, bal, volume_at, use)
        n = CONFIG["half_hours"]
        half = np.zeros(use.shape, dtype=bool)
        if b.covered is not None:
            share = patterns.roll(b.covered.astype(float), n["sessions"], "mean")
            half = (share >= n["covered_window"] - 1e-9) & b.covered
        for h, x_ in f.items():
            readings["e1c", h] = ev.against(x_, use & half, panel.third)
            readings["e_volc", h] = ev.against(x_, use & half, volgroup)
        tape = Tape(b, zones, volume_at, span, x, where, bal, rng, more)
        s.world = World(panel.days, dev, targets.asked(f, use, level, rng, hits, panel.end_row), x,
                        tape, more, half)
    return s


def coverage_by_life(s: Study) -> dict:
    """Per year the share of the eligible stock-days with enough half-hour bars, for series that end
    inside the panel and for those that live on. Counts only, read before any outcome. ``excluded``:
    in some year the ended ones are covered more than 10 points less."""
    ended = s.panel.end_row < len(s.panel.days)
    years, out, gaps = s.panel.days.year.to_numpy(), {}, []
    for y in np.unique(years[s.first:]):
        one = {}
        for name, own in (("ended", ended), ("living", ~ended)):
            use = s.world.use[years == y][:, own]
            n = int(use.sum())
            share = float((use & s.world.half[years == y][:, own]).sum() / n) if n else None
            one[name] = {"stock_days": n, "covered": share}
        out[str(y)] = one
        if one["ended"]["stock_days"] and one["living"]["stock_days"]:
            gaps.append(one["living"]["covered"] - one["ended"]["covered"])
    limit = CONFIG["half_hours"]["ended_gap"]
    return {"years": out, "largest_gap": max(gaps, default=0.0), "limit": limit,
            "excluded": bool(max(gaps, default=0.0) > limit)}


def prepare_large(prices, extra, where=None) -> World:
    b, use = data.large_of(prices, extra)
    zones = levels.zones(b, use)
    x = targets.plain_numbers(b, use)
    tape = Tape(b, zones, levels.profile(b, use), levels.median_range(b), x, where)
    return World(b.days, use, targets.asked_large(b, use), x, tape)
