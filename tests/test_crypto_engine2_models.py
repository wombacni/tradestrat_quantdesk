"""The model stage of the second chart engine on made-up data only: nothing after the last bar, the
gaps, mirror images, honest probabilities, the same result twice, verdicts and gates."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

NL = Path(__file__).resolve().parents[1] / "scripts" / "nl"
sys.path[:0] = [str(NL), str(NL / "data")]
torch = pytest.importorskip("torch")
from tests_crypto_engine2 import context as cx  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402
from tests_crypto_engine2_models import (  # noqa: E402
    compare,
    events,
    judge3,
    models,
    noise3,
    owner,
    recognise,
    run_models,
    settings,
)
from tests_crypto_engine2_models import labels as lb  # noqa: E402
from tests_crypto_engine2_models.tracks import LONGEST, Tracks, coarser, pictures  # noqa: E402

SMALL = {"stem": 4, "width": [4, 4, 4, 8], "more": 0, "dropout": 0.1, "embedding": 16}


def tape(n: int, seed: int, fat: bool = True) -> cx.Tape:
    s, rng = mu.walk(n, seed, fat), np.random.default_rng(seed)
    q = s.volume * np.exp(s.close)
    share = np.clip(0.5 + rng.normal(0, 0.05, n), 0, 1)
    return cx.Tape(s, q, q * share, rng.normal(0, 0.1, n))


def turned(t: cx.Tape) -> cx.Tape:
    s = t.s
    return cx.Tape(d2.Series.of(-s.open, -s.low, -s.high, -s.close, s.volume, logs=True), t.quote,
                   t.quote - t.buy, None if t.late is None else -t.late)


def another_future(t: cx.Tape, n: int) -> cx.Tape:
    """The same up to bar n - 1, then other prices, volumes and buyers."""
    s = mu.other_future(t.s, n - 1)
    quote, buy, late = t.quote.copy(), t.buy.copy(), t.late.copy()
    quote[n:], buy[n:], late[n:] = 3 * quote[n:], 0.0, 0.9
    return cx.Tape(s, quote, buy, late)


@pytest.fixture(autouse=True)
def on_the_processor(monkeypatch):
    monkeypatch.setattr(recognise, "chip", lambda: "cpu")
    monkeypatch.setattr(models, "chip", lambda: "cpu")
    monkeypatch.setattr(compare, "chip", lambda: "cpu")


# -------------------------------------------------------------------------- nothing after the bar
def test_no_window_holds_a_later_bar():
    t = tape(900, 1)
    for n in (200, 401, 700):
        want = Tracks.of([t]).windows([n - 1])
        for other in (cx.first(t, n), another_future(t, n)):
            assert torch.equal(want, Tracks.of([other]).windows([n - 1]))
            for a, b in zip(pictures(Tracks.of([t]), [n - 1]), pictures(Tracks.of([other]),
                                                                        [n - 1]), strict=True):
                assert torch.equal(a, b)
    # planted on purpose: one bar further is another window
    assert not torch.equal(want, Tracks.of([t]).windows([700]))


def test_no_figure_and_no_label_of_a_bar_knows_a_later_one():
    t, seen = tape(500, 2), 0
    whole = lb.sides_of(t.s)
    for n in range(150, 480, 11):
        want = lb.read_bar(whole, n)
        for other in (cx.first(t, n + 1), another_future(t, n + 1)):
            got = lb.read_bar(lb.sides_of(other.s), n)
            assert (got.name, got.stage, got.quality, got.second, got.verdict) == (
                want.name, want.stage, want.quality, want.second, want.verdict)
            assert np.array_equal(got.figures, want.figures)
        seen += want.verdict > 0
    assert seen > 5


def scouted(t: cx.Tape) -> events.Scout:
    r = events.Scout(t, np.ones(len(t.s), bool), [1, 2, 3])
    with np.errstate(all="ignore"):
        r.patterns()
        r.outcomes()
    return r


def test_no_figure_of_an_event_knows_a_later_bar():
    t, n = tape(1100, 3), 800
    whole = scouted(t)
    for other in (cx.first(t, n), another_future(t, n)):
        got = scouted(other)
        for a, b in ((whole.cases, got.cases), (whole.pauses, got.pauses)):
            a, b = ([(e["t"], e.get("kind"), repr(e["f"])) for e in x if e["t"] < n - 1]
                    for x in (a, b))
            assert a == b and len(a) > 5


def test_a_stretch_begins_empty():
    t = tape(300, 4)
    tracks = Tracks.of([tape(500, 5), t])
    w = tracks.windows([tracks.offset[1] + 150])[0]
    assert torch.equal(w, Tracks.of([t]).windows([150])[0])    # nothing of the stretch before
    assert w[0, 8].all() and (w[1:, :, 0] == 0).all() and w[2, 8].sum() == 37


# -------------------------------------------------------------------------------- mirror images
def test_a_window_upside_down_is_that_of_the_turned_chart():
    t = tape(700, 6)
    at = [200, 450, 699]
    a = Tracks.of([t]).windows(at, flip=[-1, -1, -1])
    assert torch.allclose(a, Tracks.of([turned(t)]).windows(at), atol=1e-5)
    a, b = (pictures(Tracks.of([x]), at, flip=f) for x, f in ((t, [-1] * 3), (turned(t), None)))
    assert torch.allclose(a[0], b[0], atol=2e-3) and torch.allclose(a[1], b[1], atol=1e-4)


def test_a_picture_shows_the_bars():
    t, n = tape(700, 6), 500
    drawn, beside = pictures(Tracks.of([t]), [n])
    assert drawn.shape == (1, 3, 3, 64, 64) and beside.shape == (1, 6)
    s, w = t.s, slice(n - 63, n + 1)                           # the middle one: a column a bar
    low, high = s.low[w].min(), s.high[w].max()
    filled = drawn[0, 1, 0].sum(0).numpy() / 64                # share of the height that is covered
    assert np.allclose(filled, (s.high[w] - s.low[w]) / (high - low), atol=1e-3)
    top = drawn[0, 1, 0].numpy()[-1]                           # the highest row is reached once
    assert top.argmax() == np.argmax(s.high[w])
    size = np.log((high - low) / s.unit[n]) / 2 - 1
    assert size == pytest.approx(float(beside[0, 2]), abs=1e-4)
    bare, _ = pictures(Tracks.of([t]), [n], price_only=True)
    assert (bare[:, :, 2] == 0).all() and torch.equal(bare[:, :, :2], drawn[:, :, :2])
    early, _ = pictures(Tracks.of([t]), [70])                  # nothing before the first bar
    assert (early[0, 2, :2, :, :28] == 0).all()


def test_the_label_of_the_turned_chart_is_the_twin():
    n, stages = 0, set()
    for kind in ("inverse_head_shoulders", "double_bottom", "falling_wedge", "flag", "rectangle"):
        s = mu.drawn(kind)
        t = cx.Tape(s, s.volume, s.volume / 2)
        sides = [lb.sides_of(x.s) for x in (t, turned(t))]
        for k in range(170, len(s)):
            up, down = (lb.read_bar(x, k) for x in sides)
            if {settings.NAMES[q] for r in (up, down) for q in (r.name, r.second)
                    if q != settings.NOTHING} & {"cup", "rounding_bottom"}:
                continue                                       # bowls have no twin
            assert up.verdict == down.verdict and down.stage == [0, 1, 2, 4, 3][up.stage]
            if up.verdict == 3:
                assert settings.twin(settings.NAMES[up.name]) == down.name
                n, stages = n + 1, stages | {up.stage}
    assert n > 20 and 3 in stages
    assert settings.twin("cup") == settings.NOTHING
    y = torch.zeros((1, settings.NOTHING + 1))
    y[0, settings.NAMES.index("flag")], y[0, settings.NAMES.index("cup")] = 0.6, 0.4
    z = recognise.mirrored(y, torch.as_tensor(recognise.TURN["kind"]))
    assert z[0, settings.NAMES.index("bear_flag")] == pytest.approx(0.6)
    assert z[0, settings.NOTHING] == pytest.approx(0.4)
    for head in recognise.HEADS:                               # twice turned is as before
        turn = recognise.TURN[head]
        assert all(turn[turn[k]] == k or turn[k] == settings.NOTHING for k in range(len(turn)))


def test_changes_for_training_keep_the_last_bars_and_the_order_of_prices():
    tracks, rng = Tracks.of([tape(800, 7)]), torch.Generator()
    rng.manual_seed(1)
    plain = tracks.windows([700] * 64)
    warped = tracks.windows([700] * 64, change={"warp": 0.15, "steady": 5}, rng=rng)
    assert torch.equal(plain[:, 0, :6, -5:], warped[:, 0, :6, -5:])
    assert not torch.equal(plain[:, 0, :6], warped[:, 0, :6])
    noisy = tracks.windows([700] * 64, change={"noise": 0.1}, rng=rng)
    o, h, lo, c = (noisy[:, :, k] for k in range(4))
    assert (h >= torch.maximum(o, c) - 1e-6).all() and (lo <= torch.minimum(o, c) + 1e-6).all()
    assert (tracks.windows([700], price_only=True)[:, :, [6, 7]] == 0).all()


def test_coarser_bars_end_at_the_same_moment():
    t = tape(701, 8)
    c = coarser(t, 2)
    assert len(c.s) == 350 and c.s.close[-1] == t.s.close[-1] and c.s.open[0] == t.s.open[1]
    assert c.s.high[-1] == t.s.high[-2:].max() and c.quote.sum() == pytest.approx(t.quote[1:].sum())


# ----------------------------------------------------------------------------------- the labels
def test_targets_are_shares_of_one_and_unknown_futures_do_not_count():
    f = pd.DataFrame({"name": [3, 3, settings.NOTHING, 3], "stage": [2, 1, 0, 3],
                      "second": [5, settings.NOTHING, settings.NOTHING, settings.NOTHING],
                      "verdict": [3, 2, 1, 3], "quality": [80.0, 70.0, 0.0, 90.0],
                      "next": [3, settings.NOTHING, -1, 4], "poke": [False, False, False, True]})
    y = recognise.targets(f)
    assert np.allclose(y["kind"].sum(1), 1) and np.allclose(y["stage"].sum(1), 1)
    assert y["kind"][0, 3] == pytest.approx(0.85) and y["kind"][0, 5] == pytest.approx(0.15)
    assert y["kind"][1, 3] == y["kind"][1, settings.NOTHING] == 0.5
    assert y["next"].sum(1).tolist() == [1, 1, 0, 1]
    assert y["weight"].tolist() == pytest.approx([0.8, 1.0, 1.5, 1.8])


def test_the_grades_teach_and_are_not_shown(sheet):
    """The checklist's word on every family is a target. A bowl upside down has none."""
    rows = np.arange(40)
    d = recognise.Data(Tracks.of(sheet.tapes), sheet.rows, "cpu", "picture", sheet.figures)

    class Always:
        def random(self, n):
            return np.zeros(n)                                 # every window upside down
    x, y, _ = d.batch(rows, Always())
    assert len(x) == 2 and x[0].shape[:2] == (40, 3)           # the pictures and nothing else
    bowls = settings.FAMILY.index("bowls")
    assert (y["keep"][:, bowls] == 0).all() and y["keep"].sum() == 40 * (len(settings.FAMILY) - 1)
    assert y["grade"].max() <= 3 and y["grade"].min() >= 0


