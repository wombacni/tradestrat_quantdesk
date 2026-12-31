# ruff: noqa: E501
"""Tests of r08_week.py on made-up panels. No market data is read.

    pytest -q scripts/research/center/masters/test_r08_week.py
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r08_week as w  # noqa: E402

BEFORE = 290                                              # sessions ahead of a span: 276 for the furthest old week and some
CFG = copy.deepcopy(w.CFG)
CFG["account"]["draws"] = 10
DAYS = pd.bdate_range("2010-01-04", periods=BEFORE + 260).to_numpy().astype("datetime64[D]")
LENGTH = {"A": 250, "B": 125}
PLANT = 0.0475                                            # share of the old return that comes back; makes about 18 bp for the chosen tenth


def made_up(seed, lags=(), g=0.0, days=250, lines=360, sd=0.01, industry=False, sectors=12):
    """Noise; with `lags`, each day gives back g of the noise of so many sessions before (of the industry's noise if asked)."""
    r = np.random.default_rng(seed)
    n = BEFORE + days
    sic = 10 + np.arange(lines) % sectors
    own = r.normal(0, sd, (n, lines))
    common = r.normal(0, sd, (n, sectors))[:, np.arange(lines) % sectors] if industry else np.zeros((n, lines))
    source = common if industry else own
    x = own + common
    for k in lags:
        x[k:] -= g * source[:-k]
    d = {"ret": x.astype(np.float32), "usd": np.exp(r.normal(17, .3, (n, lines)) + r.normal(0, .5, lines)).astype(np.float32), "price": np.full((n, lines), 30, np.float32),
         "mark": np.zeros((n, lines), np.uint8), "primary": np.ones((n, lines), bool), "dates": DAYS[:n], "sec": 1000 + 7 * np.arange(lines), "sic": sic, "known": np.ones(lines, bool),
         "end_day": np.full(lines, -1), "end_ret": np.zeros(lines), "end_strict": np.zeros(lines), "ex": np.zeros((n, lines), bool), "rep": np.zeros((n, lines), bool)}
    return d, [str(DAYS[BEFORE]), str(DAYS[n - 1])]


def both(seed, **k):
    out = {}
    for i, (name, days) in enumerate(LENGTH.items()):
        d, span = made_up(2 * seed + i, days=days, **k)
        out[name] = w.work(d, span, CFG)
    return out


def looked(seed, **k):
    f = w.figures(both(seed, **k), CFG)
    f["met"] = [x for _, x in w.conditions(f, CFG["gate"])]
    return f


def lead_at(d, t, cfg=CFG):
    return w.lead_of_week(d, w.measures(d, cfg), w.forward(w.held(d), cfg["hold"]), w.traded(d), t, t, cfg)


# ------------------------------------------------------------------------------------------------ effect found, none found
def test_planted_lead_is_found_within_its_error():
    f = [looked(s, lags=(252,), g=PLANT) for s in range(10)]
    plain = [looked(s) for s in range(10)]
    L = np.array([x["L"] for x in f])
    added = L - np.array([x["L"] for x in plain])          # the same noise with and without: what the plant alone adds
    assert abs(added.mean() - 18) < 1 and added.std() < 1.5
    assert abs(L.mean() - 18) < 3 * np.mean([x["L_"]["error"] for x in f]) / np.sqrt(10)
    assert np.mean([abs(x["L"] - 18) < 2.5 * x["L_"]["error"] for x in f]) >= 0.9
    assert np.mean([x["met"][0] for x in f]) >= 0.8
    assert abs(np.mean([x["C"] for x in f])) < 4 and np.mean([x["met"][3] for x in f]) >= 0.8     # the calendar alone passes condition 4
    assert abs(np.mean([x["industry"] for x in f]) - 18) < 5


def test_nothing_planted_gives_nothing():
    f = [looked(100 + s, sd=0.0142) for s in range(60)]                                           # noise so that the error is about 4 bp, as the plan expects
    L = np.array([x["L"] for x in f])
    assert abs(L.mean()) < 3 * L.std(ddof=1) / np.sqrt(60)
    assert 0.6 < L.std(ddof=1) / np.mean([x["L_"]["error"] for x in f]) < 1.5                     # the error says how far L strays
    share = np.mean([all(x["met"]) for x in f])
    alone = np.mean([x["met"][0] for x in f])
    print(f"false passes: all conditions {share:.3f}, condition 1 alone {alone:.3f}, t above 2 {np.mean([x['t'] > 2 for x in f]):.3f}, L {L.mean():.2f} strays {L.std(ddof=1):.2f}")
    # L above 9 at an error of 4 happens by luck in 1 to 2 of 100 panels; more than 4 of 60 would not be luck. 570 panels: notes/masters-r08_build.md
    assert share <= 4 / 60 and alone <= 4 / 60


def test_reversal_at_the_further_old_weeks_fails_condition_4():
    f = [looked(s, lags=(252, 262, 277), g=2 * PLANT) for s in range(6)]
    assert all(x["met"][0] for x in f) and not any(x["met"][3] for x in f)
    # momentum in the nearer weeks hides it in the mean of four; D sees it
    f = [looked(s, lags=(252, 262, 277), g=2 * PLANT) | {"C": 0.0} for s in range(3)]
    assert not any(w.conditions(x, CFG["gate"])[3][1] for x in f)


def test_industry_effect_fails_condition_5():
    f = [looked(s, lags=(252,), g=0.15, industry=True) for s in range(6)]
    assert np.mean([x["met"][0] for x in f]) >= 0.8 and not any(x["met"][4] for x in f)
    assert abs(np.mean([x["industry"] for x in f])) < 5 < np.mean([x["L"] for x in f])


# ------------------------------------------------------------------------------------------------ days
@pytest.mark.parametrize("shift", [0, -35, -20, 10, 25])
def test_signal_days_are_exact(shift):
    d, _ = made_up(1, days=20, lines=300)
    t = BEFORE + 5
    for back in range(240, 260):
        d["ret"][:] = 0
        d["ret"][t - back - shift, 3] = 0.5
        assert w.signal(d, CFG, shift)[t, 3] == pytest.approx(0.5 if 246 <= back <= 250 else 0.0)


def test_holding_days_are_exact():
    d, _ = made_up(1, days=20, lines=300)
    t = BEFORE + 5
    for ahead in range(-2, 12):
        d["ret"][:] = 0
        d["ret"][t + ahead, 3] = 0.5
        assert w.forward(w.held(d), 5)[t, 3] == pytest.approx(0.5 if 2 <= ahead <= 6 else 0.0)
    assert np.isfinite(w.forward(w.held(d), 5)[len(d["ret"]) - 7]).all() and np.isnan(w.forward(w.held(d), 5)[len(d["ret"]) - 6]).all()


def test_old_weeks_are_252_sessions_and_the_shift_before_the_holding_week():
    # what is held at t is the signal week of t + 252
    d, _ = made_up(2, days=250, lines=300)
    f, s = w.forward(w.held(d), 5), w.signal(d, CFG)
    np.testing.assert_allclose(f[10:200], s[262:452], atol=1e-6)


def test_spans_never_use_days_outside():
    d, span = made_up(4, days=250, lags=(252,), g=PLANT)
    inner = [str(d["dates"][BEFORE + 10]), str(d["dates"][-31])]
    a, b, z = w.bounds(d["dates"], inner, 5)
    assert d["dates"][z] == np.datetime64(inner[1]) and b + 6 == z and a == BEFORE + 10
    x = w.work(d, inner, CFG)
    e = copy.deepcopy(d)
    for k in ("ret", "usd", "price"):
        e[k][z + 1:] = np.nan
    e["mark"][z + 1:] = 31
    e["ex"][z + 1:] = e["rep"][z + 1:] = True
    y = w.work(e, inner, CFG)
    for k in ("lead", "industry", "high", "strict", "no_spike", "same_cases"):
        np.testing.assert_array_equal(x[k], y[k])
        assert np.isnan(x[k][:a]).all() and np.isnan(x[k][b + 1:]).all() and np.isfinite(x[k][a:b + 1]).all()
    np.testing.assert_array_equal(x["worth"], y["worth"])
    assert x["ex"] == y["ex"]
    s = w.seen(d, inner, CFG)
    assert s["n"] == b - a + 1 and s["mean"] == pytest.approx(np.nanmean(x["lead"]) * 1e4)
    assert set(s) == {"mean", "error", "t", "n", "months"}


def test_loader_refuses_later_years():
    cfg = copy.deepcopy(CFG)
    cfg["spans"]["B"] = ["2020-07-01", "2022-01-03"]
    cfg["last"] = "2022-12-31"
    with pytest.raises(ValueError, match="closed"):
        w.load("B", cfg)


# ------------------------------------------------------------------------------------------------ look-ahead
def test_nothing_after_t_changes_the_choice_and_nothing_after_t6_the_case():
    d, _ = made_up(5, days=60)
    t = BEFORE + 20

    def spoil(after):
        e, g = copy.deepcopy(d), np.random.default_rng(9)
        n = len(e["ret"]) - after - 1
        e["ret"][after + 1:] = g.normal(0, .3, (n, e["ret"].shape[1]))
        e["usd"][after + 1:] = 1.0
        e["price"][after + 1:] = np.where(g.random((n, e["ret"].shape[1])) < .3, np.nan, 2.0)
        e["mark"][after + 1:] = g.integers(0, 32, (n, e["ret"].shape[1]))
        e["primary"][after + 1:] = False
        e["end_day"][:100], e["end_ret"][:100] = after + 1, -1.0
        return e
    r = lead_at(d, t)
    q = w.choice(e := spoil(t), w.measures(e, CFG), w.signal(e, CFG), t, t, CFG)
    for k in q:
        np.testing.assert_array_equal(q[k], r[0][k])
    s = lead_at(spoil(t + 6), t)
    np.testing.assert_array_equal(s[1], r[1])
    assert s[3][t] == r[3][t]
    assert lead_at(spoil(t + 5), t)[3][t] != r[3][t]                                   # the last session held does count


# ------------------------------------------------------------------------------------------------ endings, no trade, marks
def test_ending_in_the_holding_week_by_hand():
    d, _ = made_up(6, days=40, lines=300)
    t, c = BEFORE + 10, 7
    d["ret"][t + 1:t + 5, c] = [0.5, 0.01, 0.02, 0.03]                                 # t+1 is not held; last price on t+4
    d["ret"][t + 5:, c] = d["price"][t + 5:, c] = np.nan
    d["mark"][t + 5:, c] = 8
    d["end_day"][c], d["end_ret"][c], d["end_strict"][c] = t + 5, -0.55, -1.0
    f = w.forward(w.held(d), 5)
    assert f[t, c] == pytest.approx(1.01 * 1.02 * 1.03 * 0.45 - 1, abs=1e-7)
    assert f[t + 3, c] == pytest.approx(0.45 - 1)                                       # bought at the last price: the ending, then cash
    assert w.forward(w.held(d, "end_strict"), 5)[t, c] == -1.0
    r, diff, like, _ = lead_at(d, t)
    i = np.flatnonzero(r["c"] == c)
    assert len(i) == 1 and diff[i[0]] + like[i[0]] == pytest.approx(f[t, c])
    assert np.isnan(w.outcome({"full": np.array([True]), "t": np.array([t + 4]), "c": np.array([c])}, f, w.traded(d))[0])      # ended: no purchase
    # sold at the last price if that is the day of the sale
    assert f[t - 2, c] == pytest.approx(float(np.prod(1 + d["ret"][t:t + 5, c].astype(float))) - 1)


def test_endings_are_booked_on_the_session_after_the_last_price():
    d, _ = made_up(6, days=40, lines=5)
    d["price"][100:, 2] = np.nan
    d["price"][120:, 3] = np.nan
    e = pd.DataFrame({"sec": [d["sec"][2]], "last": [d["dates"][99]], "book": [d["dates"][100]], "sharadar_reason_v1": [-.3], "sharadar_strict_v1": [-1.0]}).astype({"last": "datetime64[ms]", "book": "datetime64[ms]"})
    b = w.book_endings(d, e, "sharadar_reason_v1")
    assert b["end_day"].tolist() == [-1, -1, 100, -1, -1] and b["end_ret"][2] == -.3 and b["end_strict"][2] == -1 and b["stops"] == 1
    with pytest.raises(ValueError):
        w.book_endings(d, e.assign(book=d["dates"][101]), "sharadar_reason_v1")


@pytest.mark.parametrize("how", ["no_volume", "otc", "gone"])
def test_no_purchase_without_trade(how):
    d, _ = made_up(7, days=40)
    t = BEFORE + 10
    r, diff, _, _ = lead_at(d, t)
    i = np.flatnonzero(r["low"])[0]
    c, cell = r["c"][i], r["cell"] == r["cell"][i]
    if how == "gone":
        d["price"][t + 1, c], d["ret"][t + 1, c], d["mark"][t + 1, c] = np.nan, np.nan, 8
    else:
        d["mark"][t + 1, c] = {"no_volume": 8, "otc": 16}[how]
    s, diff2, like, _ = lead_at(d, t)
    np.testing.assert_array_equal(r["low"], s["low"])                                  # the choice was made before
    assert np.isnan(diff2[i]) and np.isfinite(diff2[cell]).sum() == cell.sum() - 1
    f = w.forward(w.held(d), 5)[t, r["c"]]
    keep = cell & (r["c"] != c)
    assert like[np.flatnonzero(keep)[0]] == pytest.approx(f[keep].mean())              # it is no like share either


@pytest.mark.parametrize("bit", [2, 4, 8])
def test_marks_in_the_signal_window_or_the_day_before_give_no_signal(bit):
    d, _ = made_up(8, days=20, lines=300)
    t = BEFORE + 5
    for back in range(243, 255):
        e = copy.deepcopy(d)
        e["mark"][t - back, 3] = bit
        s = w.signal(e, CFG)[t]
        assert np.isnan(s[3]) == (246 <= back <= 251) and np.isfinite(np.delete(s, 3)).all()
        e = copy.deepcopy(d)
        e["mark"][t - back, 3] = 1 | 16                                                # a jump or a day over the counter is no reason
        assert np.isfinite(w.signal(e, CFG)[t, 3])
        e["price"][t - back, 3] = e["ret"][t - back, 3] = np.nan
        assert np.isnan(w.signal(e, CFG)[t, 3]) == (246 <= back <= 251)


def test_eligibility():
    d, _ = made_up(9, days=20, lines=12)
    t = BEFORE + 5
    d["usd"][:] = 5e6
    d["price"][t, 0] = 4.99
    d["price"][t, 1] = 5.0
    d["usd"][t - 62:, 2] = 2.9e6
    d["usd"][:, 3] = 3.0e6
    d["mark"][t, 4], d["mark"][t, 5], d["primary"][t, 6] = 8, 16, False
    d["mark"][t, 7] = 1 | 2 | 4                                                         # known later or no reason: stays in
    d["ret"][t - 62:t - 22, 8] = d["usd"][t - 62:t - 22, 8] = np.nan                    # 23 of 63 on file
    d["ret"][t - 62:t - 39, 9] = d["usd"][t - 62:t - 39, 9] = np.nan                    # 40 of 63 on file
    d["price"][t, 10] = np.nan
    assert w.measures(d, CFG)["ok"][t].tolist() == [False, True, False, True, False, False, False, True, False, True, False, True]


# ------------------------------------------------------------------------------------------------ places, cells, ties
def test_place_and_the_tenth():
    for n, k in ((20, 2), (24, 2), (25, 2), (26, 3), (30, 3), (35, 3), (36, 4), (45, 4), (46, 5)):       # 25: place 2 is 2.5 / 25 = 0.10, not below
        p, size = w.place(np.arange(n)[::-1].astype(float), np.zeros(n, int), np.zeros(n))
        assert (size == n).all() and p[-1] == 0 and w.below(p, size, 0.10).sum() == k, n
    p, _ = w.place(np.array([1., 1., 1., 0.]), np.zeros(4, int), np.array([.5, .1, .9, .7]))
    assert p.tolist() == [2, 1, 3, 0]


def test_ties_go_by_a_number_fixed_to_the_line():
    sec = np.arange(100, 20100)
    x = w.draw_of(sec, 11)
    np.testing.assert_array_equal(w.draw_of(sec[::3], 11), x[::3])
    assert len(np.unique(x)) == len(x) and abs(x.mean() - .5) < .01 and abs(np.corrcoef(sec, x)[0, 1]) < .03 and (w.draw_of(sec, 12) != x).all()


def test_ties_do_not_hang_on_the_order_of_the_columns():
    d, _ = made_up(12, days=20)
    d["ret"][:] = 0                                                                     # every signal and every swing is tied
    t = BEFORE + 5
    e = d | {k: d[k][:, ::-1] for k in ("ret", "usd", "price", "mark", "primary")} | {"sec": d["sec"][::-1]}
    x, y = (w.choice(q, w.measures(q, CFG), w.signal(q, CFG), t, t, CFG) for q in (d, e))
    a, b = set(d["sec"][x["c"][x["low"]]]), set(e["sec"][y["c"][y["low"]]])
    assert a == b and 25 <= len(a) <= 45 and np.std(sorted(a)) > 400                     # and they are spread over the lines


def test_cells_by_hand():
    d, _ = made_up(10, days=20)
    t = BEFORE + 5
    d["price"][t, ::9] = 1.0                                                            # not eligible: takes no place
    d["mark"][t - 248, 1::9] = 8                                                        # no signal: takes no place in the thirds either
    m, s = w.measures(d, CFG), w.signal(d, CFG)
    r = w.choice(d, m, s, t, t, CFG)
    c = np.array([i for i in range(360) if i % 9 > 1])
    assert r["c"].tolist() == c.tolist()

    def third(v):
        return np.minimum(((pd.Series(v).rank().to_numpy() - .5) / len(v) * 3).astype(int), 2)
    cell = third(m["money"][t, c]) * 3 + third(m["swing"][t, c])
    np.testing.assert_array_equal(r["cell"], cell)
    for k in range(9):
        i = cell == k
        q = (pd.Series(s[t, c[i]]).rank() - .5) / i.sum()
        assert (r["low"][i] == ((q < .1).to_numpy() & (i.sum() >= 20))).all() and (r["high"][i] == ((q > .9).to_numpy() & (i.sum() >= 20))).all()
    small = copy.deepcopy(CFG)
    small["cells"]["least"] = int(r["size"].max())
    assert (w.choice(d, m, s, t, t, small)["full"] == (r["size"] == r["size"].max())).all()


def test_lead_and_industry_by_brute_force():
    d, _ = made_up(11, days=20, sectors=60)
    d["sic"][::50] = -1
    t = BEFORE + 5
    r, diff, _, lead = lead_at(d, t)
    f = w.forward(w.held(d), 5)[t, r["c"]]
    want = np.array([f[i] - np.mean([f[j] for j in range(len(f)) if r["cell"][j] == r["cell"][i]]) if r["full"][i] else np.nan for i in range(len(f))])
    np.testing.assert_allclose(diff, want, atol=1e-12)
    assert lead[t] == pytest.approx(want[r["low"]].mean())
    sic, got = d["sic"][r["c"]], w.inside_industry(r, diff, d["sic"], 5)
    for i in range(len(f)):
        o = [want[j] for j in range(len(f)) if j != i and sic[j] == sic[i] and np.isfinite(want[j])]
        if sic[i] < 0 or len(o) < 5 or not np.isfinite(want[i]):
            assert np.isnan(got[i])
        else:
            assert got[i] == pytest.approx(want[i] - np.mean(o))
    assert np.isnan(got).sum() > 8 and np.isfinite(got).sum() > 200


def test_a_day_needs_five_cases():
    r = {"t": np.r_[np.zeros(4, int), np.ones(5, int)]}
    x = w.day_lead(r, np.ones(9), np.ones(9, bool), 3, CFG)
    assert np.isnan(x[0]) and x[1] == 1 and np.isnan(x[2])


def test_old_weeks_count_only_days_all_five_have():
    x = both(3)
    x["A"]["weeks"][10][BEFORE + 4] = np.nan
    x["A"]["lead"][BEFORE + 9] = np.nan
    f = w.figures(x, CFG)
    days = sum(v["b"] - v["a"] + 1 for v in x.values())
    assert f["L_"]["n"] == days - 1 and f["common_"]["n"] == days - 2 and all(v["n"] == days - 2 for v in f["weeks_"].values())
    assert f["C"] == pytest.approx(np.mean([f["weeks_"][s]["mean"] for s in (-35, -20, 10, 25)])) and f["D"] == pytest.approx((f["weeks_"][10]["mean"] + f["weeks_"][25]["mean"]) / 2)


# ------------------------------------------------------------------------------------------------ error, conditions, account
def test_error_is_the_one_of_discovery_for_one_span(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))                                # dlib asks for it when imported; nothing is read
    monkeypatch.syspath_prepend(str(HERE.parents[1] / "search/discovery"))
    dlib = pytest.importorskip("dlib")
    g = np.random.default_rng(3)
    month, x = np.repeat(np.arange(25), 20), g.normal(.001, .01, 500)
    x[g.random(500) < .1] = np.nan
    j = object.__new__(dlib.Judge)
    j.month, j.months, j.draw = month, 25, {}
    r = np.random.default_rng(11)
    for k in (1, 3):                                                                    # as in Judge.__init__
        st = r.integers(0, 25, (2000, int(np.ceil(25 / k))))
        j.draw[k] = ((st[..., None] + np.arange(k)) % 25).reshape(2000, -1)[:, :25]
    want, got = j.stat(x), w.stat([(x, month, 25)], CFG)
    assert got["mean"] == pytest.approx(want["mean"]) and got["t"] == pytest.approx(want["t"]) and got["months"] == want["months"]


