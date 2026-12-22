"""Tests of ind_trend on made-up data only (no file of the store is read).

    .venv/bin/python -m pytest -q scripts/nl/tests_ind_trend
"""

from __future__ import annotations

import math
import shutil
import statistics
import subprocess
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg, probes, registry  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_ind_trend import data, report, rule, run_dev, run_locked  # noqa: E402

GRID = {"rule": list(rule.RULES), "sizing": list(rule.SIZINGS)}
FREE = engine.Costs(bps=0.0, borrow_bps=0.0, financing_spread=0.0)
NAN = np.nan


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry or read log."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


# ------------------------------------------------------------------------------ made-up data
def walk(days=700, columns=4, seed=0, vol=0.015, drift=0.0004, holes=(), late=(), start=None):
    """Random-walk returns. ``holes``: (column, row) without a return; ``late``: (column, rows)
    without returns at the start."""
    index = pd.bdate_range(start or "2000-01-03", periods=days)
    r = np.random.default_rng(seed).normal(drift, vol, (days, columns))
    out = pd.DataFrame(r, index=index, columns=[f"SYN{i}" for i in range(columns)])
    for column, row in holes:
        out.iloc[row, column] = NAN
    for column, rows in late:
        out.iloc[:rows, column] = NAN
    return out


def panel_of(returns, rf=0.0, market=True):
    level = {"market": data.chain(returns.mean(axis=1).to_frame("m"))["m"]} if market else {}
    return synthetic_panel(data.chain(returns), pd.Series(rf, index=returns.index), extra=level)


@pytest.fixture(scope="module")
def mixed_panel():
    """Holes (before and after availability) and a late column."""
    returns = walk(days=900, columns=5, seed=3, holes=[(1, 100), (1, 450), (1, 451), (2, 700)],
                   late=[(3, 200)])
    return panel_of(returns)


# ---------------------------------------------------------------- the channel, by hand
def test_channel_bands_by_hand():
    closes = np.array([10.0, 12.0, 11.0, 15.0, 14.0])[:, None]
    upper, lower = rule.channel_bands(closes, 2, 3)
    # n=2 needs 2 changes (3 closes); upper = min(max of 2 closes, EMA_2 + 2.8 MAC_2)
    assert np.isnan(upper[:2]).all() and np.isnan(lower[:3]).all()
    np.testing.assert_allclose(upper[2:, 0], [12.0, 15.0, 15.0])
    np.testing.assert_allclose(lower[3:, 0], [11.0, 11.0])
    # 21 closes of 100, then 200: the EMA term binds
    jump = np.r_[np.full(21, 100.0), 200.0][:, None]
    upper, lower = rule.channel_bands(jump, 20, 20)
    ema = 100 + 2 / 21 * 100
    assert upper[-1, 0] == pytest.approx(ema + 2.8 * 100 / 20)
    assert lower[-1, 0] == pytest.approx(max(100.0, ema - 2.8 * 100 / 20))


def test_channel_state_machine_entry_ratchet_exit_reentry():
    price = np.array([10, 11, 12, 12.5, 11, 10.5, 9.8, 12, 13, 12])[:, None]
    upper = np.array([NAN, 12, 12, 12, 12, 13, 13, 13, 13, 13])[:, None]
    lower = np.array([NAN, NAN, 8, 9, 10, 9, 9, 9, 9, 9])[:, None]
    got = rule.channel_machine(price, upper, lower)[:, 0]
    # t2 enters (12 >= upper(1)), stop 8 -> 9 -> 10; lower falls to 9 at t5 but the stop stays 10,
    # so 9.8 leaves at t6 (without the ratchet it would not); t8 enters again
    np.testing.assert_array_equal(got, [NAN, NAN, 1, 1, 1, 1, 0, 0, 1, 1])


def test_channel_one_change_a_day_and_no_exit_on_entry_day():
    # t2 enters although the stop lower(2)=15 is above the price: no exit check on that day.
    # t3 leaves (12 <= 15) and, though 12 >= upper(2)=11, does not enter again before t4.
    price = np.array([10, 11, 12, 12, 12])[:, None]
    upper = np.array([NAN, 11, 11, 11, 11])[:, None]
    lower = np.array([NAN, NAN, 15, 15, 15])[:, None]
    got = rule.channel_machine(price, upper, lower)[:, 0]
    np.testing.assert_array_equal(got, [NAN, NAN, 1, 0, 1])


