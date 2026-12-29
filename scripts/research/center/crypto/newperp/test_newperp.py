# ruff: noqa: E501
"""Tests of the program of `cr_new_perp_short`, on made-up markets only: ``python -m pytest -q test_newperp.py``.

How often the whole program says what, over hundreds of worlds: ``python world.py shares 200 0,0.039,0.0195``; the test here takes a few worlds only.
"""

from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QUANTDESK_STORE", "/nonexistent")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import book  # noqa: E402
import build  # noqa: E402
import cases  # noqa: E402
import compare  # noqa: E402
import dry  # noqa: E402
import report  # noqa: E402
import run  # noqa: E402
import world  # noqa: E402
from cases import Period  # noqa: E402

T0, DAYS = pd.Timestamp("2021-03-01"), 110
N5 = 288 * DAYS
K = 42                                                                                         # decision of the first new contract; its first bar lies on day 40, its first full day is 41
R0 = 24 * K                                                                                    # row of the fill
F0 = 12 * R0 + 11                                                                              # 5-minute bar that ends with the fill
P = Period("dev", "2021-04-05", f"{T0 + pd.Timedelta(days=DAYS - 8):%Y-%m-%d}", f"{T0 + pd.Timedelta(days=DAYS - 1):%Y-%m-%d}", "2021-03-01")
OLD = [f"{a}USDT" for a in ("AA", "BTC", "CC", "DD", "EE", "FF", "GG", "HH", "II", "JJ", "KK", "LL")]     # KK and LL trade least: the ten are the first ten
SHORT = 2 * (5 + 5) * 1e-4 + 2 * 0.01 * 2500 / (2 * 48000)                                     # fee, half-spread and impact of a short that ends where it began
LONG = 2 * (5 + 1) * 1e-4


def calm(new=("NEWUSDT",), at=(40,)) -> tuple[dict, dict]:
    """Prices of 100 that never move; dollars fall with the alphabet; every new contract begins at 05:00 of its day."""
    c = {s: np.full(N5, 100.0) for s in OLD}
    v = {s: 1e9 - 5e7 * i for i, s in enumerate(OLD)}
    for s, d in zip(new, at, strict=True):
        x = np.full(N5, np.nan)
        x[288 * d + 60 :] = 100.0
        c[s], v[s] = x, 1e8
    return c, v


def go(c: dict, v: dict, new=("NEWUSDT",), **kw) -> report.Run:
    return report.Run(world.from_bars(T0, c, usd_day=v, candidate=new, **kw), P)


def only(R: report.Run):
    assert len(R.main) == 1
    return R.main[0]


# ------------------------------------------------------------------ a case

def test_case_ten_and_costs_by_hand():
    R = go(*calm())
    c, r = R.F.cases[0], only(R)
    assert c.k == K and R.M.day(c.k) == T0 + pd.Timedelta(days=K)
    assert [R.M.symbols[j] for j in c.ten] == OLD[:10]
    assert r.r0 == R0 and r.short.row == R0 + 168 and r.short.why == "time"
    assert r.before() == 0
    assert r.costs() == pytest.approx(SHORT + LONG) and 0.0037 < r.costs() < 0.0039              # the plan: about 0.38% a case
    assert r.net(fee=2, spread=2, impact=2) == pytest.approx(-2 * (SHORT + LONG))


def test_who_is_a_case():
    c, v = calm()
    v["NEWUSDT"] = 9.9e6
    R = cases.find_cases(world.from_bars(T0, c, usd_day=v, candidate=["NEWUSDT"]), P)
    assert not R.cases and R.out[0][2] == "below 10 million dollars"
    c, v = calm()
    c["NEWUSDT"][288 * 41 + 100 : 288 * 41 + 112] = np.nan                                     # an hour of the first day is silent (bars 100 to 111 lie across two hours)
    c["NEWUSDT"][288 * 41 + 96 : 288 * 41 + 108] = np.nan
    assert go(c, v).F.cases[0].k == K + 1
    for d in (41, 42, 43):
        c["NEWUSDT"][288 * d + 96 : 288 * d + 108] = np.nan
    F = cases.find_cases(world.from_bars(T0, c, usd_day=v, candidate=["NEWUSDT"]), P)
    assert not F.cases and "three days" in F.out[0][2]
    c, v = calm()
    c["NEWUSDT"][288 * 40 : 288 * 40 + 60] = 100.0                                             # first bar at 00:00: that day is full
    assert go(c, v).F.cases[0].k == K - 1


def test_the_ten_need_thirty_days_and_sixty():
    c, v = calm()
    c["AAUSDT"][288 * 20 : 288 * 21] = np.nan                                                  # a day without a trade among the thirty
    R = go(c, v, age0={"CCUSDT": 60 - K - 1})                                                  # 59 days with trades at the decision
    assert [R.M.symbols[j] for j in R.F.cases[0].ten] == [s for s in OLD if s not in ("AAUSDT", "CCUSDT")]
    R = go(*calm(), age0={"CCUSDT": 60 - K})
    assert "CCUSDT" in [R.M.symbols[j] for j in R.F.cases[0].ten]


def lagging(new, at, first: int, last: int, share: float) -> tuple[dict, dict]:
    """The new contracts lose `share` in 168 hours at a steady pace, from 01:00 of day `first` after the listing to 01:00 of day `last`."""
    c, v = calm(new, at)
    for s, d in zip(new, at, strict=True):
        j = np.arange(N5) - (288 * (d + first) + 11)
        c[s] = c[s] * (1 - share) ** (np.clip(j, 0, 288 * (last - first)) / (168 * 12))
    return c, v


NEW, AT = ("NAUSDT", "NBUSDT", "NCUSDT"), (40, 48, 55)


def test_planted_lag_is_returned():
    R = go(*lagging(NEW, AT, 2, 9, 0.039), new=NEW)
    assert R.column(R.main, lambda r: r.before()) == pytest.approx(0.039)
    assert R.lead_later["mean"] == pytest.approx(0.039) and R.lead_like["mean"] == pytest.approx(0.039)
    assert all(R.gates().values()) and R.word() == "CONFIRMED"
    assert R.claim["mean"] == pytest.approx(0.039 - SHORT * (1 + 0.961) / 2 - LONG)                 # the exit is paid on the lower price
    assert R.split()["price of the short"] == pytest.approx(0.039) and R.split()["price of the ten"] == 0


def test_lag_of_a_young_coin_fails_the_second_gate():
    R = go(*lagging(NEW, AT, 2, 40, 0.039), new=NEW)
    g = list(R.gates().values())
    assert g == [True, False] and abs(R.lead_later["mean"]) < 1e-12
    assert R.lead_like["mean"] == pytest.approx(0.039) and report.name_of_a_find(R.lead_later, R.lead_like) == "a short on young coins"


# ------------------------------------------------------------------ forced closing

