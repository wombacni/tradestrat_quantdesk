"""Tests of ``crypto_trend`` on made-up data only. No real price is read.

    <python> -m pytest -q scripts/nl/tests_crypto_trend
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT), str(ROOT / "scripts" / "nl")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, registry  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from finish_t4 import lib  # noqa: E402  (the consumer of the saved paths, read only)

from tests_crypto_trend import data, rule, run_dev, run_locked  # noqa: E402

GRID = [5, 10, 20, 30, 60, 90, 150, 250, 360]
CELLS = [*GRID, None]  # None: the benchmark
NO_COSTS = engine.Costs(bps=0.0, borrow_bps=0.0, financing_spread=0.0)
FROZEN_FILE = ROOT / "docs" / "research" / "next-level" / "prereg" / "crypto_trend.md"


# ------------------------------------------------------------------------------- fixtures
@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root, so that no test can touch the real registry."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


@pytest.fixture
def pre(nl_root):
    """The frozen file of the candidate, copied into the throw-away root."""
    shutil.copy(FROZEN_FILE, prereg.path_of("crypto_trend"))
    return prereg.load("crypto_trend")


def _git(root, *args):
    cmd = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def frozen(pre, nl_root):
    _git(nl_root, "init", "-q")
    _git(nl_root, "add", "-A")
    _git(nl_root, "commit", "-q", "-m", "prereg")
    prereg.freeze("crypto_trend", "HEAD")
    return prereg.load("crypto_trend")


# --------------------------------------------------------------------------- made-up paths
def paths(coins, days, seed=1, *, start="2016-01-01", vol=0.04, listing=None, holes=None,
          stop=None) -> pd.DataFrame:
    """Daily closes of made-up coins; ``listing``: first day with a price, ``holes``: days without
    a trade, ``stop``: first day after the last price (delisted)."""
    rng = np.random.default_rng(seed)
    index = pd.date_range(start, periods=days, freq="D", name="date")
    out = pd.DataFrame(
        {c: 100.0 * np.exp(np.cumsum(rng.normal(0.001, vol, days))) for c in coins}, index=index)
    for coin, first in (listing or {}).items():
        out.iloc[:first, out.columns.get_loc(coin)] = np.nan
    for coin, positions in (holes or {}).items():
        out.iloc[list(positions), out.columns.get_loc(coin)] = np.nan
    for coin, end in (stop or {}).items():
        out.iloc[end:, out.columns.get_loc(coin)] = np.nan
    return out


def panel_of(prices, **kwargs):
    return synthetic_panel(prices, ppy=365, **kwargs)


def hourly_market(returns: np.ndarray, start="2015-01-01", seed=0):
    """(hourly bars indexed by bar_end, the CORRECT daily table) for the given daily returns."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, periods=len(returns), freq="D", name="date")
    close = 100.0 * np.cumprod(1.0 + returns)
    previous = np.concatenate([[100.0], close[:-1]])
    step = np.arange(1, 25) / 24.0
    path = previous[:, None] + (close - previous)[:, None] * step
    path *= 1.0 + rng.normal(0.0, 0.004, path.shape) * (step < 1)  # the last hour is the close
    ends = (days.to_numpy()[:, None] + (np.arange(1, 25) * np.timedelta64(1, "h"))[None, :])
    hourly = pd.DataFrame({"close": path.ravel()},
                          index=pd.DatetimeIndex(ends.ravel(), name="bar_end"))
    daily = pd.DataFrame({"close": close, "dollar_volume": 1e7, "bar_end": days + data.DAY,
                          "available": days + data.DAY}, index=days)
    return hourly, daily


def made_up_rates(start="2011-01-01", end="2026-12-31") -> pd.Series:
    days = pd.bdate_range(start, end)
    return pd.Series(np.linspace(0.1, 4.0, len(days)), index=days, name="dtb3")


# ----------------------------------------------------------------------------- the config
def test_constants_and_frozen_grid_agree(pre):
    assert pre.grid == {"n": GRID}
    assert rule.VOL_DAYS == 90 and rule.VOL_TARGET == 0.25 and rule.BAND == 0.2
    assert rule.CAP == 1.0 and rule.DAYS_PER_YEAR == 365
    assert rule.coin_share("BTC") == rule.coin_share("SYNETH") == 0.5
    assert [rule.coin_share(c) for c in data.OLD_COINS] == [0.125] * 8
    assert data.SETS["old_coins"] == data.OLD_COINS and len(data.OLD_COINS) == 8
    assert data.SOURCES == {**dict.fromkeys(("BTC", "ETH"), "bitstamp"),
                            **dict.fromkeys(data.OLD_COINS, "kraken")}  # C10.1
    assert data.FIRST_DAY == {"EOS": pd.Timestamp("2018-02-16")} and rule.DELISTING == {"*": 0.0}
    assert (run_dev.ORDER_USD, run_dev.MAX_VOLUME_SHARE) == (5000.0, 0.01)
    assert {r.name for r in pre.replication} == set(data.SETS) - {"main"}
    with pytest.raises(ValueError):
        rule.coin_share("DOGE")


# -------------------------------------------------------------------------- state machine
def test_state_machine_on_a_hand_made_path():
    #          0   1   2   3   4     5     6     7   8   9    10
    close = [10, 11, 12, 11, 13, 12.4, 12.2, 12.5, 14, 14, 13.2]
    # day 2: close = Up -> in, stop = 11.  day 3: 11 <= 11 -> out (equality leaves).
    # day 4: in, stop 12.  day 6: 12.2 > stop 12 although <= that day's Mid 12.6: still in
    # (the close is checked before the stop moves).  day 7: 12.2 -> stop 12.6, 12.5 <= 12.6 out,
    # and although 12.5 is also the 3-day high there is no re-entry the same day.
    # day 8: in, stop 13.1.  day 9: stop 13.25.  day 10: 13.2 <= 13.25 -> out.
    assert rule.donchian_state(np.array(close), 3).tolist() == [0, 0, 1, 0, 1, 1, 1, 0, 1, 1, 0]


