"""Tests of the list, the signals, the score and the book on markets in memory. Nothing real."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ur_books as ub  # noqa: E402
import ur_list as ul  # noqa: E402
import ur_madeup as made  # noqa: E402
import ur_settings as ur  # noqa: E402

CFG = ur.config()
HOUR, DAY = made.HOUR, made.DAY
ur.st.quiet()


def walk(x, **more):
    got, score, m, orders = made.walk(x, CFG, **more)
    return got, score, m, orders


@pytest.fixture(scope="module")
def plain():
    x = made.small(3, days=120, edge=0.004)
    return x, *walk(x)


def of(got, asset: str) -> np.ndarray:
    """On the list, by decision."""
    k = [i for i, n in enumerate(got.steps.names) if n.split("/")[1] == asset]
    return got.steps.step4[:, k].any(axis=1)


# ------------------------------------------------------------------------------------ the list
def test_who_is_on_the_list(plain):
    x, got, *_ = plain
    assert of(got, "X05").all()
    assert not of(got, "P0").any()                            # the parent ranks it
    assert not any(of(got, f"L{i}").any() for i in range(4))  # the sister's: 50 million a day
    assert got.steps.step4.sum(axis=1).tolist() == [60] * len(got.steps.times)
    assert got.steps.times.hour.unique().tolist() == [0, 4, 8, 12, 16, 20]


def test_the_seven_days_after_the_parents_list():
    """X00 leaves the parent's list, X01 comes to it; both ends of the seven days count."""
    x = made.small(4, days=60)
    leaves, comes = 100, 200                                  # decisions
    x.use[:leaves, 1], x.use[comes:, 2] = True, True
    got, *_ = walk(x)
    on = of(got, "X00")
    first = int(np.argmax(on))
    assert not on[:first].any() and on[first:].all()
    # last ranked at decision 99; 42 decisions later the parent's last part is just being sold
    assert first == 99 + 43
    assert got.steps.times[first] - got.steps.times[99] == 7 * DAY + 4 * HOUR
    assert of(got, "X01")[:comes].all() and not of(got, "X01")[comes:].any()


def test_the_days_before_the_first_decision_come_from_the_older_file():
    x = made.small(4, days=30)
    times = pd.date_range(x.first - 10 * DAY, x.first - 4 * HOUR, freq="4h")
    on = np.zeros((len(times), 1), dtype=bool)
    on[-1] = True                                             # ranked four hours before the start
    got, *_ = walk(x, before=[(times, ["X07USDT/X07/3"], on)])
    assert int(np.argmax(of(got, "X07"))) == 42
    with pytest.raises(RuntimeError, match="overlap"):
        walk(x, before=[(times + DAY, ["X07USDT/X07/3"], on)])


def test_age_alive_size_cost_and_the_second_contract():
    x = made.small(5, days=60)
    um, h0 = x.um, int(x.times.searchsorted(x.first))

    def silent(i, a, z):
        for k in ("open", "high", "low", "close"):
            um[k][i, a:z] = np.nan
        for k in ("quote", "buy", "trades"):
            um[k][i, a:z] = 0.0
    silent(10, 0, h0 + 1 - 40 * 24)                               # 40 days old at the start
    silent(11, h0 + 30 * 24 + 1, len(x.times))                # ends on day 30
    um["quote"][12] *= 0.1                                    # below 5 million
    um["trades"][13] *= 0.1                                   # below 5,000 trades
    um["hs"][14, h0 + 240:h0 + 480] = np.nan                  # no half-spread for ten days
    x.coins.loc[16, "asset"] = "X15"                          # a second contract of coin X15
    got, *_ = walk(x)
    t, on = got.steps.times, got.steps.step4
    # its sixtieth day with a trade begins at 00:00 of day 19
    assert t[np.argmax(on[:, 10])] == x.first + 19 * DAY + 4 * HOUR
    gone = t[len(t) - np.argmax(on[::-1, 11])]
    assert x.first + 30 * DAY < gone <= x.first + 31 * DAY
    assert not on[:, 12].any() and not on[:, 13].any()
    off = t[~on[:, 14]]
    assert off[0] <= x.first + 10 * DAY + 4 * HOUR and off[-1] >= x.first + 20 * DAY - 4 * HOUR
    assert len(off) < 6 * 12
    assert on[:, 15].all() and not on[:, 16].any()