def test_return_signs_and_average_by_hand():
    closes = np.full(253, 100.0)
    closes[-1 - 126], closes[-1 - 63], closes[-1 - 21], closes[-1] = 90.0, 120.0, 100.0, 110.0
    # returns over 21, 63, 126, 252: +10%, -8.3%, +22%, +10%
    state = rule.return_signs_state(closes[:, None], np.zeros(253))
    assert np.isnan(state[:252]).all() and state[252, 0] == 0.75
    # T-bills of 0.1% a day earn 28.6% over 252 sessions: the last flag goes
    assert rule.return_signs_state(closes[:, None], np.full(253, 0.001))[252, 0] == 0.5
    above = np.r_[np.full(199, 100.0), 101.0, 90.0][:, None]
    np.testing.assert_array_equal(rule.average_state(above)[-3:, 0], [NAN, 1, 0])


def test_vol_63_and_sizing():
    returns = np.random.default_rng(1).normal(0, 0.01, (80, 2))
    returns[0] = NAN
    sd = rule.vol_63(returns)
    assert np.isnan(sd[:63]).all()
    assert sd[-1, 1] == pytest.approx(statistics.stdev(returns[-63:, 1]))
    available = np.array([[True, True, False]])
    np.testing.assert_allclose(rule.sizes("equal", available, None), [[0.5, 0.5, 0]])
    w = rule.sizes("inverse_vol", available, np.array([[0.01, 0.03, 0.02]]))
    np.testing.assert_allclose(w, [[0.75, 0.25, 0]])
    # a constant series has no inverse volatility and gets nothing
    w = rule.sizes("inverse_vol", available, np.array([[0.0, 0.03, 0.02]]))
    np.testing.assert_allclose(w, [[0.0, 1.0, 0]])


# ------------------------------------------------------- the five rules against brute force
def brute_states(name, column, rf):
    """Plain loops, written from the text: state per day (NaN = none)."""
    carried, last = [], None
    for value in column:
        last = value if not math.isnan(value) else last
        carried.append(last)
    first = next(i for i, v in enumerate(carried) if v is not None)
    p, n_days = carried, len(carried)
    out = [NAN] * n_days
    if name == "average_200":
        for t in range(first + 199, n_days):
            out[t] = float(p[t] > sum(p[t - 199:t + 1]) / 200)
    elif name == "return_signs":
        for t in range(first + 252, n_days):
            flags = []
            for look in (21, 63, 126, 252):
                bill = 1.0
                for k in range(t - look + 1, t + 1):
                    bill *= 1 + rf[k]
                flags.append(float(p[t] / p[t - look] - 1 > bill - 1))
            out[t] = sum(flags) / 4
    else:
        n, m = {"channel_20_40": (20, 40), "channel_40_80": (40, 80),
                "channel_80_160": (80, 160)}[name]

        def ema(span):
            e, seq = None, [None] * n_days
            for t in range(first, n_days):
                e = p[t] if e is None else 2 / (span + 1) * p[t] + (1 - 2 / (span + 1)) * e
                seq[t] = e
            return seq

        def mac(t, k):
            return sum(abs(p[i] - p[i - 1]) for i in range(t - k + 1, t + 1)) / k

        e_n, e_m = ema(n), ema(m)

        def upper(t):
            if t - n < first:
                return None
            return min(max(p[t - n + 1:t + 1]), e_n[t] + 2.8 * mac(t, n))

        def lower(t):
            if t - m < first:
                return None
            return max(min(p[t - m + 1:t + 1]), e_m[t] - 2.8 * mac(t, m))

        inside, stop = False, None
        for t in range(first + 1, n_days):
            up, low = upper(t - 1), lower(t)
            if up is None or low is None:
                continue
            if inside:
                if p[t] <= stop:
                    inside = False
                else:
                    stop = max(stop, low)
            elif p[t] >= up:
                inside, stop = True, low
            out[t] = float(inside)
    return np.array(out)