def test_what_comes_next_is_the_first_break_within_reach():
    done = [(120, 4, 1, 90), (150, 7, -1, 130)]
    got = lb.next_name(np.array([99, 100, 119, 120, 131, 150, 175, 185]), done, 200)
    N = settings.NOTHING
    assert got.tolist() == [N, 4, 4, N, 7, N, N, -1]


def test_the_split_has_a_gap_and_stays_away_from_his_charts():
    day = pd.date_range("2020-01-01", periods=3000, freq="4h")
    f = pd.DataFrame({"day": np.tile(day, 2), "size": "h4", "i": np.repeat([2, 4], 3000),
                      "dealt": False})
    away = [(4, pd.Timestamp("2020-03-01"), pd.Timestamp("2020-04-01"))]
    s = recognise.split(f, away)
    cut = f["day"].iloc[s.check].min()
    assert cut - f["day"].iloc[s.fit].max() > pd.Timedelta(hours=4 * settings.R["gap"] - 1)
    own = f.iloc[np.r_[s.fit, s.check]]
    inside = own["day"].between("2020-03-01", "2020-04-01")
    assert not inside[own["i"] == 4].any() and inside[own["i"] == 2].any()


def test_the_time_of_learning_ends_with_2021():
    assert pd.Timestamp("2021-12-31") == settings.TRAIN_END
    assert min(settings.YEARS) == 2022
    with pytest.raises(settings.LockedDates):
        run_models.main(["--stage", "check", "--end", "2025-01-02"])


