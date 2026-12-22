import numpy as np
import pandas as pd
import pytest
from bench import engine, probes, series, sleeves
from bench.panel import synthetic_panel

JAN, FEB1, FEB2, FEB_END, MAR1 = (pd.Timestamp(d) for d in (
    "2021-01-29", "2021-02-01", "2021-02-02", "2021-02-26", "2021-03-01"))
DAYS = pd.bdate_range("2021-01-04", "2021-03-31")


def zigzag(amp, days=DAYS):
    """Returns +amp, -amp, ...: the sample sd of any even window of n is amp sqrt(n / (n-1))."""
    return pd.Series(amp * (-1.0) ** np.arange(len(days)), index=days)


def sigma(amp):
    return np.sqrt(252) * amp * np.sqrt(4 / 3)


def shares_of(net, budgets, caps=None, remainder="core", **kwargs):
    return sleeves.sleeve_shares(net, budgets, caps or {}, remainder, window=4, min_obs=4,
                                 **kwargs)


# ------------------------------------------------------------------------------- shares
def test_shares_by_hand():
    net = pd.DataFrame({"core": zigzag(0.01), "b": zigzag(0.02)})
    out = shares_of(net, {"core": 1.0, "b": 1.0})
    c = np.array([2 / 3, 1 / 3])
    assert list(out.targets.index) == [JAN, FEB_END, DAYS[-1]]
    assert list(out.resets.index) == [JAN]
    np.testing.assert_allclose(out.targets.loc[JAN], c, rtol=1e-12)
    assert (out.after.loc[:JAN] == 0).all().all()  # decided, not yet filled
    np.testing.assert_allclose(out.after.loc[FEB1], c, rtol=1e-12)
    r = net.loc[FEB2].to_numpy()
    np.testing.assert_allclose(out.after.loc[FEB2], c * (1 + r) / (1 + c @ r), rtol=1e-12)


def test_volatility_floor_and_budgets():
    net = pd.DataFrame({"core": zigzag(0.01), "b": zigzag(0.0001)})
    c = shares_of(net, {"core": 1.0, "b": 0.5}).targets.loc[JAN]
    raw = np.array([1.0 / sigma(0.01), 0.5 / 0.06])
    np.testing.assert_allclose(c, raw / raw.sum(), rtol=1e-12)


def test_caps_go_to_the_remainder_and_missing_sleeves_drop_out():
    net = pd.DataFrame({"core": zigzag(0.01), "mom": zigzag(0.01), "coin": zigzag(0.01)})
    budgets, caps = {"core": 1.0, "mom": 0.5, "coin": 0.25}, {"mom": 0.2, "coin": 0.05}
    np.testing.assert_allclose(shares_of(net, budgets, caps).targets.loc[JAN], [0.75, 0.2, 0.05])

    late = net.copy()
    late.loc[:JAN, "mom"] = np.nan  # no return yet at the end of January
    out = shares_of(late, budgets, caps)
    np.testing.assert_allclose(out.targets.loc[JAN], [0.95, 0.0, 0.05])
    np.testing.assert_allclose(out.targets.loc[FEB_END], [0.75, 0.2, 0.05])
    assert list(out.resets.index) == [JAN, FEB_END]

    no_core = net.assign(core=np.nan)  # the excess over the caps then stays in cash
    np.testing.assert_allclose(shares_of(no_core, budgets, caps).targets.loc[JAN],
                               [0.0, 0.2, 0.05])
    short = sleeves.sleeve_shares(net, budgets, caps, "core", window=30, min_obs=25)
    assert (short.targets.loc[JAN] == 0).all() and JAN not in short.resets.index  # 20 returns
    assert short.targets.loc[FEB_END].sum() == pytest.approx(1.0)