@pytest.mark.parametrize("times", [3.0, 30.0])
def test_a_coin_that_trebles_costs_the_stake_and_no_more(times):
    c, v = calm()
    j = F0 + 12 * 30 + 5
    c["NEWUSDT"][j:] = 100 * times
    c["AAUSDT"][j + 1] = 110.0                                                                 # the ten are sold at the close of the next bar
    R = go(c, v, funding={"NEWUSDT": {R0 + 10: 0.01}})
    r = only(R)
    assert r.short.why == "forced" and r.short.bar == j and r.short.price == -1 and r.short.funding == 0
    assert {x.bar for x in r.long} == {j + 1} and r.price_long() == pytest.approx(0.01)
    assert r.net() == pytest.approx(-1 + 0.01 - SHORT / 2 - LONG - 0.01 * 6e-4)


def spike(high: float, funding=None, bar: int = F0 + 1 + 12 * 50, **kw):
    c, v = calm()
    h = c["NEWUSDT"].copy()
    h[bar] = high
    R = go(c, v, high5={"NEWUSDT": h}, funding={"NEWUSDT": funding or {}})
    return book.outcome(R.M, R.F.cases[0], **kw).short.why


def test_price_just_under_and_over_the_level():
    level = 200 / 1.05
    assert spike(level * (1 - 1e-6)) == "time" and spike(level) == "forced" and spike(level * (1 + 1e-6)) == "forced"
    up, down = 201 / 1.05, 199 / 1.05                                                          # one percent received, one percent paid
    assert spike(up * (1 - 1e-6), {R0 + 3: 0.01}) == "time" and spike(up * (1 + 1e-6), {R0 + 3: 0.01}) == "forced"
    assert spike(down * (1 - 1e-6), {R0 + 3: -0.01}) == "time" and spike(down * (1 + 1e-6), {R0 + 3: -0.01}) == "forced"
    assert spike(level * (1 + 1e-6), {R0 + 50: 0.01}) == "time"                                # stamped at the start of the bar's hour: counted
    assert spike(level * (1 + 1e-6), {R0 + 51: 0.01}) == "forced"                              # stamped at its end: not yet
    assert spike(level * (1 + 1e-6), {R0: 0.01}) == "forced"                                   # stamped at the fill: never
    assert spike(200 / 1.1 * 1.001) == "time" and spike(200 / 1.1 * 1.001, maintenance=0.10) == "forced"
    assert spike(150 / 1.05 * 1.001) == "time" and spike(150 / 1.05 * 1.001, margin=0.5) == "forced" and spike(150 / 1.05 * 0.999, margin=0.5) == "time"


def test_first_and_last_bar_of_the_forced_closing():
    assert spike(300, bar=F0) == "time" and spike(300, bar=F0 + 1) == "forced"
    assert spike(300, bar=F0 + 168 * 12) == "forced" and spike(300, bar=F0 + 168 * 12 + 1) == "time"    # in the bar of the exit the forced closing counts


def test_a_missing_five_minute_bar_does_not_hide_the_high():
    c, v = calm()
    M = world.from_bars(T0, c, usd_day=v, candidate=["NEWUSDT"])
    i, r = M.symbols.index("NEWUSDT"), R0 + 20
    M.high[r, i] = 250
    M.windows[i][0][2][12 * r + 4] = np.nan
    x = only(report.Run(M, P))
    assert x.short.why == "forced" and x.short.bar == 12 * r + 11 and "hourly high" in x.notes[0]


# ------------------------------------------------------------------ funding

def test_funding_every_hour_fill_free_exit_charged():
    f = {r: 1e-4 for r in range(R0 + 1, R0 + 168)} | {R0: 0.5, R0 + 168: 3e-4, R0 + 169: 0.5}
    r = only(go(*calm(), funding={"NEWUSDT": f, "AAUSDT": {R0 + 8: 1e-3, R0: 0.5}}))
    assert r.short.funding == pytest.approx(167e-4 + 3e-4)                                     # received
    assert r.funding() - r.short.funding == pytest.approx(-1e-4)                               # one of the ten pays
    c, v = calm()
    c["NEWUSDT"][F0 + 12 * 80 :] = 120.0
    assert only(go(c, v, funding={"NEWUSDT": {R0 + 90: 0.01}})).short.funding == pytest.approx(0.012)    # rate x price at the stamp / entry


def test_case_without_a_funding_file_is_marked():
    R = go(*calm(), stamps=True)
    assert only(R).lost_file and R.lines()["without the cases that lack a funding file"]["n"] == 0
    assert not only(go(*calm(), stamps=True, funding={"NEWUSDT": {R0 + 9: 0.0}})).lost_file


# ------------------------------------------------------------------ holes, pauses, ends

def cut(c: dict, s: str, a: int, b: int | None = None) -> None:
    """No trade in the hours a to b - 1, counted from the hour of the fill."""
    c[s][12 * (R0 + a) : None if b is None else 12 * (R0 + b)] = np.nan


def test_a_contract_that_ends():
    c, v = calm()
    c["NEWUSDT"][F0 + 12 * 40 :] = 80.0
    c["AAUSDT"][F0 + 12 * 45 :] = 120.0
    c["AAUSDT"][F0 + 12 * 60 :] = 300.0
    cut(c, "NEWUSDT", 51)
    r = only(go(c, v, funding={"NEWUSDT": {R0 + 50: 0.01, R0 + 60: 0.5}}))
    assert r.short.why == "end" and r.short.row == R0 + 50 and r.short.price == pytest.approx(0.2) and r.short.funding == pytest.approx(0.008)
    assert r.short.spread == pytest.approx(5e-4 * (1 + 2 * 0.8))                               # twice the half-spread at the end
    assert {x.row for x in r.long} == {R0 + 50} and r.price_long() == pytest.approx(0.02)


@pytest.mark.parametrize(("back", "why", "gain"), [(150.0, "pause", -0.5), (300.0, "forced after a pause", -1.0), (200 / 1.05 * 1.0001, "forced after a pause", -1.0), (200 / 1.05 * 0.9999, "pause", 1 - 2 / 1.05 * 0.9999)])
def test_a_pause(back, why, gain):
    c, v = calm()
    cut(c, "NEWUSDT", 51, 55)
    c["NEWUSDT"][12 * (R0 + 55) :] = back
    h = c["NEWUSDT"].copy()
    h[12 * (R0 + 55) + 2] = 400.0                                                              # inside that hour only the close counts
    c["AAUSDT"][12 * (R0 + 55) + 11 :] = 120.0
    r = only(go(c, v, high5={"NEWUSDT": h}))
    assert r.short.why == why and r.short.row == R0 + 55 and r.short.price == pytest.approx(gain)
    assert {x.row for x in r.long} == {R0 + 55} and r.price_long() == pytest.approx(0.02)


def test_a_pause_over_the_exit_and_the_five_days():
    for back, why, row in ((168 + 100, "pause", 168 + 100), (168 + 120, "pause", 168 + 120), (168 + 121, "end", 149)):
        c, v = calm()
        cut(c, "NEWUSDT", 150, back)
        s = only(go(c, v)).short
        assert (s.why, s.row) == (why, R0 + row)