def test_no_state_before_the_nth_close():
    close = np.arange(1.0, 11.0)
    assert rule.donchian_state(close, 5).tolist() == [0] * 4 + [1] * 6
    assert rule.donchian_state(close[:3], 5).tolist() == [0, 0, 0]


# ------------------------------------------------------------------------------- sizing
def test_volatility_is_the_sample_sd_of_the_last_90_returns():
    close = 100 * np.cumprod(1 + np.random.default_rng(3).normal(0, 0.03, 200))
    v = rule.volatility(close)
    assert np.isnan(v[:90]).all() and not np.isnan(v[90:]).any()
    r = close[1:] / close[:-1] - 1
    for t in (90, 120, 199):
        assert v[t] == pytest.approx(np.std(r[t - 90:t], ddof=1) * math.sqrt(365), rel=1e-12)


def _alternating(amplitude, days=200):
    r = np.where(np.arange(days) % 2, amplitude, -amplitude)
    return pd.DataFrame({"SYNBTC": 100 * np.cumprod(1 + r)},
                        index=pd.date_range("2016-01-01", periods=days, freq="D"))


def test_volatility_cap_at_one():
    calm = rule.cell_targets(_alternating(0.001), None)[1]["SYNBTC"]
    assert (calm.iloc[:90] == 0).all() and (calm.iloc[90:] == 0.5).all()  # 25%/1.9% -> capped
    wild = rule.cell_targets(_alternating(0.05), None)[1]["SYNBTC"]
    v = np.std([0.05, -0.05] * 45, ddof=1) * math.sqrt(365)
    np.testing.assert_allclose(wild.iloc[90:], 0.5 * 0.25 / v, rtol=1e-12)


def test_a_cell_needs_n_closes_and_90_returns():
    rising = pd.DataFrame({"SYNBTC": np.linspace(100, 200, 400)},
                          index=pd.date_range("2016-01-01", periods=400, freq="D"))
    for n, first in ((5, 90), (90, 90), (150, 149), (360, 359)):
        state, target = rule.cell_targets(rising, n)
        assert (target.iloc[:first] == 0).all().all()
        assert target.iloc[first, 0] > 0 and state.iloc[first, 0] == 1
    assert rule.cell_targets(rising, None)[1].iloc[90, 0] > 0


def test_eth_starts_later():
    prices = paths(["SYNBTC", "SYNETH"], 800, listing={"SYNETH": 200})
    alone = rule.cell_targets(prices[["SYNBTC"]], 30)[1]["SYNBTC"]
    for n in CELLS:
        state, target = rule.cell_targets(prices, n)
        first = 200 + max((n or 1) - 1, 90)
        assert (target["SYNETH"].iloc[:first] == 0).all()
        assert (state["SYNETH"].iloc[:first] == 0).all()
        if n is None:
            assert target["SYNETH"].iloc[first] > 0
        assert rule.signal(panel_of(prices), n or 5).loc[:prices.index[199], "SYNETH"].eq(0).all()
    pd.testing.assert_series_equal(rule.cell_targets(prices, 30)[1]["SYNBTC"], alone)


# ------------------------------------------------------------------------ brute force book
def brute_force(prices: pd.DataFrame, n: int | None, always_in: bool = False):
    """The text, written again in the plainest way: day by day, coin by coin."""
    coins = list(prices.columns)
    days, k = len(prices), len(coins)
    close, start = {}, {}
    for c in coins:
        last, carried, first = float("nan"), [], None
        for t, value in enumerate(prices[c]):
            if not math.isnan(value):
                last = value
                first = t if first is None else first
            carried.append(last)
        close[c], start[c] = carried, first
    state, target = np.zeros((days, k)), np.zeros((days, k))
    for j, c in enumerate(coins):
        inside, stop = False, None
        for t in range(start[c] if start[c] is not None else days, days):
            seen = close[c][start[c]: t + 1]
            s = 1
            if n is not None and not always_in:
                s = 0
                if len(seen) >= n:
                    window = seen[-n:]
                    up, mid = max(window), (max(window) + min(window)) / 2
                    if inside:
                        if seen[-1] <= stop:
                            inside = False
                        else:
                            stop = max(stop, mid)
                    elif seen[-1] == up:
                        inside, stop = True, mid
                    s = int(inside)
            returns = [seen[i] / seen[i - 1] - 1 for i in range(1, len(seen))]
            if len(returns) < 90 or (n is not None and len(seen) < n):
                continue
            v = np.std(returns[-90:], ddof=1) * math.sqrt(365)
            state[t, j] = s
            target[t, j] = rule.coin_share(c) * s * min(0.25 / v, 1.0)
    w, pending, rows = [0.0] * k, None, {}
    for t in range(days):
        if t:
            r = [0.0 if math.isnan(close[c][t - 1]) else close[c][t] / close[c][t - 1] - 1
                 for c in coins]
            growth = 1 + sum(a * b for a, b in zip(w, r, strict=True))
            w = [a * (1 + b) / growth for a, b in zip(w, r, strict=True)]
        traded = [not math.isnan(prices.iloc[t, j]) for j in range(k)]
        if pending is not None:
            w = [pending[j] if traded[j] else w[j] for j in range(k)]
            pending = None
        orders = [traded[j] and (state[t, j] != (state[t - 1, j] if t else 0)
                                 or abs(target[t, j] - w[j]) > 0.2 * target[t, j])
                  for j in range(k)]
        if any(orders):
            pending = [target[t, j] if orders[j] else w[j] for j in range(k)]
            rows[prices.index[t]] = pending
    return pd.DataFrame.from_dict(rows, orient="index", columns=coins)


@pytest.mark.parametrize("seed", [1, 2])
@pytest.mark.parametrize("n", [5, 20, 90, 150, None])
def test_brute_force_book_on_random_paths(n, seed):
    prices = paths(["SYNBTC", "SYNETH"], 1000, seed, listing={"SYNETH": 100},
                   holes={"SYNBTC": [130, 131, 250, 600], "SYNETH": [260, 700]},
                   stop={"SYNETH": 950})
    expected = brute_force(prices, n)
    got = rule.book(panel_of(prices), n).rows
    assert len(expected) > 5
    assert got.index.equals(pd.DatetimeIndex(expected.index))
    np.testing.assert_allclose(got.to_numpy(), expected.to_numpy(), atol=1e-12)