# ------------------------------------------------------------------------------ probabilities
def test_a_temperature_and_a_level_make_probabilities_honest():
    rng = np.random.default_rng(1)
    z = rng.normal(0, 1, (20000, 3))
    p = recognise.soft(z)
    y = np.eye(3)[[rng.choice(3, p=q) for q in p]]
    assert recognise.temperature(3 * z, y, np.ones(len(z))) == pytest.approx(3, rel=0.08)
    x = rng.normal(0, 1, 20000)
    came = (rng.random(20000) < models.squash(0.4 + 0.5 * x)).astype(float)
    h = models.Honest.of(x, came)
    assert h.a == pytest.approx(0.4, abs=0.06) and h.b == pytest.approx(0.5, abs=0.06)
    level = models.Honest.of(x, came, level_only=True)
    assert level.b == 1.0 and level(x).mean() == pytest.approx(came.mean(), abs=0.01)
    none = models.Honest.of(x, rng.permutation(came))          # knows nothing: the usual share
    assert models.log_loss(none(x), came).mean() == pytest.approx(
        models.log_loss(np.full(len(x), came.mean()), came).mean(), abs=0.001)


def test_the_walk_forward_leaves_a_gap_before_the_test_year():
    rows = np.sort(np.random.default_rng(2).integers(0, 9000, 4000))
    fit, held = models.windows_of(rows, 6000)
    gap = settings.E["gap"]
    assert gap >= 120 + 20                                     # a pattern and its outcome
    assert rows[held].max() < 6000 - gap and rows[fit].max() < rows[held].min() - gap
    assert 0.1 < held.sum() / (rows < 6000 - gap).sum() < 0.2
    fit, held = models.windows_of(rows, 50)
    assert not fit.any() and not held.any()


def test_the_operating_point_does_not_speak_more_often_than_allowed():
    x = np.random.default_rng(3).random(1000)
    for share in (0.0, 0.123, 0.5, 1.0):
        v = compare.operating_point(x, share)
        assert (x >= v).mean() <= share + 1e-12
    assert (np.full(100, 0.7) >= compare.operating_point(np.full(100, 0.7), 0.3)).mean() == 0


