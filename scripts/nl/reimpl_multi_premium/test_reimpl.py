"""Toy-data tests of the blind re-implementation; every expected number is worked out by hand."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# loaded by path: other re-implementation folders have a module of the same name
_spec = importlib.util.spec_from_file_location(
    "reimpl_multi_premium", Path(__file__).with_name("reimpl.py")
)
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

approx = pytest.approx


def sessions(a="2007-01-01", b="2009-06-30"):
    d = pd.bdate_range(a, b)
    return d[~((d.month == 1) & (d.day == 1))]


DAYS = sessions()
NONE = pd.DatetimeIndex([])
EMPTY = pd.Series(dtype=float, index=NONE)
COSTS = {"SPY": 2, "MUB": 15, "FUND": 15, "*": 5}


def ts(day):
    return pd.Timestamp(day)


def flat(dates=DAYS, r=0.0):
    return pd.Series(r, index=dates, dtype=float)


def alternating(vol, dates=DAYS):
    """+a, -a, ...: any 252 in a row have mean 0 and yearly sd a * 252 / sqrt(251) = vol."""
    a = vol * np.sqrt(251) / 252
    return pd.Series(np.where(np.arange(len(dates)) % 2 == 0, a, -a), index=dates)


def panel(*names, dates=DAYS):
    return pd.DataFrame(100.0, index=dates, columns=list(names))


def holding(weights, dates=DAYS):
    """A position held all along."""
    held = pd.DataFrame([weights] * len(dates), index=dates, dtype=float)
    return {"orders": pd.DataFrame(index=NONE), "held": held}


def switch(old, new, day, dates=DAYS):
    """Holds ``old``; orders ``new`` at the close of ``day``, filled one session later."""
    names = sorted(set(old) | set(new))
    fill_day = dates[dates.get_loc(ts(day)) + 1]
    held = pd.DataFrame(
        [new if d > fill_day else old for d in dates], index=dates, columns=names, dtype=float
    ).fillna(0.0)
    orders = pd.DataFrame([new], index=[ts(day)], columns=names, dtype=float).fillna(0.0)
    return {"orders": orders, "held": held}


def sleeve(net=None, *cells):
    return {
        "net": EMPTY if net is None else net,
        "cells": {f"c{i}": c for i, c in enumerate(cells)},
    }


def six(**given):
    out = {name: sleeve() for name in R.ROSTER}
    out.update(given)
    return out


def go(sleeves, prices=None, rf=0.0, delisting=None, costs=COSTS, **kw):
    prices = panel("SPY", "IEF") if prices is None else prices
    return R.run(prices, flat(prices.index, rf), sleeves, delisting or {}, costs, **kw)


def monthly(out, vol="sd_252"):
    return out["shares"][vol]


# ------------------------------------------------------------------ volatility and shares
def test_floor_of_six_percent():
    out = go(six(rb_core=sleeve(alternating(0.12)), xa_trend=sleeve(alternating(0.01))))
    first = monthly(out).loc["2009-01-02"]
    assert first["sigma_rb_core"] == approx(0.12)
    assert first["sigma_xa_trend"] == 0.06
    # raw 1/0.12 and 1/0.06 = 1 : 2
    assert first["target_rb_core"] == approx(1 / 3)
    assert first["target_xa_trend"] == approx(2 / 3)


def test_251_returns_are_not_enough():
    assert R.sleeve_sigma(np.zeros(251), 252) is None
    assert R.sleeve_sigma(np.zeros(252), 252) == 0.06
    past = DAYS[DAYS <= "2008-12-31"]
    for count, c_trend in ((251, 0.0), (252, 0.5)):
        trend = flat(DAYS[DAYS >= past[-count]])
        out = go(six(rb_core=sleeve(flat()), xa_trend=sleeve(trend)))
        table = monthly(out)
        assert table.loc["2009-01-02", "target_xa_trend"] == c_trend
        assert table.loc["2009-01-02", "target_rb_core"] == 1.0 - c_trend
        assert table.loc["2009-02-02", "target_xa_trend"] == 0.5
        assert bool(table.loc["2009-02-02", "reset"]) is (count == 251)


def test_sleeve_that_starts_late():
    trend = flat(DAYS[DAYS >= "2008-06-02"])
    # Jun-Dec 2008: 153 sessions; Jan-Apr 2009: 21+20+22+22 = 85; May: 21
    assert (trend.index <= "2009-04-30").sum() == 238
    assert (trend.index <= "2009-05-29").sum() == 259
    table = monthly(go(six(rb_core=sleeve(flat()), xa_trend=sleeve(trend))))
    assert table.loc["2009-05-01", "target_xa_trend"] == 0.0
    assert table.loc["2009-06-01", "target_xa_trend"] == 0.5
    assert list(table.index[table["reset"].astype(bool)]) == [ts("2009-01-02"), ts("2009-06-01")]


def test_caps_give_the_surplus_to_core():
    coin = flat(pd.date_range("2007-01-01", "2009-06-30"))
    out = go(
        six(
            rb_core=sleeve(alternating(0.12)),
            xa_trend=sleeve(alternating(0.12)),
            mom_div=sleeve(flat()),
            crypto_trend=sleeve(coin),
        )
    )
    first = monthly(out).loc["2009-01-02"]
    # raw: 8.33, 8.33, 0.5/0.06 = 8.33, 0.25/0.06 = 4.17 -> 2/7, 2/7, 2/7, 1/7 before caps
    assert first["target_mom_div"] == approx(0.20)
    assert first["target_crypto_trend"] == approx(0.05)
    assert first["target_xa_trend"] == approx(2 / 7)
    assert first["target_rb_core"] == approx(13 / 28)  # 2/7 + 3/35 + 13/140


def test_cap_surplus_without_core_history_stays_in_cash():
    sigma = {"rb_core": None, "xa_trend": 0.12, "mom_div": 0.06, "crypto_trend": None}
    c = R.target_shares(sigma, R.BUDGETS, R.CAPS, R.SURPLUS_TO)
    assert c == {"rb_core": 0.0, "xa_trend": approx(0.5), "mom_div": 0.2, "crypto_trend": 0.0}


def test_756_window():
    a, b = 0.005, 0.015
    older = np.tile([b, -b], 252)  # 504 returns
    recent = np.tile([a, -a], 126)  # 252 returns
    both = np.concatenate([older, recent])
    want = np.sqrt(252 * (504 * b * b + 252 * a * a) / 755)
    assert R.sleeve_sigma(both, 756) == approx(want)
    assert R.sleeve_sigma(both, 252) == approx(a * 252 / np.sqrt(251))
    assert R.sleeve_sigma(np.concatenate([np.full(100, 0.5), both]), 756) == approx(want)


def test_band_and_drift_of_shares():
    # constant returns have no volatility: both floored, c = 0.5 each, always
    table = monthly(go(six(rb_core=sleeve(flat(r=0.003)), xa_trend=sleeve(flat()))))
    feb, mar = table.loc["2009-02-02"], table.loc["2009-03-02"]
    g20, g21, g40 = 1.003**20, 1.003**21, 1.003**40  # sessions since the fill on 01-02
    assert feb["before_rb_core"] == approx(g20 / (1 + g20))  # 0.5150: inside the band
    assert not feb["reset"]
    assert feb["share_rb_core"] == approx(g21 / (1 + g21))
    assert mar["before_rb_core"] == approx(g40 / (1 + g40))  # 0.5299: outside
    assert mar["reset"]
    assert mar["share_rb_core"] == 0.5


def test_band_is_strictly_more_than_two_points():
    assert not R.needs_reset([0.5, 0.5], [0.52, 0.48])
    assert R.needs_reset([0.5, 0.5], [0.5201, 0.4799])


# ------------------------------------------------------------------ the book
def test_first_order():
    out = go(six(rb_core=sleeve(flat(), holding({"SPY": 1.0}))), rf=0.0001)
    cell = out["cells"]["sd_252_with"]
    assert list(cell["orders"].index) == [ts("2008-12-31")]
    assert cell["orders"].loc["2008-12-31", "SPY"] == 1.0
    assert cell["weights"].index[0] == ts("2009-01-02")
    assert not cell["weights"].iloc[0].any()
    assert cell["weights"].iloc[1]["SPY"] == 1.0
    assert cell["net"].iloc[0] == approx(1.0001 * (1 - 0.0002) - 1)  # cash, then 2 bp
    assert cell["net"].iloc[1] == approx(0.0, abs=1e-15)
    assert cell["excess"].iloc[1] == approx(-0.0001)


def test_netting_before_costs():
    day = "2009-01-14"
    one = switch({"SPY": 1.0}, {"IEF": 1.0}, day)
    other = switch({"IEF": 1.0}, {"SPY": 1.0}, day)
    out = go(six(rb_core=sleeve(flat(), one), xa_trend=sleeve(flat(), other)))
    cell = out["cells"]["sd_252_with"]
    assert cell["orders"].loc[day, ["SPY", "IEF"]].tolist() == [0.5, 0.5]
    assert cell["net"].loc["2009-01-15"] == 0.0
    # if only one sleeve switches: 0.5 of SPY at 2 bp and 0.5 of IEF at 5 bp
    still = holding({"IEF": 1.0})
    out = go(six(rb_core=sleeve(flat(), one), xa_trend=sleeve(flat(), still)))
    assert out["cells"]["sd_252_with"]["net"].loc["2009-01-15"] == approx(-0.00035)


def test_grid_average_sleeve_row():
    one = holding({"SPY": 1.0})
    other = switch({}, {"IEF": 1.0}, "2009-01-14")
    rows = go(six(rb_core=sleeve(flat(), one, other)))["cells"]["sd_252_with"]["orders"]
    assert list(rows.index) == [ts("2008-12-31"), ts("2009-01-14")]
    assert rows.iloc[0][["SPY", "IEF"]].tolist() == [0.5, 0.0]
    assert rows.iloc[1][["SPY", "IEF"]].tolist() == [0.5, 0.5]


def test_overlay_order_writes_a_row_only_with_overlays():
    out = go(
        six(
            rb_core=sleeve(flat(), holding({"SPY": 1.0})),
            tsy_eom=sleeve(None, switch({}, {"IEF": 1.0}, "2009-01-23")),
        )
    )
    with_o, without = (out["cells"][f"sd_252_{s}"]["orders"] for s in ("with", "without"))
    assert list(with_o.index) == [ts("2008-12-31"), ts("2009-01-23")]
    assert list(without.index) == [ts("2008-12-31")]
    # 1.0 + 0.5 f <= 1.3 -> f = 0.6
    assert with_o.loc["2009-01-23", "IEF"] == approx(0.3)
    assert with_o.loc["2009-01-23", "SPY"] == 1.0


def _overlay_book(prices, rf):
    return go(
        six(
            rb_core=sleeve(flat(), holding({"IEF": 1.0})),
            tsy_eom=sleeve(None, holding({"IEF": 1.0})),
            muni_cef_january=sleeve(None, holding({"FUND": 1.0, "MUB": -1.0})),
        ),
        prices=prices,
        rf=rf,
    )


def test_overlay_cap_with_a_short_leg_financing_and_borrow():
    rf = 0.0002
    out = _overlay_book(panel("IEF", "MUB", "FUND"), rf)
    row = out["cells"]["sd_252_with"]["orders"].loc["2008-12-31"]
    # overlays 0.5 IEF, 0.3 FUND, -0.3 MUB: gross 1 + 1.1 f <= 1.3 -> f = 3/11
    assert row["IEF"] == approx(25 / 22)
    assert row["FUND"] == approx(9 / 110)
    assert row["MUB"] == approx(-9 / 110)
    assert row.abs().sum() == approx(1.3)
    assert out["cells"]["sd_252_without"]["orders"].loc["2008-12-31", "IEF"] == 1.0
    # long 134/110, short 9/110: no cash, debit 24/110
    want = -(24 / 110) * (rf + 0.025 / 252) - (9 / 110) * 0.005 / 252
    assert out["cells"]["sd_252_with"]["net"].loc["2009-01-05"] == approx(want)


def test_cap_is_not_checked_on_drift_days():
    prices = panel("IEF", "MUB", "FUND")
    prices.loc["2009-01-08":, "IEF"] = 80.0
    cell = _overlay_book(prices, 0.0)["cells"]["sd_252_with"]
    # IEF 25/22 loses 20%: NAV 17/22, gross (25/22 * 0.8 + 18/110) / (17/22) = 118/85
    # (rel: three days of financing and borrow come before the fall)
    assert cell["weights"].loc["2009-01-09"].abs().sum() == approx(118 / 85, rel=2e-4)
    assert list(cell["orders"].index) == [ts("2008-12-31")]


def test_overlay_factor_nets_before_the_cap():
    base = np.array([0.7, 0.3, 0.0, 0.0])
    extra = np.array([0.0, -0.3, 0.3, 0.5])
    # 0.7 + (0.3 - 0.3 f) + 0.3 f + 0.5 f = 1 + 0.5 f -> f = 0.6
    assert R.overlay_factor(base, extra) == approx(0.6)
    assert R.overlay_factor(base * 0.5, extra * 0.5) == 1.0


def test_financing_borrow_and_weight_drift():
    gross, _ = R.account_day(np.array([1.25, -0.3]), np.zeros(2), 0.0002)
    assert gross == approx(-0.25 * (0.0002 + 0.025 / 252) - 0.3 * 0.005 / 252)
    gross, drifted = R.account_day(np.array([0.5, 0.3]), np.array([0.1, -0.1]), 0.001)
    assert gross == approx(0.05 - 0.03 + 0.2 * 0.001)
    assert drifted == approx([0.55 / 1.0202, 0.27 / 1.0202])


def test_tbill_on_idle_cash():
    rf = 0.0002
    cell = go(six(rb_core=sleeve(flat(), holding({"SPY": 0.6}))), rf=rf)["cells"]["sd_252_with"]
    assert cell["net"].iloc[0] == approx((1 + rf) * (1 - 0.6 * 0.0002) - 1)
    assert cell["net"].iloc[1] == approx(0.4 * rf)
    assert cell["excess"].iloc[1] == approx(-0.6 * rf)


# ------------------------------------------------------------------ crypto and prices
def test_weekend_and_holiday_compounding():
    daily = pd.Series(
        [0.03, 0.01, 0.02, -0.01, 0.005, 0.5],
        index=pd.to_datetime(
            ["2009-01-01", "2009-01-09", "2009-01-10", "2009-01-11", "2009-01-12", "2009-07-04"]
        ),
    )
    days = sessions("2008-12-29", "2009-01-30")
    got = R.compound_onto(daily, days)
    assert got[:"2008-12-31"].isna().all()
    assert got["2009-01-02"] == approx(0.03)  # 1 January is no session
    assert got["2009-01-09"] == approx(0.01)
    assert got["2009-01-12"] == approx(1.02 * 0.99 * 1.005 - 1)  # = 0.014849
    assert got["2009-01-13":].isna().all()


def test_crypto_is_a_free_synthetic_instrument():
    coin = flat(pd.date_range("2007-01-01", "2009-06-30"))
    coin["2009-01-10"], coin["2009-01-11"], coin["2009-01-12"] = 0.02, -0.01, 0.005
    cell = go(six(crypto_trend=sleeve(coin)))["cells"]["sd_252_with"]
    assert cell["orders"].iloc[0]["CRYPTO_SLEEVE"] == 0.05  # capped, no core: rest in cash
    assert cell["net"].iloc[0] == 0.0  # no cost
    assert cell["net"].loc["2009-01-12"] == approx(0.05 * 0.014849)


def test_delisting():
    prices = panel("A", "SPY")
    prices.loc["2009-01-15":, "A"] = np.nan
    out = go(
        six(rb_core=sleeve(flat(), holding({"A": 0.5, "SPY": 0.5}))),
        prices=prices,
        delisting={"A": -0.30},
    )
    cell = out["cells"]["sd_252_with"]
    assert cell["net"].loc["2009-01-14"] == 0.0
    assert cell["net"].loc["2009-01-15"] == approx(-0.15)  # no trade, no cost
    assert cell["weights"].loc["2009-01-16", "A"] == 0.0
    assert cell["weights"].loc["2009-01-16", "SPY"] == approx(0.5 / 0.85)
    assert cell["net"].loc["2009-01-16"] == 0.0


def test_no_trade_without_a_price():
    prices = panel("B", "SPY")
    prices.loc["2009-01-02", "B"] = np.nan  # the fill day
    out = go(six(rb_core=sleeve(flat(), holding({"B": 0.5, "SPY": 0.5}))), prices=prices)
    cell = out["cells"]["sd_252_with"]
    assert cell["weights"].loc["2009-01-05", ["B", "SPY"]].tolist() == [0.0, 0.5]
    assert cell["net"].loc["2009-01-02"] == approx(-0.5 * 0.0002)
    gap = pd.DataFrame({"B": [100.0, np.nan, 110.0]}, index=DAYS[:3])
    ret, has, gone = R.instrument_returns(gap, {})
    assert ret[:, 0] == approx([0.0, 0.0, 0.1])
    assert has[:, 0].tolist() == [True, False, True] and not gone.any()


# ------------------------------------------------------------------ truncation
LONG = sessions("2007-01-01", "2009-12-31")
NAMES = ["SPY", "IEF", "TLT", "FUND", "MUB", "STK"]
DELIST = {"STK": -0.3}
USES = {
    "rb_core": (["SPY", "IEF", "TLT"], 21),
    "xa_trend": (["SPY", "TLT", "IEF"], 5),
    "mom_div": (["SPY", "STK"], 7),
    "tsy_eom": (["IEF", "TLT"], 9),
    "muni_cef_january": (["FUND", "MUB"], 13),
}


def random_orders(rng, name, dates):
    names, step = USES[name]
    rows = {}
    for day in dates[int(rng.integers(step)) :: step]:
        w = rng.dirichlet(np.ones(len(names) + 1))[: len(names)]
        if name == "muni_cef_january":
            w = np.array([1.0, -1.0]) * rng.integers(2)
        rows[day] = dict(zip(names, w, strict=True))
    return pd.DataFrame.from_dict(rows, orient="index", columns=names, dtype=float)


def raw_data(seed):
    rng = np.random.default_rng(seed)
    prices = pd.DataFrame(
        100 * np.cumprod(1 + rng.normal(0, 0.01, (len(LONG), len(NAMES))), axis=0),
        index=LONG,
        columns=NAMES,
    )
    prices.loc["2009-06-16":, "STK"] = np.nan
    calendar_days = pd.date_range("2007-01-01", "2009-12-31")
    nets = {
        name: pd.Series(rng.normal(0, sd, len(LONG)), index=LONG)
        for name, sd in (("rb_core", 0.006), ("xa_trend", 0.004), ("mom_div", 0.012))
    }
    nets["crypto_trend"] = pd.Series(
        rng.normal(0, 0.02, len(calendar_days)), index=calendar_days
    )
    return {
        "prices": prices,
        "rf": pd.Series(rng.uniform(0, 2e-4, len(LONG)), index=LONG),
        "nets": nets,
        "orders": {n: [random_orders(rng, n, LONG) for _ in range(2)] for n in USES},
    }


def own_engine(orders, prices, rf):
    """The sleeves' engine for toy data: held weights that follow from the orders."""
    market = R.Market(prices, rf, DELIST, COSTS, EMPTY)
    w = np.zeros(len(market.instruments))
    held = []
    for i in range(len(market.dates)):
        held.append(w)
        target = None
        if i and market.dates[i - 1] in orders.index:
            row = orders.loc[market.dates[i - 1]]
            target = row.reindex(market.instruments).fillna(0.0).to_numpy()
        _, w = market.step(w, i, target)
    return pd.DataFrame(held, index=market.dates, columns=market.instruments)[NAMES]


