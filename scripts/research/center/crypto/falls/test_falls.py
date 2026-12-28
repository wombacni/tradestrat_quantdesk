# ruff: noqa: E501
"""Tests of the program of `cr_fall_goes_on`, on made-up markets only: ``python -m pytest -q test_falls.py`` (about two minutes).

How often step 1 passes and the read says SHOWN over hundreds of worlds: ``python world.py shares 200 ...``; the test here takes a few worlds only.
"""

from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QUANTDESK_STORE", "/nonexistent")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import report  # noqa: E402
import world  # noqa: E402
from book import Book, PricesDiffer  # noqa: E402
from cases import SETTINGS, Cases, Market, base_of  # noqa: E402

K0, N5 = 80, 100 * 288                                                           # the day of the fall, and a hundred days of 5-minute bars
FILL = 288 * K0 + 11                                                             # the bar that ends at 01:00 on the day of the decision
DAY = "2021-03-22"
T0 = pd.Timestamp(DAY) - pd.Timedelta(days=K0)


def calm() -> tuple[dict, dict]:
    """Twelve coins that move a little until day 70 and stand still afterwards; the fallen coin loses 25% within the last hours before the decision."""
    names = ["BTCUSDT", "ETHUSDT", "FALLUSDT", "AUSDT", "BBUSDT", "CUSDT", "DUSDT", "EUSDT", "FARUSDT", "GOUSDT", "HIUSDT", "JOUSDT"]
    day = np.arange(N5) // 288
    c = {s: 100 * (1 + (0.01 + 0.0001 * i) * np.where(day < 70, day % 2, 0)) for i, s in enumerate(names)}
    c["FALLUSDT"][288 * K0 - 60 :] = 75
    v = {s: 1e7 + 1e4 * i if 2 < i < 8 else 1e8 if i > 7 else 1e7 for i, s in enumerate(names)}
    return c, v


FIVE = ["AUSDT", "BBUSDT", "CUSDT", "DUSDT", "EUSDT"]


def go(c: dict, v: dict, stress: bool = False, **kw):
    M = world.from_bars(T0, c, usd_day=v, **kw)
    C = Cases(M)
    return M, C, Book(M, C, stress=stress).run(DAY, "2021-04-05")


def pick(R, setting=(1, 0.2, 2)):
    return R.cases[R.cases.setting == SETTINGS.index(setting)].iloc[0]


# ------------------------------------------------------------------ the case and the five

def test_the_case_and_its_five():
    M, C, R = go(*calm())
    assert {k: int(x.sum()) for k, x in C.hit.items()} == {(1, 0.2): 1, (1, 0.3): 0, (2, 0.2): 1, (2, 0.3): 0, (3, 0.2): 1, (3, 0.3): 0}
    assert C.fall[1][K0, 2] == pytest.approx(-0.25)
    for n in (1, 2, 3):
        assert sorted(M.symbols[j] for j in C.matched(K0, 2, n, 4)[0]) == FIVE
    assert len(R.cases) == 9 and set(R.cases.coin) == {"FALLUSDT"} and set(R.cases.day) == {pd.Timestamp(DAY)}


def test_quiet_days_count_cases_and_not_deep_days():
    deep = np.zeros((20, 1), bool)
    deep[[2, 4, 7, 8, 9, 13, 14]] = True
    assert np.flatnonzero(Cases._first(deep)[:, 0]).tolist() == [2, 8, 14]       # 7 lies five days after 2; 8 is new though 7 was deep


def test_a_fallen_coin_and_an_open_case_are_no_match():
    c, v = calm()
    c["AUSDT"][288 * (K0 - 2) :] = 88                                            # 12% down over two and three days
    M, C, _ = go(c, v)
    assert "AUSDT" not in [M.symbols[j] for j in C.matched(K0, 2, 1, 2)[0]]
    c, v = calm()
    c["AUSDT"][288 * (K0 - 6) + 5 :] = 70                                        # a case six days and five days ago, quiet since
    M, C, _ = go(c, v)
    assert C.any[K0 - 5, 3] and C.any[K0 - 5].sum() == 1
    assert [C.matched(K0, 2, 1, h)[1] for h in (4, 5, 6)] == [9, 8, 8]           # held five days or more it is still open at 00:00


def test_who_counts():
    c, v = calm()
    c["AUSDT"][288 * K0 - 36 : 288 * K0 - 24] = np.nan                           # no trade in one of the last six hours
    c["BBUSDT"][288 * (K0 - 1) - 12 : 288 * (K0 - 1)] = np.nan                   # none in the hour that ends where the one-day fall begins
    c["CUSDT"][: 288 * (K0 - 59)] = np.nan                                       # 59 days
    v["DUSDT"] = 9e5
    M, C, _ = go(c, v)
    i = {s: j for j, s in enumerate(M.symbols)}
    assert [bool(C.who[1][K0, i[s]]) for s in ("AUSDT", "BBUSDT", "CUSDT", "DUSDT", "EUSDT")] == [False, False, False, False, True]
    assert C.who[2][K0, i["BBUSDT"]]
    c["BTCUSDT"][288 * K0 - 36 : 288 * K0 - 24] = np.nan
    M, C, _ = go(c, v)
    assert C.who[1][K0, i["AUSDT"]]                                              # Bitcoin did not trade either: no hour


