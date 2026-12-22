"""Tests of the xs_premia rule on made-up data only (no file of the store is read).

    .venv/bin/python -m pytest -q scripts/nl/tests_xs_premia
"""

from __future__ import annotations

import itertools
import math
import re
import statistics
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import probes  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_xs_premia import futures_rule, rule, sessions  # noqa: E402
from tests_xs_premia.made_up import BUCKETS, SYN, days_of, etf_panel  # noqa: E402

NAN = np.nan
CELLS = [dict(momentum=m, vol=v, signals=s)
         for m, v, s in itertools.product(rule.MOMENTUM, rule.VOLS, rule.SIGNAL_SETS)]
PREREG = ROOT / "docs" / "research" / "next-level" / "prereg" / "xs_premia.md"



@pytest.fixture(scope="module")
def messy():
    """Late joiners, identical twins (rank ties), funds that never pay (yield ties) and a bucket
    that starts with two members."""
    return etf_panel(days=1500, seed=4, late=[(4, 400), (8, 900), (11, 700)],
                     twins=[(6, 5), (10, 9)], no_dividend=[2, 3])


# ------------------------------------------------------------------------ the frozen text
def front_matter():
    return yaml.safe_load(PREREG.read_text().split("---")[1])


def test_buckets_are_the_ones_of_the_frozen_text():
    assert rule.names_of(rule.ETF_BUCKETS) == front_matter()["universe"]
    assert [len(b.members) for b in rule.ETF_BUCKETS] == [19, 9, 7, 5]
    assert [b.signals for b in rule.ETF_BUCKETS] == [
        ("momentum", "value", "yield"), ("momentum", "value", "yield"), ("momentum", "yield"),
        ("momentum",)]
    text = " ".join(PREREG.read_text().split("**Replication, exact.**")[1].split("Signals")[0]
                    .split())
    listed = dict(re.findall(r"(equity|bonds|commodities|currencies) ([A-Z0-9_, ]+)[;.]", text))
    assert {b.name: ", ".join(b.members) for b in rule.FUTURES_BUCKETS} == listed
    assert [b.signals for b in rule.FUTURES_BUCKETS] == [
        ("momentum", "value", "yield"), ("momentum", "yield"), ("momentum",), ("momentum",)]
    grid = front_matter()["grid"]
    assert (tuple(grid["momentum"]), tuple(grid["vol"]), tuple(grid["signals"])) == (
        rule.MOMENTUM, rule.VOLS, rule.SIGNAL_SETS)


def test_constants_are_the_ones_of_the_frozen_text():
    r = rule.RULE
    # "F-k" is k-1 sessions before the row date d = F-1
    assert r["momentum_end"] == 22 - 1
    assert r["momentum_starts"] == {"m12": [253 - 1], "blend": [64 - 1, 127 - 1, 253 - 1]}
    assert r["value_start"] == 1282 - 1
    assert (r["min_returns"], r["min_returns_value"]) == (253, 1282)
    assert (r["yield_window"], r["cov_window"], r["tranches"]) == (252, 252, 4)
    assert r["vol_windows"] == {"sd_63": 63, "sd_252": 252}
    assert r["fill_sessions"] == [1, 6, 11, 16] and r["min_instruments"] == 8


# -------------------------------------------------------------------------- the calendar
def rows_of(days):
    calendar = sessions.etf_calendar(days)
    return days[sessions.fill_rows(days, calendar, rule.RULE["fill_sessions"])]


def test_rows_over_a_month_boundary_and_at_the_end_of_the_data():
    days = sessions.planned_sessions("2014-12-01", "2015-02-27")
    jan = [d.strftime("%m-%d") for d in rows_of(days) if pd.Timestamp("2014-12-31") <= d
           < pd.Timestamp("2015-01-30")]
    # January 2015: sessions 2,5,6,7,8,9,12,...,16,20,...; 1st = 2nd, 6th = 9th, 11th = 16th,
    # 16th = 26th (19th is Martin Luther King day); each row is the session before
    assert jan == ["12-31", "01-08", "01-15", "01-23"]
    for last, flagged in (("2015-01-08", True), ("2015-01-07", False), ("2014-12-31", True),
                          ("2015-01-23", True)):
        short = days[days <= last]
        assert (short[-1] in rows_of(short)) is flagged, last
    full = rows_of(days)
    for cut in (30, 41, 42, 43):  # the rows do not depend on where the data ends
        short = days[:cut]
        assert rows_of(short).equals(full[full <= short[-1]])