def run_raw(raw):
    sleeves = {}
    for name in R.ROSTER:
        cells = {
            f"c{i}": {"orders": o, "held": own_engine(o, raw["prices"], raw["rf"])}
            for i, o in enumerate(raw["orders"].get(name, []))
        }
        sleeves[name] = {"net": raw["nets"].get(name, EMPTY), "cells": cells}
    return R.run(raw["prices"], raw["rf"], sleeves, DELIST, COSTS, calendar=LONG)


def cut(raw, t):
    return {
        "prices": raw["prices"].loc[:t],
        "rf": raw["rf"].loc[:t],
        "nets": {k: v.loc[:t] for k, v in raw["nets"].items()},
        "orders": {k: [o.loc[:t] for o in v] for k, v in raw["orders"].items()},
    }


def alter(raw, t, other):
    """Everything dated after t is replaced by another random history."""

    def mix(a, b):
        return pd.concat([a.loc[a.index <= t], b.loc[b.index > t]])

    return {
        "prices": mix(raw["prices"], other["prices"]),
        "rf": mix(raw["rf"], other["rf"]),
        "nets": {k: mix(v, other["nets"][k]) for k, v in raw["nets"].items()},
        "orders": {
            k: [mix(a, b) for a, b in zip(v, other["orders"][k], strict=True)]
            for k, v in raw["orders"].items()
        },
    }