@pytest.mark.parametrize("name", rule.RULES)
@pytest.mark.parametrize("seed", [0, 1])
def test_rules_against_brute_force(name, seed):
    returns = walk(days=600, columns=3, seed=seed, holes=[(1, 90), (1, 300), (1, 301), (1, 450)],
                   late=[(2, 120)])
    prices = data.chain(returns)
    rf = np.random.default_rng(9).uniform(0, 0.0002, len(prices))
    closes, _ = rule.carried_closes(prices)
    got = rule.states_of(name, closes, rf)
    for j in range(3):
        want = brute_states(name, prices.iloc[:, j].to_numpy(), rf)
        np.testing.assert_allclose(got[:, j], want, atol=1e-12, equal_nan=True,
                                   err_msg=f"{name} column {j}")
    assert 0 < np.nanmean(got) < 1  # the paths exercise both states


def brute_weights(prices, rf, name, sizing, source, market):
    """The whole signal in plain loops: state, availability, sizes, band, drift, rows."""
    days, n = prices.shape
    carried = np.empty((days, n))
    for j in range(n):
        last = NAN
        for t in range(days):
            last = prices.iat[t, j] if not math.isnan(prices.iat[t, j]) else last
            carried[t, j] = last
    if source == "always_on":
        states = [np.ones(days)] * n
    elif source == "market":
        states = [brute_states(name, market.to_numpy(), rf)] * n
    else:
        states = [brute_states(name, prices.iloc[:, j].to_numpy(), rf) for j in range(n)]
    held, row, rows = [0.0] * n, None, {}
    for d in range(days):
        ret = [0.0 if d == 0 or math.isnan(carried[d - 1, j]) else
               carried[d, j] / carried[d - 1, j] - 1 for j in range(n)]
        total = sum(held[j] * ret[j] for j in range(n))
        drift = [held[j] * (1 + ret[j]) / (1 + total) for j in range(n)]
        held = [drift[j] if row is None or math.isnan(prices.iat[d, j]) else row[j]
                for j in range(n)]
        available = [sum(not math.isnan(v) for v in prices.iloc[:d + 1, j]) - 1 >= 260
                     for j in range(n)]
        inverse = {}
        for j in range(n):
            if available[j] and sizing == "inverse_vol":
                window = [carried[k, j] / carried[k - 1, j] - 1 for k in range(d - 62, d + 1)]
                inverse[j] = 1 / statistics.stdev(window)
        target, changed = [], []
        for j in range(n):
            s = states[j][d]
            size = 0.0
            if available[j]:
                size = 1 / sum(available) if sizing == "equal" \
                    else inverse[j] / sum(inverse.values())
            target.append(0.0 if math.isnan(s) else s * size)
            before = states[j][d - 1] if d else NAN
            changed.append(not math.isnan(s) and not math.isnan(before) and s != before)
        trade = [(changed[j] or abs(target[j] - held[j]) > 0.2 * target[j])
                 and not (target[j] == 0 and held[j] == 0) for j in range(n)]
        row = None
        if any(trade):
            row = [target[j] if trade[j] else held[j] for j in range(n)]
            if sum(row) > 1:
                row = [v / sum(row) for v in row]
            rows[prices.index[d]] = row
    return pd.DataFrame.from_dict(rows, orient="index", columns=prices.columns)


@pytest.mark.parametrize("name,sizing,source", [
    ("channel_20_40", "inverse_vol", "own"), ("channel_80_160", "equal", "own"),
    ("return_signs", "inverse_vol", "own"), ("average_200", "equal", "own"),
    ("channel_40_80", "equal", "market"), ("average_200", "inverse_vol", "always_on")])
def test_signal_against_brute_force(name, sizing, source):
    returns = walk(days=560, columns=3, seed=5, vol=0.02, holes=[(1, 100), (1, 400), (0, 455)],
                   late=[(2, 40)])
    panel = panel_of(returns, rf=0.0001)
    got = rule.signal(panel, name, sizing, source)
    want = brute_weights(panel.prices, panel.rf.to_numpy(), name, sizing, source,
                         panel.extra["market"])
    assert len(want) > 3
    pd.testing.assert_index_equal(got.index, want.index, check_names=False)
    np.testing.assert_allclose(got.to_numpy(), want.to_numpy(), atol=1e-10)