def test_a_share_or_metal_never_gets_in(monkeypatch):
    x = made.small(6, days=20)
    x.coins.loc[9, "asset"] = "TSLA"
    with pytest.raises(SystemExit, match="TSLA"):
        walk(x)
    assert {"XAU", "TSLA", "PAXG", "USDC", "BTCDOM"} <= ul.no_coins()
    # the archive's list, from which the tables are cut, drops them by name before
    ca = ul.tables.ca
    u = ca.load_config()["universe"]
    for base in ("XAU", "TSLA", "SPY"):
        assert ca.excluded(base, "um", u, set()) == "not_crypto"

    class Plan(ca.Planner):
        def __init__(self):
            self.cfg = ca.load_config()

        def first_month(self, market, symbol):
            return "2026-02"
    # a new name that nobody has called a coin stays out, one that is named comes in
    uni = pd.DataFrame({"market": "um", "symbol": ["GMEUSDT", "SKRUSDT"], "base": ["GME", "SKR"],
                        "excluded": None})
    out = Plan().drop_shares(uni)["excluded"]
    assert out[0] == "new_perpetual_not_a_known_coin" and pd.isna(out[1])


# --------------------------------------------------------- the other market by the same functions
def test_volatility_and_beta_are_the_parents_formulas_on_perpetuals(plain):
    x, got, *_ = plain
    g, w = got.steps.grid, made.world(x)
    # her own grid of the spot side, whose three coins have the bars of the same perpetuals
    own = ul.ft.make_grid(w, start=x.decisions[0], end=x.decisions[-1].normalize())
    at = [list(x.coins["coin"]).index(n) for n in x.names]
    np.testing.assert_array_equal(own.vol, g.vol[:, at])
    r = np.diff(np.log(x.um["close"][5].astype(float)))
    k = int(g.rows[300])
    want = r[k - 720:k].std(ddof=1) * 24**0.5
    assert g.vol[300, 5] == pytest.approx(want, rel=1e-4)
    # beta by hand: 60 days of 4-hour returns on the mean of the perpetuals that met the size
    day = (k + 1) // 24 - 1
    c = x.um["close"][:, 3::4].astype(float)
    y = c[:, 1:] / c[:, :-1] - 1
    end = day * 6 + 5
    y, mean = y[5, end - 360:end], y[:, end - 360:end].mean(axis=0)
    slope = np.polyfit(mean, y, 1)[0]
    assert g.beta[300, 5] == pytest.approx(0.75 * slope + 0.25, abs=0.02)


def test_the_score_is_the_mean_of_eight_ranks_made_neutral(plain):
    x, got, score, m, orders = plain
    s = got.steps
    assert len(got.signals) == 8
    on = s.step4[100]
    # in single precision, as the parent's ranks are: the rounding decides between equal means
    ranks = np.mean([np.nan_to_num(pd.Series(v[100, on]).rank().sub(1).div(on.sum() - 1).mul(
        2).sub(1).to_numpy(np.float32)) for v in got.signals.values()], axis=0)
    y = pd.Series(ranks).rank().sub(1).div(on.sum() - 1).mul(2).sub(1).to_numpy()
    vol, beta = (pd.Series(v[100, on]).rank().sub(1).div(on.sum() - 1).mul(2).sub(1).to_numpy()
                 for v in (s.grid.vol, s.grid.beta))
    a = np.column_stack([np.ones(on.sum()), vol, vol**2, beta])
    want = y - a @ np.linalg.lstsq(a, y, rcond=None)[0]
    np.testing.assert_allclose(score[100, on], want, atol=1e-4)
    assert np.isnan(score[100, ~on]).all()
    # best and worst fifth, twelve each, at the row of the decision
    o = orders[100]
    order = np.flatnonzero(on)[np.argsort(want)]
    assert set(o.short) == set(order[:12]) and set(o.long) == set(order[-12:])
    assert m.times[o.row] == s.times[100]