def test_error_draws_inside_each_span():
    # two spans of wholly different level: months never cross, so the level gives no error
    month = np.repeat(np.arange(12), 20)
    g = np.random.default_rng(4)
    a, b = g.normal(0, .001, 240), g.normal(0, .001, 240)
    near = w.stat([(a, month, 12), (b, month, 12)], CFG)["error"]
    far = w.stat([(a + 1, month, 12), (b - 1, month, 12)], CFG)["error"]
    assert far == pytest.approx(near, rel=1e-6)
    assert np.isnan(w.stat([(a[:100], month[:100], 5)], CFG)["error"])


GOOD = {"L": 18.0, "t": 4.0, "A": 17.0, "B": 20.0, "common": 18.0, "C": 1.0, "D": 2.0, "industry": 14.0}


@pytest.mark.parametrize("change, missed", [({}, []), ({"L": 9.0}, [0]), ({"L": 9.01}, []), ({"t": 2.0}, [0]), ({"L": 7.0}, [0, 1]), ({"A": 0.0}, [2]), ({"B": 0.0}, [2]),
                                            ({"C": 9.0}, [3]), ({"C": 8.99}, []), ({"D": 9.0}, [3]), ({"D": 8.99}, []), ({"industry": 9.0}, [4]), ({"industry": np.nan}, [4]), ({"t": np.nan}, [0])])