# ----------------------------------------------------------------- band, drift and the book
def run_book(target, returns, changed=None, has=None):
    target = np.array(target, dtype=float)
    returns = np.array(returns, dtype=float)
    changed = np.zeros(target.shape, bool) if changed is None else np.array(changed)
    has = np.ones(target.shape, bool) if has is None else np.array(has)
    days, rows, held = rule.book(target, changed, returns, has)
    return dict(zip(days, rows, strict=True)), held


def test_band_and_drift_by_hand():
    rows, held = run_book([[0.5, 0.5]] * 4, [[0, 0], [9, 9], [0.4, 0], [0.4, 0]])
    np.testing.assert_allclose(rows[0], [0.5, 0.5])
    np.testing.assert_allclose(held[1], [0.5, 0.5])   # filled at 1: the day's return is not applied
    np.testing.assert_allclose(held[2], [0.7 / 1.2, 0.5 / 1.2])   # gap 0.083 <= 0.1: no order
    drift = [0.7 / 1.2 * 1.4, 0.5 / 1.2]
    np.testing.assert_allclose(held[3], np.array(drift) / (1 + 0.7 / 1.2 * 0.4))  # gap 0.162
    assert sorted(rows) == [0, 3]
    np.testing.assert_allclose(rows[3], [0.5, 0.5])


def test_consecutive_rows_keep_the_row_as_held_weight():
    # column 1 goes to 0 on day 1, right after the first row: held[1] is that row, not drifted
    rows, held = run_book([[0.5, 0.4], [0.5, 0.0], [0.5, 0.0]], [[0, 0], [0.3, 0.3], [0.3, 0]],
                          changed=[[False, False], [False, True], [False, False]])
    np.testing.assert_allclose(held[1], rows[0])
    np.testing.assert_allclose(rows[1], [0.5, 0.0])
    np.testing.assert_allclose(held[2], rows[1])


def test_untriggered_columns_carry_the_drifted_weight_and_nothing_happens_at_zero():
    target = [[0.3, 0.3, 0.3, 0.0]] * 3
    target[2] = [0.0, 0.3, 0.3, 0.0]
    changed = np.zeros((3, 4), bool)
    changed[2] = [True, False, False, True]           # column 3: target 0, weight 0
    rows, held = run_book(target, [[0] * 4, [0] * 4, [0.1, 0.05, 0, 0]], changed=changed)
    pre = 0.3 * 0.1 + 0.3 * 0.05
    np.testing.assert_allclose(held[2][:3], [0.33 / (1 + pre), 0.315 / (1 + pre), 0.3 / (1 + pre)])
    np.testing.assert_allclose(rows[2], [0.0, held[2][1], held[2][2], 0.0])
    # a change of state alone, at target 0 and weight 0, writes no row
    rows, _ = run_book([[0.0]] * 3, [[0]] * 3, changed=[[False], [True], [True]])
    assert rows == {}


def test_row_above_one_is_scaled_whole():
    target = [[0.6, 0.3, 0.0], [0.6, 0.3, 0.0], [0.6, 0.3, 0.5]]
    rows, held = run_book(target, [[0, 0, 0]] * 3)
    np.testing.assert_allclose(held[2], [0.6, 0.3, 0.0])
    np.testing.assert_allclose(rows[2], np.array([0.6, 0.3, 0.5]) / 1.4)
    assert rows[2].sum() == pytest.approx(1.0)


def test_blocked_fill_keeps_the_drifted_weight_and_is_ordered_again():
    has = [[True, True], [False, True], [True, True]]
    rows, held = run_book([[0.5, 0.5]] * 3, [[0, 0]] * 3, has=has)
    np.testing.assert_allclose(held[1], [0.0, 0.5])   # column 0 had no price on the fill day
    np.testing.assert_allclose(rows[1], [0.5, 0.5])
    np.testing.assert_allclose(held[2], [0.5, 0.5])