@pytest.fixture(scope="module")
def full():
    raw = raw_data(1)
    return raw, run_raw(raw)


@pytest.mark.parametrize(
    "day",
    ["2008-12-31", "2009-03-31", "2009-05-13", "2009-06-15", "2009-06-16", "2009-08-31"],
)
@pytest.mark.parametrize("how", ["removed", "altered"])
def test_nothing_after_t_changes_the_order_rows(full, day, how):
    raw, before = full
    t = ts(day)
    after = run_raw(cut(raw, t) if how == "removed" else alter(raw, t, raw_data(2)))
    for name, cell in before["cells"].items():
        want = cell["orders"].loc[:t]
        got = after["cells"][name]["orders"].loc[:t]
        assert len(want) >= 1
        assert got.index.equals(want.index)
        np.testing.assert_allclose(got.to_numpy(), want.to_numpy(), rtol=0, atol=1e-12)
        np.testing.assert_allclose(
            after["cells"][name]["net"].loc[:t], cell["net"].loc[:t], rtol=0, atol=1e-12
        )
        if how == "altered":
            assert not np.allclose(
                after["cells"][name]["net"].loc[t:].iloc[2:], cell["net"].loc[t:].iloc[2:]
            )


def test_cut_on_row_dates_rebuilds_the_weights_after_the_close(full):
    """At the last data day the next held row is missing and is rebuilt from held[t]."""
    raw, before = full
    rows = before["cells"]["sd_252_with"]["orders"]
    picked = rows.index[1::12]
    assert len(picked) >= 10
    for t in picked:
        after = run_raw(cut(raw, t))
        for name, cell in before["cells"].items():
            want = cell["orders"].loc[:t]
            got = after["cells"][name]["orders"]
            assert got.index.equals(want.index), (name, t)
            np.testing.assert_allclose(got.to_numpy(), want.to_numpy(), rtol=0, atol=1e-12)