def test_holes():
    everybody = [*OLD, "NEWUSDT"]
    c, v = calm()
    for s in everybody:
        cut(c, s, 50, 53)
        c[s][12 * (R0 + 53) :] = 100.0
    c["NEWUSDT"][12 * (R0 + 53) :] = 90.0
    r = only(go(c, v))
    assert r.short.why == "time" and r.short.price == pytest.approx(0.1) and all(x.why == "time" for x in r.long) and "3 hours a hole for everybody" in r.notes
    for some, why in ((("AAUSDT", "CCUSDT", "DDUSDT"), "time"), (("AAUSDT", "CCUSDT"), "pause"), (("BTCUSDT",), "time"), (("KKUSDT", "LLUSDT", "AAUSDT"), "pause")):     # KK and LL are not of the ten
        c, v = calm()
        for s in (*some, "NEWUSDT"):
            cut(c, s, 50, 53)
        r = only(go(c, v))
        assert r.short.why == why, some
    c, v = calm()                                                                              # a hole at the exit: the last price stands
    c["NEWUSDT"][12 * (R0 + 160) :] = 70.0
    for s in everybody:
        cut(c, s, 168, 170)
    r = only(go(c, v))
    assert r.short.why == "time" and r.short.row == R0 + 168 and r.short.price == pytest.approx(0.3)
    assert r.short.spread == pytest.approx(5e-4 + 0.7 * 10e-4)                                 # no bar to measure at the exit: 10 bp


def test_one_of_the_ten_ends_or_pauses_alone():
    c, v = calm()
    c["AAUSDT"][12 * (R0 + 40) :] = 150.0
    cut(c, "AAUSDT", 60)
    c["CCUSDT"][12 * (R0 + 70) :] = 130.0
    cut(c, "CCUSDT", 65, 70)
    c["CCUSDT"][12 * (R0 + 72) :] = 500.0
    r = only(go(c, v))
    a, b = r.long[0], r.long[2]
    assert (r.short.why, a.why, a.row, b.why, b.row) == ("time", "end", R0 + 59, "pause", R0 + 70)
    assert a.price == pytest.approx(0.5) and b.price == pytest.approx(0.3) and a.spread == pytest.approx(1e-4 * (1 + 2 * 1.5)) and b.spread == pytest.approx(1e-4 * 2.3)
    assert sorted({x.row for x in r.long} - {a.row, b.row}) == [R0 + 168]


def test_no_order_is_filled_in_a_silent_hour():
    c, v = calm()
    cut(c, "NEWUSDT", 0, 1)
    R = go(c, v)
    assert R.F.cases[0].fill == "none" and R.main[0] is None and not R.keep


# ------------------------------------------------------------------ the comparisons

def test_like_days_against_a_slow_search():
    M, Q = world.made_up(3, "dev")
    F = cases.find(M, Q)
    a, b, seen = M.k(Q.first), M.k(Q.last), set()
    old = [i for i in range(M.N) if M.symbols[i][0] in "BO"]
    for n, c in enumerate(F.cases[:25]):
        best = None
        for d in range(max(c.k - 46, a - 1), min(c.k + 44, b - 1) + 1):
            for i in old:
                x, y = abs(np.log2(M.usd[d, i] / c.usd)), abs(M.move[d, i] - c.move)
                if (d, i) not in seen and x <= 1 and y <= 0.05 and (best is None or (x + y / 0.05, d, i) < best):
                    best = (x + y / 0.05, d, i)
        got = F.like.get(n)
        assert (best is None) == (got is None)
        if best:
            seen.add(best[1:])
            assert (got.k - 1, got.i) == best[1:] and got.i not in got.ten


def test_comparisons_stay_inside_the_period():
    M, Q = world.made_up(4, "read")
    F = cases.find(M, Q)
    a, b = M.k(Q.first), M.k(Q.last)
    assert all(a <= c.k <= b for c in [*F.cases, *F.later.values(), *F.like.values()])
    assert all(F.later[n].k == F.cases[n].k + 28 for n in F.later) and len(F.later) == sum(c.k + 28 <= b for c in F.cases)


def test_periods_of_the_plan():
    d, r = cases.period("dev"), cases.period("read")
    assert (d.first, d.last, d.end) == ("2021-01-01", "2024-12-24", "2024-12-31") and (r.first, r.last, r.end) == ("2025-01-01", "2026-11-23", "2026-11-30")


# ------------------------------------------------------------------ nothing is known too early

def shaken(M: world.MadeUp, r: int, seed: int = 5, silent: float = 0.02, holes: float = 0.0, ends: float = 0.0) -> world.MadeUp:
    """The same market with other prices, dollars and funding from row r on, and some hours silent."""
    rng = np.random.default_rng(seed)
    c, q, f = M.close.copy(), M.quote.copy(), M.funding.copy()
    c[r:] *= np.exp(np.cumsum(rng.normal(0, 0.05, c[r:].shape), axis=0))
    c[r + 1 :][rng.random(c[r + 1 :].shape) < silent] = np.nan
    for h in np.flatnonzero(rng.random(M.T) < holes):                                          # nobody trades for one to four hours
        if h > r:
            c[h : h + rng.integers(1, 5)] = np.nan
    for i in np.flatnonzero(rng.random(M.N) < ends):                                           # some contracts end, a new one within its first two weeks
        x = np.flatnonzero(np.isfinite(c[:, i]))
        if M.symbols[i] != "BTCUSDT" and len(x) and x[0] > r:
            c[x[0] + rng.integers(60, 400) :, i] = np.nan
    q[r:] *= np.exp(rng.normal(0, 1.5, (1, M.N)))
    f[r:] = rng.normal(0, 1e-3, f[r:].shape)
    X = world.MadeUp(M.t0, M.symbols, c, None, q, f, age0=M.age0, first=M.first, candidate=M.candidate)
    X.set_up(M.seed, M.sig, M.gap)
    return X


def orders(M, Q, last: int) -> tuple[list, list]:
    F = cases.find_cases(M, Q)
    res = {n: book.outcome(M, c) for n, c in enumerate(F.cases)}
    a = book.account(M, res, {n: c.usd for n, c in enumerate(F.cases)})
    return [(c.i, c.k, c.usd, tuple(c.ten)) for c in F.cases if c.k <= last], [(F.cases[n].i, F.cases[n].k) for n in a.taken if F.cases[n].k <= last]


def test_look_ahead():
    M, Q = world.made_up(6, "dev")
    F = cases.find_cases(M, Q)
    for k in (F.cases[40].k, F.cases[150].k, F.cases[270].k):
        a, b = orders(M, Q, k), orders(shaken(M, 24 * k), Q, k)                                # everything from 00:00 of the decision on is another
        assert a == b and len(a[0]) >= 40
    k = F.cases[100].k
    assert orders(M, Q, k + 30) != orders(shaken(M, 24 * k), Q, k + 30)                        # and the shaking is seen where it may be


