"""Sleeve weights after the close, the crypto instrument, the refusals of the assembly and the
adapter stubs."""

import numpy as np
import pandas as pd
import pytest
from bench import engine, validate

from tests_multi_premium import inputs, toy

from .hand import DAYS, constant, rows, sleeve, zigzag

COSTS = engine.Costs(bps=5.0)
HOLD = {"cash": "tbill", "missing": "hold", "delisting": {"*": -0.30}}


@pytest.fixture(scope="module")
def data():
    return toy.market(3)


@pytest.fixture(scope="module")
def cells(data):
    return [toy._momentum(data.prices, n) for n in (3, 5)]


def whole_run(data, cells):
    """Start-of-day weights of the engine on the whole data."""
    prices = data.prices[toy.STOCKS]
    _, _, cols, held, _, _ = engine.simulate_cells(
        prices, data.rf.to_numpy(), cells, COSTS, lag=1, start=0, end=len(prices) - 1, ppy=252,
        **HOLD)
    return held, cols


# a month end, a fill day, a delisting's first day without a price plus 8 sessions, and later
@pytest.mark.parametrize("end", ["2008-06-30", "2009-03-26", "2009-11-02", "2011-06-15"])
def test_weights_after_the_close_are_the_engines_next_start_of_day(data, cells, end):
    held, cols = whole_run(data, cells)
    prices = data.prices[toy.STOCKS].loc[:end]
    frames = [c.loc[:end] for c in cells]
    runs = inputs.after_close(prices, data.rf.loc[:end], frames, COSTS, **HOLD)
    n = len(prices)
    for k, one in enumerate(runs):
        np.testing.assert_array_equal(one.held.to_numpy(), held[1 : n + 1, k])  # last day too
        cost, pre = cols["cost"][:n, k], cols["pre"][:n, k]
        np.testing.assert_array_equal(one.net.to_numpy(), (1 + pre) * (1 - cost) - 1)
        np.testing.assert_array_equal(one.net_2x.to_numpy(), (1 + pre) * (1 - 2 * cost) - 1)


def test_an_order_filled_on_the_last_day_is_in_the_last_weights(data):
    prices = data.prices[["SYNSPY"]].loc[:"2009-02-13"]
    order = pd.DataFrame({"SYNSPY": [0.7]}, index=[prices.index[-2]])
    late = pd.DataFrame({"SYNSPY": [0.1]}, index=[prices.index[-1]])  # fills after the data
    for frame, want in ((order, 0.7), (pd.concat([order, late]), 0.7)):
        (one,) = inputs.after_close(prices, data.rf.loc[prices.index], [frame], COSTS)
        assert one.held.iloc[-1, 0] == pytest.approx(want, abs=1e-12)
        assert one.held.iloc[-2, 0] == 0


def test_from_engine_counts_the_average_from_the_sleeves_own_start(data, cells):
    prices = data.prices[toy.STOCKS]
    made = inputs.from_engine(prices, data.rf, cells, COSTS, start="2008-01-02", **HOLD)
    runs = inputs.after_close(prices, data.rf, cells, COSTS, **HOLD)
    assert made.net.index[0] == pd.Timestamp("2008-01-02") and len(made.held) == 2
    np.testing.assert_allclose(made.net, ((runs[0].net + runs[1].net) / 2).loc["2008-01-02":],
                               rtol=0, atol=1e-18)
    inputs.check_net(made, made.net.copy())
    with pytest.raises(ValueError, match="differ from the saved path"):
        inputs.check_net(made, made.net + 2e-9)
    with pytest.raises(ValueError, match="date.s. missing"):
        inputs.check_net(made, pd.Series(0.0, index=prices.index))


def coin_path(returns: dict, start: str, end: str) -> validate.Headline:
    days = pd.date_range(start, end)
    net = pd.Series(0.0, index=days)
    for day, value in returns.items():
        net.loc[day] = value
    daily = pd.DataFrame(0.0, index=days, columns=list(validate.DAILY_COLUMNS))
    daily["net"] = daily["pre"] = daily["gross"] = daily["excess"] = net
    daily["net_2x"] = daily["excess_2x"] = 2 * net
    return validate.Headline("grid_average", daily, None, {}, "synthetic", 365, 1)


def test_crypto_days_compound_onto_the_next_session_over_weekends_and_holidays():
    # 2010-01-16/17 is a weekend and 01-18 Martin Luther King Day: all count on 01-19
    moves = {"2010-01-15": 0.01, "2010-01-16": 0.02, "2010-01-17": -0.03, "2010-01-18": 0.04,
             "2010-01-19": 0.05, "2010-01-20": -0.01}
    sessions = toy.sessions("2010-01-11", "2010-01-29")
    made = inputs.crypto_input(coin_path(moves, "2010-01-13", "2010-01-20"), sessions)
    holiday = 1.02 * 0.97 * 1.04 * 1.05 - 1
    assert made.net.loc["2010-01-19"] == pytest.approx(holiday, abs=1e-15)
    assert made.net.loc["2010-01-15"] == pytest.approx(0.01, abs=1e-15)
    assert made.net.loc["2010-01-20"] == pytest.approx(-0.01, abs=1e-15)
    assert made.net.index[0] == pd.Timestamp("2010-01-13")
    assert pd.Timestamp("2010-01-18") not in made.prices.index
    level = made.prices["CRYPTO_SLEEVE"]
    assert level.index[0] == pd.Timestamp("2010-01-12")  # one session before the first return
    assert level.iloc[0] == 100
    np.testing.assert_allclose(level.pct_change().iloc[1:],
                               made.net.reindex(level.index[1:], fill_value=0.0), atol=1e-15)
    assert (made.held[0]["CRYPTO_SLEEVE"] == 1).all() and not len(made.orders[0])
    np.testing.assert_allclose(made.net_2x.loc["2010-01-15"], 0.02)
    # the sleeve's calendar runs to the last session the path covers
    assert made.prices.index[-1] == pd.Timestamp("2010-01-20")