# --------------------------------------------------------------------------------- the networks
@pytest.fixture(scope="module")
def sheet() -> lb.Sheet:
    tapes, rows, figures, done, n = [], [], [], [], 0
    for k in range(4):
        t = tape(700, 20 + k)
        use = np.ones(700, bool)
        f = lb.rows_of(t.s, use, 4)
        d = lb.completed(t.s, use)
        f = f.assign(next=lb.next_name(f["t"].to_numpy(), d, 700), piece=k, at=n + f["t"],
                     size="h4", i=2 * k, dealt=k % 2 == 1, row=f["t"])
        f["day"] = pd.Timestamp("2020-01-01") + pd.to_timedelta(4 * f["t"], "h")
        figures.append(np.stack(f.pop("figures").to_numpy()))
        rows.append(f)
        tapes.append(t)
        done.append(d)
        n += 700
    return lb.Sheet(pd.concat(rows, ignore_index=True), np.concatenate(figures), tapes,
                    [{"i": 2 * k} for k in range(4)], done)


def test_the_same_seed_gives_the_same_network(sheet, monkeypatch):
    monkeypatch.setitem(settings.R, "gap", 30)
    s, tracks = recognise.split(sheet.rows), Tracks.of(sheet.tapes)
    assert len(s.fit) > 200 and len(s.check) > 50

    def one(seed):
        net, info = recognise.train("picture", tracks, sheet.rows, sheet.figures, s, seed,
                                    spec=SMALL, fit={"epochs": 2, "batch": 64})
        return recognise.predict(net, tracks, sheet.rows["at"].to_numpy()[:50], "cpu"), info
    (a, x), (b, y), (c, _) = one(1), one(1), one(2)
    assert all(np.array_equal(a[k], b[k]) for k in a) and not np.array_equal(a["kind"], c["kind"])
    assert [q["held_all"] for q in x["log"]] == [q["held_all"] for q in y["log"]]
    p = recognise.families(recognise.soft(a["kind"]))
    assert np.allclose(p.sum(1), 1) and p.shape[1] == len(settings.FAMILY) + 1


def test_the_answer_for_a_chart_upside_down_is_the_twin(sheet):
    torch.manual_seed(3)
    net = recognise.nets.recogniser("picture", SMALL).eval()
    r = compare.Recogniser("picture", [(net, {k: 1.0 for k in recognise.HEADS})])
    t, at = sheet.tapes[0], [300, 480, 610]
    a, b = (r.tell(Tracks.of([x]), at) for x in (t, turned(t)))
    k = [n for n in range(len(settings.NAMES)) if n not in compare.LONE]
    turn = np.array(recognise.TURN["kind"])
    ratio = a["kind"][:, k] / b["kind"][:, turn[k]]            # alike but for the share of bowls
    assert np.allclose(ratio, ratio[:, :1], rtol=2e-2)
    assert np.allclose(a["stage"], b["stage"][:, recognise.TURN["stage"]], atol=2e-3)
    assert [settings.NAMES[n] for n in compare.LONE] == ["cup", "rounding_bottom"]


def test_every_family_has_its_own_limit():
    rng = np.random.default_rng(6)
    n, p = 4000, np.zeros((4000, recognise.SILENT + 1))
    p[:, 0], p[:, 1] = rng.random(n) * 0.9, rng.random(n) * 0.1        # a loud and a quiet family
    p[:, -1] = 1 - p[:, 0] - p[:, 1]
    checklist = np.where(rng.random(n) < 0.2, 0, np.where(rng.random(n) < 0.2, 1, recognise.SILENT))
    says = compare.said(p, compare.family_limits(p, checklist, 0.9))
    for k in (0, 1):
        assert 0.6 * (checklist == k).mean() < (says == k).mean() <= 0.9 * (checklist == k).mean()
    assert not (says == 5).any()
    one = compare.said(p, 0.5)                                 # one limit for all silences it
    assert not (one == 1).any()


def test_random_walks_can_only_raise_a_limit(sheet, monkeypatch):
    monkeypatch.setitem(settings.R, "gap", 30)
    sp, rng = recognise.split(sheet.rows), np.random.default_rng(7)
    p = rng.dirichlet(np.ones(recognise.SILENT + 1), len(sheet.rows))

    def tell(rows):
        return {"kind": p[rows], "next": p[rows]}
    says = compare.of_checklist(sheet.rows)
    low, high = np.zeros((500, recognise.SILENT + 1)), np.full((500, recognise.SILENT + 1), 0.999)
    a, b = (np.array(compare.settle(tell, sheet, sp, (w, says[:500]))[0]) for w in (low, high))
    dealt = sheet.rows.iloc[sp.check]["dealt"].to_numpy(bool)
    alone = compare.family_limits(p[sp.check][dealt], says[sp.check][dealt], settings.R["margin"])
    assert np.allclose(a, alone) and (b >= a).all() and (b >= 0.999).all()


def test_a_first_call_is_right_if_its_pattern_breaks_later(sheet):
    f = pd.DataFrame({"piece": 0, "t": np.arange(130, 400)})
    says = np.full(len(f), recognise.SILENT)
    says[20:30], says[100:110] = 2, 2                          # from bar 150 and from bar 230 on
    name = next(k for k, g in enumerate(recognise.OF_FAMILY) if g == 2)
    e = compare.early(f, says, [[(170, name, 1, 140)]], np.array([700]))
    assert (e["calls"], e["precision"], e["breaks"], e["found"], e["lead"]) == (2, 0.5, 1, 1.0, 20)


