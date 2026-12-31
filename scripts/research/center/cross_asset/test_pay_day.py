# ruff: noqa: E501
"""Tests of pay_day.py on made-up shares; no price of the store is read."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("pay_day", Path(__file__).with_name("pay_day.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

SES = pd.bdate_range("2019-01-02", "2021-12-31").drop(pd.to_datetime(["2020-07-03", "2021-07-05"]))
N = 60
EMPTY = pd.DataFrame({"sec": [], "book": pd.to_datetime([]), "value": []})


def world(push=0.0, drift=0.0, noise=0.0, seed=1):
    """60 shares, a dividend each quarter; shares 0 to 29 yield 2%, the others 0.5%; pay days spread over the quarter."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.01, len(SES))[:, None] + rng.normal(0, noise, (len(SES), N)) if noise else np.zeros((len(SES), N))
    a = []
    for s in range(N):
        for q in range(0, 12):
            e = 5 + q * 63 + s % 30
            if e + 12 < len(SES):
                a.append((s, SES[e], SES[e + 12], 2.0 if s < 30 else 0.5, False))
                r[e + 12, s] += push
                for k in range(-12, 13):
                    if 0 <= e + 12 + k < len(SES):
                        r[e + 12 + k, s] += drift
    a = pd.DataFrame(a, columns=["sec", "ex", "pay", "rate", "special"])
    p = pd.DataFrame({"date": np.repeat(SES, N), "sec": np.tile(np.arange(N), len(SES)), "ret": r.ravel(), "price": 100.0, "usd": 2e7, "mark": 0, "primary": True})
    return p, a


def go(p, a, ends=EMPTY):
    g = m.grid(p)
    b, n = m.dividends(g, a)
    return g, m.cases(g, b, ends, n), n


def test_push_is_found_on_the_day_and_only_there():
    _, c, n = go(*world(push=0.005))
    assert len(c) > 200 and n["other four fifths"] > 0
    assert set(c.sec) <= set(range(30))
    assert np.allclose(c.lead, 0.005) and np.allclose(c["after1"].dropna(), 0) and np.allclose(c["b10"].dropna(), 0)
    assert np.allclose(c.cost, max(7, 1 + 50 * np.sqrt(2500 / 2e7 * 100)) / 1e4)


def test_signal_ends_two_sessions_before():
    p, a = world()
    g = m.grid(p)
    d = 300
    q = p.copy()
    q.loc[q.date >= SES[d - 1], ["price", "usd"]] = [1.0, 1.0]
    h = m.grid(q)
    assert (g["ok"][d] == h["ok"][d]).all() and np.allclose(g["adv"][d], h["adv"][d]) and np.allclose(g["p2"][d], h["p2"][d])


def test_drift_around_does_not_pass_rule_3():
    p, a = world(drift=0.004, noise=0.001)
    _, c, _ = go(p, a)
    f, rules = m.judge(c)
    assert c.lead.mean() > 0.001 and not rules["3 half of the lead better than ten sessions earlier and later"]
    p, a = world(push=0.006, noise=0.001)
    _, c, _ = go(p, a)
    _, rules = m.judge(c)
    assert all(rules.values()) and m.words(*m.judge(c)).startswith("PASS")


def test_special_dividends_fall_out():
    p, a = world(push=0.005)
    s = a[a.sec == 3].assign(special=True, rate=1.0)
    _, c, n = go(p, pd.concat([a, s]))
    assert 3 not in set(c.sec) and n["falls out: special dividend on the same day"] > 0


def test_a_special_alone_is_no_case_but_a_like_share_that_pays_it_is_out():
    p, a = world()
    g = m.grid(p)
    base, _ = m.dividends(g, a)
    cut = m.cuts(g, base)
    d = next(i for i in range(200, 260) if m.like(g, base, cut)[i, 3])
    extra = pd.DataFrame({"sec": [3], "ex": [SES[d - 6]], "pay": [SES[d]], "rate": [1.0], "special": [True]})
    b, n = m.dividends(g, pd.concat([a, extra]))
    assert not m.like(g, b, m.cuts(g, b))[d, 3]
    c = m.cases(g, b, EMPTY, n)
    assert not ((c.sec == 3) & (c.d == d)).any()