def test_equality_is_a_miss(change, missed):
    met = [k for _, k in w.conditions(GOOD | change, CFG["gate"])]
    assert [i for i, k in enumerate(met) if not k] == missed


def test_account_by_hand():
    cfg = copy.deepcopy(CFG)
    cfg["account"]["draws"] = 3
    h, buy = np.full((12, 2), 0.01), np.ones((12, 2), bool)
    x = w.account({0: np.array([1])}, buy, h, 0, 10, cfg, 0.0, 8)
    assert x.shape == (3, 11)
    np.testing.assert_allclose(x[0], [1, 1] + [.9 + .1 * 1.01 ** k for k in (1, 2, 3, 4, 5, 5, 5, 5, 5)])
    s = 35e-4 / 10
    assert w.account({0: np.array([1])}, buy, h, 0, 10, cfg, 7.0, 8)[0, -1] == pytest.approx(.9 + .1 * (1 - s) ** 2 * 1.01 ** 5)
    # both names each day: held names are not drawn again, two a session at most, nothing on a day without trade
    y = w.account({k: np.array([0, 1]) for k in range(6)}, buy, h, 0, 11, cfg, 0.0, 8)
    v = .8 + .2 * 1.01 ** 5
    np.testing.assert_allclose(y[:, 6], v)
    np.testing.assert_allclose(y[:, 7], .8 * v + .2 * v * 1.01)
    buy[1] = False
    assert (w.account({0: np.array([0, 1])}, buy, h, 0, 10, cfg, 0.0, 8) == 1).all()
    assert w.largest_loss(np.array([1, 2, 1, 3.0])) == -.5 and w.a_year(np.r_[1.0, np.full(252, 1.1)]) == pytest.approx(.1)