def test_the_network_begins_at_the_usual_share_and_reads_the_window():
    f = pd.DataFrame({"piece": 0, "t": np.arange(150, 650), "a": 0, "o": 1})
    for k in events.FIGURES:
        f[k] = 0.0
    t = tape(700, 9)
    late = np.array([np.argmax(t.s.volume[x - 7: x + 1]) >= 4 for x in f["t"]])
    table = models.Table.of(f.assign(y=late.astype(float)), Tracks.of([t]))
    k = np.arange(500) % 5 != 0
    trunk = models.small_trunk()
    before = {a: b.clone() for a, b in trunk.nets[0].state_dict().items()}
    net = models.Net("own", table.part(k), table.part(~k), trunk, [1])
    p = models.squash(net.raw(table.part(~k), "own"))
    assert 0 < p.min() and p.max() < 1 and len(net.log[0]) >= 1
    assert all(torch.equal(before[a], b) for a, b in trunk.nets[0].state_dict().items())
    again = models.Net("own", table.part(k), table.part(~k), trunk, [1])
    assert np.array_equal(p, models.squash(again.raw(table.part(~k), "own")))


# ------------------------------------------------------------------------------- the verdicts
def forecasts(n: int = 3000, **skill) -> models.Forecasts:
    """``skill``: how much each kind of model knows."""
    rng, rows = np.random.default_rng(4), []
    for kind in events.KINDS:
        y = rng.integers(0, 2, n).astype(float)
        f = pd.DataFrame({"kind": kind, "y": y, "year": 2022 + np.arange(n) % 3,
                          "month": np.arange(n) % 36, "cls": np.arange(n) % 3, "p base": 0.5})
        for m in models.NAMES:
            f[f"p {m} own"] = np.clip(0.5 + skill.get(m, 0) * (y - 0.5) + rng.normal(
                0, 0.02, n), 0.01, 0.99)
            for role in ("geometry", "shape", "bare", "pause", "both"):
                f[f"p {m} {role}"] = 0.5
        rows.append(f)
    return models.Forecasts(pd.concat(rows, ignore_index=True))


def verdicts(fc: models.Forecasts) -> pd.DataFrame:
    rows = [judge3.forecast_row(fc.f, k, m, 300) for k in events.KINDS for m in models.NAMES]
    rows += [judge3.lead_row(fc.f, k, 300) for k in events.KINDS]
    rows += [{"test": n, "tier": "money", "cases": 0, "p": 1.0, "estimate": np.nan,
              "steady": False, "enough": False} for n in judge3.MONEY["tests"]]
    return judge3.verdicts(pd.DataFrame(rows))


def test_a_network_is_kept_only_where_it_beats_the_simple_models():
    even = verdicts(forecasts(regression=0.3, trees=0.3, network=0.3))
    assert set(judge3.engine_model(even).values()) <= {"regression", "trees"}
    ahead = verdicts(forecasts(regression=0.1, trees=0.1, network=0.4))
    assert set(judge3.engine_model(ahead).values()) == {"network"}
    none = verdicts(forecasts())
    assert set(judge3.engine_model(none).values()) == {"none"} and not none["in_set"].any()


def test_a_lead_over_models_that_know_nothing_does_not_count():
    """The network says the usual share, the others are worse than that: ruling N9."""
    v = verdicts(forecasts(regression=-0.3, trees=-0.3)).set_index("test")["verdict"]
    for k in events.KINDS:
        assert v[f"{k}: network"] != "won"
        assert v[f"{k}: network over the simple ones"].startswith("does not count")


def test_reading_geometry_better_is_no_foresight():
    """The network's bare shape says as much as all it is given, and more than the simple models:
    so it was on made-up markets without any effect."""
    fc = forecasts(regression=0.1, trees=0.1, network=0.4)
    fc.f["p network bare"] = fc.f["p network own"]
    for k in events.KINDS:
        r = judge3.lead_row(fc.f, k, 300)
        assert r["over trees: p"] < 0.01 and r["over regression: p"] < 0.01
        assert r["p"] > 0.5 and r["weakest"].endswith("beyond the shape") and not r["steady"]


def trades(rows: np.ndarray, value: float, seed: int = 1):
    from tests_crypto_engine2 import judge2 as jg

    rng, n = np.random.default_rng(seed), len(rows)
    x = value + np.random.default_rng(9).normal(0, 0.02, 4000)[rows]
    zero = {k: np.zeros(n) for k in jg.READINGS}
    return jg.Trades(rows, rows % 50, rows // 40, rng.integers(0, 3, n), 2022 + rows % 3,
                     {k: x for k in jg.READINGS}, np.full(n, 0.002), zero,
                     {k: np.full(n, 0.0004) for k in jg.READINGS}, x)


def test_what_goes_on_by_itself_is_no_gain_from_a_pattern():
    """The picks earn well and better than what is left; a model that knows shape and impulse alone
    would have picked the same ones."""
    picked, left, others = np.arange(0, 4000, 4), np.arange(1, 4000, 4), np.arange(2, 4000, 4)
    a, b = trades(picked, 0.01), trades(left, 0.0)
    good = judge3.money_row("P1", (a, b, trades(others, 0.0)), 100, 400)
    same = judge3.money_row("P1", (a, b, a), 100, 400)
    assert good["enough"] and good["p"] < 0.01 and same["enough"] and same["p"] > 0.4
    assert same["e1 after costs: p"] < 0.01 and same["e1 over comparison: p"] < 0.01