def test_caps():
    """Eight coins fall on one day: three are taken, the largest first; the next days fill up to six."""
    rng = np.random.default_rng(0)
    day = np.arange(N5) // 288
    names = ["BTCUSDT", "ETHUSDT"] + [f"X{i:02d}USDT" for i in range(30)]
    c = {s: 100 * (1 + 0.01 * rng.random() * (day % 2) * (day < 70) + 0.003 * (day % 3) * (day < 70)) for s in names}
    v = {s: 2e7 for s in names}
    for i in range(8):
        c[f"X{i:02d}USDT"] = np.where(np.arange(N5) >= 288 * (K0 + (i >= 5) + (i >= 7)) - 30, 0.75, 1.0) * c[f"X{i:02d}USDT"]
        v[f"X{i:02d}USDT"] = 1e7 + 1e6 * i
    _, _, R = go(c, v)
    t = R.cases[R.cases.setting == SETTINGS.index((1, 0.2, 6))]
    assert t[t.k == K0].coin.tolist() == ["X04USDT", "X03USDT", "X02USDT"] and t[t.k == K0 + 1].coin.tolist() == ["X06USDT", "X05USDT"] and t[t.k == K0 + 2].coin.tolist() == ["X07USDT"]
    assert R.skipped[R.skipped.setting == SETTINGS.index((1, 0.2, 6))].why.unique().tolist() == ["more than three new cases that day"]


# ------------------------------------------------------------------ one case by hand

def test_one_case_by_hand():
    """Entry at 75, 70 at 08:00, 60 after two days, 66 after four, 81 after six; the five: +1, +2, +3, +4, +5% from the second day on. 5 bp, half-spread 2 bp."""
    c, v = calm()
    f = c["FALLUSDT"]
    f[FILL + 1 :] = 70
    f[288 * (K0 + 1) : 288 * (K0 + 2) + 12] = 60
    f[288 * (K0 + 2) + 12 : 288 * (K0 + 4) + 12] = 66
    f[288 * (K0 + 4) + 12 :] = 81
    for i, s in enumerate(FIVE):
        c[s][288 * (K0 + 1) + 100 :] = 101 + i
    pay = {"FALLUSDT": {24 * K0: 0.05, 24 * K0 + 7: -0.002}, "AUSDT": {24 * K0 + 7: 0.001}}             # the first stamp is that of the fill itself: not paid
    _, _, R = go(c, v, hs=2e-4, funding=pay)
    # Account 100,000: a setting has 5,555.56, a case 555.56 short and 111.11 in each of the five. The coin is a case in nine settings: 5,000 dollars sold, 1,000 bought
    # of each matched coin. Impact of the entry: 1% x 5,000 / 72,000 = 6.9444 bp and 1% x 1,000 / 72,000 = 1.3889 bp.
    one = 5555.5556
    got = {x: one * y for x, y in (("short", R.money(legs=(0,), costs=False, funding=False)), ("long", R.money(legs=(1,), costs=False, funding=False)), ("net", R.money()))}
    s = SETTINGS.index((1, 0.2, 2))
    assert got["short"][:, s].sum() == pytest.approx(111.11, abs=0.005)                                 # 555.56 x (1 - 60 / 75)
    assert got["short"][0, s] == pytest.approx(111.11, abs=0.005) and got["short"][1, s] == pytest.approx(0, abs=0.005)
    assert got["long"][:, s].sum() == pytest.approx(16.67, abs=0.005) and got["long"][0, s] == pytest.approx(0, abs=0.005)      # 111.11 x (1 + 2 + 3 + 4 + 5)%
    # funding at 08:00: the short pays 555.56 x 0.2% x 70 / 75 = 1.0370; the first of the five pays 111.11 x 0.1% = 0.1111
    # costs of the entry: 555.56 x (5 + 2 + 6.9444) bp = 0.7747; five x 111.11 x (5 + 2 + 1.3889) bp = 0.4660
    # exit after two days, three settings together: 555.56 x 60 / 75 = 444.44 each, impact 1% x 1,333.33 / 72,000 = 1.8519 bp: 444.44 x 8.8519 bp = 0.3934
    #   the five: 112.22 + 113.33 + 114.44 + 115.56 + 116.67 = 572.22 x 7 bp = 0.4006, and impact 1% x 3 x (112.22^2 + ... + 116.67^2) / 72,000 = 0.0273
    assert got["net"][:, s].sum() == pytest.approx(111.1111 + 16.6667 - 1.0370 - 0.1111 - 0.7747 - 0.4660 - 0.3934 - 0.4006 - 0.0273, abs=0.005)
    assert got["net"][0, s] == pytest.approx(111.1111 - 1.0370 - 0.1111 - 0.7747 - 0.4660, abs=0.005)
    assert got["short"][:, SETTINGS.index((3, 0.2, 4))].sum() == pytest.approx(66.67, abs=0.005)        # 555.56 x (1 - 66 / 75)
    assert got["short"][:, SETTINGS.index((2, 0.2, 6))].sum() == pytest.approx(-44.44, abs=0.005)       # 555.56 x (1 - 81 / 75)
    assert R.by_case()[0] * 555.5556 == pytest.approx(got["net"][:, R.setting[0]].sum(), abs=1e-4)
    assert not np.any(R.money()[:, SETTINGS.index((1, 0.3, 2))])
    # ten times smaller account: a tenth of the impact; 10 bp and twice the spread on the same notionals
    d = R.cost(10, 2) - R.cost(5, 1)
    assert np.allclose(d, R.F.money * (5e-4 + 2e-4)) and np.allclose((R.cost(usd=100000) - R.cost(usd=0)) / 10, R.cost(usd=10000) - R.cost(usd=0))