def test_the_future_of_the_45_days_moves_the_second_comparison_only():
    M, Q = world.made_up(7, "dev")
    F = cases.find(M, Q)
    n = next(j for j, c in F.like.items() if j in F.later and c.k > F.cases[j].k + 38)
    k = F.cases[n].k
    G = cases.find(shaken(M, 24 * (k + 28 + 7) + 1 + 1), Q)                                    # after the exit of the week four weeks later
    def same(a, b):
        return (a.i, a.k, tuple(a.ten)) == (b.i, b.k, tuple(b.ten))
    assert same(F.cases[n], G.cases[n]) and same(F.later[n], G.later[n])
    late = [j for j, c in F.like.items() if c.k > k + 36 and F.cases[j].k <= k]
    assert n in late and any(not (j in G.like and same(F.like[j], G.like[j])) for j in late)
    X = shaken(M, 24 * (k + 35) + 2)
    assert book.outcome(M, F.cases[n]).net() == book.outcome(X, G.cases[n]).net() and book.outcome(M, F.later[n]).before() == book.outcome(X, G.later[n]).before()


# ------------------------------------------------------------------ the account

def test_more_than_five_and_the_order_of_a_day():
    new = tuple(f"N{a}USDT" for a in "ABCDEFGH")
    c, v = calm(new, (40,) * 7 + (47,))
    for j, s in enumerate(new):
        v[s] = 1e8 + 1e6 * j                                                                   # the largest first: NG, NF, NE, ND, NC
    R = go(c, v, new=new)
    a = R.accounts["as planned"]
    assert [R.M.symbols[R.F.cases[n].i][:2] for n in a.taken] == ["NG", "NF", "NE", "ND", "NC", "NH"]     # NH comes at the hour in which the five end
    assert len(a.skipped) == 2 and a.gross.max() == 1.0 and R.claim["n"] == 8
    v["NAUSDT"] = v["NGUSDT"]                                                                  # as large: the alphabet
    R = go(c, v, new=new)
    assert [R.M.symbols[R.F.cases[n].i][:2] for n in R.accounts["as planned"].taken][:2] == ["NA", "NG"]


def test_a_forced_closing_frees_its_place_at_once():
    new = tuple(f"N{a}USDT" for a in "ABCDEF")
    c, v = calm(new, (40,) * 5 + (43,))
    assert len(go(c, v, new=new).accounts["as planned"].skipped) == 1
    c["NAUSDT"][12 * 24 * (K + 3) + 11 :] = 400.0                                              # in the bar that ends with the fill of NF
    a = go(c, v, new=new).accounts["as planned"]
    assert not a.skipped and a.gain[-1] == pytest.approx(-2500 - 2500 * (5.5 * SHORT + 6 * LONG)) and a.booked_low == pytest.approx(a.gain.min(), abs=60)


def test_the_loan():
    c, v = calm()
    h = c["NEWUSDT"].copy()
    h[F0 + 12 * 20] = 145.0
    R = go(c, v, high5={"NEWUSDT": h})
    a, b = R.accounts["as planned"], R.accounts["twice the stake with a loan"]
    assert only(R).short.why == "time" and a.gain[-1] == pytest.approx(-2500 * (SHORT + LONG))
    big = 2 * 0.01 * 5000 / (2 * 48000) / 2
    assert b.gain[-1] == pytest.approx(-2500 - 5000 * (1e-3 + big + LONG)) and b.gross.max() == pytest.approx(0.4) and b.tied.max() == 5000


def test_the_hour_of_the_crash():
    c, v = calm()
    j = 12 * (R0 + 30)
    for s in c:
        c[s][j:] = 80.0
    c["NEWUSDT"][j:] = 50.0
    R = go(c, v)
    assert list(book.crash_rows(R.M)) == [R0 + 30]
    a = R.accounts
    assert a["as planned"].gain[-1] == pytest.approx(2500 * (0.5 - 0.2), abs=15)               # without it the short earns
    x = book.outcome(R.M, R.F.cases[0], crash=book.crash_rows(R.M))
    assert x.short.why == "crash" and x.short.price == 0 and x.short.row == R0 + 29 and {y.row for y in x.long} == {R0 + 30} and x.price_long() == pytest.approx(-0.2)
    assert a["crash hour, shorts closed before it"].gain[-1] == pytest.approx(2500 * x.net())
    assert only(R).short.why == "time"                                                         # the claim does not know the crash line


def test_the_path_ends_at_the_net_result():
    M, Q = world.made_up(8, "dev", scatter=0.5)
    M = shaken(M, 24 * 300)                                                                    # pauses, holes, ends and forced closings
    R = report.Run(M, Q)
    whys = {r.short.why for r in R.main.values() if r}
    assert {"time", "forced", "pause"} <= whys
    for r in R.main.values():
        if r is not None:
            assert book.path(M, r)[-1] == pytest.approx(r.net(), abs=1e-12)
            assert book.path(M, r, 2, 2, 2)[-1] == pytest.approx(r.net(**report.TWICE), abs=1e-12)
            assert r.short.price >= -1 - (r.short.why == "pause")
    a = R.accounts["as planned"]
    assert a.gain[-1] == pytest.approx(2500 * sum(R.main[n].net() for n in a.taken)) and a.gross.max() <= 1
    R = report.Run(*world.made_up(8, "dev"))
    a, M = R.accounts["as planned"], R.M
    d = R.daily(a)
    assert d.gain.sum() == pytest.approx(a.gain[24 * M.k(Q.end) + 23] / 25000) and np.prod(1 + d.ret) == pytest.approx(1 + d.gain.sum())