def test_what_the_recogniser_was_taught_decides_nothing():
    f = pd.DataFrame({"row": np.arange(6000), "y": 1.0, "learned": np.arange(6000) % 2 == 0})
    fit, held = models.halves(models.Table(f, None), 6000)
    assert not held.f["learned"].any() and len(held.f) > 300 and fit.f["learned"].any()
    _, all_ = models.halves(models.Table(f.drop(columns="learned"), None), 6000)
    assert len(all_.f) == 2 * len(held.f) or abs(len(all_.f) - 2 * len(held.f)) <= 1


def test_the_planted_completion_hangs_on_what_shape_and_impulse_do_not_tell():
    r = events.Scout(tape(300, 11), np.ones(300, bool), [1, 2, 3], ("completes", 0.2))
    rng, out = np.random.default_rng(2), []
    for _ in range(6000):
        e = {"f": {"gauge": rng.uniform(-1, 1)}, "y": float(rng.random() < events.USUAL)}
        r.lift(e)
        out.append((e["f"]["gauge"], e["y"]))
    g, y = np.array(out).T
    share = [y[k].mean() for k in (g >= 0.2, np.abs(g) < 0.2, g <= -0.2)]
    assert np.allclose(share, [0.46, 0.26, 0.06], atol=0.03)
    assert "gauge" not in events.SHAPE and "gauge" not in events.PAUSE


def test_a_missing_p_stops_and_few_cases_have_p_one():
    t = verdicts(forecasts())
    with pytest.raises(SystemExit, match="missing"):
        judge3.verdicts(t.assign(p=[np.nan, *t["p"][1:]]))
    with pytest.raises(SystemExit, match="missing"):
        judge3.verdicts(t.iloc[1:])
    f = forecasts(n=90, network=0.9)
    r = judge3.forecast_row(f.f, "way", "network", 200)
    assert r["p"] == 1.0 and not r["enough"]


def test_months_are_drawn_whole():
    rng = np.random.default_rng(5)
    month = np.repeat(np.arange(36), 100)
    p = [judge3.above(rng.normal(0, 1, 36)[month] + rng.normal(0, 1, 3600), month, 400)["p"]
         for _ in range(150)]
    assert np.mean(np.array(p) < 0.05) < 0.12                  # events drawn one by one: about 0.4


# --------------------------------------------------------------------------- his marks, the gates
def test_his_word_becomes_a_family():
    key = {"charts": {f"c{k}": h for k, h in enumerate((
        {"source": "v2", "size": "h4", "i": 1, "t": 9, "name": "pennant"},
        {"source": "v2", "size": "h4", "i": 1, "t": 9, "name": "flag"},
        {"source": "none", "size": "d1", "i": 2, "t": 9},
        {"source": "none", "size": "d1", "i": 2, "t": 9},
        {"source": "v1", "size": "d1", "i": 2, "t": 9, "name": "double_top"},
        {"source": "v2", "size": "h4", "i": 1, "t": 9, "name": "flag", "again": "c1"}))}}
    marks = {"marks": [{"id": "c0", "mark": "real"}, {"id": "c1", "mark": "borderline"},
                       {"id": "c2", "mark": "real"}, {"id": "c3", "mark": "not"},
                       {"id": "c4", "mark": "real", "name": "rectangle"},
                       {"id": "c5", "mark": "real"}]}
    f = owner.truth(marks, key)
    family = settings.FAMILY.index
    assert f["his"].tolist() == [family("flags"), owner.BORDER, owner.UNNAMED, owner.SILENT,
                                 family("rectangle")]


def test_a_chart_on_a_coin_and_in_a_time_of_learning_is_left_out(monkeypatch):
    from types import SimpleNamespace

    days = pd.date_range("2021-12-30", periods=60, freq="4h")
    monkeypatch.setattr(owner.ck, "panel", lambda _: SimpleNamespace(days=days))
    f = pd.DataFrame({"size": "h4", "i": [2, 3, 2, 4], "t": [0, 0, 50, 11]})
    assert owner.seen_in_training(f).tolist() == [True, False, False, True]


def test_the_paired_comparison_counts_disagreements_only():
    a = np.r_[np.ones(20), np.zeros(5), np.ones(75)].astype(bool)
    b = np.r_[np.zeros(20), np.ones(5), np.ones(75)].astype(bool)
    r = owner.mcnemar(a, b)
    assert r["difference"] == pytest.approx(0.15) and r["p"] == pytest.approx(0.00204, abs=1e-4)
    assert owner.mcnemar(a, a)["p"] == 1.0


