"""Timing: the two-way identity of the book's return, the look-ahead probe (with leaking variants
it must catch) and truncation."""

import numpy as np
import pandas as pd
import pytest
from bench import engine, prereg, probes, validate
from bench.panel import synthetic_panel

from tests_multi_premium import inputs, rule, toy

FREE = engine.Costs(bps=0.0, borrow_bps=0.0, financing_spread=0.0)
FIRST_FILL = pd.Timestamp("2009-01-02")


# --------------------------------------------------------------------------- two-way identity
def calendar_of_alternate_days():
    """Sessions to the end of January 2009. Prices move only every other day: never on the first
    fill nor on any second day after it, so a fill never meets a move."""
    days = toy.sessions("2007-09-04", "2009-01-30")
    moves = (np.arange(len(days)) - days.get_loc(FIRST_FILL)) % 2 == 1
    return days, moves


def built_of(orders_every_move_day: bool):
    days, moves = calendar_of_alternate_days()
    rng = np.random.default_rng(7)
    names = [f"SYN{i}" for i in range(8)]
    ret = rng.normal(0, 0.01, (len(days), len(names))) * moves[:, None]
    ret[0] = 0.0
    prices = pd.DataFrame(100 * np.cumprod(1 + ret, axis=0), index=days, columns=names)
    rf = pd.Series(0.0, index=days)

    def weights(cols, size, signed=False):
        w = rng.random(len(cols)) + 0.2
        if signed:
            w[0] = -w[0]
        return dict(zip(cols, size * w / np.abs(w).sum(), strict=True))

    def one(cols, size, signed=False):
        at = days[moves] if orders_every_move_day else days[[1]]
        frame = pd.DataFrame([weights(cols, size, signed) for _ in at], index=at, columns=cols)
        return inputs.from_engine(prices[cols], rf, [frame], FREE, start=days[0])

    built = {"rb_core": one(names[0:3], 1.0), "xa_trend": one(names[2:5], 0.9),
             "mom_div": one(names[4:7], 1.0), "crypto_trend": one(names[6:8], 0.8),
             "tsy_eom": one(names[1:3], 0.3, signed=True),
             "muni_cef_january": one(names[5:8], 0.3, signed=True)}
    return built, rf


@pytest.mark.parametrize("overlays", ["without", "with"])
def test_the_books_return_is_the_shares_times_the_sleeves_returns_plus_the_overlays(overlays):
    """No cost, no interest, no reset. Without overlays the sleeves never trade again and no row
    follows the first; with them the sleeves and overlays order on every day that moves."""
    every = overlays == "with"
    built, rf = built_of(every)
    data = inputs.assemble(built, rf, rf.index[-1])
    p = synthetic_panel(data["prices"], data["rf"], data["extra"])
    path = rule.shares_of(p, rule.all_in(), "sd_252")
    assert [str(d.date()) for d in path.resets.index[:1]] == ["2008-12-31"]
    assert not len(path.resets.loc["2009-01-02":"2009-01-29"])
    rows = rule.signal(p, overlays=overlays)
    assert (len(rows.loc[:"2009-01-29"]) > 8) is every
    book = engine.run_weights(p, rows, FREE, cash="tbill", info=None, register=False).daily
    days = p.prices.index[p.prices.index > FIRST_FILL]
    want = (path.after.shift(1) * p.extra["net"][path.after.columns]).sum(axis=1).loc[days]
    if every:
        assert rows.abs().sum(axis=1).max() < 1.3  # no scaling
        for name, multiple in rule.PARAMS["overlays"].items():
            want = want + multiple * p.extra["net"][name].loc[days]
    np.testing.assert_allclose(book.loc[days, "net"], want, rtol=0, atol=1e-12)
    assert np.abs(want).max() > 0.002


# -------------------------------------------------------------------------------------- probe
@pytest.fixture(scope="module")
def data():
    return toy.market(0)


@pytest.fixture(scope="module")
def panel(data):
    return toy.panel_of(toy.inputs_of(data), data.rf)


def cells():
    grid = {"roster": ["all_in"], "vol": ["sd_252", "sd_756"], "overlays": ["with", "without"]}
    return validate.grid_cells(grid)


def test_the_four_cells_are_the_preregistered_grid():
    assert validate.grid_cells(prereg.load("multi_premium").grid) == cells()
    assert len(cells()) == 4


@pytest.mark.parametrize("cell", cells(), ids=lambda c: f"{c['vol']}-{c['overlays']}")
def test_no_look_ahead(panel, cell):
    result = probes.lookahead(rule.signal, panel, cell)
    assert result.ok, result.message()
    assert not result.errors or all(e["kind"] == "nan" for e in result.errors)
    assert result.reacts_to["net"] and result.reacts_to["held|rb_core|0"]
    assert result.reacts_to["orders|mom_div|0"]
    assert result.reacts_to["prices"] is False  # the book reads the sleeves' weights only
    assert not [w for w in result.warnings if "data ends" in w]


def leaking(what: str):
    """The book with one input ("held": every weight frame, "net": the returns) taken a day
    early."""
    def signal(p, **params):
        extra = {key: value.shift(-1).ffill() if key == what or key.startswith(what + "|")
                 else value for key, value in p.extra.items()}
        return rule.signal(p.with_prices(p.prices, extra), **params)

    return signal


@pytest.mark.parametrize("what", ["held", "net"])
def test_the_probe_catches_a_book_that_looks_a_day_ahead(panel, what):
    result = probes.lookahead(leaking(what), panel, cells()[0])
    assert not result.passed, result.message()
    assert result.first_difference is not None


def test_the_probe_catches_order_rows_taken_a_day_early(panel):
    def signal(p, **params):
        extra = dict(p.extra)
        for key in p.extra:
            if key.startswith("orders|"):  # the row of t+1 is read on t
                days = p.prices.index
                at = days.get_indexer(p.extra[key].index) - 1
                extra[key] = p.extra[key].iloc[at >= 0].set_axis(days[at[at >= 0]])
        return rule.signal(p.with_prices(p.prices, extra), **params)

    result = probes.lookahead(signal, panel, cells()[0])
    assert not result.passed, result.message()


# --------------------------------------------------------------------------------- truncation
# cut at a month end, two days before one, mid month, the fill day of a month, and a year end
CUTS = ["2009-08-31", "2010-02-24", "2010-06-16", "2010-09-01", "2010-12-31", "2011-07-29"]


@pytest.mark.parametrize("cut", CUTS)
def test_rows_to_t_are_the_same_from_data_cut_at_t(data, panel, cut):
    """Everything is built again from the cut data: sleeve rules, their engine runs, the crypto
    path, the assembly and the book. (A name that stopped in the last five sessions of a cut is
    not yet delisted for the engine, so no cut is taken there.)"""
    short = toy.panel_of(toy.inputs_of(data, cut), data.rf, cut)
    assert short.prices.index[-1] == pd.Timestamp(cut)
    for cell in cells():
        full = rule.signal(panel, **cell).loc[:cut]
        again = rule.signal(short, **cell)
        assert set(again.columns) == set(full.columns)
        pd.testing.assert_frame_equal(again[full.columns], full, check_exact=False, rtol=0,
                                      atol=1e-15, check_freq=False)
        assert len(full) > 20