@pytest.mark.parametrize(("move", "reset"), [(0.03, False), (0.10, True)])
def test_band(move, reset):
    net = pd.DataFrame({"core": zigzag(0.01), "b": zigzag(0.01)})
    net.loc["2021-02-05", "core"] = move  # long before the four days the sd is taken from
    out = shares_of(net, {"core": 1.0, "b": 1.0})
    assert (FEB_END in out.resets.index) is reset
    assert bool(abs(out.after.loc[FEB_END, "core"] - 0.5) > 0.02) is reset
    if reset:
        np.testing.assert_allclose(out.after.loc[MAR1], [0.5, 0.5])
    else:
        assert abs(out.after.loc[MAR1, "core"] - 0.5) > 0.001  # still drifting


def test_net_table():
    days = DAYS[:5]
    table = sleeves.net_table({"a": zigzag(0.01, days), "b": zigzag(0.01, days[2:])}, days)
    assert table["b"].isna().tolist() == [True, True, False, False, False]
    with pytest.raises(ValueError, match="no return on"):
        sleeves.net_table({"a": zigzag(0.01, days[:4])}, days)  # stops early
    with pytest.raises(ValueError, match="not in the calendar"):
        sleeves.net_table({"a": zigzag(0.01, DAYS[:6])}, days)


# ------------------------------------------------------------------------ sleeve weights
def frame(days, rows, columns):
    return pd.DataFrame(rows, index=pd.DatetimeIndex(days), columns=columns, dtype=float)


PRICES = pd.DataFrame({"SYNX": [100, 100, 110, 110, 99.0],
                       "SYNY": [50, 50, 50, 55, 55.0]}, index=DAYS[:5])


def test_drifted_by_hand():
    held = sleeves.drifted(frame(DAYS[:1], [[0.5, 0.0]], ["SYNX", "SYNY"]), PRICES)
    assert held.iloc[0].tolist() == [0.0, 0.0]
    assert held.iloc[1].tolist() == [0.5, 0.0]  # filled a day after the order
    assert held.iloc[2, 0] == pytest.approx(0.55 / 1.05)
    assert held.iloc[3, 0] == held.iloc[2, 0]
    w = held.iloc[3, 0]
    assert held.iloc[4, 0] == pytest.approx(w * 0.9 / (1 - 0.1 * w))


def test_grid_average_of_two_cells():
    one = frame(DAYS[:1], [[1.0]], ["SYNX"])
    two = frame(DAYS[2:3], [[1.0]], ["SYNY"])
    rows, held = sleeves.sleeve_state([one, two], PRICES)
    assert list(rows.index) == [DAYS[0], DAYS[2]]
    assert rows.iloc[0].tolist() == [0.5, 0.0]  # the second cell holds nothing yet
    assert rows.iloc[1].tolist() == [0.5, 0.5]  # first cell drifted (all in X), second orders
    assert held.iloc[3].tolist() == [0.5, 0.5]
    alone, _ = sleeves.sleeve_state(one, PRICES)
    pd.testing.assert_frame_equal(alone, one.assign(SYNY=0.0), check_freq=False)


# --------------------------------------------------------------------------------- book
def test_book_row_takes_orders_of_the_day_and_held_weights_of_the_others():
    days = DAYS[:5]
    shares = pd.DataFrame({"a": [0, 0, 0.6, 0.61, 0.62], "b": [0, 0, 0.4, 0.39, 0.38]},
                          index=days, dtype=float)
    resets = frame(days[1:2], [[0.6, 0.4]], ["a", "b"])
    held = {"a": frame(days, [[0.1 * i] for i in range(5)], ["SYNX"]),
            "b": frame(days, [[0.2 * i] for i in range(5)], ["SYNY"])}
    orders = {"a": frame([days[0], days[3]], [[1.0], [0.9]], ["SYNX"]),
              "b": frame([], np.empty((0, 1)), ["SYNY"])}
    book = sleeves.book(held, shares, resets, orders)
    # no row on day 0: the sleeve has no share yet
    assert list(book.index) == [days[1], days[3]]
    np.testing.assert_allclose(book.loc[days[1]], [0.6 * 0.1, 0.4 * 0.2])  # c, held at close
    np.testing.assert_allclose(book.loc[days[3]], [0.61 * 0.9, 0.39 * 0.6])  # order row of a