# ------------------------------------------------------- availability, new column, NaN day
def test_first_available_day():
    panel = panel_of(walk(days=300, columns=3, seed=2, vol=0.001))
    for source in ("always_on", "own"):
        weights = rule.signal(panel, "average_200", "equal", source)
        assert weights.index[0] >= panel.prices.index[260]
    weights = rule.signal(panel, sizing="equal", source="always_on")
    assert weights.index[0] == panel.prices.index[260]
    np.testing.assert_allclose(weights.iloc[0], [1 / 3] * 3)


def test_new_column_changes_n_others_trade_only_if_the_band_says_so():
    # 8 old columns + 1 that starts at row 100 (first price; available 260 returns later)
    panel = panel_of(walk(days=420, columns=9, seed=4, vol=0.0005, drift=0.0, late=[(8, 101)]))
    book = rule.build(panel, sizing="equal", source="always_on")
    new_day = panel.prices.index[360]
    assert list(book.weights.index) == [panel.prices.index[260], new_day]
    assert not book.available.iloc[359, 8] and book.available.iloc[360, 8]
    held, row = book.held.loc[new_day].to_numpy(), book.weights.loc[new_day].to_numpy()
    want = np.r_[held[:8], 1 / 9]                      # gap 1/8 - 1/9 is inside the band
    np.testing.assert_allclose(row, want / want.sum(), atol=1e-12)
    # with 3 + 1 columns the gap is outside: the old ones go to 1/4
    panel = panel_of(walk(days=420, columns=4, seed=4, vol=0.0005, drift=0.0, late=[(3, 101)]))
    weights = rule.signal(panel, sizing="equal", source="always_on")
    np.testing.assert_allclose(weights.loc[panel.prices.index[360]], [0.25] * 4)


def test_day_without_a_return():
    returns = walk(days=320, columns=2, seed=6, vol=0.001, holes=[(0, 50), (0, 262)])
    panel = panel_of(returns)
    hole = panel.prices.index[50]
    assert np.isnan(panel.prices.loc[hole, "SYN0"])
    closes, has = rule.carried_closes(panel.prices)
    assert closes[50, 0] == closes[49, 0] and not has[50, 0]
    assert rule.daily_returns(closes)[50, 0] == 0
    # one hole before availability: column 0 is available one day later (row 261 against 260)
    book = rule.build(panel, sizing="equal", source="always_on")
    assert book.available.iloc[:, 0].idxmax() == panel.prices.index[261]
    assert book.weights.index[0] == panel.prices.index[260]
    # the row of day 261 (column 0 at 1/2) is filled on day 262, a day without a price: no fill
    assert panel.prices.index[261] in book.weights.index
    assert book.held.iloc[262, 0] == 0
    assert panel.prices.index[262] in book.weights.index   # ordered again by the band
    again = book.weights.loc[panel.prices.index[262]]
    assert book.held.iloc[263, 0] == pytest.approx(again.iloc[0])
    result = engine.run_weights(panel, book.weights, FREE, cash="tbill", info=None,
                                missing="hold")
    np.testing.assert_allclose(result.held.iloc[1:], book.held.iloc[:-1], atol=1e-12)
    assert result.diagnostics["n_skipped_orders"] >= 1


@pytest.mark.parametrize("source", rule.SOURCES)
def test_self_computed_weights_equal_the_engine_on_every_day(mixed_panel, source):
    """Zero cost, zero T-bill: held at the close of d is the engine's book of day d+1."""
    for name in rule.RULES:
        for sizing in rule.SIZINGS:
            book = rule.build(mixed_panel, name, sizing, source)
            result = engine.run_weights(mixed_panel, book.weights, FREE, cash="tbill", info=None,
                                        missing="hold")
            np.testing.assert_allclose(result.held.iloc[1:].to_numpy(),
                                       book.held.iloc[:-1].to_numpy(), atol=1e-10,
                                       err_msg=f"{source} {name} {sizing}")
            assert len(book.weights) > 5