@pytest.mark.parametrize("n", [20, 150, 250])
def test_brute_force_book_of_the_extra_benchmark(n):
    prices = paths(["SYNBTC", "SYNETH"], 1000, 3, listing={"SYNETH": 100},
                   holes={"SYNBTC": [130, 250, 600], "SYNETH": [260]}, stop={"SYNETH": 950})
    expected = brute_force(prices, n, always_in=True)
    got = rule.benchmark_same_start(panel_of(prices), n)
    assert len(expected) > 5
    assert got.index.equals(pd.DatetimeIndex(expected.index))
    np.testing.assert_allclose(got.to_numpy(), expected.to_numpy(), atol=1e-12)


def test_the_extra_benchmark_starts_with_its_cell():
    prices = paths(["SYNBTC", "SYNETH"], 700, 8, listing={"SYNETH": 100})
    panel = panel_of(prices)
    literal = rule.book(panel, None)
    for n in (5, 30, 90):  # nothing to wait for beyond the 90 returns: the benchmark itself
        pd.testing.assert_frame_equal(rule.benchmark_same_start(panel, n), literal.rows)
    for n in (150, 360):
        extra = rule.book(panel, n, always_in=True)
        for coin, listed in (("SYNBTC", 0), ("SYNETH", 100)):
            first = listed + n - 1
            assert (extra.target[coin].iloc[:first] == 0).all()
            assert (extra.state[coin].iloc[first:] == 1).all()
            np.testing.assert_array_equal(extra.target[coin].iloc[first:],
                                          literal.target[coin].iloc[first:])
            assert literal.target[coin].iloc[first - 1] > 0  # the literal one is already in
        assert extra.rows.index[0] == prices.index[n - 1]
        # the trend cell starts no earlier and holds the same size whenever it is in
        target = rule.cell_targets(prices, n)[1].to_numpy()
        np.testing.assert_array_equal(target[target > 0], extra.target.to_numpy()[target > 0])


# ---------------------------------------------------------------- band, drift and the engine
@pytest.mark.parametrize("n", [5, 30, 150, None])
def test_self_computed_weights_equal_the_engine_held(n):
    prices = paths(["SYNBTC", "SYNETH"], 900, 5, listing={"SYNETH": 150},
                   holes={"SYNBTC": [200, 201, 400], "SYNETH": [500]})
    panel = panel_of(prices)  # rf = 0
    book = rule.book(panel, n)
    result = engine.run_weights(panel, book.rows, NO_COSTS, cash="tbill", info=None, lag=1,
                                missing="hold")
    assert len(book.rows) > 20
    # engine held[t] = weights since the close of t-1
    np.testing.assert_allclose(result.held.to_numpy()[1:], book.held.to_numpy()[:-1], rtol=0,
                               atol=1e-10)
    assert result.daily["long"].max() > 0


def test_band_full_book_and_state_changes():
    prices = paths(["SYNBTC", "SYNETH"], 900, 7, vol=0.03)
    book = rule.book(panel_of(prices), 30)
    held, target, state = book.held.to_numpy(), book.target.to_numpy(), book.state.to_numpy()
    ordered = book.held.index.isin(book.rows.index)
    before = np.vstack([np.zeros(2), state[:-1]])
    beyond = np.abs(target - held) > 0.2 * target
    assert not beyond[~ordered].any() and not (state != before)[~ordered].any()
    assert ((np.abs(target - held) > 1e-6) & ~beyond)[~ordered].any()  # the band does work
    for i, day in enumerate(book.rows.index):
        t = prices.index.get_loc(day)
        fired = book.triggered.to_numpy()[t]
        assert fired.any()
        np.testing.assert_array_equal(fired, (state[t] != before[t]) | beyond[t])
        np.testing.assert_array_equal(book.rows.iloc[i].to_numpy(),
                                      np.where(fired, target[t], held[t]))


def test_a_day_without_a_trade_is_not_filled_and_orders_wait():
    prices = paths(["SYNBTC"], 130, 2, vol=0.03, holes={"SYNBTC": [91]})
    panel = panel_of(prices)
    book = rule.book(panel, None)
    days = prices.index
    assert list(book.rows.index[:2]) == [days[90], days[92]]  # none on the day without a trade
    assert book.held.iloc[91, 0] == 0 and book.held.iloc[92, 0] == 0
    assert book.held.iloc[93, 0] == book.target.iloc[92, 0] > 0
    result = engine.run_weights(panel, book.rows, NO_COSTS, cash="tbill", info=None,
                                missing="hold")
    skipped = result.diagnostics["skipped_orders"]
    assert [s["date"] for s in skipped] == [days[91].strftime("%Y-%m-%d")]
    np.testing.assert_allclose(result.held.to_numpy()[1:], book.held.to_numpy()[:-1], atol=1e-10)
    # the carried close gives a zero return on that day, the engine the same
    assert result.daily["gross"].iloc[91] == 0


def test_a_delisted_coin_goes_to_cash():
    prices = paths(["SYNBTC", "SYNETH"], 500, 4, stop={"SYNETH": 300})
    panel = panel_of(prices)
    for n in (5, None):
        book = rule.book(panel, n)
        assert not book.triggered["SYNETH"].iloc[300:].any()
        result = engine.run_weights(panel, book.rows, NO_COSTS, cash="tbill", info=None,
                                    missing="hold", delisting=rule.DELISTING)
        assert (result.held["SYNETH"].iloc[301:] == 0).all()
        np.testing.assert_allclose(result.held["SYNBTC"].to_numpy()[1:],
                                   book.held["SYNBTC"].to_numpy()[:-1], atol=1e-10)
    holding = rule.book(panel, None)
    assert result.held["SYNETH"].iloc[300] > 0 and result.diagnostics["n_delistings"] == 1
    assert result.diagnostics["delistings"][0]["return"] == 0.0
    with pytest.raises(engine.MissingPrice):
        engine.run_weights(panel, holding.rows, NO_COSTS, cash="tbill", info=None,
                           missing="hold")