def test_the_second_round_stays_closed_until_both_plans_are_frozen(monkeypatch):
    from bench import prereg
    from tests_crypto_engine2 import round2, stage2

    def opened(*_):
        raise AssertionError("the file was looked for")
    monkeypatch.setattr(round2, "newest", opened)
    for frozen in (set(), {settings.ID}, {stage2.ID}):
        def ask(name, frozen=frozen):
            if name not in frozen:
                raise prereg.PreregError("not frozen")
        monkeypatch.setattr(prereg, "require_frozen", ask)
        with pytest.raises(prereg.PreregError):
            owner.round_two()
    # no other place in the code knows the folder of the second round
    for path in Path(owner.__file__).parent.glob("*.py"):
        text = [n.value for n in ast.walk(ast.parse(path.read_text()))
                if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        assert sum(v in ("mark2", "marks2") for v in text) == (path.name == "owner.py")


GOOD = {"full": True, "complete": True, "passed": True, "reasons": [], "noise": {"a": 1},
        "spreads": {"a": 1}, "momentum": {"a": 1}, "planted": {"a": 1}, "charts": {"a": 1}}


def test_the_gate_of_the_noise_check(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "private", lambda: tmp_path)
    with pytest.raises(SystemExit, match="calibrate first"):
        run_models.noise_check()
    path, good = tmp_path / "calibration" / "calibration.json", GOOD | {
        "code_state": settings.code_state()}
    run_models.write(path, good)
    assert run_models.noise_check()["passed"]
    for change, word in (({"code_state": "x"}, "other code"), ({"full": False}, "in full"),
                         ({"complete": None}, "in full"), ({"passed": None}, "failed"),
                         ({"reasons": ["x"]}, "failed"), ({"charts": {}}, "nothing about charts")):
        run_models.write(path, good | change)
        with pytest.raises(SystemExit, match=word):
            run_models.noise_check()


def test_no_real_stage_without_frozen_plans_or_into_a_full_folder(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from bench import prereg

    def refuse(name):
        raise prereg.PreregError("not frozen")
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    for stage in ("recognition", "run"):
        with pytest.raises(prereg.PreregError):
            run_models.main(["--stage", stage])
    plan = tmp_path / "plan.md"
    plan.write_text("other networks")
    monkeypatch.setattr(prereg, "require_frozen", lambda name: (
        SimpleNamespace(path=plan), {"commit": "x"}))
    monkeypatch.setattr(run_models, "noise_check", lambda: GOOD)
    monkeypatch.setattr(run_models, "results", lambda: tmp_path / "results")
    with pytest.raises(SystemExit, match="other networks"):
        run_models.gate()
    plan.write_text(f"networks `{settings.fit_state()[:16]}`")
    assert run_models.gate()[2] == GOOD
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "tests.csv").write_text("x")
    with pytest.raises(SystemExit, match="is not empty"):
        run_models.gate()


def test_a_network_that_sees_patterns_in_chance_does_not_recognise_better():
    r1 = {"p": 0.001, "difference": 0.1}
    out = {"eye": {"round two": {"R1": {"tcn": r1}, "R2": {
        "tcn": {"p": 0.01, "area": 0.7}, "trees": {"area": 0.6}, "regression": {"area": 0.72}}}},
        "same": {k: {"tcn": {"test": {"p": 0.01, "difference": 0.06}}} for k in owner.CHANGES},
        "early": {"tcn": {"p": 0.01, "more_found": 0.1, "precision_against": -0.05},
                  "trees": {"p": 0.01, "more_found": 0.1, "precision_against": -0.01}},
        "random": {"walks": {"checklist": 0.3, "tcn": 0.31}, "dealt": {"checklist": 0.3,
                                                                       "tcn": 0.2}}}
    c = run_models.recognition_claims(out, "tcn")
    assert c["R1"]["won"] and not c["R4"]["won"] and not c["the_network_recognises_better"]
    assert not c["R2"]["won"]                                  # regression tells them apart better
    assert c["R3"]["won"] and not c["R5"]["won"]               # early calls are right less often
    assert c["R6"]["won"]
    out["random"]["walks"]["tcn"] = 0.29
    assert run_models.recognition_claims(out, "tcn")["the_network_recognises_better"]


def git(root: Path, *args) -> None:
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c",
                    "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c",
                    "core.hooksPath=/dev/null", *args], check=True, capture_output=True)


