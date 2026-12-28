"""The recognition layer of the crypto chart engine, version 2, on made-up series only.

First and most important: a call at bar t may not change when later bars are cut off or altered.
Then: a textbook example of every pattern is found and scored high, each of the audit's four main
faults is rejected for its reason, a bearish pattern is its twin upside down.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

NL = Path(__file__).resolve().parents[1] / "scripts" / "nl"
sys.path.insert(0, str(NL))
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402


def as_text(calls) -> list[str]:
    return [repr(c.plain()) for c in calls]


# ------------------------------------------------------------------------------------- look-ahead
@pytest.mark.parametrize("seed", range(3))
def test_calls_do_not_change_when_the_future_is_cut_off_or_another_one(seed):
    full = mu.walk(420, seed)
    whole = d2.scan(full, forming=True)
    assert len(whole) > 3
    for t in (240, 333, 419):
        until = as_text(c for c in whole if c.t <= t)
        assert as_text(d2.scan(mu.first(full, t + 1), forming=True)) == until
        if t + 50 < 420:
            later = d2.scan(mu.first(full, t + 51), forming=True)
            assert as_text(c for c in later if c.t <= t) == until
        other = mu.other_future(full, t)
        assert as_text(c for c in d2.scan(other, forming=True) if c.t <= t) == until


def test_calls_do_not_change_on_a_drawn_pattern_whose_end_is_missing():
    s = mu.drawn("inverse_head_shoulders", after=40)
    whole = d2.scan(s, forming=True)
    done = next(c.t for c in whole if c.complete)
    for t in range(done - 12, done + 3, 2):
        assert as_text(d2.scan(mu.first(s, t + 1), forming=True)) == as_text(
            c for c in whole if c.t <= t)


def test_the_look_ahead_test_would_catch_a_measure_that_peeks(monkeypatch):
    """The usual range taken five bars too late: the comparison above has to notice."""
    honest = d2.usual_range

    def peeks(high, low, n=60):
        x = honest(high, low, n)
        return np.r_[x[5:], np.full(5, x[-1])]
    monkeypatch.setattr(d2, "usual_range", peeks)
    full = mu.walk(900, 0)
    whole = d2.scan(full)
    assert whole and any(as_text(d2.scan(mu.first(full, t + 1))) != as_text(
        c for c in whole if c.t <= t) for t in {c.t for c in whole})


def test_the_usual_range_and_the_swings_know_the_past_only():
    s = mu.walk(400, 3)
    cut = mu.first(s, 250)
    assert np.array_equal(cut.unit[60:], s.unit[60:250])
    for m in d2.K["swings"]:
        z, y = s.swings[m], cut.swings[m]
        n = int((z.known < 250).sum())
        assert np.array_equal(z.bar[:n], y.bar) and np.array_equal(z.known[:n], y.known)
        assert (z.known > z.bar).all()


# --------------------------------------------------------------------------------- textbook shapes
DRAWN = [(k, False) for k in mu.SHAPES] + [(k, True) for k in mu.SHAPES if k in d2.TURNED]


@pytest.mark.parametrize("kind, turned", DRAWN)
def test_a_textbook_drawing_is_found_and_scored_high(kind, turned):
    name = d2.TURNED[kind] if turned else kind
    if name in d2.K["dropped"]:
        pytest.skip("not called")
    if name == "pennant" and d2.K.get("pennant_is_flag"):
        name = "bear_flag" if turned else "flag"
    found = 0
    for seed in range(5):
        s = mu.drawn(kind, seed=seed, turned=turned)
        own = [c for c in d2.scan(s) if c.name == name and c.side == (-1 if turned else 1)]
        good = [c for c in own if c.t >= len(s) - 5 and c.quality >= 75]
        found += bool(good)
        for c in good:
            assert c.complete and c.verdict == "clean" and c.k == c.n and c.step == "break"
            assert c.lines and c.points and all(k <= c.t for _, k, _ in c.points)
            assert all(k < c.t for q in c.lines for k in q["touches"])
    assert found >= 4, f"{name}: found in {found} of 5 drawings"


def test_the_twin_upside_down_gets_the_same_checklist():
    for kind in ("inverse_head_shoulders", "double_bottom", "flag"):
        s = mu.drawn(kind)
        flipped = d2.Series.of(-s.open, -s.low, -s.high, -s.close, s.volume, logs=True)
        a, b = d2.scan(s)[-1], d2.scan(flipped)[-1]
        assert (d2.TURNED[a.name], a.t, a.quality, a.k) == (b.name, b.t, b.quality, b.k)
        assert a.side == -b.side


# ------------------------------------------------------------- what the owner's first marks changed
after_marks = pytest.mark.skipif(d2.RULES == "stage1", reason="rules set after the first marks")


def names(points, seed=0, turned=False):
    p = [(k, -v) for k, v in points] if turned else points
    return [(c.name, c.side) for c in d2.scan(mu.chart(p, seed))]


@after_marks
@pytest.mark.parametrize("turned", (False, True))
def test_a_triangle_may_break_against_the_books_and_keeps_its_name(turned):
    # flat tops, rising lows, then the close below them
    p = [(0, -4), (15, 8), (24, 0), (33, 8), (41, 3), (48, 8), (54, 5), (57, 6.5), (61, 1)]
    name = "descending_triangle" if turned else "ascending_triangle"
    side = 1 if turned else -1
    got = sum((name, side) in names(p, seed, turned) for seed in range(6))
    assert got >= 4
    assert d2.usual_side(name) == -side
    assert d2.mirrored(d2.mirrored(name)) == name


@after_marks
@pytest.mark.parametrize("turned", (False, True))
def test_a_long_pause_after_a_long_pole_is_a_flag(turned):
    p = [(0, 0), (18, 18), (24, 12.5), (30, 16), (37, 11), (43, 14.5), (50, 9.8), (53, 14.5)]
    found = 0
    for seed in range(6):
        s = mu.chart([(k, -v) for k, v in p] if turned else p, seed)
        found += any(c.name == ("bear_flag" if turned else "flag") and c.t - next(
            k for w, k, _ in c.points if w == "top") > 21 for c in d2.scan(s))
    assert found >= 4


@after_marks
def test_a_pennant_is_called_a_flag_and_said_to_narrow():
    c = next(c for seed in range(6) for c in d2.scan(mu.drawn("pennant", seed=seed), forming=True)
             if c.name == "flag" and not c.complete and c.step.endswith("narrowing"))
    assert not any(n == "pennant" for n, _ in c.others)


@after_marks
def test_a_forming_pattern_is_named_only_when_the_name_is_earned():
    seen = [c for seed in range(3) for c in d2.scan(mu.walk(900, seed), forming=True)
            if not c.complete]
    assert len(seen) > 20
    for c in seen:
        assert c.step != "second trough"                       # no right shoulder yet
        assert not [x.key for x in c.items if x.key in d2.NAMING and not x.met]
        assert d2.usual_side(c.name) in (0, c.side)            # as the books expect it


@after_marks
def test_rallies_that_end_on_two_levels_make_no_triple_bottom():
    p = [(0, 15), (25, 0), (36, 7), (47, 0.3), (58, 4.6), (69, 0), (79, 9)]
    assert not any(n == "triple_bottom" for seed in range(4) for n, _ in names(p, seed))


@after_marks
def test_the_rules_of_stage_one_are_still_there():
    base = d2.ALL["detect2"]
    assert "either_side" not in base and base["dropped"] == [] and base["flag"].keys() < d2.K[
        "flag"].keys()
    assert d2.laid_over({"a": {"b": 1, "c": 2}, "d": 3}, {"a": {"b": 9}}) == {
        "a": {"b": 9, "c": 2}, "d": 3}


# ------------------------------------------------------------------------- the audit's main faults
def judged(points, name, **at):
    """The checklist of the shape a careless engine would draw, without giving up early."""
    s = mu.chart(points)
    c = d2.View(s, len(s) - 2, early=False)
    b = {k: mu.LEAD + v for k, v in at.items()}

    def low(k):
        return k - 2 + int(np.argmin(s.low[k - 2: k + 3]))

    def high(k):
        return k - 2 + int(np.argmax(s.high[k - 2: k + 3]))
    if name == "double_bottom":
        x = d2.double(c, low(b["x"]), high(b["m"]), low(b["y"]))
    elif name == "inverse_head_shoulders":
        x = d2.shoulders(c, low(b["x"]), high(b["a"]), low(b["y"]), high(b["b"]), low(b["z"]))
    else:
        raise KeyError(name)
    return x, {i.key for i in x.items if i.needed and not i.met}


@pytest.mark.parametrize("fault, name, at, because", [
    ("swing skipped, head and shoulders", "inverse_head_shoulders",
     {"x": 24, "a": 32, "y": 43, "b": 59, "z": 66}, "head is the lowest of all"),
    ("swing skipped, double bottom", "double_bottom", {"x": 25, "m": 37, "y": 49},
     "starts at a new low"),
    ("unlike shoulders", "inverse_head_shoulders",
     {"x": 24, "a": 32, "y": 43, "b": 54, "z": 62}, "shoulders alike"),
    ("unlike lows", "double_bottom", {"x": 25, "m": 37, "y": 49}, "lows on one level"),
    ("no prior move, double bottom", "double_bottom", {"x": 25, "m": 37, "y": 49}, "prior move"),
    ("no prior move, head and shoulders", "inverse_head_shoulders",
     {"x": 24, "a": 32, "y": 43, "b": 54, "z": 62}, "prior move")])
def test_a_near_miss_fails_for_its_reason_and_is_not_called(fault, name, at, because):
    points, same = mu.FAULTS[fault]
    assert same == name
    shape, missed = judged(points, name, **at)
    assert because in missed, missed
    assert shape.verdict != "clean"
    for seed in range(4):
        assert name not in {c.name for c in d2.scan(mu.chart(points, seed))}


@pytest.mark.parametrize("fault, start, slope_of", [
    ("lines not touched, wedge", 12, "falling_wedge"),
    ("lines not touched, channel", 12, "channel_down")])
def test_lines_that_nothing_touches_are_refused(fault, start, slope_of):
    points, name = mu.FAULTS[fault]
    assert name == slope_of
    s = mu.chart(points)
    c = d2.View(s, len(s) - 2, early=False)
    a = mu.LEAD + start
    # the price runs once from the upper line to the lower one: the best that can be drawn
    z = [k for k, side in d2.turns_in(s.high, s.low, a, c.t - 1, mu.U) if side > 0]
    lows = [k for k, side in d2.turns_in(s.high, s.low, a, c.t - 1, mu.U) if side < 0]
    for size in d2.K["swings"]:
        assert not [x for x in d2.propose(d2.View(s, c.t), False) if x.verdict == "clean"
                    and x.name in ("falling_wedge", "channel_down")], size
    if len(z) > 1 and len(lows) > 1:
        got = d2.band(c, (z[0], z[-1]), (lows[0], lows[-1]))
        if got is not None:
            missed = {i.key for i in got.items if i.needed and not i.met}
            assert missed & {"both lines touched twice", "touches in all",
                             "price swings from side to side", "no long stretch without a touch"}
    for seed in range(4):
        assert name not in {q.name for q in d2.scan(mu.chart(points, seed))}


# ----------------------------------------------------------------------------- stage and one name
def test_a_forming_pattern_says_how_far_it_is_and_complete_only_at_the_break():
    s = mu.drawn("inverse_head_shoulders")
    calls = d2.scan(s, forming=True)
    own = [c for c in calls if c.name == "inverse_head_shoulders"]
    early, done = [c for c in own if not c.complete], [c for c in own if c.complete]
    assert early and len(done) == 1 and early[0].t < done[0].t
    assert all(c.k < c.n and c.step != "break" for c in early)
    assert any(x.key == "close beyond the line" and x.open_ for x in early[0].items)
    assert done[0].k == done[0].n
    neck = next(q for q in done[0].lines if q["what"] == "neck")
    assert s.close[done[0].t] > neck["pb"] and len(neck["touches"]) == 2


def test_one_break_gets_one_name_and_then_silence():
    for seed in range(3):
        got = d2.scan(mu.walk(1500, seed))
        for side in (1, -1):
            t = [c.t for c in got if c.side == side]
            assert (np.diff(t) > d2.K["quiet"]).all()
        for c in got:
            assert c.name not in [n for n, _ in c.others]


def test_quality_is_fifty_at_the_limit_and_hundred_at_the_ideal():
    at_limit, ideal = d2.least("a", 1, (1, 2)), d2.most("b", 0, (0.2, 0.0))
    assert d2.quality([at_limit]) == 50 and d2.quality([ideal]) == 100
    miss = d2.least("c", 0.8, (1, 2))
    assert d2.verdict([at_limit]) == "clean" and d2.verdict([miss]) == "borderline"
    assert d2.verdict([d2.least("d", 0.1, (1, 2))]) == "dropped"
    assert d2.least("e", 0.8, (1, 2), grows=True).open_


def test_base_rate_on_random_walks():
    """Patterns are a matter of geometry as well: a walk without memory shows them too. The figure
    is reported in STAGE1.md; here only that it is neither zero nor out of all proportion."""
    n = sum(len(d2.scan(mu.walk(2500, seed))) for seed in range(4))
    assert 20 < n < 250                                       # in 9,480 bars


def test_no_kind_is_missing_and_every_limit_is_a_number():
    names = set(d2.TURNED) | set(d2.TURNED.values()) | {"cup", "rounding_bottom"}
    assert names == set(d2.KINDS)

    def numbers(x):
        if isinstance(x, dict):
            return all(numbers(v) for v in x.values())
        if isinstance(x, list):
            return all(numbers(v) for v in x)
        return isinstance(x, (int, float))
    assert numbers({k: v for k, v in d2.K.items() if k != "dropped"})


# --------------------------------------------------------------------------- the marking viewer
def test_every_condition_and_step_has_german_words():
    from tests_crypto_engine2.mark import german as de

    calls = [c for k in mu.SHAPES for turned in (False, True) if not turned or k in d2.TURNED
             for c in d2.scan(mu.drawn(k, turned=turned), forming=not turned)]
    assert set(de.NAMES) == set(d2.KINDS) >= {c.name for c in calls}
    for c in calls:
        assert de.step(c.step, c.side)
        for x in c.items:
            assert not {"T", "Ts", "H", "Hs"} & set(de.turned(de.RULES[x.key], c.side).split())
    assert de.turned("Genau drei Ts", -1) == "Genau drei Hochs"


def test_the_halves_are_dealt_within_origin_and_kind():
    from collections import Counter

    from tests_crypto_engine2.mark import held_out as ho

    charts = {f"c{k:03d}": {"source": "v2" if k % 3 else "v1", "name": "flag" if k % 2 else "cup"}
              for k in range(48)}
    h = ho.halves(charts)
    assert h == ho.halves(dict(reversed(charts.items()))) and Counter(h.values()) == {"A": 24,
                                                                                      "B": 24}
    for k in (("v2", "flag"), ("v1", "cup")):
        own = Counter(h[i] for i, c in charts.items() if (c["source"], c["name"]) == k)
        assert abs(own["A"] - own["B"]) <= 1


def test_a_direction_given_after_the_engines_view_does_not_count():
    from tests_crypto_engine2.mark import marks_report as mr

    charts = {k: {"source": "v2", "size": "h4", "i": 1, "t": 9, "side": 1, "again": None,
                  "context": {"expects": -1, "gauge": g}} for k, g in (("a", 50), ("b", -50),
                                                                       ("c", 5))}
    charts["d"] = charts["a"] | {"again": "a"}
    marks = {"marks": [
        {"id": "a", "mark": "real", "way": "down", "way_first": "up", "way_saw_engine": False},
        {"id": "b", "mark": "not", "way": "down", "way_first": "down", "way_saw_engine": True},
        {"id": "c", "mark": "real"},
        {"id": "d", "mark": "not", "way_first": "up", "way_saw_engine": False}]}
    v = mr.views(marks, {"charts": charts}).set_index("id")
    assert v.index.tolist() == ["a", "c"]
    assert v.loc["a", ["his", "books", "gauge"]].tolist() == [1, -1, 1]
    assert v.loc["c", ["his", "gauge"]].tolist() == [0, 0]
    assert mr.steadiness(marks, {"charts": charts}) == {
        "twice": 1, "same mark": 0, "real against not": 1, "direction twice": 1,
        "same direction": 1}


def test_the_context_has_german_words_for_every_class():
    from tests_crypto_engine2 import context as cx
    from tests_crypto_engine2.mark import german as de

    q = {"way": -1, "bars": 1, "size": 7.2, "per_height": 1.4, "volume": 2.1, "push": 0.2,
         "retraced": 0.4}
    for name in d2.KINDS:
        for strong in (True, False):
            kind, side = cx.textbook(name, -1, strong)
            r = {"impulse": q, "strong": strong, "dries": 0.6, "before": {"trend": -1},
                 "now": {"trend": 0}, "class": kind, "expects": side}
            assert "abwärts" in de.around(r) and "Verkäufer" in de.around(r)
            assert de.book(r).startswith("Lehrbuch: ")


def test_the_report_counts_the_marks_by_origin():
    from tests_crypto_engine2.mark import marks_report as mr

    met, missed = ["prior move", True, False, True, 1.0, 0.9], ["prior move", False, False, True,
                                                              0.1, 0.2]
    charts = {f"a{k}": {"source": "v2", "name": "flag", "eye": "clean", "items": [met]}
              for k in range(10)}
    charts |= {f"b{k}": {"source": "v1", "name": "flag", "eye": "not", "items": [missed]}
               for k in range(10)}
    charts["c0"] = {"source": "none"}
    marks = [{"id": k, "mark": "real" if k[0] in "ac" else "not"} for k in charts]
    marks[0]["mark"] = "borderline"
    marks[1]["name"] = "rectangle"                             # a pattern, but not that one
    f = mr.joined({"set": "x", "marks": marks}, {"set": "x", "charts": charts})
    t = mr.by_kind(f[f["source"] == "v2"])
    assert t.loc["flag", "real"] == 9 and t.loc["flag", "precision"] == 0.9
    assert t.loc["flag", "right"] == 8
    assert mr.by_kind(f[f["source"] == "v1"]).loc["all", "real"] == 0
    s = mr.separating(f[f["source"] != "none"])
    assert s.index[0] == "prior move" and s.iloc[0]["difference"] > 1
    mr.report({"set": "x", "marks": marks}, {"set": "x", "charts": charts})
    with pytest.raises(SystemExit):
        mr.joined({"set": "y", "marks": marks}, {"set": "x", "charts": charts})