# ----------------------------------------------------------------- reports asked for in C10
def test_liquidity_and_days_without_trade():
    days = pd.date_range("2020-01-01", periods=8, freq="D", name="date")
    nan = float("nan")
    prices = pd.DataFrame({"SYNA": [1, 1, 1, nan, 1, 1, 1, 1],
                           "SYNB": [nan, nan, 1, 1, 1, 1, 1, nan]}, index=days)
    volume = pd.DataFrame({"SYNA": [1e6, 4e5, 5e5, nan, 4.999e5, 1e6, 0.0, 1e6],
                           "SYNB": [nan, nan, 1e7, 1e7, 1e7, 1e7, 100.0, nan]}, index=days)
    panel = SimpleNamespace(prices=prices, extra={"dollar_volume": volume})
    held = pd.DataFrame(0.0, index=days, columns=prices.columns)
    held.iloc[[1, 2], 0] = 0.3
    decided = pd.DataFrame(False, index=days, columns=prices.columns)
    decided.iloc[3, 0] = True  # decided at the close of day 3: the order is due on day 4
    books = {5: SimpleNamespace(triggered=decided)}

    found = run_dev.liquidity_report(panel, books, held, days)
    assert found["order_usd"] == 5000 and found["max_share_of_volume"] == 0.01
    a, b = found["coins"]["SYNA"], found["coins"]["SYNB"]
    # above: day 1 (400k), day 3 (no trade), day 4 (499.9k), day 6 (no volume); 500k is exactly 1%
    assert a["days"] == 8 and a["share_above"] == 0.5
    assert a["days_held_or_ordered"] == 3  # held on days 1 and 2, order due on day 4
    assert a["share_above_held_or_ordered"] == pytest.approx(2 / 3)
    assert b["days"] == 5 and b["days_not_listed"] == 3 and b["share_above"] == 0.2
    assert b["days_held_or_ordered"] == 0 and b["share_above_held_or_ordered"] is None
    # only the days of the evaluation window count
    assert run_dev.liquidity_report(panel, books, held, days[:2])["coins"]["SYNA"]["days"] == 2
    assert run_dev.days_without_trade(panel, days) == {"SYNA": 1, "SYNB": 0}
    assert run_dev.days_without_trade(panel, days[4:]) == {"SYNA": 0, "SYNB": 0}


def test_days_with_financing_are_counted():
    def result(long):
        return SimpleNamespace(daily=pd.DataFrame({"long": long}))

    grid = SimpleNamespace(cells=[{"n": 5}, {"n": 10}],
                           results=[result([0.5, 1.2, 1.0]), result([1.1, 1.3, 0.2])])
    found = run_dev.financing_report(grid, result([1.0, 1.0, 1.5]), grid)
    assert found == {"days_any_trend_cell": 2, "days_per_trend_cell": {"5": 1, "10": 2},
                     "days_holding": 1, "days_any_same_start_cell": 2}


def test_eos_starts_on_its_first_day():
    source = made_up_source(dict.fromkeys(data.OLD_COINS, "2017-07-01"), last="2018-04-30")
    report: dict = {}
    fetch = data.make_fetch("old_coins", report=report, **source)
    out = fetch(None, pd.Timestamp("2018-04-30"))
    prices, volume = out["prices"], out["extra"]["dollar_volume"]
    first = pd.Timestamp("2018-02-16")
    assert prices["EOS"].first_valid_index() == volume["EOS"].first_valid_index() == first
    assert prices.drop(columns="EOS").notna().all().all()
    assert report["EOS"]["first"] == report["EOS"]["first_day_applied"] == "2018-02-16"
    assert "first_day_applied" not in report["LTC"] and report["LTC"]["first"] == "2017-07-01"
    # a read that ends before that day has no EOS price at all
    early = fetch(None, pd.Timestamp("2018-01-31"))["prices"]
    assert early["EOS"].isna().all() and early["LTC"].notna().all()


# ------------------------------------------------------------------------------ look-ahead
def _probe_panel():
    prices = paths(["SYNBTC", "SYNETH"], 800, 11, listing={"SYNETH": 150},
                   holes={"SYNBTC": [250, 251], "SYNETH": [400]})
    return panel_of(prices, eval_start=prices.index[200])


def test_lookahead_probe_passes_for_all_cells_and_the_benchmark():
    found = run_dev.probe_all(_probe_panel(), {"n": GRID})
    assert set(found) == ({f"n={n}" for n in GRID} | {"holding"}
                          | {f"{run_dev.EXTRA} n={n}" for n in GRID})
    assert all(f["ok"] and not f["warnings"] for f in found.values())


def test_probe_tolerates_only_the_known_warning():
    panel = _probe_panel()
    volume = panel.prices.notna() * 1e7

    def with_extra(**extra):
        return panel_of(panel.prices, eval_start=panel.eval_start, extra=extra)

    found = run_dev.probe_all(with_extra(dollar_volume=volume), {"n": [5]})
    for f in found.values():
        assert len(f["warnings"]) == 1
        assert f["warnings"][0].startswith(run_dev.EXPECTED_WARNING)
    with pytest.raises(run_dev.ProbeFailed, match="something_else"):
        run_dev.probe_all(with_extra(dollar_volume=volume, something_else=volume), {"n": [5]})


def _peeking(panel, n):
    """Uses the close of t+1 on day t: the one-day stamp error inside a signal."""
    return rule.book(SimpleNamespace(prices=panel.prices.shift(-1)), n).rows


def test_a_planted_look_ahead_is_caught(monkeypatch):
    panel = _probe_panel()
    for n in (5, 60):
        result = probes.lookahead(_peeking, panel, {"n": n})
        assert not result.passed and "LOOK-AHEAD" in result.message()
    monkeypatch.setattr(rule, "signal", _peeking)
    with pytest.raises(run_dev.ProbeFailed):
        run_dev.probe_all(panel, {"n": [5]})


# ------------------------------------------------------------------------------ day stamps
def test_correct_day_stamps_pass():
    hourly, daily = hourly_market(np.random.default_rng(1).normal(0, 0.03, 300))
    report = data.assert_day_stamps(daily, hourly)
    assert report["compared"] == report["rows"] == 300 and report["mismatches"] == 0
    aware = daily.assign(available=daily["available"].dt.tz_localize("UTC"))
    data.assert_day_stamps(aware, hourly.tz_localize("UTC"))