def test_ended_share_is_booked_by_its_reason():
    p, a = world()
    pay = a[(a.sec == 4) & (a.pay > "2020-03-01")].pay.iloc[0]
    p = p[~((p.sec == 4) & (p.date >= pay))]
    a = a[~((a.sec == 4) & (a.ex >= pay))]
    ends = pd.DataFrame({"sec": [4], "book": [pay], "value": [-0.55]})
    _, c, n = go(p, a, ends)
    x = c[(c.sec == 4) & (c.day == pay)]
    assert len(x) == 1 and np.isclose(x.ret.iloc[0], -0.55) and n["ended on the pay day, booked by its reason"] == 1
    _, c, n = go(p, a)
    assert not ((c.sec == 4) & (c.day == pay)).any() and n["falls out: no price on the pay day"] >= 1


def test_holiday_and_weekend_move_the_pay_day_to_the_next_session():
    p, a = world()
    g = m.grid(p)
    x = pd.DataFrame({"sec": [1, 2], "ex": pd.to_datetime(["2020-06-15", "2020-06-15"]), "pay": pd.to_datetime(["2020-07-03", "2020-07-11"]), "rate": 2.0, "special": False})
    b, _ = m.dividends(g, x)
    assert list(g["ses"][b.sort_values("sec").d]) == [pd.Timestamp("2020-07-06"), pd.Timestamp("2020-07-13")]


def test_like_shares_neither_pay_nearby_nor_go_ex_and_are_in_the_top_fifth():
    p, a = world()
    g = m.grid(p)
    b, _ = m.dividends(g, a)
    lk = m.like(g, b, m.cuts(g, b))
    for r in b.itertuples():
        assert not lk[r.e, r.j]
        assert not lk[max(0, r.d - 3):r.d + 4, r.j].any()
    assert not lk[:, 30:].any() and lk[200:].any()


def test_pay_days_after_the_last_session_are_dates_only():
    p, a = world()
    g = m.grid(p)
    x = pd.DataFrame({"sec": [1], "ex": [SES[-8]], "pay": [pd.Timestamp("2022-01-04")], "rate": 2.0, "special": False})
    b, n = m.dividends(g, x)
    assert b.d.iloc[0] == len(SES) + 1
    assert len(m.cases(g, pd.concat([m.dividends(g, a)[0], b]), EMPTY, n)) > 0


def test_nothing_after_the_last_day_is_kept():
    p, _ = world()
    late = p[p.date == SES[-1]].assign(date=pd.Timestamp("2022-01-03"))
    assert m.grid(pd.concat([p, late]))["ses"][-1] == pd.Timestamp("2021-12-31")


def test_second_line_poor_or_untraded_shares_fall_out():
    for col, val in (("primary", False), ("usd", 1e6), ("price", 4.0), ("mark", 8)):
        p, a = world()
        p.loc[p.sec == 5, col] = val
        _, c, _ = go(p, a)
        assert 5 not in set(c.sec) and len(c) > 100


def test_errors_by_hand():
    x, d = np.array([1.0, 3.0, 5.0]), np.array([1, 1, 2])
    assert np.isclose(m.cases_equal(x, d)[0], 3) and np.isclose(m.cases_equal(x, d)[1], np.sqrt(4 + 4) / 3)
    assert np.isclose(m.days_equal(x, d)[0], 3.5) and np.isclose(m.days_equal(x, d)[1], np.std([2, 5], ddof=1) / np.sqrt(2))


def made(net, days=400, start="2020-05-04"):
    n = len(net)
    day = pd.bdate_range(start, periods=days)[np.arange(n) % days]
    return pd.DataFrame({"day": day, "lead": np.asarray(net) + 0.0008, "cost": 0.0008, "b-10": 0.0, "b10": 0.0, "ret": np.asarray(net) + 0.0008})


def test_rules_fail_one_by_one():
    rng = np.random.default_rng(3)
    good = 0.003 + rng.normal(0, 0.001, 800)
    assert all(m.judge(made(good))[1].values())
    few = np.where(np.arange(800) % 400 < 9, 0.2, 0.0011) + rng.normal(0, 1e-4, 800)
    f, r = m.judge(made(few))
    assert [k[0] for k, v in r.items() if not v] == ["5"] and m.words(f, r).startswith("BETWEEN")
    c = made(good)
    c.loc[c.day.dt.year == 2021, "lead"] -= 0.004
    assert not m.judge(c)[1]["4 above zero in 2021, both ways"]
    c = made(good, start="2020-02-17")
    c["lead"] = np.where(c.day <= "2020-04-30", 0.03, 0.0008) + rng.normal(0, 1e-3, 800)
    r = m.judge(c)[1]
    assert not r["6 rule 1 without 15 February to 30 April 2020"]
    assert not m.judge(made(good - 0.0025))[1]["2 at least 10 bp after cost, cases equal"]