def test_reports_answered_and_industry_codes():
    days = np.array(["2015-01-02", "2015-01-05", "2015-01-06"], "datetime64[D]")          # Friday, Monday, Tuesday
    t = pd.Series(pd.to_datetime(["2015-01-02 21:05", "2015-01-05 12:00", "2015-01-05 16:00", "2015-01-05 21:00", "2015-01-03 15:00"], utc=True))
    assert w.answer_day(t, days).tolist() == [1, 1, -1, 2, -1]
    assert w.two_digits(pd.Series(["2834", "100", None, "0", "6798"])).tolist() == [28, 1, -1, -1, 67]


def test_report_text_has_all_parts():
    x = both(1, lags=(252,), g=PLANT)
    say, rows, f = w.report(x, {k: np.full(v["z"] - v["a"], .0004) for k, v in x.items()}, CFG)
    text = "\n".join(say)
    for part in ("CONDITIONS", "VERDICT", "14 bp", "span A", "signals of 2011", "old week 45", "old week 57", "highest tenth", "swing 3", "ten best days", "spike", "strict", "without the industry rule", "report results", "signal week held", "ex-dividend", "20 February", "account of 10 places"):
        assert part in text, part
    assert len(rows) >= 10 and isinstance(f["goes_on"], bool)
    json.dumps(f, default=float)