def test_wrong_day_stamps_are_refused():
    hourly, daily = hourly_market(np.random.default_rng(1).normal(0, 0.03, 300))
    one = data.DAY

    def moved(by, keep_available=False):
        out = daily.copy()
        out.index = out.index + by
        out.index.name = "date"
        if not keep_available:
            out["available"] = out.index + one
        return out.drop(columns="bar_end")

    # stamped with the closing timestamp, the true publication time kept
    with pytest.raises(data.DayStampError, match="available"):
        data.assert_day_stamps(moved(one, keep_available=True), hourly)
    # shifted by one day in each direction, date and 'available' together: only the hours see it
    for by in (one, -one):
        data.assert_day_stamps(moved(by))  # the contract alone cannot notice
        with pytest.raises(data.DayStampError, match="shifted"):
            data.assert_day_stamps(moved(by), hourly)
    # hourly bars stamped with their opening time
    with pytest.raises(data.DayStampError, match="shifted"):
        data.assert_day_stamps(daily, hourly.set_axis(hourly.index - pd.Timedelta(hours=1)))
    with pytest.raises(data.DayStampError, match="available"):
        data.assert_day_stamps(daily.drop(columns="available"), hourly)
    with pytest.raises(data.DayStampError, match="bar_end"):
        data.assert_day_stamps(daily.assign(bar_end=daily.index + 2 * one), hourly)
    with pytest.raises(data.DayStampError, match="cannot be verified"):
        data.assert_day_stamps(daily, hourly.iloc[: 24 * 10])


def _sharpe_on_the_true_clock(weights: pd.DataFrame, true_daily: pd.DataFrame) -> float:
    """Weights computed from some table, filled and earned on the true closes (lag 1)."""
    panel = panel_of(true_daily[["close"]].set_axis(["SYNBTC"], axis=1))
    weights = weights.loc[weights.index.isin(panel.prices.index)]
    result = engine.run_weights(panel, weights, NO_COSTS, cash="zero", info=None, lag=1,
                                missing="hold")
    return engine.excess_sharpe(result.daily["excess"].to_numpy(), 365)


def test_a_one_day_shift_would_show_as_a_fake_profit():
    """A table whose dates are uniformly shifted gives the same backtest if prices, signal and
    fills all come from it; the damage appears where it meets another clock (fills, live trading,
    the SPY merge). Returns here follow MA(1): tomorrow is predictable, the day after is not, so
    only a signal that already knows tomorrow's close can earn anything at lag 1."""
    e = np.random.default_rng(5).normal(0, 0.02, 3001)
    _, daily = hourly_market(e[1:] + 0.9 * e[:-1])

    def follow_last_return(table):
        close = table["close"]
        return (close.pct_change() > 0).astype(float).to_frame("SYNBTC").iloc[1:]

    def cell(table):
        prices = table[["close"]].set_axis(["SYNBTC"], axis=1)
        return rule.book(SimpleNamespace(prices=prices), 5).rows

    early = daily.set_axis(daily.index - data.DAY)  # row d holds the close of d+1
    late = daily.set_axis(daily.index + data.DAY)   # row d holds the close of d-1
    for make in (follow_last_return, cell):
        right = _sharpe_on_the_true_clock(make(daily), daily)
        wrong = _sharpe_on_the_true_clock(make(early), daily)
        assert wrong > right + 2.0, (make.__name__, right, wrong)
    assert abs(_sharpe_on_the_true_clock(follow_last_return(daily), daily)) < 1.0
    assert abs(_sharpe_on_the_true_clock(follow_last_return(late), daily)) < 1.0


# --------------------------------------------------------------------------- T-bill and data
def test_one_calendar_day_earns_one_day_of_interest():
    rates = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0],
                      index=pd.to_datetime(["2019-12-31", "2020-01-02", "2020-01-03",
                                            "2020-01-06", "2020-01-07"]))  # 1 Jan: holiday
    index = pd.date_range("2020-01-01", "2020-01-08", freq="D")
    rf = data.daily_rf(rates, index)
    #      Wed   Thu   Fri   Sat   Sun   Mon   Tue   Wed: the rate of the day before or earlier
    used = [1.0, 1.0, 2.0, 3.0, 3.0, 3.0, 4.0, 5.0]
    np.testing.assert_allclose(rf, np.array(used) / 100 / 360, rtol=1e-12)
    assert rf.loc["2020-01-04":"2020-01-06"].sum() == pytest.approx(3 * 3.0 / 100 / 360)
    with pytest.raises(ValueError, match="too long"):
        data.daily_rf(rates, pd.date_range("2020-01-01", "2020-02-15", freq="D"))
    with pytest.raises(ValueError, match="consecutive"):
        data.daily_rf(rates, pd.bdate_range("2020-01-01", "2020-01-08"))


def made_up_source(first: dict[str, str], *, last="2023-03-01", holes=(), shift=0):
    """Loader functions like ``loaders_crypto``'s, on made-up data. ``holes``: dates without a
    trade; ``shift``: days the daily table's stamps are wrong by."""
    tables = {}
    for seed, (coin, start) in enumerate(sorted(first.items())):
        days = len(pd.date_range(start, last))
        hourly, daily = hourly_market(np.random.default_rng(seed).normal(0.001, 0.04, days),
                                      start, seed)
        gone = pd.DatetimeIndex(holes)
        daily = daily.drop(index=daily.index.intersection(gone))
        hourly = hourly[~(hourly.index - pd.Timedelta(seconds=1)).floor("D").isin(gone)]
        if shift:
            daily = daily.set_axis(daily.index + shift * data.DAY)
            daily.index.name = "date"
            daily = daily.assign(available=daily.index + data.DAY,
                                 bar_end=daily.index + data.DAY)
        tables[coin] = (daily, hourly)
    return {"daily": lambda c, s: tables[c][0], "hourly": lambda c, s: tables[c][1],
            "rates": made_up_rates, "sources": dict.fromkeys(tables, "made-up")}