@pytest.mark.parametrize("accepted", [True, False])
def test_the_run_from_the_gates_to_the_register(tmp_path, monkeypatch, accepted):
    """A throw-away project, both plans frozen, a made-up market, tiny networks."""
    from bench import prereg, registry
    from crypto_base import tables
    from tests_crypto_engine2 import markets, round2, stage2

    root, store = tmp_path / "root", tmp_path / "store"
    monkeypatch.setitem(settings.M["network"], "seeds", [1])
    monkeypatch.setitem(settings.CONFIG, "draws", 100)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setattr(settings, "private", lambda: store)
    (root / "docs/research/next-level/prereg").mkdir(parents=True)
    real = NL.parents[1] / "docs/research/next-level/prereg"
    for name in (settings.ID, stage2.ID):
        text = (real / f"{name}.md").read_text()
        prereg.path_of(name).write_text(f"{text}\nnetworks {settings.fit_state()[:16]}\n")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "plans")
    for name in (settings.ID, stage2.ID):
        prereg.freeze(name, "HEAD")
    state = {"code_state": settings.code_state()}
    run_models.write(store / "calibration" / "calibration.json", GOOD | state)
    with np.errstate(all="ignore"):
        w, _ = markets.made(12, "noise", 44, "2022-01-01", "2022-08-31")
    few, stretches = noise3.walks(1, 400), noise3.stretches
    monkeypatch.setattr(noise3, "walks", lambda *_: few)
    monkeypatch.setattr(noise3, "stretches", lambda p, *_, **__: stretches(p)[:12])
    monkeypatch.setattr(tables, "load", lambda *_, **__: w)
    monkeypatch.setattr(tables, "version", lambda: settings.BASE["data_version"])
    monkeypatch.setattr(owner, "TWO", store / "mark2")
    monkeypatch.setattr(round2, "newest", lambda _: store / "marks.json")
    monkeypatch.setattr(round2, "read", lambda _: {
        "go_on": accepted, "reasons": [] if accepted else ["R1"], "dropped": ["rectangle"],
        "drop_new_sorts": False})
    with pytest.raises(SystemExit, match="stage recognition first"):
        run_models.main(["--stage", "run"])
    claims = {k: {"p": 0.5, "figure": 0.0, "won": False} for k in ("R1", "R2", "R3", "R5", "R6")}
    run_models.write(store / "recognition.json", state | {"claims": claims | {"R4": {}}})
    monkeypatch.setattr(run_models, "the_trunk", models.small_trunk)
    seen, judged = [], run_models.judged

    def every(w, p, fc, folder, draws, keep=None):
        seen.extend(fc.f["name"])
        return judged(w, p, fc, folder, draws, True, keep)     # books of all money tests
    monkeypatch.setattr(run_models, "judged", every)
    with np.errstate(all="ignore"):
        run_models.main(["--stage", "run", "--processes", "1"])
    folder = root / "docs/research/next-level/results" / settings.ID
    have, got = {x.name for x in folder.iterdir()}, json.loads((folder / "result.json").read_text())
    if not accepted:
        assert have == {"recognition.json", "result.json"} and got["tests"] == 0 and not seen
        return
    assert have == run_models.FILES | {"recognition.json", "result.json"}
    assert got["tests"] == 15 and got["registry_rows"] == 20 and got["tier"] is None
    assert seen and "rectangle" not in seen
    rows = registry.read()
    assert set(judge3.TESTS) <= set(rows["hypothesis_id"]) and set(rows["candidate"]) == {
        settings.ID}
    with pytest.raises(SystemExit, match="is not empty"):
        run_models.main(["--stage", "run"])


def test_the_summary_fails_when_a_market_is_missing_or_too_much_is_found(tmp_path):
    counts = dict.fromkeys(noise3.KINDS, 1)
    base = pd.DataFrame({"test": judge3.TESTS, "p": 0.5, "in_set": False, "verdict": "not shown",
                         "estimate": 0.0, "error": 1.0, "enough": True, "cases": 500,
                         "seconds": 1.0, "planted": 0.0, "note_cases_without_a_spread": 0,
                         "note_cases_over_a_halt": 0,
                         "tier": ["forecast"] * 9 + ["lead"] * 3 + ["money"] * 3})
    for j in noise3.jobs(counts):
        t = base.assign(kind=j["kind"], seed=j["seed"])
        if j["kind"] == "noise":
            t = pd.concat([t, t.assign(kind="spreads")])
        t.to_csv(tmp_path / f"{noise3.job_name(j)}.csv", index=False)
    charts = {"walks": {"bars": 9, "checklist": 0.3, "tcn": 0.4}}
    meta = {"full": True}
    got = noise3.summary(tmp_path, counts, charts, meta)
    assert got["complete"] and not got["passed"]               # the planted effects were not found
    assert got["speaks_too_often"] == ["tcn on walks"]
    assert not got["network_sees_what_no_figure_holds"]
    assert any("completes" in r for r in got["reasons"])
    (tmp_path / f"{noise3.job_name(noise3.jobs(counts)[-1])}.csv").unlink()
    got = noise3.summary(tmp_path, counts, None, meta)
    assert not got["complete"] and any("missing" in r for r in got["reasons"])


def test_the_plan_can_be_read_and_names_what_the_code_does():
    from bench import prereg

    pre = prereg.load(settings.ID)
    assert pre.max_tier == "C" and pre.grid == {} and pre.dev_end.year == 2024
    text = pre.path.read_text()
    for name in ("R1", "R2", "R3", "R4", "R5", "R6", "P1", "P2", "P3"):
        assert f"**{name}**" in text
    assert "not frozen" in text.lower() or "frozen" in text.lower()


def test_figures_are_named_once_and_geometry_holds_no_volume():
    assert len(set(events.FIGURES)) == len(events.FIGURES)
    assert not set(events.SHAPE) & set(events.CONTEXT) and set(events.PAUSE) <= set(events.FIGURES)
    assert not {"loud", "gauge", "volume_now", "bought_10"} & set(events.SHAPE)
    assert LONGEST == 384
    assert json.dumps(settings.CONFIG, default=str)


def test_a_reading_that_ends_early_is_handed_no_later_bar():
    from tests_crypto_engine2 import markets

    with np.errstate(all="ignore"):
        _, p = markets.made(13, "noise", 12, "2022-01-01", "2022-06-30")
    until = 500
    got = noise3.stretches(p, until=until)
    assert got and max(a + len(t.s) for _, a, t, _ in got) == until
    assert max(a + len(t.s) for _, a, t, _ in noise3.stretches(p)) > until