def test_market_source_gives_every_column_the_same_state(mixed_panel):
    closes = rule.carried_closes(mixed_panel.extra["market"].to_frame())[0]
    rf = mixed_panel.rf.to_numpy()
    for name in rule.RULES:
        state = rule.build(mixed_panel, name, "equal", "market").state
        want = rule.states_of(name, closes, rf)[:, 0]
        for column in state:
            np.testing.assert_array_equal(state[column].to_numpy(), want)


def test_always_on_does_not_depend_on_the_rule(mixed_panel):
    first = rule.signal(mixed_panel, "channel_20_40", "inverse_vol", "always_on")
    for name in (*rule.RULES, None):
        pd.testing.assert_frame_equal(
            rule.signal(mixed_panel, name, "inverse_vol", "always_on"), first)


# --------------------------------------------------------------------------------- look-ahead
@pytest.fixture(scope="module")
def probe_panel():
    returns = walk(days=640, columns=4, seed=7, vol=0.02, holes=[(1, 500)])
    return panel_of(returns, rf=0.0001)


@pytest.mark.parametrize("source", rule.SOURCES)
def test_lookahead_probe_passes(probe_panel, source):
    """All 10 cells (B1: the two sizings); the market level is scrambled as well."""
    cells = [{"rule": r, "sizing": s} for r in rule.RULES for s in rule.SIZINGS]
    if source == "always_on":
        cells = [{"sizing": s} for s in rule.SIZINGS]
    for cell in cells:
        got = probes.lookahead(partial(rule.signal, source=source), probe_panel, cell, cuts=4)
        assert got.ok, (source, cell, got.message())
        assert not got.errors, got.errors[:1]
        assert not got.not_probed
        if source == "market":
            assert got.reacts_to["market"]


@pytest.mark.parametrize("source", ["own", "market"])
def test_planted_one_day_lookahead_is_caught(probe_panel, monkeypatch, source):
    honest = rule.states_of

    def tomorrow(name, closes, rf):
        state = honest(name, closes, rf)
        return np.vstack([state[1:], state[-1:]])

    monkeypatch.setattr(rule, "states_of", tomorrow)
    for name in ("channel_20_40", "average_200"):
        got = probes.lookahead(partial(rule.signal, source=source), probe_panel,
                               {"rule": name, "sizing": "equal"}, cuts=8)
        assert not got.passed and "LOOK-AHEAD" in got.message()


# --------------------------------------------------------------------------------------- data
def test_chain_with_a_hole_and_a_late_start():
    index = pd.bdate_range("2000-01-03", periods=4)
    got = data.chain(pd.DataFrame({"a": [0.1, NAN, 0.2, 0.0], "b": [NAN, 0.1, NAN, 0.2]}, index))
    np.testing.assert_allclose(got["a"], [110, NAN, 132, 132])
    np.testing.assert_allclose(got["b"], [100, 110, NAN, 132])


def test_country_returns_last_known_close_dividends_and_start():
    sessions = pd.DatetimeIndex(["2001-01-02", "2001-01-03", "2001-01-04", "2001-01-05"])
    closes = pd.DataFrame(
        {"^GDAXI": [100.0, 110.0, NAN, 121.0, NAN], "^FTSE": [NAN, NAN, 200.0, NAN, 220.0]},
        index=pd.DatetimeIndex(["2001-01-01", "2001-01-02", "2001-01-03", "2001-01-04",
                                "2001-01-05"]))
    got = data.country_returns(closes, sessions)
    add = 0.025 / 252
    # DAX (total return): close of 1 Jan 100, of 2 Jan 110, none 3 Jan, 121 on 4 Jan
    np.testing.assert_allclose(got["^GDAXI"], [NAN, 0.0, 0.1, 0.0], atol=1e-15)
    # FTSE: first close 3 Jan (session 2): returns from session 3, with dividends added
    np.testing.assert_allclose(got["^FTSE"], [NAN, NAN, add, 0.1 + add])
    np.testing.assert_allclose(data.basket(got), [NAN, 0.0, (0.1 + add) / 2, (0.1 + add) / 2])