def by_the_hour(M, c) -> tuple[float, str]:
    """The same case walked through hour by hour, written without book.py: result before costs, and how the short ended."""
    r0, x, no = 24 * c.k, 24 * c.k + 168, lambda i, r: not M.traded[r, i]
    hole = lambda r: no(M.btc, r) or sum(no(j, r) for j in c.ten) >= 3                          # noqa: E731

    def walk(i, until, short):
        last = entry = next(M.close[r, i] for r in range(r0, -1, -1) if not no(i, r))
        paid = paid_at_last = 0.0
        waiting = False
        for r in range(r0 + 1, until + 121):
            level = entry * (2 + paid) / 1.05
            if not no(i, r):
                last = M.close[r, i]
                if short and not waiting:
                    for q, h in enumerate(M.five(i, 12 * r, 12 * r + 12)[1]):
                        if h >= level:
                            return "forced", 12 * r + q, -1.0
            elif not hole(r) and r <= until:
                waiting = True
            paid += M.funding[r, i] * last / entry
            if not no(i, r):
                paid_at_last = paid
            if waiting and not no(i, r):
                if short and last >= entry * (2 + paid) / 1.05:
                    return "forced after a pause", 12 * r + 11, -1.0
                return "pause", 12 * r + 11, (1 - last / entry + paid) if short else (last / entry - 1 - paid)
            if r == until and not waiting:
                return "time", 12 * r + 11, (1 - last / entry + paid) if short else (last / entry - 1 - paid)
        end = max([r for r in range(r0 + 1, until + 1) if not no(i, r)], default=r0)
        return "end", 12 * end + 11, (1 - last / entry + paid_at_last) if short else (last / entry - 1 - paid_at_last)

    why, bar, gain = walk(c.i, x, True)
    legs = []
    for j in c.ten:
        if why != "forced":
            legs.append(walk(int(j), bar // 12, False)[2] if bar // 12 > r0 else 0.0)
            continue
        w = walk(int(j), (bar + 1) // 12 - 1, False) if (bar + 1) // 12 - 1 > r0 else ("time", 0, 0.0)
        if w[0] != "time":
            legs.append(w[2])
            continue
        b = next(b for b in range(bar + 1, bar + 3000) if np.isfinite(M.five(int(j), b, b + 1)[0][0]))
        entry = next(M.close[r, j] for r in range(r0, -1, -1) if not no(j, r))
        px, paid, last = M.five(int(j), b, b + 1)[0][0], 0.0, entry
        for r in range(r0 + 1, (b + 1) // 12):
            last = last if no(j, r) else M.close[r, j]
            paid += M.funding[r, j] * last / entry
        legs.append(px / entry - 1 - paid)
    return gain + float(np.mean(legs)), why


def test_against_a_slow_walk():
    M, Q = world.made_up(10, "dev", scatter=0.5)
    M = shaken(M, 24 * 90, silent=0.0004, holes=0.003, ends=0.3)
    F = cases.find(M, Q)
    seen: dict[str, int] = {}
    for c in [*F.cases, *list(F.later.values())[:60]]:
        r = book.outcome(M, c)
        if r is None or r.r0 + 168 + 121 >= M.T:
            continue
        slow, why = by_the_hour(M, c)
        assert why == r.short.why and slow == pytest.approx(r.before(), abs=1e-9), (c.i, c.k, why)
        seen[why] = seen.get(why, 0) + 1
    assert min(seen[k] for k in ("time", "pause", "end", "forced")) > 5 and sum(seen.values()) > 250, seen


# ------------------------------------------------------------------ the statistics and the words

def test_error_by_week_and_words():
    x, w = np.array([0.1, 0.2, -0.1, 0.4, 0.0]), np.array([1, 1, 2, 3, 3])
    s = report.by_week(x, w)
    m = 0.12
    dev = np.array([(0.1 - m) + (0.2 - m), -0.1 - m, (0.4 - m) + (0.0 - m)])
    assert s["mean"] == pytest.approx(m) and s["error"] == pytest.approx((dev @ dev * 3 / 2) ** 0.5 / 5) and s["weeks"] == 3
    from scipy.stats import t
    assert s["p"] == pytest.approx(1 - t.cdf(m / s["error"], 2))
    for mean, p, rest, say in ((0.01, 0.05, -1, "CONFIRMED"), (0.01, 0.0501, 0.001, "WORTH WATCHING"), (0.01, 0.10, -0.001, "NOT SHOWN"), (0.01, 0.1001, 0.001, "NOT SHOWN"), (0.0, 0.5, 0, "AGAINST"), (-0.01, 0.9, 0, "AGAINST")):
        assert report.word({"mean": mean, "p": p}, rest) == say
    g, z, b = {"mean": 0.01, "p": 0.04}, {"mean": 0.01, "p": 0.06}, {"mean": 0.0, "p": 0.5}
    assert report.name_of_a_find(g, g) == "a short on new perpetuals" and "is not shown" in report.name_of_a_find(g, z)
    assert report.name_of_a_find(b, g) == "a short on young coins" and report.name_of_a_find(g, b) == "a short on busy days"


def test_a_few_whole_worlds():
    flat = [report.Run(*world.made_up(s, "read")) for s in range(6)]
    full = [report.Run(*world.made_up(s, "read", 0.10)) for s in range(6)]
    assert abs(np.mean([r.claim["mean"] for r in flat])) < 0.03 and sum(r.word() == "CONFIRMED" for r in flat) <= 2
    assert np.mean([r.claim["mean"] for r in full]) - np.mean([r.claim["mean"] for r in flat]) == pytest.approx(0.10, abs=0.02) and sum(r.word() == "CONFIRMED" for r in full) >= 5
    assert all(len(r.keep) == 265 for r in flat) and 0.2 < flat[0].net.std() < 0.4


# ------------------------------------------------------------------ the files a step writes

def test_files_hold_no_price(tmp_path):
    M, Q = world.made_up(9, "dev", 0.05)
    R = report.Run(M, Q)
    v, text = report.write(R, "step1", tmp_path)
    j = json.loads((tmp_path / "step1.json").read_text())
    assert j["passed"] == all(R.gates().values()) == v["passed"] and j["figures"]["claim"]["n"] == 282
    t, d = pd.read_csv(tmp_path / "step1_cases.csv"), pd.read_csv(tmp_path / "step1_daily.csv")
    assert not {"price", "entry", "exit", "close", "usd", "dollars"} & set(t.columns) and list(d.columns) == ["date", "net", "net_2x", "gain", "gain_2x", "exposure"]
    assert d.date.iloc[0] == "2021-01-01" and d.date.iloc[-1] == "2024-12-31" and d.net_2x.sum() < d.net.sum()
    for must in ("BY YEAR", "TEN LARGEST GAINS", "costs twice", "fill a day later", "split:", "10 October 2025", "without the week", "against Bitcoin", "D1", "D2", "with a loan", "to pay in"):
        assert must in text
    assert text.index("BY YEAR") < text.index("TEN LARGEST") < text.index("THE CLAIM")
    rows = report.register(R, v["figures"], "step1")
    from bench import registry
    assert len({registry.params_json(i.params) for i, *_ in rows}) == len(rows) >= 18 and [registry._row(*r)["purpose"] for r in rows].count("dev") == 1


# ------------------------------------------------------------------ the locks

def locks(monkeypatch, frozen: bool, passed: bool, entered: bool, changed: str = "") -> list:
    """Sets the answers; every try to read a file is written down."""
    opened: list = []
    monkeypatch.setattr(build, "frozen", lambda: frozen)
    monkeypatch.setattr(build, "changed", lambda: changed)
    monkeypatch.setattr(build, "passed", lambda: passed)
    monkeypatch.setattr(build, "entered", lambda: entered)
    monkeypatch.setattr(build, "_OPEN", False)
    monkeypatch.setattr(Path, "read_bytes", lambda self: opened.append(self) or b"")
    for f in ("load", "read_csv", "read_parquet"):
        monkeypatch.setattr(np if f == "load" else pd, f, lambda *a, **k: opened.append(a) or (_ for _ in ()).throw(RuntimeError("opened")))
    return opened


@pytest.mark.parametrize("state", [(False, False, False), (False, True, True), (True, False, False), (True, True, False), (True, False, True)])
def test_refused_before_anything_is_opened(monkeypatch, state):
    opened = locks(monkeypatch, *state)
    for what in (["build", "read"], ["step2"], *([["step1"]] if not state[0] else [])):
        with pytest.raises(build.Locked):
            run.main(what)
    for name in ("BTCUSDT-1h-2025-01.zip", "BTCUSDT-fundingRate-2026-11.zip", "BTCUSDT-bookDepth-2025-01-01.parquet"):
        with pytest.raises(build.Locked):
            build.read_file(name)
    assert not opened
    build.read_file("BTCUSDT-1h-2024-12.zip")
    assert len(opened) == 1


def test_refused_when_the_program_is_not_the_frozen_one(monkeypatch):
    opened = locks(monkeypatch, True, True, True, changed="scripts/x.py")
    for what in (["step1"], ["step2"], ["build", "read"]):
        with pytest.raises(build.Locked, match="not as frozen: scripts/x.py"):
            run.main(what)
    with pytest.raises(build.Locked):
        build.read_file("BTCUSDT-1h-2025-01.zip")
    assert not opened


def test_what_counts_as_changed(monkeypatch, tmp_path):
    """A small repository with the watched files: every kind of change is seen, and only a dated amendment moves the freeze."""
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

    def commit():
        git("add", "-A")
        git("commit", "-q", "--no-verify", "-m", "x")
        return git("rev-parse", "HEAD")
    prog = tmp_path / build.PROGRAM
    prog.mkdir(parents=True)
    for f in ("build.py", "book.py", "names.csv"):
        (prog / f).write_text("a\n")
    for f in build.WATCHED[1:]:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("a\n")
    git("init", "-q")
    first = commit()
    rows: list[dict] = []
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "frozen_rows", lambda: rows)
    assert build.changed() == "no frozen row"
    rows.append({"commit": first, "time": "2026-12-29T10:00:00Z", "amendment": ""})
    assert build.changed() == ""
    (tmp_path / "other.txt").write_text("something else may change")
    assert build.changed() == ""
    for f in (prog / "book.py", prog / "names.csv", *(tmp_path / f for f in build.WATCHED[1:])):
        f.write_text("b\n")
        assert build.changed() == str(f.relative_to(tmp_path))
        f.write_text("a\n")
    (prog / "new.py").write_text("a\n")
    assert build.changed().endswith("new.py")
    (prog / "new.py").unlink()
    (prog / "book.py").unlink()
    assert build.changed().endswith("book.py")
    (prog / "book.py").write_text("c\n")
    second = commit()
    assert build.changed().endswith("book.py")                                                 # committed is not frozen
    rows.append({"commit": second, "time": "2026-12-30T10:00:00Z", "amendment": ""})
    assert "without a dated amendment" in build.changed()
    rows[-1]["amendment"] = "a fault mended"
    assert build.changed() == ""
    (prog / "book.py").write_text("d\n")
    assert build.changed().endswith("book.py")                                                 # an amendment covers its own commit only
    rows[-1]["commit"] = "0" * 40
    assert "not known" in build.changed()


def test_open_only_with_all_three_and_never_december(monkeypatch):
    opened = locks(monkeypatch, True, True, True)
    build.read_file("BTCUSDT-1h-2025-01.zip")
    build.read_file("BTCUSDT-1h-2026-11.zip")
    for name in ("BTCUSDT-1h-2026-12.zip", "BTCUSDT-1h-2026-12-03.zip", "BTCUSDT.zip"):
        with pytest.raises(build.Locked):
            build.read_file(name)
    assert len(opened) == 2


def test_step_one_passed_is_read_from_its_json(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    f = build.home() / "step1.json"
    f.parent.mkdir(parents=True)
    assert not build.passed()
    monkeypatch.setattr(build, "frozen_rows", lambda: [{"sha256": "0", "commit": "0"}, {"sha256": "1", "commit": "2"}])
    z = ', "frozen": {"sha256": "1", "commit": "2"}}'
    for text, ok in (('{"passed": false' + z, False), ('{"passed": "true"' + z, False), ('{"passed": true, "made-up prices": true' + z, False), ('{"passed": true}', False),
                     (('{"passed": true' + z).replace('"1"', '"0"'), False), (('{"passed": true' + z).replace('"2"', '"0"'), False), ('{"passed": true' + z, True)):
        f.write_text(text)
        assert build.passed() is ok


def test_the_row_of_the_read_names_the_freeze(monkeypatch):
    from types import SimpleNamespace
    rows: list[dict] = []
    monkeypatch.setattr(build, "prereg", lambda: SimpleNamespace(locked_reads=lambda plan: rows))
    monkeypatch.setattr(build, "frozen_rows", lambda: [{"sha256": "old", "commit": "old"}, {"sha256": "s", "commit": "c"}])
    assert not build.entered()
    for kind, h, c, ok in (("locked", "old", "old", False), ("locked", "s", "old", False), ("locked", "old", "c", False), ("replication", "s", "c", False), ("locked", "s", "c", True)):
        rows[:] = [{"kind": kind, "hash": h, "commit": c}]
        assert build.entered() is ok
    monkeypatch.setattr(build, "frozen_rows", lambda: [])
    assert not build.entered()


def test_a_mended_build_and_nothing_else(monkeypatch, tmp_path):
    """Section 6a in a small repository: build.py alone, committed, its sum in a committed note, no trace of step 2; for the read only."""
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

    def commit():
        git("add", "-A")
        git("commit", "-q", "--no-verify", "-m", "x")
        return git("rev-parse", "HEAD")

    def opens(which):
        try:
            build.gate(which)
        except build.Locked:
            return False
        return True
    prog, note = tmp_path / build.PROGRAM, tmp_path / build.REPAIR
    prog.mkdir(parents=True)
    note.parent.mkdir(parents=True)
    for f in (prog / "build.py", prog / "book.py", *(tmp_path / f for f in build.WATCHED[1:])):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("a\n")
    git("init", "-q")
    first = commit()
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path.parent / (tmp_path.name + "_store")))
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "NOTES", note.parent)
    monkeypatch.setattr(build, "frozen_rows", lambda: [{"sha256": "s", "commit": first, "time": "t", "amendment": ""}])
    for f in ("frozen", "passed", "entered"):
        monkeypatch.setattr(build, f, lambda: True)
    assert opens("dev") and opens("read")
    (prog / "build.py").write_text("b\n")
    assert not opens("read")
    commit()
    assert not opens("read")                                                                   # no note
    note.write_text(f"fault, change, sum {build.sum_of(prog / 'build.py')}\n")
    assert not opens("read")                                                                   # the note is not committed
    commit()
    assert opens("read") and not opens("dev")                                                  # step 1 never runs on a mended program
    assert build.repaired() == build.sum_of(prog / "build.py")
    (prog / "build.py").write_text("c\n")
    assert not opens("read")                                                                   # another sum than the note's
    (prog / "build.py").write_text("b\n")
    (prog / "book.py").write_text("b\n")
    assert not opens("read")                                                                   # something else changed as well
    (prog / "book.py").write_text("a\n")
    assert opens("read")
    build.home().mkdir(parents=True)
    for f in (build.home() / "step2.json", build.home() / "step2_cases.csv", build.NOTES / "crypto-r02_newperp_step2.txt"):
        f.write_text("{}")
        assert not opens("read")                                                               # a figure may have been seen
        f.unlink()
    assert opens("read")


def test_the_page_quotes_the_sum_of_a_mended_build(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    for k, v in {"NOTES": tmp_path, "gate": lambda which: None, "load": lambda which: world.made_up(11, which)[0], "last_freeze": lambda: {"sha256": "1", "commit": "2"},
                 "changed": lambda: "build.py", "repaired": lambda: "f" * 64}.items():
        monkeypatch.setattr(build, k, v)
    run.main(["step2"])
    text = (tmp_path / "crypto-r02_newperp_step2.txt").read_text()
    assert text.startswith("build.py WAS MENDED") and "f" * 64 in text.splitlines()[0] and json.loads((build.home() / "step2.json").read_text())["build.py mended"] == "f" * 64


def test_real_prices_give_no_outcome_without_the_gate(monkeypatch):
    M, Q = world.made_up(1, "read")
    F = cases.find(M, Q)
    for which in ("dev", "read"):
        M.real, M.allowed = which, False
        asked: list = []

        def no(w, asked=asked):
            asked.append(w)
            raise build.Locked("no")
        monkeypatch.setattr(build, "gate", no)
        with pytest.raises(build.Locked):
            report.Run(M, Q)
        with pytest.raises(PermissionError):
            book.outcome(M, F.cases[0])
        assert asked == [which]
    monkeypatch.setattr(build, "gate", lambda w: None)
    assert report.Run(M, Q).claim["n"] == 265


def test_names_and_fixed_sentences():
    from types import SimpleNamespace
    good, bad = {"mean": 0.01, "p": 0.01}, {"mean": -0.01, "p": 0.9}
    for w, named in (("CONFIRMED", True), ("WORTH WATCHING", True), ("NOT SHOWN", False), ("AGAINST", False)):
        for lead in (good, bad):
            n = report.verdict(SimpleNamespace(word=lambda w=w: w, lead_later=lead, lead_like=lead), "step2")["name of a find"]
            assert (n != "no find, no name") == named


def test_the_page_says_what_it_is_not(monkeypatch, tmp_path):
    R = report.Run(*world.made_up(9, "dev"))
    one = report.write(R, "step1", tmp_path)[1]
    assert one.startswith("These years chose the idea; a pass is no evidence.") and "It holds only a part of the judged cases; its figure is not the claim." in one
    for w in ("WORTH WATCHING", "NOT SHOWN"):
        monkeypatch.setattr(R, "word", lambda w=w: w)
        two = report.write(R, "step2", tmp_path)[1]
        assert ("This is no proof." in two) == (w == "WORTH WATCHING") and "These years chose" not in two and ("no find, no name" in two) == (w == "NOT SHOWN")


def test_a_step_refuses_on_any_trace(monkeypatch, tmp_path):
    from bench import registry
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "s"))
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "r"))
    monkeypatch.setattr(build, "gate", lambda which: None)
    monkeypatch.setattr(build, "NOTES", tmp_path)
    monkeypatch.setattr(build, "load", lambda which: pytest.fail("tables were opened"))
    build.home().mkdir(parents=True)
    for f in (build.home() / "step2.json", tmp_path / "crypto-r02_newperp_step2.txt"):
        f.write_text("{}")
        with pytest.raises(build.Locked, match="once"):
            report.step("step2")
        f.unlink()
    assert build.traces("step2") == []
    from types import SimpleNamespace
    info = SimpleNamespace(team="t", candidate=cases.PLAN, hypothesis_id=cases.PLAN, params={}, purpose="dev", note="step1; x")
    registry.record_run(info, "d", "2021", None)
    assert build.traces("step1") == ["registry.csv"] and build.traces("step2") == []
    with pytest.raises(build.Locked, match="registry.csv"):
        report.step("step1")