def one_day(base, overlays, max_gross=1.3):
    """The book row of one reset day: sleeve "a" with share 1 and overlays ``{name: (m, w)}``."""
    days = DAYS[:1]
    weights = {"a": base, **{name: w for name, (_, w) in overlays.items()}}
    held = {name: frame(days, [list(w.values())], list(w)) for name, w in weights.items()}
    orders = {name: h.iloc[:0] for name, h in held.items()}
    shares = frame(days, [[1.0]], ["a"])
    return sleeves.book(held, shares, shares, orders,
                        {name: m for name, (m, _) in overlays.items()}, max_gross).iloc[0]


def test_overlays_are_scaled_together_to_the_gross_cap():
    row = one_day({"X": 1.0}, {"o1": (0.5, {"Y": 1.0}), "o2": (0.3, {"Z": 1.0})})
    factor = 0.3 / 0.8
    assert row.to_dict() == pytest.approx({"X": 1.0, "Y": 0.5 * factor, "Z": 0.3 * factor})
    assert row.abs().sum() == pytest.approx(1.3)
    assert one_day({"X": 0.5}, {"o1": (0.5, {"Y": 1.0})}).to_dict() == {"X": 0.5, "Y": 0.5}


def test_the_cap_is_on_the_sum_after_netting():
    # |0.2 - f| + 0.8: falls first, then rises; 1.3 is reached at f = 0.7
    row = one_day({"X": 0.2, "Z": 0.8}, {"o": (1.0, {"X": -1.0})})
    assert row.to_dict() == pytest.approx({"X": -0.5, "Z": 0.8})
    # netting makes room: 1.0 + 0.5 would break the cap without it
    assert one_day({"X": 1.0}, {"o": (0.5, {"X": -1.0})}).to_dict() == {"X": 0.5}
    # sleeves alone above the cap: the overlays get nothing
    assert one_day({"X": 1.5}, {"o": (0.5, {"Y": 1.0})}).to_dict() == {"X": 1.5, "Y": 0.0}


def test_netting_gives_one_small_position_and_lower_cost():
    days = DAYS[:6]
    prices = pd.DataFrame(100.0, index=days, columns=["SYN_IEF", "SYN_SPY"])
    a = frame(days[:1], [[1.0, 0.0]], list(prices))
    b = frame(days[:1], [[-0.8, 0.8]], list(prices))
    state = {"a": sleeves.sleeve_state(a, prices), "b": sleeves.sleeve_state(b, prices)}
    shares = pd.DataFrame(0.5, index=days, columns=["a", "b"])
    book = sleeves.book({n: s[1] for n, s in state.items()}, shares, shares.iloc[:0],
                        {n: s[0] for n, s in state.items()})
    np.testing.assert_allclose(book.loc[days[0]], [0.1, 0.4])
    panel = synthetic_panel(prices)

    def cost(weights):
        return engine.run_weights(panel, weights, engine.Costs(bps=10.0), cash="zero",
                                  info=None).daily["cost"].sum()

    assert cost(book) == pytest.approx(0.5 * 10e-4)
    assert 0.5 * cost(a) + 0.5 * cost(b) == pytest.approx(1.3 * 10e-4)


def monthly_top(prices, lookback=20):
    """Month-end rows: all in the instrument with the best return of ``lookback`` days."""
    month = prices.index.to_period("M")
    ends = np.append(month[1:] != month[:-1], False)
    past = prices.pct_change(lookback, fill_method=None)[ends].dropna()
    return past.eq(past.max(axis=1), axis=0).astype(float)


def random_prices(columns, n=600, seed=7):
    days = pd.bdate_range("2018-01-01", periods=n)
    r = np.random.default_rng(seed).normal(3e-4, 0.01, (n, len(columns)))
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=days, columns=columns)