def test_words():
    rng = np.random.default_rng(4)
    assert m.words(*m.judge(made(rng.normal(-0.001, 0.001, 800)))).startswith("MISS")
    f = {"all": {"cases": (0.0012, 0.0011), "days": (0.0012, 0.0001)}, "best": 0.4}
    assert m.words(f, {"1 a": False}).startswith("NOT TOLD APART")


def test_account_and_largest_loss():
    ses = pd.bdate_range("2021-01-04", periods=4)
    c = pd.DataFrame({"day": [ses[1], ses[1], ses[2]], "ret": [0.10, -0.02, -0.10], "cost": 0.001})
    r, v = m.account(c, 1, ses)
    assert np.isclose(r.iloc[1], 0.0078) and np.isclose(r.iloc[2], -0.0101) and np.isclose(m.largest_loss(v), 0.0101)
    assert np.isclose(m.account(c, 2, ses)[0].iloc[2], -0.0102)


def test_no_run_without_a_released_commit():
    with pytest.raises(SystemExit):
        m.frozen("HEAD")


def test_cut_comes_from_the_quarter_before():
    p, a = world()
    a = a.assign(rate=np.where(a.sec < 30, 2.0, 0.5) * (1 + pd.PeriodIndex(a.ex, freq="Q").astype("int64") % 5 / 10 + a.sec / 1000))
    g = m.grid(p)
    b, _ = m.dividends(g, a)
    cut = m.cuts(g, b)
    for q in (pd.Period("2020Q2"), pd.Period("2021Q1")):
        z = b[pd.PeriodIndex(SES[b.e], freq="Q") == q - 1]
        z = z[g["ok"][z.e, z.j]]
        assert np.isclose(cut[q], (z.rate / 100).quantile(0.8))
        now = b[pd.PeriodIndex(SES[b.e], freq="Q") == q]
        assert not np.isclose(cut[q], (now.rate / 100).quantile(0.8))


def test_highest_yield_comes_first_and_ten_are_the_rule():
    p, a = world()
    a = a[a.sec >= 13]
    x = pd.DataFrame({"sec": range(12), "ex": SES[300], "pay": SES[310], "rate": [2.0 + s / 10 for s in range(12)], "special": False})
    _, c, _ = go(p, pd.concat([a, x]))
    c = c[c.day == SES[310]].sort_values("rank")
    assert list(c.sec[c.sec < 12])[:12] == list(range(11, -1, -1)) and list(c["rank"]) == list(range(1, len(c) + 1))


def test_windows_stand_on_their_side_and_are_cleared():
    p, a = world()
    one = a[(a.sec == 7) & (a.pay > "2020-06-01")].iloc[0]
    d = SES.get_loc(one.pay)
    p.loc[(p.sec == 7) & (p.date == SES[d + 10]), "ret"] = 0.05
    p.loc[(p.sec == 7) & (p.date == SES[d - 10]), "ret"] = -0.03
    _, c, _ = go(p, a)
    x = c[(c.sec == 7) & (c.d == d)].iloc[0]
    assert np.isclose(x["b10"], 0.05) and np.isclose(x["b-10"], -0.03) and np.isclose(x["lead"], 0)
    for extra in ({"ex": SES[d + 2], "pay": SES[d + 12]}, {"ex": SES[d + 11], "pay": SES[d + 21]}):     # pays or goes ex beside the later window
        _, c, _ = go(p, pd.concat([a, pd.DataFrame([{"sec": 7, "rate": 2.0, "special": False, **extra}])]))
        x = c[(c.sec == 7) & (c.d == d)].iloc[0]
        assert np.isnan(x["b10"]) and np.isclose(x["b-10"], -0.03)


def test_rule_1_and_3_need_both_ways_and_both_windows():
    rng = np.random.default_rng(5)
    c = made(0.003 + rng.normal(0, 0.001, 800))
    big = pd.concat([c, pd.DataFrame({"day": c.day.iloc[0], "lead": -0.02, "cost": 0.0008, "b-10": 0.0, "b10": 0.0, "ret": 0.05}, index=range(3000))])
    f, r = m.judge(big)
    assert f["all"]["cases"][0] / f["all"]["cases"][1] < 1.645 < f["all"]["days"][0] / f["all"]["days"][1]
    assert not r["1 lead after cost, t at least 1.645, both ways"]
    for k in ("b-10", "b10"):
        assert not m.judge(c.assign(**{k: 0.003}))[1]["3 half of the lead better than ten sessions earlier and later"]