def test_average_is_the_mean_of_four_cells(full):
    _, out = full
    assert sorted(out["cells"]) == [
        "sd_252_with",
        "sd_252_without",
        "sd_756_with",
        "sd_756_without",
    ]
    for key in ("net", "excess"):
        want = np.mean([c[key].to_numpy() for c in out["cells"].values()], axis=0)
        np.testing.assert_allclose(out["average"][key].to_numpy(), want, rtol=0, atol=1e-15)
    for name, cell in out["cells"].items():
        assert cell["orders"].abs().sum(axis=1).max() <= 1.3 + 1e-9, name


# ------------------------------------------------------------------ futures replication
def test_replication_shares_drift_and_free_resets():
    out = R.replication(flat(r=0.003), flat(), start="2009-01-02")
    net = out["cells"]["sd_252"]
    assert net.index[0] == ts("2009-01-02") and net.iloc[0] == 0.0
    assert net.loc["2009-01-05"] == approx(0.0015)
    assert net.loc["2009-01-06"] == approx(0.003 * 1.003 / 2.003)
    mean = (out["cells"]["sd_252"] + out["cells"]["sd_756"]) / 2
    pd.testing.assert_series_equal(out["average"], mean)
    charged = R.replication(flat(r=0.003), flat(), start="2009-01-02", reset_bps=5)
    assert charged["cells"]["sd_252"].iloc[0] == approx(-0.0005)