def test_planned_calendar_keeps_unannounced_closures_and_drops_days_of_mourning():
    planned = sessions.planned_sessions("2001-09-01", "2001-09-30")
    assert pd.Timestamp("2001-09-11") in planned and len(planned) == 19
    assert pd.Timestamp("2018-12-05") not in sessions.planned_sessions("2018-12-01",
                                                                      "2018-12-31")
    assert pd.Timestamp("2012-10-29") in sessions.planned_sessions("2012-10-01", "2012-10-31")
    assert pd.Timestamp("2021-06-18") in sessions.planned_sessions("2021-06-01", "2021-06-30")
    assert pd.Timestamp("1997-01-20") in sessions.planned_sessions("1997-01-01", "1997-01-31")
    # data with the closure: the order for the closed 6th session is written the day before it
    data = planned.drop(sessions.unplanned_closures()[:4])
    assert pd.Timestamp("2001-09-10") in rows_of(data)
    with pytest.raises(ValueError, match="not NYSE sessions"):
        sessions.etf_calendar(pd.DatetimeIndex(["2001-09-07", "2001-09-08"]))


def test_futures_calendar_counts_the_reference_dates():
    days = sessions.planned_sessions("2015-01-02", "2015-01-09")
    extra = days.append(pd.DatetimeIndex(["2015-01-19", "2015-01-20"]))  # a date NYSE lacks
    numbers = sessions.next_session_numbers(extra, sessions.futures_calendar(extra))
    assert list(numbers) == [2, 3, 4, 5, 6, 7, 8, 9]  # after the last date NYSE goes on


# ------------------------------------------------------------------- F-1, F-22, F-253, F-1282
def test_index_mapping_of_the_signals():
    days = 1400
    levels = np.column_stack([1000.0 + np.arange(days)] * 3)
    price = np.column_stack([5000.0 + 2 * np.arange(days)] * 3)
    index = days_of(days)
    inputs = rule.Inputs(index, ["SYN0", "SYN1", "SYN2"], levels, price,
                         lambda i: np.full(3, float(i)))
    d = 1350  # the row date: F = d + 1, so "close of F-k" is row d + 1 - k
    close_of = lambda table, k: table[d + 1 - k, 0]  # noqa: E731
    got = rule.raw_signals(inputs, d, "m12")
    assert got["momentum"][0, 0] == close_of(levels, 22) / close_of(levels, 253) - 1
    assert got["value"][0] == -(close_of(price, 22) / close_of(price, 1282) - 1)
    assert got["yield"][0] == d  # asked for at the row date itself
    blend = rule.raw_signals(inputs, d, "blend")["momentum"]
    for row, k in zip(blend, (64, 127, 253), strict=True):
        assert row[0] == close_of(levels, 22) / close_of(levels, k) - 1
    # joining: 253 returns through F-1 (row 253), the value signal at 1,282 (row 1282)
    for row, momentum, value in ((252, False, False), (253, True, False), (1281, True, False),
                                 (1282, True, True)):
        got = rule.raw_signals(inputs, row, "m12")
        assert bool(np.isfinite(got["momentum"][0, 0])) is momentum, row
        assert bool(np.isfinite(got["value"][0])) is value, row
        assert bool(np.isfinite(got["yield"][0])) is momentum, row


def test_yield_window_and_split_adjusted_dividends():
    index = days_of(600)
    close = pd.DataFrame(50.0, index=index, columns=SYN[:3])
    paid = pd.DataFrame(0.0, index=index, columns=SYN[:3])
    paid.iloc[[300 - 252, 300 - 251, 300, 301]] = 1.0
    panel = synthetic_panel(close.copy(), extra={"close": close, "dividend": paid})
    # the 252 sessions through row 300 are rows 49..300: the payment on row 48 is out
    assert rule.etf_inputs(panel).yields(300)[0] == pytest.approx(2.0 / 50.0)
    assert np.isnan(rule.etf_inputs(panel).yields(250)).all()