def test_a_missing_signal_counts_as_the_middle(plain):
    x = copy.deepcopy(plain[0])
    x.um["ls_top"][:] = np.nan                                # as in most of 2022
    got, score, _, orders = walk(x)
    assert np.isnan(got.signals["top"]).all() and np.isfinite(score[got.steps.step4]).all()
    assert all(len(o.long) == 12 for o in orders)
    assert ul.counts(got)["missing_signals_by_year"]["2022"]["top"] == 1.0


def test_fewer_than_twenty_coins_leave_the_part_empty():
    x = made.small(7, days=20, coins=19)
    got, _, m, orders = walk(x)
    assert got.steps.step4.sum(axis=1).max() == 19
    assert not any(len(o.long) or len(o.short) for o in orders)
    b = made.book(m, orders, CFG)
    assert b.counts["empty"] == len(orders) and (b.frame()["net"] == 0).all()


# -------------------------------------------------------------------------------- look-ahead
def test_noise_after_a_cut_changes_nothing_before_it(plain):
    """Every table is replaced by noise in the bars that end after the cut, and the parent's rows
    too: list, signals and score of all decisions up to the cut stay the same to the last bit."""
    x0, got0, score0, *_ = plain
    for hours in (0, 12):                                     # a cut at midnight and one at noon
        x = copy.deepcopy(x0)
        cut = x.first + 50 * DAY + hours * HOUR
        k, rng = int(x.times.searchsorted(cut, side="right")), np.random.default_rng(1)
        for name, t in x.um.items():
            t[:, k:] = np.abs(t[:, k:] * rng.lognormal(0, 1, t[:, k:].shape)) if name != "funding" \
                else rng.normal(0, 1e-2, t[:, k:].shape)
        late = x.decisions > cut
        x.use[late] = rng.random(x.use[late].shape) < 0.5
        got, score, *_ = walk(x)
        old = np.asarray(got.steps.times <= cut)
        assert old.sum() == 301 + hours // 4
        np.testing.assert_array_equal(got.steps.step4[old], got0.steps.step4[old])
        np.testing.assert_array_equal(score[old], score0[old])
        for a in got.signals:
            np.testing.assert_array_equal(got.signals[a][old], got0.signals[a][old])
        later = np.flatnonzero(~old)[6 * 3:]                  # and the noise does reach the rest
        assert not np.array_equal(score[later], score0[later])


# ------------------------------------------------------------------------------------ the book
def test_an_edge_is_found_with_the_right_sign_and_size():
    x = made.small(1, days=400, edge=0.004)
    _, _, m, orders = walk(x)
    b = made.book(m, orders, CFG, fee=0.0, spread_times=0.0, no_spread=0.0)
    got, want = b.frame()["net"], made.expected(b, x, m, 0.004)
    error = got.std() * (365 / len(got)) ** 0.5 * 365**0.5
    assert want > 0.8 and abs(got.mean() * 365 - want) < 2.5 * error
    assert ub.vv.one_sided(got.iloc[7:], 10) < 1e-6
    wrong = made.small(1, days=400, edge=-0.004)              # the signal points the wrong way
    _, _, m, orders = walk(wrong)
    assert made.book(m, orders, CFG).frame()["net"].mean() * 365 < -0.8


def a_short(b, after: int) -> tuple[int, int]:
    """(row, coin) in which a net short was held for a whole day around ``after``."""
    d = b.deals
    u = d[(d["entry"] <= after - 12) & (d["exit"] > after + 12)].groupby("coin")["units"].sum()
    return after, int(u.idxmin())