def test_fetch_us_cuts_at_end_and_chains(monkeypatch):
    index = pd.bdate_range("1990-01-01", periods=10)
    wide = pd.DataFrame({"A": 0.01, "B": -0.01}, index=index)
    ff = pd.DataFrame({"mkt_rf": 0.002, "smb": 0.0, "hml": 0.0, "rf": 0.0001}, index=index)
    monkeypatch.setattr(data.loaders_factors, "load_french", lambda *a, **k: wide)
    monkeypatch.setattr(data.loaders_factors, "french_us_factors", lambda *a, **k: ff)
    got = data.fetch_us(None, index[5])
    assert got["prices"].index[-1] == index[5] and got["extra"]["market"].index[-1] == index[5]
    assert got["rf"].index.equals(got["prices"].index)
    assert got["extra"]["market"].iloc[-1] == pytest.approx(100 * 1.0021 ** 6)
    assert data.fetch_us(index[2], index[5])["prices"].index[0] == index[2]


def test_fetch_countries_cuts_at_end(monkeypatch):
    index = pd.bdate_range("1993-02-01", periods=30)
    closes = pd.DataFrame(100.0 * np.cumprod(1 + np.full((30, len(data.COUNTRIES)), 0.001), 0),
                          index=index, columns=list(data.COUNTRIES))
    monkeypatch.setattr(data, "spy_table", lambda end: pd.Series(1.0, index[index <= end]))
    monkeypatch.setattr(data, "index_closes", lambda end: closes.loc[:end])
    monkeypatch.setattr(data, "rates", lambda end: pd.Series(3.6, index).loc[:end])
    got = data.fetch_countries(None, index[20])
    prices, rf = got["prices"], got["rf"]
    assert prices.index[-1] == index[20] and prices.shape == (21, 24)
    assert prices.iloc[0].tolist() == [100.0] * 24        # base on the first known close
    assert prices["^FTSE"].iloc[1] == pytest.approx(100 * (1.001 + 0.025 / 252))
    assert prices["^BVSP"].iloc[1] == pytest.approx(100 * 1.001)
    assert rf.iloc[0] == 0 and rf.iloc[1] == pytest.approx(0.036 * 1 / 360)
    assert rf.index.equals(prices.index) and got["extra"]["market"].index.equals(prices.index)


# ------------------------------------------------------- the two run scripts, on made-up data
@pytest.fixture
def frozen(nl_root):
    """The real pre-registration, committed and frozen in the temporary root."""
    target = nl_root / "docs" / "research" / "next-level" / "prereg" / "ind_trend.md"
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / "ind_trend.md", target)

    def git(*args):
        subprocess.run(["git", "-C", str(nl_root), "-c", "user.name=t", "-c",
                        "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c",
                        "core.hooksPath=/dev/null", *args], check=True, capture_output=True)

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    prereg.freeze("ind_trend", "HEAD")
    return prereg.load("ind_trend")


def made_up_fetch(first, stop=None, columns=5, seed=11):
    """A ``fetch`` like the real ones: ``first(end)`` is the first date; cut at ``end``."""
    def fetch(start, end):
        assert start is None
        last = min(pd.Timestamp(end), pd.Timestamp(stop or end))
        days = pd.bdate_range(first(pd.Timestamp(end)), last)
        r = np.random.default_rng(seed).normal(0.0004, 0.02, (len(days), columns))
        returns = pd.DataFrame(r, index=days, columns=[f"X{i}" for i in range(columns)])
        return {"prices": data.chain(returns), "rf": pd.Series(0.0001, index=days),
                "extra": {"market": data.chain(returns.mean(axis=1).to_frame("m"))["m"]}}
    return fetch


def fake_spy(end):
    days = pd.bdate_range("1993-01-29", pd.Timestamp(end))
    return pd.Series(np.random.default_rng(12).normal(0.0004, 0.01, len(days)), days, name="spy")


def fake_mkt(end):
    days = pd.bdate_range("1943-01-01", pd.Timestamp(end))
    return pd.Series(np.random.default_rng(13).normal(0.0003, 0.01, len(days)), days,
                     name="mkt_rf")