# --------------------------------------------------------------------- one bucket by hand
def hadamard(n=8):
    out = np.array([[1.0]])
    while len(out) < n:
        out = np.block([[out, out], [out, -out]])
    return out


def test_ranks_z_k_u_and_scaling_by_hand():
    momentum = rule.rank_scores(np.array([0.10, 0.05, 0.05, -0.02]))
    np.testing.assert_allclose(momentum, [1.0, 0.0, 0.0, -1.0])  # ranks 4, 2.5, 2.5, 1
    value = rule.rank_scores(np.array([NAN, 1.0, 2.0, 3.0]))
    np.testing.assert_allclose(value, [NAN, -1.0, 0.0, 1.0])
    scores = np.array([momentum, value])
    # z = 1, mean(0, -1), mean(0, 0), mean(-1, 1) = 1, -0.5, 0, 0
    sd = np.array([0.01, 0.02, 0.01, 0.04])
    # sum z/s = 100 - 25 = 75, sum 1/s = 100 + 50 + 100 + 25 = 275
    k = 75.0 / 275.0
    u = np.array([(1 - k) / 0.01, (-0.5 - k) / 0.02, (0 - k) / 0.01, (0 - k) / 0.04])
    assert u.sum() == pytest.approx(0.0, abs=1e-12)
    window = hadamard()[:, 1:5] * sd  # orthogonal columns with mean 0: a diagonal covariance
    vol = math.sqrt(sum(u**2 * sd**2) * 8 / 7)
    got = rule.bucket_weights(scores, sd, window)
    np.testing.assert_allclose(got, u / vol, rtol=1e-12)
    assert float(got @ np.cov(window, rowvar=False) @ got) == pytest.approx(1.0)


def test_small_bucket_equal_z_and_missing_signals():
    sd, window = np.full(3, 0.01), hadamard()[:, 1:4] * 0.01
    two = np.array([[-1.0, 1.0, NAN]])
    assert rule.bucket_weights(two, sd, window) is None  # fewer than 3 members with a z
    # opposite ranks cancel: every z is 0, the bucket has no weight (no division of noise)
    opposite = np.array([[-1.0, 0.0, 1.0], [1.0, 0.0, -1.0]])
    assert rule.bucket_weights(opposite, sd, window) is None
    assert np.isnan(rule.rank_scores(np.array([1.0, NAN, NAN]))).all()  # n < 2: missing
    np.testing.assert_allclose(rule.rank_scores(np.array([2.0, NAN, 1.0])), [1.0, NAN, -1.0])
    # a member without any signal is out: the other three share the bucket
    four = np.array([[-1.0, NAN, 0.0, 1.0]])
    got = rule.bucket_weights(four, np.full(4, 0.01), hadamard()[:, 1:5] * 0.01)
    assert got[1] == 0 and got[0] == pytest.approx(-got[3]) and got[3] > 0


def test_blend_ranks_three_horizons_and_ranks_again():
    horizons = np.array([[0.1, 0.2, 0.3, 0.5], [0.3, 0.2, 0.1, NAN], [0.0, 0.5, 0.2, 0.9]])
    # the fourth lacks a horizon; ranks of the other three: (1,3,1) (2,2,3) (3,1,2), means
    # 5/3, 7/3, 2, ranked again 1, 3, 2
    np.testing.assert_allclose(rule.momentum_scores(horizons), [-1.0, 1.0, 0.0, NAN])
    np.testing.assert_allclose(rule.momentum_scores(horizons[:1]), rule.rank_scores(horizons[0]))


def test_tranche_average_by_hand():
    targets = np.array([[4.0], [8.0], [0.0], [0.0], [0.0], [8.0]])
    got = rule.tranche_average(targets, 4)[:, 0]
    # all four = 4; then slots 1, 2, 3, 0, 1 are replaced
    np.testing.assert_allclose(got, [4.0, 5.0, 4.0, 3.0, 2.0, 2.0])