def two(**kw):
    return {"a": sleeve(constant({"SYNA": 1.0}), zigzag(0.01)),
            "b": sleeve(constant({"SYNB": 1.0}), zigzag(0.01)), **kw}


def assemble(built, end=None, rf=None):
    end = DAYS[-1] if end is None else end
    return inputs.assemble(built, pd.Series(0.0, index=DAYS) if rf is None else rf, end)


def test_assembly_merges_one_price_column_per_ticker():
    late = DAYS[50:]
    b = sleeve(constant({"SYNA": 1.0}, late), zigzag(0.01, late), price=100.0 * (1 + 1e-12))
    out = assemble(two(b=b))
    assert list(out["prices"].columns) == ["SYNA"]
    assert out["prices"]["SYNA"].notna().all() and out["static"] == []
    assert (out["extra"]["held|b|0"].iloc[:50] == 0).all().all()  # before the sleeve: nothing
    assert out["extra"]["net"]["b"].iloc[:50].isna().all()


def test_assembly_refuses_two_prices_of_one_ticker():
    other = sleeve(constant({"SYNA": 1.0}), zigzag(0.01), price=100.001)
    with pytest.raises(ValueError, match="SYNA: a and b give different prices"):
        assemble(two(b=other))
    holed = two(b=sleeve(constant({"SYNA": 1.0}), zigzag(0.01)))
    holed["b"].prices.iloc[20, 0] = np.nan  # a hole inside both spans
    with pytest.raises(ValueError, match="different prices"):
        assemble(holed)


def test_assembly_refuses_holes_in_the_net_returns():
    holed = zigzag(0.01)
    holed.iloc[30] = np.nan
    with pytest.raises(ValueError, match="hole"):
        sleeve(constant({"SYNA": 1.0}), holed)
    with pytest.raises(ValueError, match="without a gap"):
        sleeve(constant({"SYNA": 1.0}), zigzag(0.01).drop(DAYS[30]))
    with pytest.raises(ValueError, match="without a gap"):
        sleeve(constant({"SYNA": 1.0}), zigzag(0.01).iloc[:-1])  # stops early


def test_assembly_refuses_another_calendar_and_data_after_the_end():
    thin = DAYS.delete(40)
    b = sleeve(constant({"SYNB": 1.0}, thin), zigzag(0.01, thin))
    with pytest.raises(ValueError, match="b is on another calendar"):
        assemble(two(b=b))
    stops = DAYS[:-5]
    b = sleeve(constant({"SYNB": 1.0}, stops), zigzag(0.01, stops))
    with pytest.raises(ValueError, match="b is on another calendar"):
        assemble(two(b=b))
    with pytest.raises(ValueError, match="after the requested end"):
        assemble(two(), end=DAYS[-2])
    with pytest.raises(ValueError, match="rf must have a value"):
        assemble(two(), rf=pd.Series(0.0, index=DAYS[1:]))


def test_delisting_entries_are_kept_and_must_not_contradict():
    built = two()
    object.__setattr__(built["a"], "delisting", {"*": -0.3})
    out = assemble(built)
    assert out["static"] == ["delisting"] and out["extra"]["delisting"]["*"] == -0.3
    object.__setattr__(built["b"], "delisting", {"*": -0.5})
    with pytest.raises(ValueError, match="delisting return"):
        assemble(built)


def test_a_sleeve_input_refuses_weights_it_cannot_price():
    with pytest.raises(ValueError, match="without prices"):
        inputs.SleeveInput([pd.DataFrame()], [constant({"SYNB": 1.0})], zigzag(0.01),
                           zigzag(0.01), constant({"SYNA": 100.0}))
    with pytest.raises(ValueError, match="exactly the dates"):
        inputs.SleeveInput([pd.DataFrame()], [constant({"SYNA": 1.0}).iloc[1:]], zigzag(0.01),
                           zigzag(0.01), constant({"SYNA": 100.0}))
    with pytest.raises(ValueError, match="numbers and NaN"):
        bad = rows({"2009-01-14": {"SYNA": 1.0, "SYNB": 0.0}})
        bad.iloc[0, 1] = np.nan
        sleeve(constant({"SYNA": 1.0, "SYNB": 0.0}), zigzag(0.01), bad)


def test_the_fetch_asks_every_adapter_for_the_same_end():
    asked = []

    def adapter(name):
        def load(end):
            asked.append((name, end))
            return two()[name]

        return load

    out = inputs.fetch_of({n: adapter(n) for n in "ab"},
                          lambda days: pd.Series(0.0, index=days))(None, DAYS[-1])
    assert asked == [("a", DAYS[-1]), ("b", DAYS[-1])]
    assert set(out) == {"prices", "rf", "extra", "static"}
