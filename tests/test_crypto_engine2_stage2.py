"""Stage 2 of the second chart engine on made-up data only: the reading, the traps, the statistics,
the owner's round, the gates, and every path to the last file."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

NL = Path(__file__).resolve().parents[1] / "scripts" / "nl"
sys.path[:0] = [str(NL), str(NL / "data")]
from tests_crypto_engine2 import (  # noqa: E402
    books2,
    fast,
    markets,
    noise2,
    panel,
    round2,
    run_engine2,
    seeing,
    stage2,
)
from tests_crypto_engine2 import context as cx  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import direction as dr  # noqa: E402
from tests_crypto_engine2 import judge2 as jg  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402

CAL = stage2.CAL
TIERS = ["forecast"] * len(stage2.FORECAST) + ["money"] * len(stage2.MONEY)


def tape(n: int, seed: int, fat: bool = True) -> cx.Tape:
    s, rng = mu.walk(n, seed, fat), np.random.default_rng(seed)
    q = s.volume * np.exp(s.close)
    share = np.clip(0.5 + 0.1 * np.sign(np.diff(np.r_[0, s.close])) * rng.random(n)
                    + rng.normal(0, 0.05, n), 0, 1)
    return cx.Tape(s, q, q * share, rng.normal(0, 0.1, n))


def reader(t: cx.Tape, **more) -> seeing.Reader:
    r = seeing.Reader(t, np.ones(len(t.s), bool), [1, 2, 3], limits=CAL["impulse"], **more)
    with np.errstate(all="ignore"):
        r.patterns()
        r.zones()
    return r


@pytest.fixture(scope="module")
def market():
    """Forty coins, ten months, with a gain planted after every signal of the money tests."""
    with np.errstate(all="ignore"):
        return noise2.read({"kind": "money", "size": 0.05, "seed": 11}, 40, "2023-03-01",
                           1.0, "2023-12-31")


# ------------------------------------------------------------------------------------ the reading
@pytest.mark.parametrize("seed", range(3))
def test_the_quick_detector_sees_the_same_shapes(seed):
    s = mu.walk(900, seed, bool(seed % 2))
    both = [(x, fast.Plain(x)) for x in (s, s.turned())]
    n = 0
    for now in range(140, len(s) - 1, 3):
        for turned, (side, plain) in enumerate(both):
            got = []
            for c in (d2.View(side, now), fast.View(side, now, plain)):
                (fast.switch_on if isinstance(c, fast.View) else fast.switch_off)()
                got.append([repr(x) for x in d2.at_bar(c, turned == 1, False, (
                    "clean", "borderline", "dropped"), pauses=True)])
            fast.switch_on()
            assert got[0] == got[1]
            n += len(got[0])
    assert n > 100


def test_events_are_those_of_the_description():
    t = tape(2500, 5)
    with np.errstate(all="ignore"):
        old, _ = dr.look(t, np.ones(2500, bool), 3, 1)
        r = reader(t)
        new, _, _ = r.finish(np.zeros(2500, int))
    assert len(old) > 10
    keys = ("t", "name", "way", "size", "loud", "n", "range", "first", "broke", "bar", "expects")
    assert repr([[e[k] for k in keys] for e in old]) == repr([[e[k] for k in keys] for e in new])


def test_nothing_that_is_read_depends_on_later_bars():
    t = tape(1500, 3)
    whole, cut = reader(t), 1000
    s, q, b, late = mu.other_future(t.s, cut), t.quote.copy(), t.buy.copy(), t.late.copy()
    q[cut + 1:] *= 5
    b[cut + 1:] = 0
    other = reader(cx.Tape(s, q, b, late), gauge=True)

    def upto(rows, *leave):
        return [repr({k: v for k, v in e.items() if k not in leave}) for e in rows
                if e["t"] <= cut]
    # the dealt buyers are a placebo and may come from any bar of a stretch
    assert len(upto(whole.events)) > 3
    assert upto(whole.events, "gauge2") == upto(other.events, "gauge2")
    assert upto(whole.pauses) == upto(other.pauses)
    a, b = ([(e["t"], e["side"], e["strength"]) for e in r.touches
             if e["real"] and e["bar"] <= cut] for r in (whole, other))
    assert a == b and a


def test_a_push_changes_later_bars_only():
    t = tape(600, 1)
    x = seeing.pushed(t, 300, 5, 0.2)
    for k in ("open", "high", "low", "close", "volume", "unit"):
        np.testing.assert_array_equal(getattr(t.s, k)[:300], getattr(x.s, k)[:300])
    np.testing.assert_allclose(x.s.close[304:] - t.s.close[304:], 0.2)
    assert (x.s.high >= np.maximum(x.s.open, x.s.close)).all()
    assert (x.s.low <= np.minimum(x.s.open, x.s.close)).all()
    assert seeing.pushed(t, 700, 5, 0.2) is t


def test_buyers_are_dealt_among_bars_of_like_movement():
    t = tape(2000, 4)
    who = seeing.dealt_buyers(t, np.random.default_rng(1))
    assert sorted(who.tolist()) == list(range(2000)) and (who != np.arange(2000)).mean() > 0.8
    move = np.r_[0, np.diff(t.s.close)]
    assert np.corrcoef(move[200:], move[who][200:])[0, 1] > 0.7
    x = seeing.others_buyers(t, who)
    np.testing.assert_allclose(x.buy / x.quote, (t.buy / t.quote)[who])


def test_a_turn_is_counted_from_the_bar_after_the_touch():
    def s(path):
        c = np.array(path, float)
        return d2.Series(c, c + 0.1, c - 0.1, c, np.ones(len(c)), np.ones(len(c)))
    away = [0, 5, 4.9, *[3.0] * 25]
    assert seeing.turned(s(away), 1, 1, 5.0, 1.0) == 1
    assert seeing.turned(s([0, 5, *[7.0] * 25]), 1, 1, 5.0, 1.0) == 0
    assert seeing.turned(s([0, 5, *[5.0] * 25]), 1, 1, 5.0, 1.0) == 0.5
    assert np.isnan(seeing.turned(s([0, 5, 5]), 1, 1, 5.0, 1.0))
    assert seeing.turned(s([0, -5, *[-3.0] * 25]), 1, -1, -5.0, 1.0) == 1


# -------------------------------------------------------------------------------------- the traps
def test_no_case_over_a_swap_and_none_without_a_spread(market):
    _, p, seen, _ = market
    assert p.notes["traps"]["swaps"] and p.notes["traps"]["unpriced"]
    assert seen.notes["cases_without_a_spread"] == seen.notes["cases_over_a_halt"] == 0
    assert len(seen.events) > 100 and p.notes["unpriced_coin_days_above_the_floor"] > 0
    bad = replace(p, pool=np.ones_like(p.pool))
    with pytest.raises(SystemExit, match="without a spread"):
        panel.check(bad)


def test_an_unsplit_swap_is_refused():
    w, _ = markets.made(3, "noise", 12, "2023-06-01")
    b = w.spot
    col = int(np.argmax(np.isfinite(b.hs).all(axis=0) & (b.trades > 0).all(axis=0)))
    row = len(b.times) // 2 // 24 * 24              # inside a bar the base's loader sees it
    wrong = markets.unsplit_swap(b, col, row)
    x = panel.wd.World(wrong, w.um, w.assets, w.rf, w.usdt)
    with pytest.raises(SystemExit, match="change of the unit"):
        panel.check(panel.of_world(x))
    right = panel.wd.World(markets.split_swap(b, col, row), w.um, w.assets, w.rf, w.usdt)
    panel.check(panel.of_world(right))


def test_a_jump_is_refused_unless_the_maker_names_it(market):
    p = market[1]
    i, a, b = next(p.pieces())
    logs = {k: v.copy() for k, v in p.logs.items()}
    for v in logs.values():
        v[(a + b) // 2:, i] += 2
    bad = replace(p, logs=logs, notes={k: v for k, v in p.notes.items() if k != "falls"})
    with pytest.raises(SystemExit, match="jump"):
        panel.check(bad)
    panel.check(replace(bad, notes={"falls": [i, *p.notes["falls"]]}))


def test_trading_at_cheaper_moments_is_no_gain(market):
    _, p, _, c = market
    a, _ = c.money["M2"]
    # both sides earn the same before costs; the comparison pays ten times as much
    b = replace(a, cost=10 * a.cost)
    zero = replace(a, value={k: v - np.nanmean(v) + np.nanmean(a.cost) + 0.05
                             for k, v in a.value.items()})
    dear = replace(b, value=zero.value)
    got = jg.paid(replace(c, money=c.money | {"M2": (zero, dear)}), "M2")
    assert got["e1 after costs"].value > 0
    assert abs(got["e1 over comparison"].value) < 1e-12
    assert got["e1 over comparison"].p(500)["p"] > 0.3


def test_dear_spreads_change_costs_and_nothing_else(market):
    _, p, _, c = market
    a, b = c.money["M2"][0], jg.money(noise2.dear(p, 1), c)["M2"][0]
    np.testing.assert_array_equal(a.row, b.row)
    # a coin that ends is sold at three times its cost, which is part of its return
    assert np.isclose(a.value["e1"], b.value["e1"], equal_nan=True).mean() > 0.95
    assert np.nanmean(b.cost) > 1.5 * np.nanmean(a.cost)


# ---------------------------------------------------------------------------------- the statistics
def test_a_week_counts_with_ten_cases_at_most():
    week = np.r_[np.zeros(100, int), np.arange(1, 11)]
    a = jg.arm(np.r_[np.ones(100), np.zeros(10)], week, 12)
    assert a.mean == pytest.approx(10 / 20) and a.cases == 110 and a.weeks == 11
    assert a.part.sum() == pytest.approx(0)


def test_p_values_are_even_without_an_effect_and_small_with_one():
    rng, low, seen = np.random.default_rng(1), 0, 0
    week = np.repeat(np.arange(120), 5)
    for _ in range(300):
        shock = rng.normal(0, 0.3, 120)[week]                  # coins of a week move together
        y = shock + rng.normal(0, 1, len(week))
        low += jg.gap(jg.arm(y, week, 120)).p(400)["p"] < 0.05
        seen += jg.gap(jg.arm(y + 0.35, week, 120)).p(400)["p"] < 0.05
    assert low / 300 < 0.09 and seen / 300 > 0.95


def test_a_drift_that_goes_on_by_itself_is_no_pattern(market):
    """Outcomes that follow the recent movement alone; events have more of it than pauses."""
    _, p, _, c = market
    rng = np.random.default_rng(2)
    n, m = 1500, 6000
    names = ["size", "loud", "n", "range", "back", "move_10", "move_30", "move_60"]

    def cases_(k, more):
        x = pd.DataFrame(np.exp(rng.normal(0, 0.3, (k, 4))), columns=names[:4])
        for j in names[4:]:
            x[j] = rng.normal(more * (j == "move_30"), 1, k)
        y = (rng.random(k) < 0.5 + 0.1 * np.clip(x["move_30"], -3, 3)).astype(float)
        return x.assign(**{"with": y, "way": 1, "year": 2020 + np.arange(k) % 5,
                           "week": rng.integers(0, 200, k)})
    e, q = cases_(n, 0.7), cases_(m, 0.0)
    near, balance, a, b = jg.nearest(e, q)
    x = replace(c, events=e, pauses=q, near=near, like=(a, b), weeks=200)
    got = jg.of_pauses(x, np.ones(n, bool), e["with"].to_numpy(), q["with"].to_numpy())
    assert e["with"].mean() - q["with"].mean() > 0.05 and abs(got.value) < 0.03
    assert balance["move_30"] < 0.35 and got.enough
    # and an effect of the pattern itself is not taken out with it
    y = noise2.lifted(e["with"].to_numpy(), np.ones(n, bool), 0.1, rng)
    more = jg.of_pauses(x, np.ones(n, bool), y, q["with"].to_numpy())
    assert more.value - got.value == pytest.approx(0.1, abs=0.03) and more.p(500)["p"] < 0.01


def test_a_pause_without_an_outcome_is_left_out(market):
    c = market[3]
    e, y, z = c.events, *c.money[jg.MATCHED]["e1"]
    k = jg.cell(c, e, "D1") & (c.near[:, 0] >= 0)
    z = np.where(np.arange(len(z)) % 7 == 0, np.nan, z)
    assert k.any()
    assert np.isfinite(jg.of_pauses(c, k, y, z).value)


def test_too_few_cases_have_p_one_and_say_so(market):
    _, _, _, c = market
    few = replace(c, events=c.events.iloc[:0], near=c.near[:0])
    r = jg.row(few, "D1", 200)
    assert r["p"] == 1.0 and r["cases"] == 0 and set(r["unread"].split("; ")) == {
        "usual", "dealt", "pause"}


def test_a_find_about_shapes_lets_no_money_test_in():
    f = pd.DataFrame({"test": stage2.TESTS, "tier": TIERS,
                      "p": [1e-5] * 6 + [0.06] + [1] * (len(stage2.MONEY) - 1)})
    g = jg.form_sets(f).set_index("test")
    assert g.loc["D1", "in_set"] and not g.loc["M1", "in_set"]


def test_planted_outcomes_move_by_their_size(market):
    c, rng = market[3], np.random.default_rng(1)
    k = np.ones(len(c.events), bool)
    y = c.events["with"].to_numpy(float)
    assert np.nanmean(noise2.lifted(y, k, 0.1, rng) - y) == pytest.approx(0.1, abs=0.025)
    a = noise2.planted(c, "pressure", 0.4, rng)
    assert jg.pressure(a)["usual"].value - jg.pressure(c)["usual"].value > 0.25


# -------------------------------------------------------------------------------- the owner's round
def round_(right: dict | None = None, no: int = 0, steady: int = 12, unmarked: int = 0):
    """A made-up second round; ``right``: how many of a sort he confirms (default: all)."""
    names = [*(n for v in stage2.CONFIG["recognition"]["kinds"].values() for n in v
               if n not in ("triple_top", "triple_bottom")), "triple", "long flag",
             "against the books"]
    real = {"triple": "triple_bottom", "long flag": "flag", "against the books": "rising_wedge"}
    charts, marks = {}, []
    for n in names:
        for j in range(6):
            k = f"d{len(charts):03d}"
            charts[k] = {"source": "v2", "sort": n, "name": real.get(n, n), "again": None}
            ok = j < (right or {}).get(n, 6)
            marks.append({"id": k, "mark": "real"} | ({} if ok else {"name": "cup"}))
    for m in marks[len(marks) - no:] if no else []:
        m["mark"] = "not"
    first = list(charts)[:12]
    for j, k in enumerate(first):
        charts[f"x{j}"] = {"source": "v2", "name": charts[k]["name"], "again": k,
                           "sort": charts[k]["sort"]}
        marks.append({"id": f"x{j}", "mark": "real" if j < steady else "borderline"})
    if unmarked:
        marks = marks[unmarked:]
    return {"set": "s", "marks": marks}, {"set": "s", "charts": charts}


def test_the_made_up_round_has_the_shape_of_the_real_one():
    _, key = round_()
    assert sum(1 for h in key["charts"].values() if not h["again"]) == 114


def test_the_round_can_close_the_engine_and_drop_kinds():
    got = round2.judge(*round_())
    assert got["go_on"] and got["dropped"] == [] and got["R1"]["right"] == 114
    got = round2.judge(*round_({"rectangle": 3, "flag": 2, "bear_flag": 5}))
    assert got["dropped"] == ["bear_flag", "flag", "rectangle"] and got["go_on"]
    assert round2.judge(*round_({"rectangle": 4, "flag": 2, "bear_flag": 6}))["dropped"] == []
    got = round2.judge(*round_({"long flag": 3, "against the books": 4}))
    assert got["drop_new_sorts"] and got["dropped"] == []
    names = [n for n in d2.KINDS if n != "pennant"]
    few = round2.judge(*round_(dict.fromkeys(names, 4)))
    assert not few["go_on"] and few["reasons"][0].startswith("R1: ")
    assert not round2.judge(*round_(no=13))["go_on"]
    assert not round2.judge(*round_(unmarked=1))["go_on"]


def test_unsteady_marks_drop_nothing():
    got = round2.judge(*round_({"rectangle": 0}, steady=8))
    assert got["dropped"] == [] and not got["R4"]["steady"]


def test_dropping_can_only_take_away(market):
    _, p, seen, c = market
    less = jg.cases(p, seen, ("flag", "bear_flag"))
    assert not less.events["name"].isin(["flag", "bear_flag"]).any()
    kept = c.events[~c.events["name"].isin(["flag", "bear_flag"])]
    assert less.events["row"].tolist() == kept["row"].tolist()


# ---------------------------------------------------------------------------- the path to the files
def test_every_path_reaches_the_last_file(market, tmp_path):
    w, p, seen, _ = market
    kept, want = round2.everything_kept(), {"books.csv", "counts.json", "described.csv",
                                            "tests.csv"}
    none = seeing.Seen(*(getattr(seen, k).iloc[:0] for k in seeing.COLUMNS))
    with np.errstate(all="ignore"):
        got = {"full": run_engine2.judged(w, p, seen, kept, tmp_path / "full", 200, every=True,
                                          change=run_engine2.lifted),
               "no_find": run_engine2.judged(w, p, seen, kept | {"drop_new_sorts": True},
                                             tmp_path / "no_find", 200),
               "none": run_engine2.judged(w, p, none, kept, tmp_path / "none", 200, every=True)}
    for name in got:
        assert {x.name for x in (tmp_path / name).iterdir()} == want
        assert pd.read_csv(tmp_path / name / "tests.csv")["test"].tolist() == list(stage2.TESTS)
        pd.read_csv(tmp_path / name / "books.csv")
    assert {"Z", "P"} <= set(got["full"]["won"]) and "M4" in got["full"]["in_set"]
    assert got["full"]["outcome"] == "reading aid with a hint"
    assert not got["full"]["falsified"]["strong_zones_turn_the_price"]
    assert set(got["none"]["verdicts"].values()) == {"too few cases"}
    assert got["none"]["outcome"] == "reading aid without a direction"
    assert all(got["none"]["falsified"].values())
    books = pd.read_csv(tmp_path / "full" / "books.csv").set_index("test")
    assert books.loc["M4", "return_a_year"] > books.loc["M4", "return_a_year_at_double_costs"]


def test_a_book_decides_a_money_test():
    f = pd.DataFrame({"test": ["M1", "M2", "M3"], "verdict": ["to the book"] * 2 + ["open"]})
    held = pd.DataFrame({"test": ["M1", "M2"], "passes": [True, False]})
    assert books2.final(f, held)["verdict"].tolist() == [
        "passes", "pattern without a tradable gain", "open"]


def test_counting_attaches_no_outcome(market):
    p = market[1]
    with np.errstate(all="ignore"):
        x = seeing.look(replace(p, use=p.use & (np.arange(p.use.shape[1]) < 3)), draws=0,
                        outcomes=False, limits=CAL["impulse"])
    assert len(x.events) and x.events[["first", "base", "broke"]].isna().all().all()
    assert (x.events["bar"] == -1).all() and x.touches["turned"].isna().all()
    assert run_engine2.count_cases(p, x)["events"]["cases"] == len(x.events)


# --------------------------------------------------------------------------------------- the gates
GOOD = {"full": True, "complete": True, "passed": True, "reasons": [], "noise": {"a": 1},
        "spreads": {"a": 1}, "momentum": {"a": 1}, "planted": {"a": 1}, "power": {"a": 1}}


def test_the_gate_of_the_noise_check(monkeypatch, tmp_path):
    monkeypatch.setattr(run_engine2, "private", lambda: tmp_path)
    with pytest.raises(SystemExit, match="calibrate first"):
        run_engine2.noise_check()
    path = tmp_path / "stage2" / "calibration" / "calibration.json"
    good = GOOD | {"code_state": stage2.code_state()}
    run_engine2.write(path, good)
    assert run_engine2.noise_check()["passed"]
    for change, word in (({"code_state": "x"}, "other code"), ({"full": False}, "in full"),
                         ({"complete": None}, "in full"), ({"passed": None}, "failed"),
                         ({"reasons": ["x"]}, "failed"), ({"power": {}}, "nothing about power"),
                         ({"momentum": None}, "nothing about momentum")):
        run_engine2.write(path, good | change)
        with pytest.raises(SystemExit, match=word):
            run_engine2.noise_check()
    for k in good:                                             # a field that is not there
        run_engine2.write(path, {a: b for a, b in good.items() if a != k})
        with pytest.raises(SystemExit):
            run_engine2.noise_check()


def test_no_real_stage_without_a_frozen_plan_or_with_a_locked_date(monkeypatch):
    from bench import prereg

    def refuse(*_):
        raise prereg.PreregError("not frozen")
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    for stage in ("run", "recognition"):
        with pytest.raises(prereg.PreregError):
            run_engine2.main(["--stage", stage])
    for stage in ("run", "coverage"):
        with pytest.raises(stage2.LockedDates):
            run_engine2.main(["--stage", stage, "--end", "2025-01-01"])


def full_check(folder: Path) -> dict:
    """A made-up set of market files that passes every rule."""
    counts, rng = CAL["markets"], np.random.default_rng(1)
    for j in noise2.jobs(counts):
        for kind in (j["kind"], "spreads") if j["kind"] == "noise" else (j["kind"],):
            f = pd.DataFrame({"test": stage2.TESTS, "tier": TIERS})
            f = f.assign(kind=kind, seed=j["seed"], planted=j["size"], seconds=60.0, cases=500,
                         p=rng.uniform(0.2, 1, len(TIERS)), estimate=0.01, error=0.02,
                         smallest_gap=0.01, largest_error=0.02, unread="", in_set=False,
                         verdict="open", note_cases_without_a_spread=0, note_cases_over_a_halt=0)
            f["usual: gap"], f["pause: gap"] = (0.05 if kind == "momentum" else 0.0), 0.0
            aim = noise2.AIM.get(kind)
            if aim:
                f.loc[f["test"].isin([aim] if isinstance(aim, str) else aim), "in_set"] = True
            path = folder / f"{noise2.job_name(j)}.csv"
            f = pd.concat([pd.read_csv(path), f]) if path.exists() else f
            f.to_csv(path, index=False)
        if j["kind"] == "noise":
            pd.DataFrame({"effect": "go_on", "size": [0.04, 0.08], "test": "D1", "p": 0.1,
                          "in_set": [False, True], "won": False, "cases": 500, "error": 0.02}
                         ).to_csv(folder / f"curve_{j['seed']}.csv", index=False)
    return counts


def test_the_summary_fails_when_something_was_not_read(tmp_path):
    counts = full_check(tmp_path)
    meta = {"full": True, "code_state": "x"}

    def reasons():
        got = noise2.summary(tmp_path, dict(meta), counts)
        json.dumps(noise2.plain(got), allow_nan=False)
        assert got["passed"] == (not got["reasons"])
        return " ".join(got["reasons"])
    assert reasons() == ""
    assert noise2.summary(tmp_path, dict(meta), counts)["power"]["go_on D1"][
        "found_with_80"] == pytest.approx(0.072)
    assert not noise2.summary(tmp_path, meta | {"full": False}, counts)["passed"]
    for name, change, word in (
            ("noise_1000", {"p": np.nan}, "p-value is missing"),
            ("noise_1000", {"note_cases_over_a_halt": 1}, "over a halt"),
            ("momentum_2000", {"usual: gap": -9.0}, "cannot be seen"),
            ("momentum_2000", {"pause: gap": 0.5}, "left against the pauses"),
            ("momentum_2000", {"pause: gap": np.nan}, "left against the pauses"),
            ("go_on_3000", {"kind": "other"}, "")):
        path = tmp_path / f"{name}.csv"
        old = path.read_text()
        pd.read_csv(path).assign(**change).to_csv(path, index=False)
        assert word in reasons() or name.startswith("go_on")
        path.write_text(old)
    for name in ("zone_4000", "momentum_2003", "curve_1005"):
        path = tmp_path / f"{name}.csv"
        old = path.read_text()
        path.unlink()
        assert "missing" in reasons()
        path.write_text(old)
    assert reasons() == ""


# ------------------------------------------------------------------------------- the run, rehearsed
def git(root: Path, *args) -> None:
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c",
                    "user.email=t@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                   check=True, capture_output=True)


@pytest.fixture
def desk(tmp_path, monkeypatch, market):
    """A throw-away project with the real plan, frozen, a made-up market and a made-up round."""
    from bench import prereg
    from crypto_base import tables

    root, store = tmp_path / "root", tmp_path / "store"
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setattr(run_engine2, "private", lambda: store)
    (root / "docs/research/next-level/prereg").mkdir(parents=True)
    plan = NL.parents[1] / "docs/research/next-level/prereg/crypto_engine2.md"
    prereg.path_of("crypto_engine2").write_text(plan.read_text())
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "plan")
    prereg.freeze("crypto_engine2", "HEAD")
    run_engine2.write(store / "stage2/calibration/calibration.json",
                      GOOD | {"code_state": stage2.code_state()})
    monkeypatch.setattr(tables, "load", lambda *_, **__: market[0])
    monkeypatch.setattr(tables, "version", lambda: stage2.BASE["data_version"])
    monkeypatch.setattr(seeing, "look", lambda *_, **__: market[2])
    of_tests = books2.of_tests
    monkeypatch.setattr(books2, "of_tests", lambda f, p, c, w, draws, every, keep: of_tests(
        f, p, c, w, 200, True, keep))

    def marks(*a, **k):
        m, key = round_(*a, **k)
        (store / "mark2").mkdir(parents=True, exist_ok=True)
        (store / "mark2" / "marks2_test.json").write_text(json.dumps(m))
        (store / "mark2" / "key.json").write_text(json.dumps(key))
    return root, marks


def test_the_run_from_the_gates_to_the_register(desk):
    from bench import registry

    root, marks = desk
    with pytest.raises(SystemExit, match="no marks"):
        run_engine2.main(["--stage", "run"])
    marks({"rectangle": 1})
    run_engine2.main(["--stage", "recognition"])
    with np.errstate(all="ignore"):
        run_engine2.main(["--stage", "run"])
    folder = root / "docs/research/next-level/results/crypto_engine2"
    assert {x.name for x in folder.iterdir()} == {
        "recognition.json", "result.json", "tests.csv", "described.csv", "books.csv",
        "counts.json"}
    got = json.loads((folder / "result.json").read_text())
    assert got["registry_rows"] == got["tests"] == len(stage2.TESTS) and got["tier"] is None
    assert json.loads((folder / "recognition.json").read_text())["dropped"] == ["rectangle"]
    rows = registry.read()
    held = pd.read_csv(folder / "books.csv")
    assert (rows["hypothesis_id"] == "books").sum() == held["pays"].notna().sum() > 0
    assert set(stage2.TESTS) <= set(rows["hypothesis_id"])
    with pytest.raises(SystemExit, match="is not empty"):
        run_engine2.main(["--stage", "run"])


def test_a_failed_round_reads_no_price(desk, monkeypatch):
    from crypto_base import tables

    root, marks = desk
    marks(no=20)
    monkeypatch.setattr(tables, "load", lambda *_, **__: pytest.fail("a price was read"))
    run_engine2.main(["--stage", "run"])
    folder = root / "docs/research/next-level/results/crypto_engine2"
    assert {x.name for x in folder.iterdir()} == {"recognition.json", "result.json"}
    assert "closed" in json.loads((folder / "result.json").read_text())["outcome"]


def test_the_run_refuses_a_plan_of_other_definitions(desk, monkeypatch):
    desk[1]()
    monkeypatch.setattr(run_engine2, "definitions", lambda: "0" * 16)
    with pytest.raises(SystemExit, match="other definitions"):
        run_engine2.main(["--stage", "run"])


# ---------------------------------------------------------------------------------------- the plan
def test_the_plan_names_what_the_code_does():
    text = (NL.parents[1] / "docs/research/next-level/prereg/crypto_engine2.md").read_text()
    assert stage2.definitions() in text
    from bench import prereg

    pre = prereg.load("crypto_engine2")
    assert pre.max_tier == "C" and len(pre.falsified_if) == 7
    assert str(pre.dev_end) == stage2.BASE["dev_end"] and stage2.BASE["data_version"] in pre.dataset


def test_a_changed_number_changes_the_code_state(monkeypatch):
    old = stage2.code_state()
    new = copy.deepcopy(stage2.CONFIG)
    new["won"]["points"] = 0.02
    monkeypatch.setattr(stage2, "CONFIG", new)
    assert stage2.code_state() != old