# --------------------------------------------------------- the slow version, from the text
def slow_rank(values: dict) -> dict:
    n = len(values)
    if n < 2:
        return {}
    out = {}
    for name, v in values.items():
        rank = sum(w < v for w in values.values()) + (sum(w == v for w in values.values()) + 1) / 2
        out[name] = 2 * (rank - 1) / (n - 1) - 1
    return out


def slow_book(panel, buckets, momentum, vol, signals):
    """Plain loops written from the text; returns {row date: book} and the tranche targets."""
    names = list(panel.prices.columns)
    dates = list(panel.prices.index)
    table = {"tr": panel.prices, "p": panel.extra["close"], "div": panel.extra["dividend"]}
    col = {key: {n: list(frame[n]) for n in names} for key, frame in table.items()}
    first = {n: next(t for t, v in enumerate(col["tr"][n]) if not math.isnan(v)) for n in names}
    ret = {n: [None if t <= first[n] else col["tr"][n][t] / col["tr"][n][t - 1] - 1
               for t in range(len(dates))] for n in names}
    calendar = list(sessions.planned_sessions(dates[0].replace(day=1),
                                              dates[-1] + pd.Timedelta(days=45)))
    number, count = {}, {}
    for day in calendar:
        count[(day.year, day.month)] = count.get((day.year, day.month), 0) + 1
        number[day] = count[(day.year, day.month)]
    books, tranches, slots, k = {}, {}, None, 0
    for t, date in enumerate(dates):
        upcoming = next(day for day in calendar if day > date)
        if number[upcoming] not in (1, 6, 11, 16):
            continue
        joined = [n for n in names if t - first[n] >= 253]
        if slots is None and len(joined) < 8:
            continue
        book = {n: 0.0 for n in names}
        for bucket in buckets:
            members = [n for n in bucket.members if n in joined]
            tr, p = col["tr"], col["p"]
            qs = []
            if momentum == "m12":
                qs.append(slow_rank({n: tr[n][t - 21] / tr[n][t - 252] - 1 for n in members}))
            else:
                ranks = {n: [] for n in members}
                for back in (63, 126, 252):
                    got = slow_rank({n: tr[n][t - 21] / tr[n][t - back] - 1 for n in members})
                    for n, q in got.items():  # back from q to the rank
                        ranks[n].append(round((q + 1) * (len(got) - 1) + 2) / 2)
                qs.append(slow_rank({n: sum(r) / 3 for n, r in ranks.items() if len(r) == 3}))
            if "value" in bucket.signals:
                qs.append(slow_rank({n: -(p[n][t - 21] / p[n][t - 1281] - 1) for n in members
                                     if t - first[n] >= 1282}))
            if "yield" in bucket.signals and signals == "with_yield":
                qs.append(slow_rank({n: sum(col["div"][n][t - 251 : t + 1]) / p[n][t]
                                     for n in members}))
            z, sd = {}, {}
            for n in members:
                have = [q[n] for q in qs if n in q]
                if have:
                    z[n] = sum(have) / len(have)
                    window = {"sd_63": 63, "sd_252": 252}[vol]
                    sd[n] = statistics.stdev(ret[n][t - window + 1 : t + 1])
            if len(z) < 3 or max(z.values()) - min(z.values()) <= 1e-12:
                continue
            level = sum(z[n] / sd[n] for n in z) / sum(1 / sd[n] for n in z)
            u = {n: (z[n] - level) / sd[n] for n in z}
            x = {n: ret[n][t - 251 : t + 1] for n in z}
            x = {n: [v - sum(row) / 252 for v in row] for n, row in x.items()}
            variance = sum(u[a] * u[b] * math.fsum(i * j for i, j in zip(x[a], x[b],
                                                                        strict=True)) / 251
                           for a in z for b in z)
            for n in z:
                book[n] = u[n] / math.sqrt(variance)
        total = sum(abs(v) for v in book.values())
        target = [book[n] / total if total > 0 else 0.0 for n in names]
        if slots is None:
            slots = [target] * 4
        else:
            k += 1
            slots[k % 4] = target
        tranches[date] = target
        books[date] = [sum(s[j] for s in slots) / 4 for j in range(len(names))]
    frame = partial(pd.DataFrame.from_dict, orient="index", columns=names)
    return frame(books), frame(tranches)


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: "-".join(c.values()))
def test_fast_equals_slow_in_all_eight_cells(messy, cell):
    book = rule.etf_book(messy, buckets=BUCKETS, **cell)
    want, targets = slow_book(messy, BUCKETS, **cell)
    assert len(want) > 150
    pd.testing.assert_index_equal(book.weights.index, want.index, check_names=False)
    np.testing.assert_allclose(book.tranches.to_numpy(), targets.to_numpy(), atol=1e-9)
    np.testing.assert_allclose(book.weights.to_numpy(), want.to_numpy(), atol=1e-9)
    # the made-up data reaches every branch
    assert book.weighted["a"].mean() > 0.9 and not book.weighted["d"].any()
    assert 0 < book.weighted["c"].mean() < 1


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: "-".join(c.values()))
def test_every_tranche_sums_to_zero_with_gross_one(messy, cell):
    book = rule.etf_book(messy, buckets=BUCKETS, **cell)
    t = book.tranches
    np.testing.assert_allclose(t.sum(axis=1), 0.0, atol=1e-10)
    np.testing.assert_allclose(t.abs().sum(axis=1), 1.0, atol=1e-10)
    np.testing.assert_allclose(t.clip(lower=0).sum(axis=1), 0.5, atol=1e-10)
    for bucket in BUCKETS:
        np.testing.assert_allclose(t[list(bucket.members)].sum(axis=1), 0.0, atol=1e-10)
    np.testing.assert_allclose(book.weights.sum(axis=1), 0.0, atol=1e-10)
    assert (book.weights.abs().sum(axis=1) <= 1 + 1e-10).all()  # the mean is not rescaled
    assert (book.weights.abs().sum(axis=1) < 0.999).any()