def test_the_book_is_used_where_there_is_one():
    _, _, R = go(*calm(), book=lambda i, j, side: 72000.0 if side < 0 else np.nan)
    f = R.F[(R.F.i == 2) & (R.F.j == FILL)]
    assert R.cost(0, 0)[f.index[0]] == pytest.approx(0.1 * 0.01 * 5000 / 144000)


# ------------------------------------------------------------------ stop, forced closing, stress, ends

def up(level: float, high: float, after: float, opened: float | None = None, bar: int = 500):
    c, v = calm()
    f = c["FALLUSDT"]
    f[FILL + bar] = level
    f[FILL + bar + 1 :] = after
    h, o = f.copy(), np.r_[f[0], f[:-1]]
    h = np.maximum(h, o)
    h[FILL + bar] = high
    if opened is not None:
        o[FILL + bar] = opened
    c["AUSDT"][FILL + bar + 1 :] = 90
    return go(c, v, high5={"FALLUSDT": h}, open5={"FALLUSDT": o})


def test_stop_pays_the_higher_of_the_high_and_the_next_close():
    _, _, R = up(88, 90.0, 85)                                                   # 90 = exactly 20% above 75
    x = pick(R)
    assert x.why == "stop" and x.paid == pytest.approx(0.20) and not x.above and not x.forced
    _, _, R = up(88, 90.0, 99)
    assert pick(R).paid == pytest.approx(0.32)
    _, _, R = up(88, 89.99, 85)
    assert pick(R).why == "time"
    _, _, R = up(88, 97.5, 85)                                                   # jumps over the stop inside the bar
    x = pick(R)
    assert x.paid == pytest.approx(0.30) and R.cases.why.eq("stop").all()
    f = R.F[(R.F.case == x.name) & (R.F.leg == 1) & (R.F.side == -1)]
    assert (f.j == FILL + 501).all()                                             # the five are sold at the next bar's close
    a = f[f.i == 3].iloc[0]
    assert a.money == pytest.approx(0.02 * 0.9)


def test_opening_above_the_stop():
    _, _, R = up(96, 99, 95, opened=93)
    x = pick(R)
    assert x.why == "stop" and x.above and x.paid == pytest.approx(0.32)


def test_forced_closing():
    _, _, R = up(105, 108.75, 100)                                               # 45% above entry
    x = pick(R)
    assert x.forced and x.paid == pytest.approx(0.45)
    s = SETTINGS.index((1, 0.2, 2))
    assert R.money(legs=(0,), costs=False)[:, s].sum() == pytest.approx(-0.05)   # half of the 10%
    exits = R.F[(R.F.case == x.name) & (R.F.leg == 0) & (R.F.side == 1)]
    assert R.cost()[exits.index].sum() == 0 and R.cost()[R.F[(R.F.case == x.name) & (R.F.leg == 1)].index].min() > 0
    _, _, R = up(105, 400, 380)
    assert R.money(legs=(0,), costs=False)[:, s].sum() == pytest.approx(-0.05)


def test_a_stop_inside_a_hole_of_the_5_minute_bars():
    c, v = calm()
    M = world.from_bars(T0, c, usd_day=v)
    r = 24 * K0 + 30
    M.high[r, 2] = 91
    assert pick(Book(M, Cases(M)).run(DAY, DAY, "2021-04-05")).why == "time"     # all twelve bars are there and do not show it: the bars count
    s, o, h, x = M.windows[2][0]
    for a in (o, h, x):
        a[12 * r + 3 : 12 * r + 5] = np.nan
    y = pick(Book(M, Cases(M)).run(DAY, DAY, "2021-04-05"))
    assert y.why == "stop" and y.paid == pytest.approx(91 / 75 - 1)