def test_a_coin_that_doubles_within_an_hour_costs_its_stake_and_no_more(plain):
    x0, _, _, m0, orders0 = plain
    b0 = made.book(m0, orders0, CFG)
    k, c = a_short(b0, 60 * 24)
    x = copy.deepcopy(x0)
    at = int(x.times.searchsorted(m0.times[k]))
    for name in ("high", "close"):
        x.um[name][c, at] *= 2.2
    for name in ("open", "high", "low", "close"):
        x.um[name][c, at + 1:] *= 2.2
    _, _, m, orders = walk(x)
    b = made.book(m, orders, CFG)
    hit = [f for f in b.forced if f[:2] == (k, c)]
    assert len(hit) == 1 and hit[0][4] < 0 and len(b.forced) == 1
    assert b.gap < 1e-9 and b.largest_loss <= 1 and b.least_free >= -1e-12
    d = int((b.when[k] - b.days[0]) // DAY)
    stake = b0.deals.query("coin == @c and entry <= @k and exit > @k")
    paid = -(stake["units"] * stake["entry_price"]).sum() / b.equity[d]
    assert 0.5 * paid < -b.by_coin()[d, c] < 1.3 * paid       # its stake with what it had gained
    # without the closing the same hour costs more: 1.2 times the entry value
    free = made.book(m, orders, CFG, maintenance=None, limited=False)
    assert free.by_coin()[d, c] < b.by_coin()[d, c]


def test_a_contract_that_ends_while_held_is_closed_at_its_last_price(plain):
    x0, _, _, m0, orders0 = plain
    k, c = a_short(made.book(m0, orders0, CFG), 60 * 24)
    x = copy.deepcopy(x0)
    at = int(x.times.searchsorted(m0.times[k]))
    for name in ("open", "high", "low", "close"):
        x.um[name][c, at:] = np.nan
    for name in ("quote", "buy", "trades"):
        x.um[name][c, at:] = 0.0
    got, _, m, orders = walk(x)
    b = made.book(m, orders, CFG)
    end = b.deals.query("why == 'ended'")
    assert b.counts["ended"] == 1 and set(end["coin"]) == {c} and set(end["exit"]) == {k}
    np.testing.assert_allclose(end["exit_price"], m.mark[k - 1, c])
    assert not got.steps.step4[got.steps.times > m.times[k] + 28 * HOUR][:, c].any()
    # three times fee and half-spread on the net position
    d = int((b.when[k] - b.days[0]) // DAY)
    value = abs(end["units"].sum()) * m.mark[k - 1, c]
    assert b.cost[d, c] >= 3 * (5e-4 + 3e-4) * value * (1 - 1e-6)


def test_a_coin_that_enters_the_parents_list_while_held_stays_its_seven_days():
    x = made.small(8, days=60)
    got0, _, m, orders = walk(x)
    b0 = made.book(m, orders, CFG)
    held = ub.held_days(b0)
    assert held[25:35, :2].any(axis=1).all()
    x.names[1:] = [x.coins["coin"][i] for i in (0, 1)]
    k = 30 * 6                                                # the decision at 00:00 of day 30
    x.use[k:, 1:] = True
    got, score, m, orders = walk(x)
    b = made.book(m, orders, CFG)
    assert not got.steps.step4[k:, :2].any() and got.steps.step4[:k, :2].all()
    d = b.deals[b.deals["coin"].isin([0, 1])]
    begun = m.times[d["entry"].to_numpy()]
    assert begun.max() <= x.decisions[k - 1] + 2 * HOUR       # no new part in them
    late = d[d["exit"] > int(m.times.searchsorted(x.decisions[k]))]
    assert len(late) and set(late["why"]) == {"due"}
    assert (late["exit"] - late["entry"] == 168).all()        # none is closed early
    o = ub.overlaps(b, got.ranked, got.steps.grid.b.asset, "2022-06-08", "2022-07-30")
    since = b.days >= x.decisions[k]
    days = ub.held_days(b)[since][:, :2].sum()
    assert o["coin_days_in_both_lists"] == days > 0
    on = ub.judged(b, "2022-06-08", "2022-07-30")
    mine = b.by_coin()[since][:, :2][ub.held_days(b)[since][:, :2]].sum() * 365 / on.sum()
    assert o["gain_in_them_a_year"] == pytest.approx(mine)
    none = ub.overlaps(b0, got0.ranked, got0.steps.grid.b.asset, "2022-06-08", "2022-07-30")
    assert none["coin_days_in_both_lists"] == 0


def test_nothing_there_gives_nothing():
    """A dozen seeds; the count over many seeds stands in the note of the build."""
    p = []
    for seed in range(100, 112):
        x = made.small(seed, days=120)
        _, _, m, orders = walk(x)
        b = made.book(m, orders, CFG, fee=0.0, spread_times=0.0, no_spread=0.0)
        p.append(ub.vv.one_sided(b.frame()["net"].iloc[7:], 10))
    assert sum(v <= 0.05 for v in p) <= 3 and 0.2 < np.mean(p) < 0.8