def test_buckets_have_equal_expected_volatility(messy):
    inputs = rule.etf_inputs(messy)
    book = rule.etf_book(messy, "m12", "sd_63", "with_yield", buckets=BUCKETS)
    day = book.tranches.index[-1]
    i = inputs.index.get_loc(day)
    window = inputs.returns[i - 251 : i + 1]
    vols = []
    for name in np.array(["a", "b", "c"])[book.weighted.loc[day].to_numpy()[:3]]:
        cols = [SYN.index(m) for b in BUCKETS if b.name == name for m in b.members]
        w = book.tranches.loc[day].to_numpy()[cols]
        vols.append(math.sqrt(w @ np.cov(window[:, cols], rowvar=False) @ w))
    assert len(vols) >= 2
    np.testing.assert_allclose(vols, vols[0], rtol=1e-10)


# ----------------------------------------------------------------------- joining and start
def test_rows_start_with_eight_instruments():
    panel = etf_panel(days=700, seed=2, names=SYN[:9], late=[(7, 100), (8, 420)])
    buckets = (rule.Bucket("a", ("momentum",), tuple(SYN[:9])),)
    weights = rule.signal(panel, "m12", "sd_63", "with_yield", buckets=buckets)
    rows = rows_of(panel.prices.index)
    joined = panel.prices.index[100 + 253]  # the eighth has 253 returns there
    assert weights.index[0] == rows[rows >= joined][0]
    # the ninth joins later: no weight before its first tranche, some after
    ninth = panel.prices.index[420 + 253]
    assert (weights.loc[: ninth - pd.Timedelta(days=1), SYN[8]] == 0).all()
    assert (weights.loc[ninth:, SYN[8]] != 0).any()


def test_a_late_etf_enters_at_253_returns_and_its_value_at_1282():
    panel = etf_panel(days=1500, seed=9, late=[(4, 30)])
    inputs = rule.etf_inputs(panel)
    for row, momentum, value in ((282, False, False), (283, True, False), (1311, True, False),
                                 (1312, True, True)):
        raw = rule.raw_signals(inputs, row, "blend")
        assert bool(np.isfinite(raw["momentum"][:, 4]).all()) is momentum, row
        assert bool(np.isfinite(raw["value"][4])) is value, row
    book = rule.etf_book(panel, "blend", "sd_252", "with_yield", buckets=BUCKETS)
    first = book.tranches.index[book.tranches[SYN[4]] != 0][0]
    rows = rows_of(panel.prices.index)
    assert first == rows[rows >= panel.prices.index[283]][0]