def test_one_sleeve_without_overlay_is_the_sleeve_run_itself():
    prices = random_prices(["SYN1", "SYN2", "SYN3"])
    panel = synthetic_panel(prices)
    rows = monthly_top(prices)
    costs = engine.Costs(bps=5.0)
    own = engine.run_weights(panel, rows, costs, cash="zero", info=None)

    net = sleeves.net_table({"a": own.daily["net"]}, prices.index)
    shares = sleeves.sleeve_shares(net, {"a": 1.0}, {}, "a", window=252)
    state = sleeves.sleeve_state(rows, prices)
    book = sleeves.book({"a": state[1]}, shares.after, shares.resets, {"a": state[0]})
    whole = engine.run_weights(panel, book, costs, cash="zero", info=None)

    # drifted() is the engine's own drift (no interest, long only): weights after each close
    np.testing.assert_allclose(state[1].iloc[:-1], own.held.iloc[1:], rtol=0, atol=1e-15)
    start = shares.resets.index[0]  # one reset: the first month end with 252 returns
    assert len(shares.resets) == 1 and start == rows.index[rows.index >= prices.index[251]][0]
    pd.testing.assert_frame_equal(book, rows.loc[start:], check_freq=False)
    filled = prices.index.get_loc(start) + 1
    assert (whole.daily["net"].iloc[:filled] == 0).all()  # absent until then
    later = slice(prices.index[filled + 1], None)
    np.testing.assert_allclose(whole.daily["net"].loc[later], own.daily["net"].loc[later],
                               rtol=0, atol=1e-15)


# ----------------------------------------------------------------------------- look-ahead
def probe_panel():
    prices = random_prices(["SYNA1", "SYNA2", "SYNB", "SYNO"], n=420, seed=3)
    coin = pd.Series(np.random.default_rng(5).normal(1e-3, 0.03, len(prices)), prices.index)
    coin.iloc[:150] = np.nan  # this sleeve starts late
    prices["SYN_CRYPTO"] = series.levels(coin)
    moves = prices.pct_change(fill_method=None)
    net = sleeves.net_table({"a": moves["SYNA1"].fillna(0.0), "b": moves["SYNB"].fillna(0.0),
                             "coin": coin}, prices.index)
    month = prices.index.to_period("M")
    month_start = prices.index[np.append(False, month[1:] != month[:-1])]
    extra = {
        "net": net,
        "a": 0.4 + 0.2 * monthly_top(prices[["SYNA1", "SYNA2"]]),  # both held: they drift
        "b": frame(month_start, np.ones((len(month_start), 1)), ["SYNB"]),
        "coin": frame(prices.index[149:150], [[1.0]], ["SYN_CRYPTO"]),
        "o": frame(prices.index[5::15], [[0.9]] * len(prices.index[5::15]), ["SYNO"]),
    }
    return synthetic_panel(prices, extra=extra)


def book_signal(panel, leak=False):
    net = panel.extra["net"].shift(-1) if leak else panel.extra["net"]
    shares = sleeves.sleeve_shares(net, {"a": 1.0, "b": 0.5, "coin": 0.25},
                                   {"b": 0.4, "coin": 0.05}, "a", window=63, min_obs=63)
    names = ["a", "b", "coin", "o"]
    state = {n: sleeves.sleeve_state(panel.extra[n], panel.prices) for n in names}
    return sleeves.book({n: s[1] for n, s in state.items()}, shares.after, shares.resets,
                        {n: s[0] for n, s in state.items()}, overlays={"o": 0.2})


def test_probe():
    panel = probe_panel()
    book = book_signal(panel)
    assert (book["SYN_CRYPTO"] > 0.02).any()
    run = engine.run_weights(panel, book, engine.Costs(bps={"*": 5.0, "SYN_CRYPTO": 0.0}),
                             cash="zero", info=None)
    assert np.isfinite(run.daily["net"]).all()
    result = probes.lookahead(book_signal, panel, {})
    assert result.ok, result.message()
    assert not [w for w in result.warnings if "data ends" in w], result.warnings
    assert all(result.reacts_to.values()), result.reacts_to
    assert not probes.lookahead(book_signal, panel, {"leak": True}).passed