def test_fetch_builds_the_calendar_and_cuts():
    source = made_up_source({"BTC": "2016-01-01", "ETH": "2017-01-01"}, last="2018-03-01",
                            holes=["2017-05-05"])
    report: dict = {}
    out = data.make_fetch("main", report=report, **source)(None, pd.Timestamp("2017-12-31"))
    prices, rf = out["prices"], out["rf"]
    assert set(out) == {"prices", "rf", "extra"} and list(prices.columns) == ["BTC", "ETH"]
    volume = out["extra"]["dollar_volume"]
    assert volume.index.equals(prices.index) and volume.isna().equals(prices.isna())
    assert prices.index.equals(pd.date_range("2016-01-01", "2017-12-31", freq="D", name="date"))
    assert prices.loc["2017-05-05"].isna().all() and prices.loc["2017-05-04"].notna().all()
    assert prices["ETH"].first_valid_index() == pd.Timestamp("2017-01-01")
    assert rf.index.equals(prices.index) and (rf > 0).all()
    assert report["BTC"]["source"] == "made-up" and report["BTC"]["mismatches"] == 0


def test_fetch_refuses_unset_sources_and_shifted_tables():
    source = made_up_source({"BTC": "2016-01-01"}, last="2017-01-01")
    unset = data.make_fetch("btc_before_the_paper", **{**source, "sources": {"BTC": None}})
    with pytest.raises(ValueError, match="no data source"):
        unset(None, pd.Timestamp("2016-12-31"))
    for shift in (-1, 1):
        wrong = made_up_source({"BTC": "2016-01-01"}, last="2017-01-01", shift=shift)
        with pytest.raises(data.DayStampError):
            data.make_fetch("btc_before_the_paper", **wrong)(None, pd.Timestamp("2016-12-31"))


# --------------------------------------------------------------------- the development run
def made_up_spy(start="2012-01-01", end="2026-12-31", seed=9) -> pd.Series:
    days = pd.bdate_range(start, end)
    r = np.random.default_rng(seed).normal(0.0004, 0.01, len(days))
    return pd.Series(100 * np.cumprod(1 + r), index=days, name="SPY")


def use_made_up_loaders(monkeypatch, source):
    """Put made-up loaders where the real ones are, so that ``main`` runs as it would on data."""
    monkeypatch.setattr(data, "SOURCES", dict.fromkeys(data.SOURCES, "made-up"))
    for name in ("daily", "hourly", "rates"):
        monkeypatch.setattr(data, f"load_{name}", source[name])
    monkeypatch.setattr(data, "load_spy", lambda end: made_up_spy().loc[:pd.Timestamp(end)])


def test_development_run_through_the_guard_on_made_up_data(frozen, tmp_path, monkeypatch, capsys):
    source = made_up_source({"BTC": "2012-01-01", "ETH": "2017-08-01"})
    panel = guard.dev_panel("crypto_trend", data.make_fetch("main", **source))
    assert panel.kind == "dev" and panel.ppy == 365
    assert panel.eval_start == pd.Timestamp("2015-01-01")
    assert panel.prices.index[0] == pd.Timestamp("2015-01-01") - 451 * data.DAY
    assert panel.prices.index[-1] == pd.Timestamp("2022-12-31")

    use_made_up_loaders(monkeypatch, source)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    run_dev.main()
    assert "grid average Sharpe" in capsys.readouterr().out

    rows = registry.read()
    # nine cells, the benchmark and the nine cells of the extra benchmark
    assert len(rows) == 19 and set(rows["purpose"]) == {"dev"}
    assert rows["params"].str.contains(run_dev.EXTRA).sum() == 9
    saved = json.loads(
        (registry.research_dir() / "results" / "crypto_trend" / "dev.json").read_text())
    assert set(saved["cells"]) == {str(n) for n in GRID}
    for key in ("grid_average", "holding", "vs_holding", "vs_spy", "deflated_sharpe", "pbo",
                "falsifier_2", "plateau_share", "contributions", "orders", "files", "data",
                "holding_same_start", "vs_holding_same_start", "financing", "liquidity",
                "days_without_trade", "loader_sha256"):
        assert key in saved, key
    assert saved["loader_sha256"] == data.LOADER_SHA256 and len(data.LOADER_SHA256) == 3
    assert saved["holding_same_start"]["label"].startswith("extra, no evidence")
    assert set(saved["holding_same_start"]["cells"]) == {str(n) for n in GRID}
    assert saved["holding_same_start"]["cells"]["90"]["sharpe"] == pytest.approx(
        saved["holding"]["sharpe"]["sharpe"])
    # falsifier 2 reads the literal benchmark only
    assert saved["falsifier_2"]["difference"] == saved["vs_holding"]["sharpe_diff"]["diff"]
    assert saved["falsifier_2"]["extra_no_evidence"]["difference"] == \
        saved["vs_holding_same_start"]["sharpe_diff"]["diff"]
    assert saved["days_without_trade"] == {"BTC": 0, "ETH": 0}
    assert saved["grid_average"]["days_with_financing"] >= 0
    assert saved["financing"]["days_any_trend_cell"] >= max(
        saved["financing"]["days_per_trend_cell"].values())
    assert saved["liquidity"]["coins"]["BTC"]["share_above"] == 0.0  # 1e7 USD a day
    assert saved["grid_average"]["sharpe"]["lo"] < saved["grid_average"]["sharpe"]["hi"]
    assert saved["vs_spy"]["trend"]["mix_gain"]["ppy"] == 252
    assert saved["deflated_sharpe"]["own"]["n_trials"] == 19
    assert saved["grid_average"]["days"] == len(pd.date_range("2015-01-01", "2022-12-31"))
    assert saved["falsifier_2"]["falsified"] in (True, False)

    out_dir = tmp_path / "store" / "nl_results" / "crypto_trend"
    returns = pd.read_parquet(out_dir / "returns.parquet")
    held = pd.read_parquet(out_dir / "held_weights.parquet")
    cells = pd.read_parquet(out_dir / "held_weights_cells.parquet")
    assert returns.index.name == held.index.name == "date"
    assert returns.index.equals(pd.date_range("2015-01-01", "2022-12-31", name="date"))
    assert list(held.columns) == ["BTC", "ETH", "holding_BTC", "holding_ETH"]
    assert list(cells.columns) == ["n", "BTC", "ETH"] and sorted(cells["n"].unique()) == GRID
    mean = cells.groupby(level="date")[["BTC", "ETH"]].mean()
    np.testing.assert_allclose(mean, held[["BTC", "ETH"]], atol=1e-12)
    nets = returns[[f"net_n{n}" for n in GRID]].mean(axis=1)
    np.testing.assert_allclose(nets, returns["net"], atol=1e-12)

    record = saved["engine"]
    assert set(record["runs"]) == {"trend", "holding", run_dev.EXTRA}
    assert json.loads((out_dir / "engine.json").read_text()) == record
    info = engine.RunInfo(team="T4", candidate="crypto_trend", hypothesis_id="H1",
                          purpose="dev", params={}, note="rebuilt from saved paths")
    rebuilt = {}
    for label, made in record["runs"].items():
        daily = lib.split_keys(pd.read_parquet(out_dir / f"{label}_daily.parquet"))
        weights = lib.split_keys(pd.read_parquet(out_dir / f"{label}_held.parquet"))
        assert len(daily) == len(made["cells"]) + 1
        assert all(list(d.columns) == list(engine.COLUMNS) for d in daily.values())
        common = {"dataset": record["dataset"], "info": info, "ppy": 365}
        if made["cells"]:  # rebuild_grid also checks the average against the cells
            rebuilt[label] = lib.rebuild_grid(daily, weights, made["cells"], made["settings"],
                                              **common).average
        else:
            rebuilt[label] = lib.rebuild_result(daily["average"], weights["average"],
                                                made["settings"], **common)
    for label, column in (("trend", "net"), ("holding", "holding_net"),
                          (run_dev.EXTRA, f"{run_dev.EXTRA}_net")):
        np.testing.assert_allclose(rebuilt[label].daily["net"], returns[column], atol=1e-15)
    np.testing.assert_allclose(rebuilt["holding"].held, held[["holding_BTC", "holding_ETH"]],
                               atol=1e-15)