def patch_sources(monkeypatch):
    monkeypatch.setattr(data, "spy_total", fake_spy)
    monkeypatch.setattr(data, "us_mkt_rf", fake_mkt)


def test_run_dev_on_made_up_data(frozen, tmp_path, monkeypatch):
    patch_sources(monkeypatch)
    monkeypatch.setattr(data, "fetch_us",
                        made_up_fetch(lambda end: "1998-06-01", stop="2001-06-29"))
    monkeypatch.setattr(report, "code_state", lambda: {"commit": "x" * 40, "uncommitted": []})
    out = run_dev.main(["--bulky-dir", str(tmp_path / "bulky"),
                        "--numbers-dir", str(tmp_path / "numbers"), "--probe-cuts", "2"])
    assert out["errors"] == [], out["errors"]
    assert out["window"][0] == pd.Timestamp("2000-01-03")
    assert out["mix_with_spy"]["rule"] == "inverse_vol"
    rows = registry.read()
    assert rows.groupby("hypothesis_id").size().to_dict() == {"H1": 10, "H1-B1": 2, "H1-B2": 10}
    assert set(rows.purpose) == {"dev"} and registry.own_trials("ind_trend") == 22
    assert rows[rows.hypothesis_id != "H1"].note.str.contains("no evidence").all()
    folder = next((tmp_path / "bulky").iterdir())
    for name in ("candidate", "B1", "B2"):
        assert (folder / f"dev_{name}_daily.parquet").exists()
        assert (folder / f"dev_{name}_held.parquet").exists()
    assert (next((tmp_path / "numbers").iterdir()) / "dev.json").exists()


def test_run_locked_on_made_up_data(frozen, tmp_path, monkeypatch):
    patch_sources(monkeypatch)
    first = {True: "1944-01-03", False: "2016-01-04"}
    monkeypatch.setattr(data, "fetch_us", made_up_fetch(lambda end: first[end.year < 2001]))
    monkeypatch.setattr(data, "fetch_countries", made_up_fetch(lambda end: "1993-01-29", seed=14))
    monkeypatch.setattr(data, "check_sources", lambda end: {"made": "up"})
    monkeypatch.setattr(report, "code_state", lambda: {"commit": "x" * 40, "uncommitted": []})
    dirs = ["--bulky-dir", str(tmp_path / "bulky"), "--numbers-dir", str(tmp_path / "numbers")]
    args = ["--reader", "tester", "--hash", frozen.sha256, *dirs]

    assert run_locked.main([*args, "--check"]) == {}
    assert prereg.locked_reads() == [] and registry.count_trials() == 0

    out = run_locked.main(args)
    assert list(out) == list(run_locked.SETS)
    assert all(o["errors"] == [] for o in out.values()), [o["errors"] for o in out.values()]
    assert out["locked"]["window"][0] == pd.Timestamp("2019-01-02")
    assert out["us_1946_1999"]["window"] == [pd.Timestamp("1946-01-02"),
                                             pd.Timestamp("1999-12-31")]
    assert [r["kind"] for r in prereg.locked_reads()] == ["locked", "replication", "replication"]
    rows = registry.read()
    assert rows.purpose.value_counts().to_dict() == {"replication": 60, "locked": 30}
    assert registry.own_trials("ind_trend") is None       # a read is no new trial
    folder = next((tmp_path / "bulky").iterdir())
    assert (folder / "country_indices_B2_held.parquet").exists()
    with pytest.raises(SystemExit, match="already read"):
        run_locked.main(args)


def test_run_locked_refuses_before_reading(frozen, tmp_path, monkeypatch):
    dirs = ["--bulky-dir", str(tmp_path / "b"), "--numbers-dir", str(tmp_path / "n")]
    with pytest.raises(SystemExit, match="not the frozen"):
        run_locked.main(["--reader", "r", "--hash", "0" * 64, *dirs])
    monkeypatch.setattr(report, "code_state", lambda: {"commit": "x", "uncommitted": ["M f.py"]})
    with pytest.raises(SystemExit, match="uncommitted"):
        run_locked.main(["--reader", "r", "--hash", frozen.sha256, *dirs])
    assert prereg.locked_reads() == []