# ------------------------------------------------------------------------------------------------ guards
def test_guards_refuse(tmp_path):
    plan, settings, folder = tmp_path / "plan.md", tmp_path / "s.yaml", tmp_path / "out"
    plan.write_text("the plan")
    settings.write_text("a: 1")
    folder.mkdir()
    word = hashlib.sha256(b"the plan").hexdigest()

    def go(command, word=word):
        w.guard(command, folder, plan, settings, word)
    for bad in ("", "yes", hashlib.sha256(b"another").hexdigest()):
        for command in ("step0", "look"):
            with pytest.raises(SystemExit, match="HEAD_WORD"):
                go(command, bad)
    go("step0")
    with pytest.raises(SystemExit, match="not been made"):
        go("look")
    first = {"passed": False, "plan": word, "settings": w.sha(settings), "program": w.sha(Path(w.__file__).resolve())}
    (folder / "step0.json").write_text(json.dumps(first))
    with pytest.raises(SystemExit, match="made once"):
        go("step0")
    with pytest.raises(SystemExit, match="missed"):
        go("look")
    (folder / "step0.json").write_text(json.dumps(first | {"passed": True}))
    go("look")
    (folder / "step0.json").write_text(json.dumps(first | {"passed": True, "plan": "x"}))
    with pytest.raises(SystemExit, match="not those"):
        go("look")
    (folder / "step0.json").write_text(json.dumps(first | {"passed": True, "program": "x"}))
    with pytest.raises(SystemExit, match="program is not that"):
        go("look")
    (folder / "step0.json").write_text(json.dumps(first | {"passed": True}))
    (folder / "look.json").write_text("{}")
    with pytest.raises(SystemExit, match="made once"):
        go("look")