def test_a_step_runs_once(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setattr(build, "frozen", lambda: True)
    monkeypatch.setattr(build, "changed", lambda: "")
    build.home().mkdir(parents=True)
    (build.home() / "step1.json").write_text('{"passed": false}')
    with pytest.raises(build.Locked, match="once"):
        report.step("step1")


def test_both_steps_from_the_command_to_the_files(monkeypatch, tmp_path):
    """The whole way of a step, with a made-up market in the place of the tables and every file in a folder of the test."""
    from bench import registry
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setattr(build, "NOTES", tmp_path)
    monkeypatch.setattr(build, "gate", lambda which: None)
    monkeypatch.setattr(build, "load", lambda which: world.made_up(11, which, 0.06)[0])
    monkeypatch.setattr(build, "frozen_rows", lambda: [{"sha256": "123", "commit": "abc"}])
    monkeypatch.setattr(build, "changed", lambda: "")
    assert not build.passed()
    run.main(["step1"])
    assert build.passed()
    run.main(["step2"])
    j = json.loads((build.home() / "step2.json").read_text())
    assert j["result"] in ("CONFIRMED", "WORTH WATCHING", "NOT SHOWN", "AGAINST") and j["name of a find"] and j["frozen"] == {"sha256": "123", "commit": "abc"} and j["build.py mended"] == ""
    text = (tmp_path / "crypto-r02_newperp_step2.txt").read_text()
    assert f"step2: {j['result']}" in text and "2025" in text
    d = registry.read()
    assert (d.purpose == "dev").sum() == 1 and (d.purpose == "locked").sum() == 1 and set(d.candidate) == {cases.PLAN}
    with pytest.raises(build.Locked, match="once"):
        run.main(["step2"])


def test_the_comparison_mode_knows_no_outcome():
    assert not {"outcome", "book", "report", "Run", "account"} & set(vars(compare))
    text = Path(compare.__file__).read_text().split('"""', 2)[2]
    assert "outcome" not in text and "2025" not in text and 'period("dev")' in text and 'period("read")' not in text


# ------------------------------------------------------------------ from raw zips to a case

def put(root: Path, key: str, f: pd.DataFrame, header: bool) -> None:
    p = root / "ext/crypto_archive/raw" / key
    p.parent.mkdir(parents=True, exist_ok=True)
    b = io.StringIO()
    f.to_csv(b, index=False, header=header)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(p.stem + ".csv", b.getvalue())


def test_raw_zips_to_a_case(monkeypatch, tmp_path):
    """Files as the archive has them: with and without a header, empty bars after an end, funding stamps 40 ms late, a `SETTLED` copy, a share, an index."""
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    ms = lambda t: (pd.DatetimeIndex(t).as_unit("ns").asi8 // 10**6)                            # noqa: E731
    ext = ["AAPLUSDT", "BTCDOMUSDT", "NEWUSDTSETTLED"]
    listing, names = {"A": [], "B": []}, [*OLD, "NEWUSDT", *ext]
    begin, end = pd.Timestamp("2020-12-01"), pd.Timestamp("2021-05-31 23:55")
    fine = pd.date_range(begin, end, freq="5min")
    new = pd.Timestamp("2021-03-10 05:00")
    fill = pd.Timestamp("2021-03-12 01:00")
    for n, s in enumerate(names):
        price = np.full(len(fine), 100.0)
        if s == "NEWUSDT":
            price[fine >= fill + pd.Timedelta(hours=48)] = 90.0
        f = pd.DataFrame({"open_time": fine, "close": price, "volume": 1.0 * (1e6 - 1e4 * n) / 288})
        if s.startswith("NEW"):
            f = f[f.open_time >= new]
        if s == "LLUSDT":
            f.loc[f.open_time >= "2021-01-05", "volume"] = 0.0                                  # ended, goes on printing
        for iv, rule in (("1h", "1h"), ("5m", "5min")):
            g = f.groupby(f.open_time.dt.floor(rule)).agg(close=("close", "last"), volume=("volume", "sum")).reset_index()
            q = g.volume * g.close
            k = pd.DataFrame({"open_time": ms(g.open_time), "open": g.close, "high": g.close, "low": g.close, "close": g.close, "volume": g.volume, "close_time": 0, "quote_volume": q, "count": 1,
                              "taker_buy_volume": g.volume / 2, "taker_buy_quote_volume": q / 2 * (1 + 4e-4), "ignore": 0})
            for m, x in k.groupby(g.open_time.dt.strftime("%Y-%m")):
                key = f"data/futures/um/monthly/klines/{s}/{iv}/{s}-{iv}-{m}.zip"
                put(tmp_path, key, x, header=m >= "2021-03")
                listing["A" if iv == "1h" else "B"].append(("um", "klines", iv, s, m, key))
        t = pd.date_range(max(begin, new if s.startswith("NEW") else begin).ceil("1h"), end, freq="1h")
        pay = pd.DataFrame({"calc_time": ms(t) + 40, "funding_interval_hours": 1, "last_funding_rate": np.where(t == fill, 0.5, np.where(t == fill + pd.Timedelta(days=7), 2e-3, 1e-5)) if s == "NEWUSDT" else 0.0})
        for m, x in pay.groupby(t.strftime("%Y-%m")):
            key = f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"
            put(tmp_path, key, x, header=True)
            listing["A"].append(("um", "fundingRate", "", s, m, key))
    plan = tmp_path / "ext/crypto_archive/plan"
    plan.mkdir(parents=True)
    for t, r in listing.items():
        pd.DataFrame(r, columns=["market", "kind", "interval", "symbol", "date", "key"]).to_csv(plan / f"files_{t}.csv.gz", index=False)
    pd.DataFrame({"market": "um", "symbol": names, "base": [s.split("USDT")[0] for s in names], "excluded": ["not_crypto" if s == "AAPLUSDT" else "" for s in names]}).to_csv(plan / "universe.csv", index=False)
    monkeypatch.setattr(build, "names", lambda: pd.DataFrame({"symbol": names, "first_month": "2021-03", "spot_first_month": ["2021-02" if s == "NEWUSDT" else "" for s in names], "in": ["in" if s == "NEWUSDT" else "" for s in names]}))
    Q = Period("dev", "2021-03-01", "2021-04-23", "2021-04-30", "2021-01-01")
    M = build.tables(Q, say=lambda *_: None)
    assert M.symbols == sorted([*OLD, "NEWUSDT"]) and M.age0[M.symbols.index("AAUSDT")] == 31 and M.first[0] == begin + pd.Timedelta(hours=1)
    assert M.real == "dev"
    monkeypatch.setattr(build, "gate", lambda which: None)
    R = report.Run(M, Q)
    r = only(R)
    assert R.M.day(R.F.cases[0].k) == fill.normalize() and M.known[R.F.cases[0].i] and [M.symbols[j] for j in R.F.cases[0].ten] == OLD[:10]
    assert r.short.price == pytest.approx(0.1) and r.short.spread == pytest.approx(4e-4 * 1.9)
    assert r.short.funding == pytest.approx(1e-5 * (48 + 0.9 * 119) + 0.9 * 2e-3)               # not the one 40 ms after the fill, but the one 40 ms after the exit
    build.save(M, build.home() / "dev")
    x = only(report.Run(build.read_tables("dev"), Q))
    assert x.net() == r.net() and not x.lost_file
    dry_run(monkeypatch, M, Q, tmp_path)
    monkeypatch.setattr(build, "made_by", lambda: "another")
    with pytest.raises(SystemExit, match="another program"):
        build.read_tables("dev")


def dry_run(monkeypatch, M, Q, tmp_path) -> None:
    """Every price is another, everything else stays, the bars fit together, and nothing is written outside the folder."""
    D = dry.made_up_prices(M)
    m = M.traded
    assert D.real == "" and M.real == "dev"
    assert (D.traded == m).all() and (D.close[m] != M.close[m]).all() and (D.high[m] >= D.close[m]).all() and (D.usd == M.usd).all() and (D.stamp == M.stamp).all()
    for i in range(M.N):
        f = M.funding[M.stamp[:, i], i]
        assert np.sort(np.abs(D.funding[M.stamp[:, i], i])) == pytest.approx(np.sort(np.abs(f - f.mean()) if len(f) else f)) and not D.funding[~M.stamp[:, i], i].any()
        for (a, c, h, g), (_, c0, _, g0) in zip(D.windows[i], M.windows.get(i, ()), strict=True):
            on = np.isfinite(c)
            assert (on == np.isfinite(c0)).all() and np.array_equal(g, g0, equal_nan=True) and (h[on] >= c[on]).all()
            r = np.arange(a // 12, (a + len(c)) // 12)
            full = np.isfinite(c.reshape(-1, 12)[:, 11])
            assert (c.reshape(-1, 12)[full, 11] == D.close[r[full], i]).all() and (np.nanmax(h.reshape(-1, 12)[full], axis=1) == D.high[r[full], i]).all()
    monkeypatch.setattr(dry, "period", lambda which: Q)
    out = tmp_path.parent / (tmp_path.name + "_scratch")
    for no in (tmp_path / "x", cases.ROOT / "x"):
        with pytest.raises(SystemExit, match="scratch only"):
            run.main(["dry", str(no)])
    there = build.home() / "step1.json"
    run.main(["dry", str(out)])
    assert not there.exists() and "QUANTDESK_NL_ROOT" not in os.environ
    assert (out / "crypto-r02_newperp_made_up_step1.txt").read_text().startswith("MADE-UP PRICES") and json.loads((out / "made_up_step1.json").read_text())["made-up prices"] is True
    assert (out / "docs/research/next-level/registry.csv").exists()