def test_development_run_refuses_while_no_source_is_set(pre, tmp_path, monkeypatch):
    monkeypatch.setattr(data, "SOURCES", dict.fromkeys(data.SOURCES))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    with pytest.raises(SystemExit, match="no data source"):
        run_dev.main()


def test_a_failed_probe_stops_before_any_performance(frozen, tmp_path, monkeypatch):
    source = made_up_source({"BTC": "2014-01-01", "ETH": "2017-08-01"})
    panel = guard.dev_panel("crypto_trend", data.make_fetch("main", **source))
    monkeypatch.setattr(rule, "signal", _peeking)
    with pytest.raises(run_dev.ProbeFailed):
        run_dev.execute(panel, frozen, spy=made_up_spy(), out_dir=tmp_path / "s",
                        json_path=tmp_path / "dev.json")
    assert not registry.registry_path().exists() and not (tmp_path / "dev.json").exists()


# --------------------------------------------------------------------------- the reader's run
def synthetic_sets(name: str):
    """Made-up panels in the shape of the three reads (the guard is not called)."""
    rates = made_up_rates()
    if name == "locked":
        prices = paths(["SYNBTC", "SYNETH"], 1500, 21, start="2021-01-01")
        first = "2023-01-01"
    elif name == "btc_before_the_paper":
        prices = paths(["SYNBTC"], 1100, 22, start="2012-01-01")
        first = "2012-08-15"
    else:
        coins = [f"SYN{c}" for c in data.OLD_COINS]
        prices = paths(coins, 1400, 23, start="2016-01-01",
                       listing={coins[1]: 200, coins[3]: 500}, stop={coins[7]: 1000},
                       holes={coins[2]: [300, 301]})
        first = "2016-01-01"
    rf = data.daily_rf(rates, prices.index)
    volume = prices.notna().astype(float).where(prices.notna()) * 1e7
    panel = panel_of(prices, rf=rf, extra={"dollar_volume": volume},
                     eval_start=pd.Timestamp(first))
    return panel, {"source": "made up"}


def test_reader_run_end_to_end_on_synthetic_panels(pre, tmp_path, monkeypatch):
    seen = []
    real_check = engine.check_run

    def watch(panel, info, register, infos=None):
        seen.extend([info] if infos is None else infos)
        return real_check(panel, info, register, infos)

    monkeypatch.setattr(engine, "check_run", watch)
    json_path = tmp_path / "locked.json"
    report = run_locked.execute(
        pre, run_locked.SETS, panel_for=synthetic_sets, spy=made_up_spy(),
        out_dir=tmp_path / "out", json_path=json_path, reader="test reader",
        frozen_hash=pre.sha256,
        dev_report={"grid_average": {"sharpe": {"sharpe": 0.5}}})
    saved = json.loads(json_path.read_text())
    assert list(saved["sets"]) == list(run_locked.SETS) and saved["reader"] == "test reader"
    assert saved["loader_sha256"] == data.LOADER_SHA256
    assert [saved["sets"][s]["purpose"] for s in run_locked.SETS] == \
        ["locked", "replication", "replication"]
    for name, entry in saved["sets"].items():
        assert set(entry["cells"]) == {str(n) for n in GRID}
        assert "t" in entry["t_mean_excess"] and "sharpe_diff" in entry["vs_holding"]
        assert "above_holding_same_start" in entry and "liquidity" in entry
        assert "days_any_trend_cell" in entry["financing"]
        assert set(entry["engine"]["runs"]) == {"trend", "holding", run_dev.EXTRA}
        assert entry["engine"]["runs"]["trend"]["settings"]["cells"] == len(GRID)
        for label in entry["engine"]["runs"]:
            for what in ("daily", "held"):
                assert (tmp_path / "out" / name / f"{label}_{what}.parquet").exists()
        assert (tmp_path / "out" / name / "returns.parquet").exists()
    assert "vs_spy" in saved["sets"]["locked"] and "against_development" in saved["sets"]["locked"]
    assert set(saved["falsifier_1"]["above_holding"]) == set(run_locked.SETS[1:])
    assert report["sets"]["old_coins"]["orders"]["delistings"] > 0
    assert not registry.registry_path().exists()  # synthetic: no register row

    # every run the reader makes is allowed on a frozen panel (bench check, without a real read)
    frozen_panel = SimpleNamespace(grid=dict(pre.grid), kind="locked")
    assert len(seen) == 3 * 19
    for info in seen:
        engine.check_cell(frozen_panel, info)
        assert info.candidate == "crypto_trend" and info.purpose in ("locked", "replication")