# --------------------------------------------------------------------------- the probes
@pytest.mark.parametrize("cell", CELLS, ids=lambda c: "-".join(c.values()))
def test_look_ahead_probe(messy, cell):
    got = probes.lookahead(partial(rule.signal, buckets=BUCKETS), messy, cell, cuts=6)
    assert got.ok, got.message()
    assert not got.not_probed and not got.errors
    assert got.reacts_to["prices"] and got.reacts_to["dividend"] is (cell["signals"]
                                                                    == "with_yield")
    assert got.reacts_to["close"]
    assert not [w for w in got.warnings if "data ends" in w]


@pytest.mark.parametrize("leak", ["returns", "dividends"])
def test_a_planted_look_ahead_is_caught(messy, monkeypatch, leak):
    real = rule.etf_inputs

    def leaky(panel, params=rule.RULE):
        if leak == "returns":  # the next day's return enters volatility and covariance
            got = real(panel, params)
            got.returns[:-1] = got.returns[1:].copy()
            return got
        ahead = {**panel.extra, "dividend": panel.extra["dividend"].shift(-1)}
        return real(type("P", (), {"prices": panel.prices, "extra": ahead})(), params)

    monkeypatch.setattr(rule, "etf_inputs", leaky)
    got = probes.lookahead(partial(rule.signal, buckets=BUCKETS), messy, CELLS[0], cuts=6)
    assert not got.passed and "LOOK-AHEAD" in got.message()


# ---------------------------------------------------------------------- futures: the inputs
def contract_frame(price, carry, price_contract, carry_contract, forward=None,
                   forward_contract=None, index=None):
    n = len(price)
    return pd.DataFrame(
        {"price": price, "price_contract": price_contract, "carry": carry,
         "carry_contract": carry_contract,
         "forward": forward if forward is not None else [NAN] * n,
         "forward_contract": forward_contract or [None] * n},
        index=index if index is not None else days_of(n))


def test_carry_yield_formula_and_sign():
    frame = contract_frame(
        price=[100.0, 100.0, 100.0, 100.0, -1.0, 100.0],
        carry=[101.0, 101.0, 101.0, NAN, 101.0, 99.0],
        price_contract=["20240300", "20240600", "20240300", "20240300", "20240300", "20241200"],
        carry_contract=["20240600", "20240300", "20240300", "20240600", "20240600", "20250300"])
    got = futures_rule.carry_yield(frame)
    # carry contract later and dearer: negative carry; carry contract nearer and dearer: positive
    assert got.iloc[0] == pytest.approx(0.01 * 12 / -3)
    assert got.iloc[1] == pytest.approx(0.01 * 12 / 3)
    assert got.iloc[2:5].isna().all()  # one month, no carry price, a price at or below zero
    assert got.iloc[5] == pytest.approx(-0.01 * 12 / -3)
    np.testing.assert_allclose(
        futures_rule.contract_month(pd.Series(["20240300", None])), [2024 * 12 + 3, NAN])


def test_chained_level_rolls_and_off_calendar_moves():
    index = pd.DatetimeIndex(["2015-01-02", "2015-01-05", "2015-01-06", "2015-01-07",
                              "2015-01-10", "2015-01-12", "2015-01-13"])
    frame = contract_frame(
        price=[100.0, 110.0, 50.0, 55.0, 66.0, 66.0, 80.0],
        carry=[NAN] * 7, price_contract=["A", "A", "B", "B", "B", "B", "C"],
        carry_contract=[None] * 7, forward=[NAN, 40.0, NAN, NAN, NAN, NAN, NAN],
        forward_contract=[None, "B", None, None, None, None, None], index=index)
    calendar = pd.DatetimeIndex(["2015-01-02", "2015-01-05", "2015-01-06", "2015-01-07",
                                 "2015-01-08", "2015-01-12", "2015-01-13", "2015-01-14"])
    level = futures_rule.signal_level(frame, calendar)
    # +10%, the roll linked through the forward (50/40), +10%, the 8th carried, Saturday's +20%
    # booked on the 12th, the roll without a forward counts 0, the last day carried
    want = [1.0, 1.1, 1.375, 1.5125, 1.5125, 1.815, 1.815, 1.815]
    np.testing.assert_allclose(level.to_numpy(), want)
    assert list(futures_rule.unlinked_dates(frame)) == [pd.Timestamp("2015-01-13")]
    late = futures_rule.signal_level(frame.iloc[2:], calendar)
    assert late.iloc[:2].isna().all() and late.iloc[2] == 1.0