def test_replication_floor_no_caps_and_late_series():
    out = R.replication(alternating(0.12), alternating(0.01), start="2009-01-02")
    first = out["shares"]["sd_252"].loc["2009-01-02"]
    assert first["target_core"] == approx(1 / 3)
    assert first["target_trend"] == approx(2 / 3)
    late = R.replication(flat(r=0.001), flat(DAYS[DAYS >= "2008-06-02"]), start="2009-01-02")
    assert late["cells"]["sd_252"].loc["2009-01-05"] == approx(0.001)  # core alone
    assert late["shares"]["sd_252"].loc["2009-06-01", "target_trend"] == 0.5


def test_replication_compounds_trend_onto_core_dates():
    trend = flat()
    trend[ts("2009-01-10")] = 0.01  # a Saturday, absent from the core dates
    out = R.replication(flat(), trend.sort_index(), start="2009-01-02")
    assert out["cells"]["sd_252"].loc["2009-01-12"] == approx(0.005)


def test_replication_uses_252_and_756():
    old, new = DAYS[DAYS < "2008-01-01"], DAYS[DAYS >= "2008-01-01"]
    core = pd.concat([alternating(0.30, old), alternating(0.08, new)])
    out = R.replication(core, alternating(0.12), start="2009-01-02")
    short, long = (out["shares"][v].loc["2009-01-02", "sigma_core"] for v in R.WINDOWS)
    assert short == approx(0.08, rel=0.01)
    assert long > 0.20