def test_reader_main_wires_each_set_to_its_guard_read(frozen, tmp_path, monkeypatch, capsys):
    """``main`` with stand-ins for the guard's two one-time reads (the real ones are not called)."""
    calls = []

    def locked_panel(prereg_id, frozen_hash, fetch, reader):
        calls.append(("locked", prereg_id, frozen_hash, reader))
        return synthetic_sets("locked")[0]

    def replication_panel(prereg_id, frozen_hash, name, fetch, reader):
        calls.append((name, prereg_id, frozen_hash, reader))
        return synthetic_sets(name)[0]

    monkeypatch.setattr(run_locked, "guard", SimpleNamespace(
        locked_panel=locked_panel, replication_panel=replication_panel))
    monkeypatch.setattr(data, "SOURCES", dict.fromkeys(data.SOURCES, "made-up"))
    monkeypatch.setattr(data, "load_rates", made_up_rates)
    monkeypatch.setattr(data, "load_spy", lambda end: made_up_spy().loc[:pd.Timestamp(end)])
    monkeypatch.setattr(data, "loader_module", lambda name: None)
    monkeypatch.setattr(run_locked, "code_changes", lambda *args, **kwargs: [])
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))

    with pytest.raises(SystemExit, match="frozen hash"):
        run_locked.main(["reader two", "0" * 64])
    assert calls == []  # refused before any read
    run_locked.main(["reader two", frozen.sha256])
    assert calls == [(s, "crypto_trend", frozen.sha256, "reader two") for s in run_locked.SETS]
    assert "falsifier 1" in capsys.readouterr().out
    assert (registry.research_dir() / "results" / "crypto_trend" / "locked.json").exists()
    assert (tmp_path / "store" / "nl_results" / "crypto_trend" / "old_coins").is_dir()


def test_reader_run_keeps_earlier_sets_and_stops_at_a_failure(pre, tmp_path):
    keywords = {"spy": None, "out_dir": tmp_path / "out", "json_path": tmp_path / "locked.json",
                "reader": "r", "frozen_hash": pre.sha256}
    run_locked.execute(pre, ["btc_before_the_paper"], panel_for=synthetic_sets, **keywords)

    def broken(name):
        raise RuntimeError("load failed")

    with pytest.raises(RuntimeError):
        run_locked.execute(pre, ["old_coins", "locked"], panel_for=broken, **keywords)
    saved = json.loads((tmp_path / "locked.json").read_text())
    assert list(saved["sets"]) == ["btc_before_the_paper"]
    assert saved["failed"] == {"set": "old_coins", "error": "RuntimeError: load failed",
                               "not_run": ["locked"]}


def test_reader_paths_are_on_disk_before_any_statistic(pre, tmp_path, monkeypatch):
    def broken(*args):
        raise RuntimeError("a statistic failed")

    monkeypatch.setattr(run_dev, "evaluate", broken)
    with pytest.raises(RuntimeError):
        run_locked.execute(pre, ["btc_before_the_paper"], panel_for=synthetic_sets, spy=None,
                           out_dir=tmp_path / "out", json_path=tmp_path / "locked.json",
                           reader="r", frozen_hash=pre.sha256)
    folder = tmp_path / "out" / "btc_before_the_paper"
    names = {f"{label}_{what}.parquet" for label in ("trend", "holding", run_dev.EXTRA)
             for what in ("daily", "held")}
    names |= {"engine.json", "returns.parquet", "held_weights.parquet"}
    assert names <= {f.name for f in folder.iterdir()}


def test_falsifier_1_needs_both_replication_sets():
    def made(a=None, b=None):
        done = {}
        if a is not None:
            done["btc_before_the_paper"] = {"above_holding": a}
        if b is not None:
            done["old_coins"] = {"above_holding": b}
        return run_locked.falsifier_1(done)["falsified"]

    assert made(True, True) is False
    assert made(True, False) is True and made(False, True) is True and made(False) is True
    assert made(True) is None and made() is None


def test_preflight_refuses_before_any_read(pre):
    rates = made_up_rates()
    good = dict.fromkeys(data.SOURCES, "x")
    run_locked.preflight(pre, pre.sha256, run_locked.SETS, rates=rates, sources=good, changed=[])
    cases = [
        (dict(frozen_hash="0" * 64), "frozen hash"),
        (dict(sources={**good, "EOS": None}), "no data source"),
        (dict(rates=rates.loc[:"2025-12-31"]), "T-bill"),
        (dict(changed=["scripts/nl/tests_crypto_trend/rule.py"]), "not the committed code"),
    ]
    for change, message in cases:
        arguments = {"frozen_hash": pre.sha256, "rates": rates, "sources": good, "changed": [],
                     **change}
        with pytest.raises(SystemExit, match=message):
            run_locked.preflight(pre, arguments.pop("frozen_hash"), run_locked.SETS, **arguments)


def test_code_changes_sees_changed_and_new_files(tmp_path):
    root = tmp_path / "repo"
    folder = root / "scripts" / "nl" / "tests_crypto_trend"
    folder.mkdir(parents=True)
    (folder / "rule.py").write_text("x = 1\n")
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "code")
    commit = _git(root, "rev-parse", "HEAD")
    assert run_locked.code_changes(commit, root) == []
    (folder / "rule.py").write_text("x = 2\n")
    (folder / "new.py").write_text("y = 1\n")
    changed = ["scripts/nl/tests_crypto_trend/new.py", "scripts/nl/tests_crypto_trend/rule.py"]
    assert run_locked.code_changes(commit, root) == changed
    assert run_locked.code_changes(root=root) == changed  # default: against HEAD