@pytest.mark.parametrize("command", ["step0", "look"])
def test_program_stops_without_the_word(command, monkeypatch, tmp_path):
    monkeypatch.delenv("HEAD_WORD", raising=False)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setattr(w, "load", lambda *a: pytest.fail("data were loaded"))
    with pytest.raises(SystemExit, match="REFUSED"):
        {"step0": w.run_step0, "look": w.run_look}[command]()
    assert not list(tmp_path.iterdir())


def test_a_run_from_end_to_end_on_made_up_data(monkeypatch, tmp_path):
    """Step 0, then the look, with the files they leave; a second start of either is refused."""
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setenv("HEAD_WORD", w.sha(w.PLAN))
    monkeypatch.setattr(w, "NOTES", tmp_path)
    monkeypatch.setattr(w, "HERE", tmp_path)
    data = {"step0": made_up(20, lags=(252,), g=2 * PLANT), "A": made_up(21), "B": made_up(22, days=125)}
    monkeypatch.setattr(w, "CFG", CFG | {"spans": {k: v[1] for k, v in data.items()}})
    monkeypatch.setattr(w, "load", lambda k: data[k][0])
    monkeypatch.setattr(w, "market", lambda a, b: pd.Series(0.0004, index=pd.DatetimeIndex(DAYS)))
    w.run_step0()
    text = (tmp_path / "masters-r08_look.txt").read_text()
    assert text.startswith("Step 0. L ") and text.strip().endswith("pass") and text.count("\n") == 1
    w.run_look()
    assert "VERDICT: dropped" in (tmp_path / "masters-r08_look.txt").read_text() and text in (tmp_path / "masters-r08_look.txt").read_text()
    out = w.result_folder()
    assert {p.name for p in out.iterdir()} == {"step0.json", "look.json", "lead_by_day.parquet"}
    x = pd.read_parquet(out / "lead_by_day.parquet")
    np.testing.assert_allclose(x.chosen - x.like, x.lead, atol=1e-12)
    assert "dropped" in (tmp_path / "trials.csv").read_text()
    for f in (w.run_step0, w.run_look):
        with pytest.raises(SystemExit, match="made once"):
            f()
