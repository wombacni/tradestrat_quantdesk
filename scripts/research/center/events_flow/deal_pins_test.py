# ruff: noqa: E501
"""Made-up shares for `deal_pins.py`: every case of point 13 of the plan. No price is read.

    PYTHONPATH=. python -m pytest -q scripts/research/center/events_flow/deal_pins_test.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deal_pins as dp  # noqa: E402

RF = 0.0002
EARLY, LATE = 0.0016, 0.0011
DATES = pd.bdate_range("1998-01-02", "2009-12-31").to_numpy()
START = int(np.searchsorted(DATES, np.datetime64("1999-01-01")))


def market(days: int = 700, n: int = 40, seed: int = 0, swing: float = 0.02) -> dict:
    g = np.random.default_rng(seed)
    ret = np.clip(g.normal(RF, swing, (days, n)), -0.08, 0.08).astype(np.float32)
    d = {"ret": ret, "usd": np.full((days, n), 2e7, np.float32), "mark": np.zeros((days, n), np.uint8), "primary": np.ones((days, n), bool),
         "dates": DATES[:days], "lines": pd.DataFrame({"sec": np.arange(n) + 100, "company": [f"k{i}" for i in range(n)]}),
         "ends": pd.DataFrame(columns=["sec", "last", "reason", "payment", "paid_share", "sharadar_strict_v1", "sharadar_reason_v1"])}
    d["price"] = (30 * np.cumprod(1 + ret.astype(float) * 0.2, 0)).astype(np.float32)
    return d


STRICT = {"deal_terms_unknown": 0.0, "bankruptcy": -1.0, "good_standing": -0.30, "deal_pattern": 0.0, "unknown": -1.0}
MILD = {"deal_terms_unknown": 0.0, "bankruptcy": -0.55, "good_standing": 0.0, "deal_pattern": 0.0, "unknown": -0.30}


def stop(d: dict, c: int, z: int, reason: str = "paid", pay: float | None = 1.0) -> None:
    """The last price of line `c` stands on day z."""
    for k, v in (("ret", np.nan), ("usd", np.nan), ("price", np.nan), ("mark", 8), ("primary", False)):
        d[k][z + 1:, c] = v
    paid = pay - 1 if reason == "paid" and pay is not None else 0.0
    row = {"sec": d["lines"].sec[c], "last": pd.Timestamp(d["dates"][z]), "reason": reason, "payment": "known" if pay is not None else "missing", "paid_share": pay if reason == "paid" and pay is not None else np.nan,
           "sharadar_strict_v1": paid if reason == "paid" else STRICT[reason], "sharadar_reason_v1": paid if reason == "paid" else MILD[reason]}
    d["ends"] = pd.DataFrame([*d["ends"].to_dict("records"), row])


def pin(d: dict, c: int, j: int, seed: int = 1, up: float = 0.3, swing: float = 0.001) -> None:
    g = np.random.default_rng(seed + c)
    d["ret"][j, c] = up
    d["usd"][j, c] = 1e8
    d["ret"][j + 1:, c] = np.clip(g.normal(RF, swing, len(d["ret"]) - j - 1), -4 * swing, 4 * swing)


def sig(rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["c", "t", "usd"])


def flat(d: dict, c: int, value: float = 0.0) -> None:
    d["ret"][:, c] = value


def rate(d: dict, v: float = 0.0) -> np.ndarray:
    return np.full(len(d["dates"]), v)


def test_pin_is_seen_bought_a_day_later_and_paid():
    d = market()
    pin(d, 3, 300)
    stop(d, 3, 360, pay=1.02)
    x = dp.pins(d)
    assert len(x) == 1 and x.c[0] == 3 and x.j[0] == 300 and 316 <= x.t[0] <= 330
    dp.prepare(d)
    (q,) = dp.cases_a(d, x)
    assert q.b == x.t[0] + 1 and q.s == 360 and q.how == "ending"
    r = d["ret"][q.b + 1:361, 3].astype(float)
    assert q.gross[-1] == pytest.approx(np.prod(1 + r) * 1.02)
    assert q.costs[-1] == 0 and q.entry == EARLY
    res = dp.book(d, [q], rate(d, RF))
    v = res["value"]
    k = q.b - START
    assert v[k - 1] == pytest.approx((1 + RF) ** k)
    stake = v[k - 1] / 20
    free = v[k - 1] * (1 + RF) - stake * (1 + EARLY)                                        # all in bills from the first session on
    assert v[361 - START] == pytest.approx(free * (1 + RF) ** (361 - q.b) + stake * q.gross[-1])
    assert v[-1] == pytest.approx(v[361 - START] * (1 + RF) ** (len(v) - 1 - 361 + START))


def test_break_no_exit_on_a_fall_sold_after_exactly_250():
    d = market()
    pin(d, 3, 300)
    d["ret"][340, 3] = -0.25
    x = dp.pins(d)
    dp.prepare(d)
    (q,) = dp.cases_a(d, x)
    assert q.how == "sale" and q.s == q.b + 250 and len(q.gross) == 251
    assert q.gross[-1] < 0.85 and q.costs[-1] == pytest.approx(q.gross[-1] * EARLY)
    k = dp.book(d, [q], rate(d))["cases"]
    assert k.fate[0] == "placed" and not k.taken[0]


def test_sale_waits_for_trade():
    d = market()
    flat(d, 0)
    d["mark"][310 + 251, 0] = 8
    dp.prepare(d)
    assert dp.single(d, "pin", 0, 310, 1.0, 250).s == 310 + 252


def test_move_to_another_market_is_no_ending():
    d = market()
    pin(d, 3, 300)
    d["mark"][345:, 3] = 16
    x = dp.pins(d)
    dp.prepare(d)
    (q,) = dp.cases_a(d, x)
    assert q.how == "sale" and q.s == q.b + 250 and q.gross[-1] > 0.95
    off = market()
    pin(off, 3, 300)
    off["mark"][310:, 3] = 16
    assert len(dp.pins(off)) == 0


@pytest.mark.parametrize(("pay", "table", "want"), [(1.25, "headline", 0), (1.25, "to 30%", 0.25), (1.05, "headline", 0.05), (0.75, "headline", 0), (0.96, "headline", -0.04), (1.03, "last price paid", 0),
                                                   (None, "headline", 0)])
def test_payment_only_near_the_last_price(pay, table, want):
    d = market()
    flat(d, 0)
    stop(d, 0, 400, pay=pay)
    dp.prepare(d)
    q = dp.single(d, "pin", 0, 310, 1.0, 250, table)
    assert q.end == pytest.approx(want, abs=1e-6)


def test_election_takes_the_lower_believable_choice():
    """The panel books the lower choice; the screen then sees one payment."""
    near = pd.DataFrame({"action": ["acquisitionelectcash", "acquisitionelectstock"], "value": [20.4, 1.0], "contraticker": ["B", "B"]})
    share, status = dp.panel.payment(near, 20.0, lambda s: 20.2, 0.30)
    assert (round(share, 4), status) == (1.01, "known")
    d = market()
    flat(d, 0)
    stop(d, 0, 400, pay=share)
    dp.prepare(d)
    assert dp.single(d, "pin", 0, 310, 1.0, 250).end == pytest.approx(0.01)


@pytest.mark.parametrize(("reason", "table", "want", "sale"), [("bankruptcy", "headline", -1.0, True), ("bankruptcy", "reason_v1", -0.55, True), ("good_standing", "headline", -0.30, True), ("deal_terms_unknown", "headline", 0.0, False),
                                                              ("deal_pattern", "headline", 0.0, False), ("unknown", "last price paid", -1.0, True)])
def test_other_endings(reason, table, want, sale):
    d = market()
    flat(d, 0)
    stop(d, 0, 400, reason, None)
    dp.prepare(d)
    q = dp.single(d, "pin", 0, 310, 1.0, 250, table)
    assert q.end == pytest.approx(want) and q.pay == 0
    assert q.costs[-1] == pytest.approx((1 + want) * EARLY if sale else 0)


def test_ending_on_the_day_of_the_purchase_and_before():
    d = market()
    flat(d, 0)
    flat(d, 1)
    stop(d, 0, 310)                     # last price at the signal: gone before the purchase
    stop(d, 1, 311, pay=1.01)           # last price at the purchase
    dp.prepare(d)
    assert dp.single(d, "pin", 0, 310, 1.0, 250).b == -1
    q = dp.single(d, "pin", 1, 310, 1.0, 250)
    assert (q.b, q.s, len(q.gross)) == (311, 311, 2) and q.gross[-1] == pytest.approx(1.01)


def test_no_trade_for_five_days_drops_the_order():
    d = market()
    flat(d, 0)
    d["mark"][311:316, 0] = 8
    dp.prepare(d)
    assert dp.single(d, "pin", 0, 310, 1.0, 250).b == -1
    assert dp.single(d, "pin", 0, 311, 1.0, 250).b == 316
    k = dp.book(d, [dp.single(d, "pin", 0, 310, 1.0, 250)], rate(d))["cases"]
    assert k.fate[0] == "no trade"


def test_nothing_of_the_purchase_day_is_earned():
    d = market()
    flat(d, 0)
    d["ret"][311, 0] = 0.5
    dp.prepare(d)
    q = dp.single(d, "pin", 0, 310, 1.0, 250)
    assert q.b == 311 and q.gross[0] == 1 and q.gross[-1] == pytest.approx(1.0)


def test_one_place_left_goes_to_the_more_traded():
    d = market(n=60)
    for c in range(22):
        flat(d, c)
    dp.prepare(d)
    first = [(c, 300, 1e6) for c in range(19)]
    x = sig([*first, (19, 310, 2e6), (20, 310, 9e6)])
    k = dp.book(d, dp.cases_a(d, x), rate(d))["cases"]
    assert k.fate[19] == "no place" and k.fate[20] == "placed" and (k.fate == "placed").sum() == 20


def test_place_and_money_of_a_sale_are_free_the_session_after():
    d = market(n=60)
    for c in range(24):
        flat(d, c)
    stop(d, 0, 400)
    dp.prepare(d)
    x = sig([(c, 300, 1e6) for c in range(20)] + [(20, 399, 1e6), (21, 400, 1e6), (22, 550, 1e6), (23, 551, 1e6)])
    k = dp.book(d, dp.cases_a(d, x), rate(d))["cases"]
    assert k.fate.tolist()[20:] == ["no place", "placed", "no place", "placed"]             # ending: last price at 400, free at 401; sale at 551, free at 552


def test_cash_never_below_zero_with_twenty_grown_places():
    d = market(n=60, days=900)
    for c in range(30):
        flat(d, c)
    for c in range(10):
        d["ret"][302:420, c] = 0.01                                     # ten places grow threefold, the account with them
    stop(d, 15, 430)
    dp.prepare(d)
    x = sig([(c, 300, 1e6) for c in range(20)] + [(20, 430, 1e6)])
    for mult in (1, 2):
        res = dp.book(d, dp.cases_a(d, x), rate(d), mult)
        k = res["cases"]
        assert res["least_cash"] >= -1e-12
        assert k.fate[20] == "placed" and k.stake[20] < k.account[20] / 20 * 0.7            # only what the paid-out place left
        assert np.isfinite(res["net"]).all()


def test_open_on_the_last_day_stands_at_its_close():
    d = market()
    flat(d, 0, 0.001)
    dp.prepare(d)
    q = dp.single(d, "pin", 0, 600, 1.0, 250)
    assert q.how == "open" and q.costs[-1] == 0 and q.gross[-1] == pytest.approx(1.001 ** (699 - 601), rel=1e-5)


# ------------------------------------------------------------------------------------------------ pairs
def link(d: dict, c: int, b: int, j: int, slope: float = 0.8) -> None:
    d["ret"][j, c], d["usd"][j, c] = 0.3, 1e8
    g = np.random.default_rng(5)
    d["ret"][j + 1:, c] = slope * d["ret"][j + 1:, b] + g.normal(0, 0.0005, len(d["ret"]) - j - 1)


def test_pair_is_found_and_hedged():
    d = market()
    link(d, 3, 7, 300)
    y = dp.pairs(d)
    assert len(y) == 1 and (y.c[0], y.b[0], y.t[0]) == (3, 7, 321) and y.slope[0] == pytest.approx(0.8, abs=0.05)
    stop(d, 3, 360, pay=1.01)
    dp.prepare(d)
    (q,) = dp.cases_b(d, y, rate(d))
    f = np.prod(1 + d["ret"][323:361, 3].astype(float))
    g = np.prod(1 + d["ret"][323:361, 7].astype(float))
    h = y.slope[0]
    assert (q.b, q.s, q.how) == (322, 360, "ending")
    loan = sum(h * np.prod(1 + d["ret"][323:i + 1, 7].astype(float)) for i in range(322, 360)) * 0.005 / 252
    assert q.gross[-1] == pytest.approx(f * 1.01 - h * (g - 1) - loan)
    assert q.entry == pytest.approx(EARLY * (1 + h)) and q.costs[-1] == pytest.approx(EARLY * h * g)
    assert np.std(np.diff(q.gross[:-1])) < 0.003                          # the partner's swing is gone


def test_slope_is_cut_and_proceeds_earn_bills_in_the_second_line():
    d = market()
    flat(d, 0)
    flat(d, 1)
    dp.prepare(d)
    q = dp.pair(d, 0, 1, 1.7, 310, 1.0, rate(d, RF))
    w = dp.pair(d, 0, 1, 1.7, 310, 1.0, rate(d, RF), fund=True)
    assert q.gross[-1] == pytest.approx(1 - 250 * 0.005 / 252)
    assert w.gross[-1] - q.gross[-1] == pytest.approx(250 * RF)


def test_partner_pays_dividends_through_its_total_return():
    d = market()
    flat(d, 0)
    flat(d, 1)
    d["ret"][330, 1] = 0.02                                               # price unchanged, 2% paid out
    dp.prepare(d)
    assert dp.pair(d, 0, 1, 1.0, 310, 1.0, rate(d)).gross[-1] == pytest.approx(1 - 0.02 - 250 * 0.005 / 252, abs=2e-4)


@pytest.mark.parametrize(("reason", "pay", "against"), [("bankruptcy", None, 0.0), ("good_standing", None, 0.0), ("paid", 0.97, 0.0), ("paid", 1.03, 0.03), ("paid", 1.25, 0.0)])
def test_never_a_gain_from_the_end_of_the_partner(reason, pay, against):
    d = market()
    flat(d, 0)
    flat(d, 1)
    stop(d, 1, 400, reason, pay)
    dp.prepare(d)
    q = dp.pair(d, 0, 1, 0.5, 310, 1.0, rate(d))
    loan = 0.5 * (400 - 311) * 0.005 / 252
    assert (q.how, q.s) == ("sale", 400)
    assert q.gross[-1] == pytest.approx(1 - loan - 0.5 * against)
    assert q.costs[-1] == pytest.approx(EARLY * 1.5)


# ------------------------------------------------------------------------------------------------ form C
def crowd() -> tuple[dict, pd.DataFrame]:
    """Twelve pins; on day 400 six of them fall by 3%, on day 500 one alone."""
    d = market(n=60)
    for c in range(12):
        flat(d, c)
    d["ret"][400, :6] = -0.03
    d["ret"][500, 0] = -0.03
    dp.prepare(d)
    return d, sig([(c, 330, 1e6) for c in range(12)])


def test_second_stake_only_when_pins_fall_together():
    d, x = crowd()
    hit, together = dp.falls(d, x)
    assert hit[400, :6].all() and not hit[400, 6:].any() and together[400] and hit[500, 0] and not together[500]
    k = dp.book(d, dp.cases_a(d, x), rate(d), fall=(hit, together))["cases"]
    s = k[k.kind == "second"]
    assert len(s) == 6 and set(s.t) == {400} and set(s.b) == {401} and set(s.s) == {421} and (s.fate == "placed").all()        # once in 20 sessions a share


def test_second_stake_needs_a_free_place_and_a_held_pin():
    d, x = crowd()
    fall = dp.falls(d, x)
    more = pd.concat([x, sig([(c, 340, 1e6) for c in range(20, 26)])], ignore_index=True)       # 18 places taken
    a = dp.cases_a(d, more)
    s = dp.book(d, a, rate(d), fall=(np.c_[fall[0], np.zeros((700, 6), bool)], fall[1]))["cases"].query("kind == 'second'")
    assert (s.fate == "placed").sum() == 2 and (s.fate == "no place").sum() == 4
    only = dp.book(d, dp.cases_a(d, x)[:3], rate(d), fall=fall)["cases"].query("kind == 'second'")
    assert len(only) == 3


def test_a_company_counts_once_the_first_signal():
    d = market()
    d["lines"].loc[1, "company"] = "k0"
    dp.prepare(d)
    a = dp.cases_a(d, sig([(0, 310, 1e6), (2, 320, 1e6)]))
    b = [dp.pair(d, 1, 5, 0.5, 320, 1.0, rate(d)), dp.pair(d, 2, 5, 0.5, 320, 1.0, rate(d)), dp.pair(d, 3, 5, 0.5, 320, 1.0, rate(d))]
    out = dp.once(d, a, b)
    assert [(q.kind, q.c) for q in out] == [("pin", 0), ("pin", 2), ("pair", 3)]


# ------------------------------------------------------------------------------------------------ look-ahead
def many(seed: int, days: int, n: int, pay: float, dead: float = 0.9) -> dict:
    """Shares that each jump once and are then calm, most of them paid out; some follow a partner."""
    g = np.random.default_rng(seed)
    d = market(days, n, seed, 0.025)
    for c in range(n // 10, n):                                           # the first tenth never jump: partners and calm shares
        j = int(g.integers(80, days - 30))
        if c % 8 == 0:
            link(d, c, int(g.integers(0, n // 10)), j)
        else:
            pin(d, c, j, seed, swing=0.002)
        z = j + int(g.integers(25, 140))
        if g.random() < dead and z < days - 1:
            stop(d, c, z, pay=pay)
    return d


def test_later_prices_endings_and_primary_change_nothing_before():
    d = many(3, 900, 260, 1.01)
    stops = set(np.searchsorted(d["dates"], pd.to_datetime(d["ends"]["last"]).to_numpy()))
    day = next(i for i in range(620, 700) if i not in stops)
    e = {k: v.copy() for k, v in d.items()}
    g = np.random.default_rng(9)
    late = e["ret"][day + 1:].shape
    alive = np.isfinite(d["price"][day])
    e["ret"][day + 1:] = np.where(alive, g.normal(0, 0.05, late), np.nan)
    e["usd"][day + 1:] = np.where(alive, 7e6, np.nan)
    e["price"][day + 1:] = np.where(alive, 9.0, np.nan)
    e["mark"][day + 1:] = np.where(alive, g.integers(0, 2, late) * 8, 8)
    e["primary"][day + 1:] = np.where(alive, g.random(late) < 0.5, False)
    e["ends"] = e["ends"][pd.to_datetime(e["ends"]["last"]) <= pd.Timestamp(d["dates"][day])].reset_index(drop=True)
    for c in np.flatnonzero(alive)[::3]:
        stop(e, int(c), day + 1 + int(c) % 40, "bankruptcy", None)
    rf = rate(d, RF)
    out = []
    for w in (d, e):
        dp.prepare(w)
        x, y = dp.pins(w), dp.pairs(w)
        fall = dp.falls(w, x)
        ev = dp.quiet_closes(w)
        a, b = dp.cases_a(w, x), dp.cases_b(w, y, rf)
        cut = x[x.t <= day]
        k = day - START + 1
        out.append((cut, y[y.t <= day].drop(columns="date"), ev[ev.t <= day], fall[1][:day + 1], fall[0][:day + 1, :len(cut)] if (cut.index == range(len(cut))).all() else None,
                    dp.book(w, a, rf)["net"][:k], dp.book(w, b, rf)["net"][:k], dp.book(w, dp.once(w, a, b), rf, fall=fall)["net"][:k]))
    one, two = out
    for i in range(3):
        assert len(one[i]) > 5
        pd.testing.assert_frame_equal(one[i].reset_index(drop=True), two[i].reset_index(drop=True))
    assert (one[3] == two[3]).all()
    for i in (5, 6, 7):
        assert np.abs(one[i]).max() > 0
        np.testing.assert_allclose(one[i], two[i], atol=1e-12)


def test_the_loader_closes_later_days():
    with pytest.raises(ValueError):
        dp.load("2010-01-04")


# ------------------------------------------------------------------------------------------------ whole markets
def rates(d: dict, seed: int = 2) -> pd.DataFrame:
    g = np.random.default_rng(seed)
    n = len(d["dates"])
    return pd.DataFrame({"mkt_rf": g.normal(0.0004, 0.011, n), "smb": g.normal(0, 0.005, n), "hml": g.normal(0, 0.005, n), "rf": RF}, index=pd.DatetimeIndex(d["dates"]))


@pytest.fixture(scope="module")
def two_markets():
    out = {}
    for pay in (1.0, 1.03):
        d = many(11, len(DATES), 900, pay)
        dp.prepare(d)
        out[pay] = (d, dp.pins(d))
    return out


def test_no_gain_gives_minus_the_costs(two_markets):
    d, x = two_markets[1.0]
    a, rf = dp.cases_a(d, x), rate(d, RF)
    free, once_, twice = (dp.head(dp.book(d, a, rf, m)) for m in (0, 1, 2))
    k = dp.book(d, a, rf)["cases"]
    k = k[k.fate == "placed"]
    cost = float((k.entry / k.account).sum() + sum(a[i].costs[-1] * k.stake[i] / k.account[i] for i in k.index)) / free["months"]
    assert len(k) > 300 and abs(free["mean"]) < 3 * free["error"]
    assert free["mean"] - once_["mean"] == pytest.approx(cost, rel=0.05)
    assert free["mean"] - twice["mean"] == pytest.approx(2 * cost, rel=0.05)
    assert once_["mean"] == pytest.approx(-cost, abs=3 * free["error"])


def test_a_planted_gain_comes_out(two_markets):
    (d0, x0), (d1, x1) = two_markets[1.0], two_markets[1.03]
    assert x0[["c", "t"]].equals(x1[["c", "t"]])
    rf = rate(d0, RF)
    r0, r1 = dp.book(d0, dp.cases_a(d0, x0), rf), dp.book(d1, dp.cases_a(d1, x1), rf)
    k = r1["cases"]
    planted = 0.03 / 20 * int(((k.fate == "placed") & k.taken).sum()) / 132
    h0, h1 = dp.head(r0), dp.head(r1)
    assert h1["mean"] - h0["mean"] == pytest.approx(planted, rel=0.10)
    assert h1["t"] > 5 and h1["mean"] > 0.001 > h0["mean"]


def test_intercept_of_a_book_that_follows_the_market_a_day_late_is_zero():
    d = {"dates": DATES}
    fr = rates(d, 4)
    late = fr.mkt_rf.shift(1).fillna(0).to_numpy()
    res = {"net": (fr.rf + 0.3 * late).to_numpy()[START:], "rf": fr.rf.to_numpy()[START:], "dates": DATES[START:], "invested": np.ones(len(DATES) - START)}
    v = dp.lines_of(res, fr)
    first = next(iter(v.values()))
    assert abs(first["intercept"]) < 2e-4 and dp.head(res)["mean"] > 0.001
    assert abs(v["daily, five days before too (a month = 21 days)"]["intercept"]) < 1e-6
    assert abs(v["market times invested share"]["intercept"]) < 2e-4
    assert sum(first["slopes"].values()) == pytest.approx(0.3, abs=0.02)


def test_newey_west_on_known_numbers():
    g = np.random.default_rng(0)
    x = g.normal(size=(4000, 1))
    y = 0.5 + 2 * x[:, 0] + g.normal(size=4000)
    b, e = dp.line(y, x, 3)
    assert b == pytest.approx([0.5, 2], abs=0.06) and e == pytest.approx([1 / np.sqrt(4000)] * 2, rel=0.12)


def test_equal_stakes_by_hand():
    d = market(n=60)
    flat(d, 0, 0.001)
    flat(d, 1, 0.003)
    dp.prepare(d)
    a = [dp.single(d, "pin", 0, 310, 1.0, 250), dp.single(d, "pin", 1, 320, 1.0, 250)]
    q = dp.equal_stakes(d, a, rate(d, RF))["net"]
    assert q[300 - START] == pytest.approx(RF) and q[315 - START] == pytest.approx(0.001, abs=1e-6) and q[330 - START] == pytest.approx(0.002, abs=1e-6)
    assert q[311 - START] == pytest.approx(RF - EARLY) and q[321 - START] == pytest.approx(0.001 - EARLY / 2, abs=1e-6)


def test_calm_shares_have_the_pins_days_and_no_jump():
    d = market(n=60)
    pin(d, 3, 300)
    pin(d, 4, 300)
    d["ret"][:, 10:20] *= 0.05
    stop(d, 3, 360, pay=1.02)
    x = dp.pins(d)
    dp.prepare(d)
    a = dp.cases_a(d, x)
    calm, missing = dp.calm_shares(d, x, a, rate(d, RF))
    assert missing == 0
    for q, w in zip(a, calm, strict=True):
        assert (q.b, q.s, q.how, len(q.gross)) == (w.b, w.s, w.how, len(w.gross))
    s, b = 360, a[0].b
    five = [np.prod(1 + d["ret"][b + 1:s + 1, c].astype(float)) for c in range(60) if c not in (3, 4)]
    assert min(five) <= calm[0].gross[s - b] <= max(five)
    assert calm[0].gross[-1] == pytest.approx(calm[0].gross[-2] * (1 + RF)) and calm[0].costs[-1] > 0


def test_the_whole_report_on_a_made_up_market(capsys):
    d = many(21, len(DATES), 500, 1.01, 0.8)
    e = dp.prepare(d)
    sigs = {s: dp.pins(e, **dict(zip(dp.SAME, s, strict=True))) for s in dp.all_settings()}
    say = dp.Out()
    kept = dp.report(d, rates(d), sigs, dp.pairs(d), dp.quiet_closes(d), say)
    text = "\n".join(say.text)
    for word in ("What drops form A", "What drops form C", "17 neighbours", "Second stakes by themselves", "Rule of ev01", "Calm shares", "taken over", "Three worst months", "double cost"):
        assert word in text
    assert len(say.rows) == 14 and len(kept["near"]) == 17
    assert not any(str(v) in text for v in ("nan%", "k12"))