def test_two_amounts_of_a_day_are_added_and_few_like_shares_stop():
    p, a = world()
    _, c, _ = go(p, pd.concat([a, a[a.sec == 5].assign(rate=1.0)]))
    assert np.allclose(c.y[c.sec == 5], 0.03)
    p, a = world()
    a = a[(a.sec < 9) | (a.sec >= 30)]
    _, c, n = go(p, a)
    assert (c.n_like >= 10).all() and n["falls out: fewer than ten like shares"] > 0


def test_unknown_pay_day_is_no_like_share():
    p, a = world()
    a.loc[a.sec == 9, "pay"] = pd.NaT
    g = m.grid(p)
    b, _ = m.dividends(g, a)
    assert not m.like(g, b, m.cuts(g, b))[:, 9].any()


def test_amounts_are_held_against_the_second_vendor():
    d = lambda *x: pd.to_datetime(list(x))  # noqa: E731
    a = pd.DataFrame({"sec": [1, 1, 2, 3, 4, 4], "ex": d("2020-03-02", "2020-03-02", "2020-03-02", "2020-03-02", "2020-03-02", "2020-03-02"), "pay": d(*["2020-03-20"] * 6), "rate": [0.27, 1.05, 0.80, 0.5, 0.3, 0.2], "special": False})
    div = pd.DataFrame({"sec": [1, 2, 4], "date": d("2020-03-02", "2020-03-03", "2020-03-02"), "value": [0.27, 0.20, 0.5]})
    split = pd.DataFrame({"sec": [2, 2], "date": d("2021-01-05", "2019-01-05"), "value": [4.0, 7.0]})
    assert list(m.confirmed(a, div, split)) == [2, 1, 2, 0, 2, 2]


def test_exception_for_an_even_gain_only_if_the_head_set_it(monkeypatch):
    f = {"all": {"cases": (0.002, 0.0008), "days": (0.002, 0.0009)}, "best": 0.7}
    r = {"1 a": True, "5 b": False}
    monkeypatch.setitem(m.CFG, "even_gain_exception", False)
    assert m.words(f, r, 0.9).startswith("BETWEEN")
    monkeypatch.setitem(m.CFG, "even_gain_exception", True)
    assert m.words(f, r, 0.9).startswith("PASS BY THE EXCEPTION") and m.words(f, r, 0.6).startswith("BETWEEN")
    assert m.words(f, {"1 a": True, "2 c": False, "5 b": False}, 0.9).startswith("BETWEEN")
    f["all"]["days"] = (0.002, 0.002)
    assert m.words(f, {"1 a": False}, 0.9).startswith("NOT TOLD APART")


def test_even_share_knows_a_few_lucky_days():
    rng = np.random.default_rng(6)
    c = made(0.001 + rng.normal(0, 0.004, 800))
    assert m.judge(c)[0]["best"] <= m.even_share(c)
    few = made(np.where(np.arange(800) % 400 < 9, 0.3, 0.0005) + rng.normal(0, 1e-4, 800))
    assert np.isfinite(m.even_share(few)) and m.even_share(made(np.full(800, -0.001))) != m.even_share(few)


def test_ex_day_limits_and_yield_limit():
    p, a = world()
    x = a[(a.sec == 6) & (a.pay > "2020-06-01")].iloc[0]
    d = SES.get_loc(x.pay)
    row = {"sec": 6, "rate": 2.0, "special": False}
    _, c, _ = go(p, pd.concat([a, pd.DataFrame([{**row, "ex": SES[d], "pay": SES[d + 30]}])]))           # next ex-day on the pay day
    assert not ((c.sec == 6) & (c.d == d)).any()
    _, c, n = go(p, pd.concat([a, pd.DataFrame([{**row, "ex": SES[d + 30], "pay": SES[d + 25]}])]))      # ex-day after the pay day
    assert not ((c.sec == 6) & (c.d == d + 25)).any() and n["falls out: ex-day not before the pay day"] == 1
    _, c, n = go(p, pd.concat([a, pd.DataFrame([{**row, "rate": 11.0, "ex": SES[d + 20], "pay": SES[d + 30]}])]))
    assert not ((c.sec == 6) & (c.d == d + 30)).any() and n["falls out: yield above ten per cent"] == 1


def test_a_special_does_not_decide_what_is_like():
    p, a = world()
    g = m.grid(p)
    b, _ = m.dividends(g, pd.concat([a, pd.DataFrame([{"sec": 40, "ex": SES[300], "pay": SES[340], "rate": 5.0, "special": True}])]))
    assert not m.like(g, b, m.cuts(g, b))[:, 40].any()