def test_futures_yield_is_the_mean_of_the_values_of_the_last_63_sessions():
    index = days_of(200)
    prices = pd.DataFrame(100.0, index=index, columns=["SYN0", "SYN1"])
    carry = pd.DataFrame(NAN, index=index, columns=["SYN0", "SYN1"])
    carry.iloc[[50, 100, 130], 0] = [1.0, 2.0, 6.0]
    inputs = futures_rule.futures_inputs(synthetic_panel(prices, extra={"carry_yield": carry}))
    assert inputs.yields(130)[0] == pytest.approx(4.0)  # rows 68..130: 2 and 6
    assert inputs.yields(112)[0] == pytest.approx(1.5)  # rows 50..112
    assert inputs.yields(193)[0] != inputs.yields(193)[0]  # none in rows 131..193: missing
    assert np.isnan(inputs.yields(130)[1])
    assert inputs.value is inputs.levels  # value on the chained index


def futures_panel(days=1500, seed=1):
    """Made-up chained indices and daily carry yields for the small universe."""
    index = days_of(days)
    rng = np.random.default_rng(seed)
    levels = pd.DataFrame(np.cumprod(1 + rng.normal(0, 0.01, (days, len(SYN))), axis=0),
                          index=index, columns=SYN)
    levels.iloc[:300, 4] = NAN
    carry = pd.DataFrame(rng.normal(0, 0.05, (days, len(SYN))), index=index, columns=SYN)
    carry = carry.mask(rng.random(carry.shape) < 0.4)
    carry.iloc[:, 7] = NAN  # a market that never has a carry price
    return synthetic_panel(levels, extra={"carry_yield": carry})


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: "-".join(c.values()))
def test_futures_form_is_the_same_rule_and_passes_the_probe(cell):
    panel = futures_panel()
    book = futures_rule.futures_book(panel, buckets=BUCKETS, **cell)
    assert len(book.weights) > 150
    np.testing.assert_allclose(book.tranches.sum(axis=1), 0.0, atol=1e-10)
    np.testing.assert_allclose(book.tranches.abs().sum(axis=1), 1.0, atol=1e-10)
    signal = partial(futures_rule.signal, buckets=BUCKETS)
    got = probes.lookahead(signal, panel, cell, cuts=5)
    assert got.ok, got.message()
    assert not got.errors and got.reacts_to["prices"]
    assert got.reacts_to["carry_yield"] is (cell["signals"] == "with_yield")


def test_without_yield_leaves_a_momentum_bucket_and_value():
    panel = futures_panel()
    both = [futures_rule.signal(panel, "m12", "sd_63", s, buckets=BUCKETS)
            for s in rule.SIGNAL_SETS]
    changed = panel.extra["carry_yield"] * -1
    flipped = synthetic_panel(panel.prices, extra={"carry_yield": changed})
    again = [futures_rule.signal(flipped, "m12", "sd_63", s, buckets=BUCKETS)
             for s in rule.SIGNAL_SETS]
    pd.testing.assert_frame_equal(both[1], again[1])
    assert not np.allclose(both[0].to_numpy(), again[0].to_numpy())
    # bucket c (momentum only) does not see the yield at all
    pd.testing.assert_frame_equal(
        futures_rule.futures_book(panel, "m12", "sd_63", "with_yield",
                                  buckets=BUCKETS[2:3] + (rule.Bucket("x", ("momentum",),
                                                                      tuple(SYN[:8])),)).weights,
        futures_rule.futures_book(panel, "m12", "sd_63", "without_yield",
                                  buckets=BUCKETS[2:3] + (rule.Bucket("x", ("momentum",),
                                                                      tuple(SYN[:8])),)).weights)