def test_the_run_stops_when_the_tables_differ_at_a_fill():
    M = world.from_bars(T0, *calm()[:1])
    M.windows[2][0][3][FILL] *= 1.002
    with pytest.raises(PricesDiffer):
        Book(M, Cases(M)).run(DAY, DAY, "2021-04-05")


def test_stress_line():
    """The whole market loses 20% within half an hour; the fallen coin 40%. Main form: held to its time. Stress line: the short is bought back at the price before."""
    c, v = calm()
    a = FILL + 1 + 12 * 42 + 5                                                   # inside an hour: the close before it lies 5 bars back, the one after it 6 bars on
    for s in c:
        c[s] = c[s] * np.where(np.arange(N5) >= a, 0.6 if s == "FALLUSDT" else 0.8, 1.0)
    c["FALLUSDT"][FILL + 400 :] *= 0.9
    _, _, R = go(c, v)
    _, _, S = go(c, v, stress=True)
    assert pick(R).why == "time" and pick(R).paid == pytest.approx(0.54 - 1)
    x = pick(S, (1, 0.2, 4))
    assert x.why == "stress" and x.paid == pytest.approx(-0.10)
    f = S.F[(S.F.case == x.name) & (S.F.j > FILL)]
    assert f[f.leg == 0].j.tolist() == [FILL + 12 * 42] and (f[f.leg == 1].j == FILL + 12 * 43).all() and np.allclose(f[f.leg == 1].money, 0.02 * 0.8)


def test_stress_reads_full_hours_and_goes_before_a_stop_within_the_hour():
    c, v = calm()
    a = FILL + 1 + 12 * 30
    for s in c:                                                                  # 10% in the second half of one hour, 10% in the first of the next: 19% in sixty minutes, no hour below -15%
        c[s] = c[s] * np.where(np.arange(N5) >= a + 8, 0.9, 1.0) * np.where(np.arange(N5) >= a + 14, 0.9, 1.0)
    _, _, S = go(c, v, stress=True)
    assert "stress" not in set(S.cases.why)
    c, v = calm()
    for s in c:
        c[s] = c[s] * np.where(np.arange(N5) >= a + 3, 1.3 if s == "FALLUSDT" else 0.8, 1.0)
    _, _, R = go(c, v)
    _, _, S = go(c, v, stress=True)
    assert pick(R).why == "stop" and pick(S).why == "stress" and pick(S).paid == 0


def test_the_three_best_cases_are_a_coin_and_a_day():
    M = world.made_up(1, "2024-01-01", "2024-12-31", [253])
    P = report.Period(M, "2024-01-01", "2024-12-31")
    c, net = P.main.cases, P.main.by_case()
    s = pd.Series(net).groupby([c.coin, c.day]).sum().sort_values(ascending=False)
    out = c[np.isin(P.one, P.best_cases())]
    assert set(zip(out.coin, out.day, strict=True)) == set(s.index[:3]) and len(set(P.one)) > len(set(P.fall))
    assert P.figures()["without three cases"] == pytest.approx(P.x.mean() - s.iloc[:3].sum() * 0.1 / 18 / len(P.x))


def test_contract_that_ends_while_held():
    c, v = calm()
    c["FALLUSDT"][FILL + 1 :] = 50
    c["FALLUSDT"][FILL + 1 + 12 * 20 :] = np.nan
    c["AUSDT"][FILL + 200 :] = 105
    _, _, R = go(c, v, hs=3e-4)
    x = pick(R)
    assert x.why == "contract ended" and x.paid == pytest.approx(50 / 75 - 1) and x["days held"] == pytest.approx(20 / 24)
    f = R.F[(R.F.case == x.name) & (R.F.j > FILL)]
    assert (f.j == FILL + 240).all() and f[f.leg == 0].times.tolist() == [2] and set(f[f.leg == 1].times) == {1} and f[f.i == 3].money.iloc[0] == pytest.approx(0.02 * 1.05)


def test_matched_coin_that_ends():
    c, v = calm()
    c["AUSDT"][FILL + 100 :] = 80
    c["AUSDT"][FILL + 1 + 12 * 24 :] = np.nan
    _, _, R = go(c, v)
    x = pick(R)
    f = R.F[(R.F.case == x.name) & (R.F.j > FILL)]
    assert x.why == "time" and f[f.i == 3].j.tolist() == [FILL + 288] and f[f.i == 3].money.iloc[0] == pytest.approx(0.016)
    assert R.money(legs=(1,), costs=False)[:, SETTINGS.index((1, 0.2, 2))].sum() == pytest.approx(-0.004)


def halt(price: float, unit: bool, stop: int = 60 * 12):
    """The fallen coin does not trade for two and a half days and comes back at a price; `unit`: as a new life."""
    c, v = calm()
    f = c["FALLUSDT"]
    f[FILL + 1 + 12 * 5 : FILL + 1 + 12 * 5 + stop] = np.nan
    f[FILL + 1 + 12 * 5 + stop :] = price
    if not unit:
        return go(c, v, open5={"FALLUSDT": np.where(np.isfinite(f), f, np.nan)})
    new = np.where(np.arange(N5) > FILL + 12 * 5 + stop, f, np.nan)
    c["FALLUSDT"] = np.where(np.arange(N5) > FILL + 12 * 5 + stop, np.nan, f)
    return go(c | {"NEW": new}, v | {"NEW": 1e7}, lives={"NEW": ("FALLUSDT", 2)}, open5={"NEW": new})


def test_pause_while_held():
    _, _, R = halt(60, False)
    x = pick(R)                                                                  # held two days, back after two and a half: the first price then
    assert x.why == "pause" and x.paid == pytest.approx(60 / 75 - 1) and x["days held"] == pytest.approx((65 * 12 + 1) / 288)
    f = R.F[(R.F.case == x.name) & (R.F.leg == 1) & (R.F.side == -1)]
    assert set(f.j) == {FILL + 1 + 65 * 12}
    _, _, R = halt(95, False)
    assert pick(R, (1, 0.2, 6)).why == "stop" and pick(R, (1, 0.2, 6)).above


def test_pause_with_a_new_life_and_a_price_threefold_away():
    _, _, R = halt(7500, True)
    x = pick(R)
    assert x.why == "pause, new unit" and x.forced and any("not on the list" in n for n in R.notes)     # the worse counts: the whole margin
    _, _, R = halt(0.75, True)
    x = pick(R)
    assert x.paid == pytest.approx(0.0) and not x.forced                         # the worse is the price before


def test_a_new_life_after_the_end_is_noted_and_changes_nothing():
    def held(days: int):
        c, v = calm()
        n = 288 * 130
        c = {s: np.r_[x, np.full(n - N5, x[-1])] for s, x in c.items()}
        cut, back = FILL + 1 + 12 * 20, FILL + 1 + 12 * 20 + 288 * days
        f = c["FALLUSDT"]
        c["FALLUSDT"] = np.where(np.arange(n) < cut, f, np.nan)
        return go(c | {"NEW": np.where(np.arange(n) >= back, 90.0, np.nan)}, v | {"NEW": 1e7}, lives={"NEW": ("FALLUSDT", 2)})[2]
    R, Q = held(20), held(40)
    assert pick(R).why == pick(Q).why == "contract ended"
    assert [n for n in R.notes if "new life after the end" in n and "-20.0%" in n and "20.0 days" in n] and not any("new life" in n for n in Q.notes)
    assert np.array_equal(R.money(), Q.money())


# ------------------------------------------------------------------ no look ahead

def test_no_look_ahead():
    first, last, series, counts = world.SIZES["step1"]
    M = world.made_up(5, first, "2023-06-30", counts[:2])
    C = Cases(M)
    t = C.table(M.k(first), M.K - 10)
    days = t.k.to_numpy()[[len(t) // 4, len(t) // 2, -1]]
    rng = np.random.default_rng(1)
    for k in days:
        Q = Market(M.t0, M.symbols, M.close.copy(), None, M.quote.copy(), M.hs, M.funding)
        Q.close[24 * k :] *= np.exp(rng.normal(0, 0.5, Q.close[24 * k :].shape))
        Q.quote[24 * k :] *= np.exp(rng.normal(0, 1, Q.quote[24 * k :].shape))
        D = Cases(Q)
        assert all((C.hit[s][: k + 1] == D.hit[s][: k + 1]).all() for s in C.hit) and any((C.hit[s][k + 1 :] != D.hit[s][k + 1 :]).any() for s in C.hit)
        for r in t[t.k == k].itertuples():
            for h in (2, 4, 6):
                assert C.matched(k, r.i, r.n, h) == D.matched(k, r.i, r.n, h)


def test_nothing_after_the_exit_counts():
    c, v = calm()
    rng = np.random.default_rng(2)
    move = {s: np.exp(np.cumsum(rng.normal(0, 0.002, N5) * (np.arange(N5) > FILL))) for s in c}
    c = {s: c[s] * move[s] for s in c}
    _, _, R = go(c, v)
    end = FILL + 2 * 288
    late = np.arange(N5) > end + 1                                               # the bar after the exit is allowed: a stop in the last bar is paid there
    d = {s: np.where(late, c[s] * 1.7, c[s]) for s in c}
    _, _, Q = go(d, v)
    s = [i for i, x in enumerate(SETTINGS) if x[2] == 2]
    assert np.allclose(R.money(costs=False)[:, s], Q.money(costs=False)[:, s]) and not np.allclose(R.money(costs=False), Q.money(costs=False))


# ------------------------------------------------------------------ statistics, gates, order of the steps

def test_statistics():
    rng = np.random.default_rng(0)
    x = rng.normal(0.001, 0.01, 1000)
    assert report.error(x) == pytest.approx(0.01 / 1000**0.5, rel=0.25)
    lo, hi = report.interval(x)
    assert lo < x.mean() < hi and hi - lo == pytest.approx(2 * 1.645 * 0.01 / 1000**0.5, rel=0.25)
    w = np.ones(1000)
    assert report.interval(2 * x, 2 * w) == pytest.approx((lo, hi))
    assert report.loss(np.array([-0.1, 0.2, -0.05, -0.05, 0.3])) == pytest.approx(-0.1)
    y = np.zeros(60)
    y[20:34] = 1
    y[50] = 5
    z = report.without_best_fortnight(y)
    assert z.sum() == 5 and z[20:34].sum() == 0


def test_gates_and_verdict():
    good = {"mean": 1e-3, "error": 1e-4, "p": 0.01, "loss": -0.2, "settings": 12, "without five": 1, "without three cases": 1, "p of the draws": 0.1, "2024": 1, "stress": 1, "10 bp, twice the spread": 1, "without the best fortnight": 1}
    assert all(report.step1(good).values()) and len(report.step1(good)) == 7 and report.step3(good)[0] == "SHOWN"
    for k, bad in (("mean", 0), ("loss", -0.51), ("settings", 11), ("without five", 0), ("without three cases", 0), ("p of the draws", 0.101), ("2024", 0), ("stress", 0)):
        assert sum(not x for x in report.step1(good | {k: bad}).values()) == 1, k
    assert all(report.step1(good | {"loss": -0.49}).values()) and report.step3(good | {"loss": -0.49})[0] == "SHOWN"
    assert report.step3(good | {"mean": 0})[0] == "AGAINST"
    for k, bad in (("p", 0.051), ("loss", -0.51), ("without three cases", 0), ("stress", 0), ("10 bp, twice the spread", 0), ("without the best fortnight", 0)):
        assert report.step3(good | {k: bad})[0] == "NOT SHOWN", k
    assert all(report.step2(good | {"mean": -0.9e-4}).values()) and not all(report.step2(good | {"mean": -1.1e-4}).values())


def test_no_step_before_its_time():
    yes, no = (lambda: True), (lambda: False)

    def can(step, frozen, entered, **done):
        try:
            report.may_start(step, lambda s: done.get(s), frozen, entered)
        except SystemExit:
            return False
        return True
    assert not can("step1", no, no) and can("step1", yes, no) and not can("step1", yes, no, step1=True)
    assert not can("step2", yes, no) and not can("step2", yes, no, step1=False) and can("step2", yes, no, step1=True)
    assert not can("step3", yes, no, step1=True, step2=True) and can("step3", yes, yes, step1=True, step2=True) and not can("step3", yes, yes, step1=True)

    def may(step, frozen, entered, *done):
        try:
            build.allowed(*build.STEPS[step]["tables"], frozen, entered, lambda s: s in done)
        except SystemExit:
            return False
        return True
    assert not may("step1", no, yes, "step1", "step2") and may("step1", yes, no) and not may("step2", yes, no) and may("step2", yes, no, "step1")
    assert not may("step3", yes, no, "step1", "step2") and not may("step3", yes, yes, "step1") and may("step3", yes, yes, "step1", "step2")


# ------------------------------------------------------------------ the builder, on made-up zips

def zipped(path: Path, rows: pd.DataFrame, head: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(path.stem + ".csv", rows.to_csv(index=False, header=head))


def test_builder(tmp_path, monkeypatch):
    """Three months of zips: hours, 5-minute bars and funding come back; a swap of the unit and a long hole start new lives; the copy under SETTLED is dropped."""
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    base = tmp_path / "ext/crypto_archive"
    c, _ = calm()
    n, t0 = 95 * 288, T0
    c = {s: x[:n].copy() for s, x in c.items()}
    f = c["FALLUSDT"]
    f[FILL + 1 + 12 * 5 : FILL + 1 + 12 * 30] = np.nan
    f[FILL + 1 + 12 * 30 :] = 7500
    c["AUSDT"][288 * 5 : 288 * 12] = np.nan
    c["FALLUSDTSETTLED"] = np.where(np.arange(n) >= 288 * 60, f, np.nan)
    whole = c["BBUSDT"].copy()
    c["BBUSDT"] = np.where(np.arange(n) < 288 * 81, whole, np.nan)               # a matched coin whose last days stand under SETTLED
    c["BBUSDTSETTLED"] = np.where((np.arange(n) >= 288 * 81) & (np.arange(n) < 288 * 88), whole, np.nan)
    files = []
    end = t0 + pd.to_timedelta((np.arange(n) + 1) * 5, unit="min")
    for s, x in c.items():
        q = 2e7 / 288
        b = pd.DataFrame({"end": end, "close": x}).dropna()
        b["open"] = b.close.shift(1).fillna(b.close.iloc[0])
        same = np.maximum(b.open / b.close, b.close / b.open) < 3
        b["open"] = np.where(same, b.open, b.close)
        for iv, step in (("5m", "5min"), ("1h", "1h")):
            g = b.assign(bar=b.end.dt.ceil(step)).groupby("bar").agg(open=("open", "first"), high=("close", "max"), close=("close", "last"), low=("close", "min"), m=("close", "size")).reset_index()
            g["high"], g["low"] = np.maximum(g.high, g.open), np.minimum(g.low, g.open)
            g["open_time"] = ((g.bar - pd.Timedelta(step)) - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)
            usd = q * g.m
            buy = usd / 2 / (g.close * 1.0003)                                   # buyers pay 3 bp more than the close, sellers get 3 bp less
            sell = usd / 2 / (g.close * 0.9997)
            g = g.assign(volume=buy + sell, close_time=0, quote_volume=usd, trades=100 + (g.open_time // 300000) % 7, taker_buy_base=buy, taker_buy_quote=usd / 2, ignore=0)
            for day, part in g.groupby((g.bar - pd.Timedelta(step)).dt.strftime("%Y-%m")):
                key = f"data/futures/um/monthly/klines/{s}/{iv}/{s}-{iv}-{day}.zip"
                zipped(base / "raw" / key, part[["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore"]], True)
                files.append(("A" if iv == "1h" else "B", "um", "klines", iv, s, day, key, 1))
        for day in ("2021-01", "2021-02", "2021-03", "2021-04"):
            stamp = pd.date_range(day + "-01", periods=pd.Period(day).days_in_month * 3, freq="8h")
            key = f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{day}.zip"
            zipped(base / "raw" / key, pd.DataFrame({"calc_time": (stamp - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1) + 3, "funding_interval_hours": 8, "last_funding_rate": 1e-4}), True)
            files.append(("A", "um", "fundingRate", "", s, day, key, 1))
    F = pd.DataFrame(files, columns=["tier", "market", "kind", "interval", "symbol", "date", "key", "size"])
    (base / "plan").mkdir()
    for t in "AB":
        F[F.tier == t].to_csv(base / f"plan/files_{t}.csv.gz", index=False)
    pd.DataFrame({"market": "um", "symbol": list(c), "base": [base_of(s) for s in c], "excluded": ["not_crypto" if s == "JOUSDT" else "" for s in c]}).to_csv(base / "plan/universe.csv", index=False)

    class Here:
        map = staticmethod(lambda f, jobs, chunksize=1: map(f, jobs))
    a, b = str(t0.date()), str((t0 + pd.Timedelta(days=94)).date())
    X, names, jumps = build.hourly_tables(a, b, Here)
    assert "JOUSDT" not in set(names.symbol) and not any(s.endswith("SETTLED") for s in names.symbol)
    assert names[names.symbol == "BBUSDT"].piece.tolist() == [f"BBUSDTSETTLED:{24 * 81}:{24 * 88 - 1}"]
    assert names[names.symbol == "FALLUSDT"].why.tolist() == ["first in the span", "new unit of the price"] and names[names.symbol == "AUSDT"].life.tolist() == [1, 2]
    assert [j["read as"] for j in jumps if j["symbol"] == "FALLUSDT"] == ["new unit"]
    M = Market(a, names.symbol, X["close"], X["high"], X["quote"], funding=X["funding"], lives=names.life)
    build.write(tmp_path / f"nl_results/center/crypto/falls/{a}_{b}", a, X, names, jumps, build.fine_tables(M, a, b, names, Here))
    M = build.load(a, b)
    i = {n: j for j, n in enumerate(map(M.name, range(M.N)))}
    k = M.k(DAY)
    assert k == K0 and M.funding[24 * k + 7, i["BBUSDT"]] == pytest.approx(1e-4) and M.funding[24 * k + 8, i["BBUSDT"]] == 0
    assert M.hs[24 * 90 - 1, i["CUSDT"]] == pytest.approx(3e-4, rel=0.02)       # by then most of the thirty days stand still: no price step, the gap counts
    assert M.pieces == {i["BBUSDT"]: [(24 * 81, 24 * 88 - 1)]}
    x = M.five(i["BBUSDT"], 288 * 81 - 5, 288 * 81 + 200)[2]
    assert np.isfinite(x).all() and np.allclose(x, whole[288 * 81 - 5 : 288 * 81 + 200]) and M.five(i["FALLUSDT#2"], FILL + 1 + 12 * 30, FILL + 1 + 12 * 30 + 3)[0].tolist() == [7500.0] * 3
    o, h, x = M.five(i["FALLUSDT"], FILL - 3, FILL + 5)
    assert np.allclose(x, 75) and M.close[24 * k, i["FALLUSDT"]] == 75
    assert np.allclose(Cases(M).hours()[24 * k : 24 * k + 5], 0)
    R = Book(M, Cases(M)).run(DAY, DAY, str((t0 + pd.Timedelta(days=90)).date()))
    x = pick(R)
    assert len(R.cases) == 9 and x.why == "pause, new unit" and x.forced and R.from_book == 0 and R.no_spread == 0 and not R.missing


def test_pieces_under_settled_are_joined():
    """The end of a contract stands under SETTLED: joined where it follows within an hour, left alone where it does not; the symbol's next contract is its next life."""
    def g(s: str, at: np.ndarray, price: float) -> dict:
        x = np.full(len(at), price)
        return {"sym": s, "at": at, "life": build.lives(pd.DataFrame({"bar_end": T0 + (at + 1) * build.H1, "close": x}))[0], "jumps": [], "pay": pd.Series(dtype=float), "close": x, "high": x, "quote": x, "trades": at + 5}
    h = np.arange
    got = {"BTCUSDT": g("BTCUSDT", np.r_[h(0, 202), h(205, 2000)], 1), "AUSDT": g("AUSDT", np.r_[h(0, 100), h(400, 2000)], 1), "AUSDTSETTLED": g("AUSDTSETTLED", h(50, 180), 1),
           "BUSDT": g("BUSDT", h(0, 202), 1), "BUSDTSETTLED": g("BUSDTSETTLED", h(205, 260), 1), "BUSDTSETTLEDSETTLED": g("BUSDTSETTLEDSETTLED", h(260, 300), 1),
           "CUSDT": g("CUSDT", h(0, 100), 1), "CUSDTSETTLED": g("CUSDTSETTLED", h(103, 150), 1), "DUSDT": g("DUSDT", np.r_[h(0, 100), h(170, 400)], 1), "DUSDTSETTLED": g("DUSDTSETTLED", h(100, 150), 1)}
    out = build.join_pieces(build.without_copies(got), T0)
    assert set(out) == {"BTCUSDT", "AUSDT", "BUSDT", "CUSDT", "CUSDTSETTLED", "DUSDT"}
    assert out["AUSDT"]["at"].tolist() == [*range(180), *range(400, 2000)] and out["AUSDT"]["life"][[0, 179, 180]].tolist() == [1, 1, 2] and out["AUSDT"]["pieces"] == [("AUSDTSETTLED", 100, 179)]
    assert len(out["BUSDT"]["pieces"]) == 2 and out["BUSDT"]["at"][-1] == 299 and set(out["BUSDT"]["life"]) == {1}      # Bitcoin did not trade in the hours between
    assert set(out["DUSDT"]["life"]) == {1}                                      # back after less than five days


def test_funding_of_a_joined_piece_is_listed_when_held():
    M = world.from_bars(T0, *calm()[:1])
    M.pieces = {2: [(24 * K0 + 10, 24 * K0 + 20)], 3: [(24 * K0 - 30, 24 * K0 - 20)]}
    R = Book(M, Cases(M)).run(DAY, DAY, "2021-04-05")
    assert len(R.notes) == 1 and "no funding known: FALLUSDT" in R.notes[0] and "11 hours" in R.notes[0]


# ------------------------------------------------------------------ whole made-up markets

def test_worlds():
    """A few whole markets: no effect earns nothing before costs, a planted lag is found, a crash that hits wild coins harder leaves nothing to earn."""
    x = world.many([("step1", s, g, c) for g, c in ((0.0, 0), (0.0115, 0), (0.0, 6)) for s in range(6)])
    g = x.groupby(["gain", "crashes"])[["gross a case", "net a case", "pass", "stressed"]].mean()
    print(g)
    assert g.loc[(0.0115, 0), "net a case"] > 0.015 and g.loc[(0.0115, 0), "pass"] >= 0.5
    assert abs(g.loc[(0.0, 0), "gross a case"]) < 0.015 and abs(g.loc[(0.0, 6), "gross a case"]) < 0.02 and g.loc[(0.0, 0), "pass"] <= 0.34 and g.loc[(0.0, 6), "pass"] <= 0.34


def test_the_page_prints(capsys):
    first, last, series, counts = world.SIZES["step1"]
    M = world.made_up(3, "2024-01-01", "2024-12-31", counts[2:])
    report.show(report.Period(M, "2024-01-01", "2024-12-31"), pd.Series(0.0, pd.date_range(first, last)))
    out = capsys.readouterr().out
    for s in ("MAIN FORM", "STRESS LINE", "pair against Bitcoin", "worst ten", "18 settings", "lead of a fall", "without the three best cases", "size at which", "one member of the team"):
        assert s in out
