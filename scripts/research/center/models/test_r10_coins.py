"""Sheets 2 and 3 on made-up data: planted effects, look-ahead traps, money by hand."""

import copy

import numpy as np
import pandas as pd
import pytest
import r10_coins as k

H = pd.Timedelta(hours=1)
D = pd.Timedelta(days=1)


def world(n=40, start="2021-01-01", end="2024-12-31 23:00", noise=0.0, seed=0, rets=None):
    """Coins with hourly bars built from returns: open is the price before the hour."""
    hours = pd.date_range(start, end, freq="h")
    r = np.random.default_rng(seed).normal(0, noise, (n, len(hours))) if noise else 0.0
    r = np.zeros((n, len(hours))) + r
    if rets is not None:
        r = r + rets
    close = np.cumprod(1 + r, axis=1)
    open_ = np.column_stack([np.ones(n), close[:, :-1]])
    names = np.array([f"C{i:02d}USDT" for i in range(n)])
    return k.Hours(
        names,
        hours,
        open_,
        np.maximum(open_, close),
        close,
        np.full((n, len(hours)), 1e7),
        np.zeros((n, len(hours))),
    )


def remake(h, **change):
    arrays = {n: getattr(h, n).copy() for n in ("open", "high", "close", "quote", "fund")}
    return k.Hours(h.symbol, h.hours, **(arrays | change))


def no_bill(start="2020-12-01", end="2024-12-31"):
    return pd.Series(0.0, pd.date_range(start, end))


# ------------------------------------------------------------------------------------ card 2
def drawn_days():
    first = pd.date_range("2021-02-10", periods=24, freq="60D")
    return pd.DatetimeIndex(sorted([*first, *(first + D)]))


def deposit_frame(seed=1, coins=40):
    """A reading and four controls per coin and block; three senders each."""
    rng = np.random.default_rng(seed)
    rows, values = [], {}
    for b, day in enumerate(drawn_days()):
        if b % 2 == 0:
            values = {i: rng.random(5) for i in range(coins)}
        for i, v in values.items():
            for who in ("a", "b", "c"):
                rows.append(
                    dict(
                        day=day,
                        coin=f"C{i:02d}USDT",
                        who=who,
                        kind="one-way",
                        usd=(1 + 9 * v[0]) * 1e5,
                        med=2e7,
                        trade=2e7 * (1 + v[1]),
                        ret=v[2],
                        past=v[3],
                        sd=v[4],
                    )
                )
    return pd.DataFrame(rows)


def planted_deposit_world(dep, effect):
    base = world(noise=0.002, seed=5)
    rets = np.zeros(base.open.shape)
    sides, _ = k.deposit_sides(k.readings(dep))
    for _, q in sides.groupby(sides.day.map(k.blocks_of(dep.day))):
        day = q.day.min()
        a = base.index(day + D + H)
        for coin, side in zip(q.coin, q.side, strict=True):
            rets[k.rows_of(base, coin)[0], a : a + 192] += side * effect / 168
    return world(noise=0.002, seed=5, rets=rets)


def test_deposits_a_planted_effect_passes_and_noise_does_not():
    dep = deposit_frame()
    good = k.look_deposits(dep, planted_deposit_world(dep, 0.03), no_bill())
    assert good["tested"]["passed"] and good["tested"]["periods"] == 24
    assert good["tested"]["hurts"] > 0.02 and good["beside"]["positions"] == 48 * 16
    assert good["beside"]["by_year"].keys() == {2021, 2022, 2023, 2024}
    none = k.look_deposits(dep, planted_deposit_world(dep, 0.0), no_bill())
    assert not none["tested"]["passed"]


def test_deposits_sides_do_not_use_later_rows_and_need_three_senders():
    dep = deposit_frame()
    day = drawn_days()[9]
    later = dep.copy()
    later.loc[later.day > day, ["usd", "ret", "past", "sd", "trade"]] *= -3
    a, _ = k.deposit_sides(k.readings(dep))
    b, _ = k.deposit_sides(k.readings(later))
    pd.testing.assert_frame_equal(a[a.day <= day], b[b.day <= day])
    two = dep[~((dep.coin == "C00USDT") & (dep.who == "c"))]
    two = pd.concat([two, two[(two.coin == "C00USDT") & (two.who == "a")]])
    assert "C00USDT" not in set(k.readings(two).coin)  # the same sender twice counts once
    other = dep.assign(kind=np.where(dep.who == "c", "hub", "one-way"))
    assert k.readings(other).empty


def test_deposits_the_jump_between_the_day_and_the_fill_earns_nothing():
    dep = deposit_frame()
    h = world(start="2021-01-01", end="2021-04-01")
    books, _ = k.deposit_books(
        k.deposit_sides(k.readings(dep[dep.day < "2021-03-01"]))[0], h, "side"
    )
    first = books[0]
    at = first["e"] - 1  # the hour 00:00 of d+1, before the order at 01:00
    close, open_ = h.close.copy(), h.open.copy()
    up = np.where(first["money"] > 0, 1.2, 0.8)[:, None]
    close[first["rows"], at:] *= up
    open_[first["rows"], at + 1 :] *= up
    j = remake(h, close=close, open=open_, high=np.maximum(open_, close))
    _, daily, _ = k.deposit_score([first], k.blocks_of(dep.day), j, no_bill(), 0.0)
    assert daily.abs().max() < 1e-12


def test_deposits_costs_funding_and_bill_by_hand():
    h = world(n=2, start="2021-03-01", end="2021-03-20 23:00")
    e = h.index(pd.Timestamp("2021-03-03 01:00"))
    x = e + 168
    fund = h.fund.copy()
    fund[0, e] = 0.5  # settled at the moment of the entry: not paid
    fund[0, x] = 0.001  # settled at the moment of the exit: paid
    h = remake(h, fund=fund)
    bill = pd.Series(1e-4, pd.date_range("2021-03-01", "2021-03-20"))
    book = dict(
        day=pd.Timestamp("2021-03-02"), rows=np.array([0, 1]), e=e, x=x, money=np.array([0.5, -0.5])
    )
    figures, daily, _ = k.deposit_score([book], {book["day"]: 0}, h, bill, k.DEPOSIT_COST)
    want = -13.2e-4 - 0.001 * 0.5 - 1e-4 * 7 * 0.5
    assert figures[0] == pytest.approx(want) and daily.sum() == pytest.approx(want)
    assert daily.index[0] == pd.Timestamp("2021-03-03") and len(daily) == 8


def test_deposits_fifths_need_five_a_side_and_an_ended_coin_leaves_at_its_last_trade():
    dep = deposit_frame(coins=24)
    sides, why = k.deposit_sides(k.readings(dep))
    assert sides.empty and why["days with fewer than five a side"] == 48
    h = world(n=1, start="2021-03-01", end="2021-03-20 23:00")
    open_, close = h.open.copy(), h.close.copy()
    end = h.index(pd.Timestamp("2021-03-06"))
    close[0, end - 1] = 0.9
    open_[0, end:], close[0, end:] = np.nan, np.nan
    j = remake(h, open=open_, close=close, high=close)
    assert j.fill([0], end + 24)[0] == 0.9


def test_holes_are_filled_from_spot_only_inside_the_window_of_a_living_coin():
    hours = pd.date_range("2022-02-25", periods=200, freq="h")
    um = {n: np.ones((2, 200)) * 2 for n in ("open", "high", "close")}
    spot = {n: np.ones((1, 200)) for n in ("open", "high", "close")}
    spot["close"][0, 30:] = spot["open"][0, 30:] = 1.1
    for n in um:
        um[n][0, 25:97] = np.nan  # a hole inside the window
        um[n][1, 25:] = np.nan  # a contract that ended
    filled = k.fill_holes(um, spot, [(0, 0), (1, 0)], hours)
    assert filled == 72 and um["close"][0, 50] == pytest.approx(2.2)
    assert np.isnan(um["close"][1, 50])


# ------------------------------------------------------------------------------------ card 3
def korea_world(effect, noise=0.001):
    """40 coins, one arrival each: a spike on the listing day, the first lower close on the second
    day, then the planted fall over the three days held."""
    n = 40
    days = pd.date_range("2021-03-01", periods=n, freq="35D")
    base = world(n=60, noise=noise, seed=7)
    rets = np.zeros(base.open.shape)
    for i, day in enumerate(days):
        h0 = base.index(day)
        rets[i, h0 + 2] = 0.20
        rets[i, h0 + 3] = -0.125  # 1.05 at the first close
        rets[i, h0 + 30] = -0.03  # about 1.02 at the second: the first lower one
        rets[i, h0 + 49 : h0 + 121] += -effect / 72
    found = pd.DataFrame(
        {
            "coin": [f"C{i:02d}" for i in range(n)],
            "day": days,
            "venue": ["bithumb", "upbit"] * (n // 2),
            "perp": [f"C{i:02d}" for i in range(n)],
        }
    )
    return world(n=60, noise=noise, seed=7, rets=rets), found


def test_korea_a_planted_fall_passes_and_noise_does_not():
    h, found = korea_world(0.10)
    good = k.look_korea(found, h, no_bill())
    assert good["tested"]["passed"] and good["beside"]["cases"] == 40
    assert good["tested"]["hurts"] > 0.05 and good["beside"]["bithumb_alone"]["cases"] == 20
    h, found = korea_world(0.0)
    none = k.look_korea(found, h, no_bill())
    assert not none["tested"]["passed"]


def same(a, b):
    keys = ("t", "stop", "row", "day")
    assert [[x[n] for n in keys] for x in a] == [[x[n] for n in keys] for x in b]
    for x, y in zip(a, b, strict=True):
        assert x["basket"].tolist() == y["basket"].tolist()
        assert [i for i, _ in x["five"]] == [i for i, _ in y["five"]]


def test_korea_cases_do_not_use_bars_after_the_entry():
    h, found = korea_world(0.05)
    found = found.iloc[:1]
    cases, _ = k.korea_cases(found, h)
    t = cases[0]["t"]
    assert t == h.index(found.day[0]) + 49
    rng = np.random.default_rng(3)
    change = {n: getattr(h, n).copy() for n in ("open", "high", "close", "quote")}
    change["open"][:, t + 1 :] *= rng.uniform(0.5, 1.5, change["open"][:, t + 1 :].shape)
    for n in ("high", "close", "quote"):
        change[n][:, t:] *= rng.uniform(0.5, 1.5, change[n][:, t:].shape)
    same(cases, k.korea_cases(found, remake(h, **change))[0])


def test_korea_the_fall_between_the_close_and_the_fill_earns_nothing():
    h = world(n=10, start="2021-01-01", end="2021-06-30 23:00")
    h0 = h.index(pd.Timestamp("2021-03-01"))
    open_, close = h.open.copy(), h.close.copy()
    close[0, h0 + 23], open_[0, h0 + 24] = 0.99, 0.99  # the lower close at 00:00
    close[0, h0 + 24 :], open_[0, h0 + 25 :] = 0.9, 0.9  # falls in the hour before the order
    j = remake(h, open=open_, close=close, high=np.maximum(open_, close))
    found = pd.DataFrame(
        {"coin": ["C00"], "day": [pd.Timestamp("2021-03-01")], "venue": ["upbit"], "perp": ["C00"]}
    )
    cases, _ = k.korea_cases(found, j)
    assert cases[0]["t"] == h0 + 25
    lead = k.korea_score(cases, j, no_bill(), 0.0)[0]
    assert lead == pytest.approx([0.0])


def test_korea_stop_is_the_worse_of_stop_and_open_and_capped():
    h = world(n=1, start="2021-03-01", end="2021-03-20 23:00")
    h0, t = 0, 49
    high, open_ = h.high.copy(), h.open.copy()
    high[0, 5] = 1.5  # far above: the stop is 25% over the entry
    high[0, t + 3] = 1.3
    ex = k.leave(remake(h, high=high), 0, h0, t)
    assert (ex["stop"], ex["price"], ex["end"], ex["fund_to"]) == (1.25, 1.25, t + 4, t + 3)
    open_[0, t + 3] = 1.28  # opens beyond the stop
    assert k.leave(remake(h, high=high, open=open_), 0, h0, t)["price"] == 1.28
    high[0, 5], high[0, t + 3] = 1.1, 1.1
    ex = k.leave(remake(h, high=high), 0, h0, t)
    assert ex["stopped"] and ex["stop"] == 1.1


def test_korea_costs_funding_and_bill_by_hand():
    h = world(n=3, start="2021-03-01", end="2021-03-20 23:00")
    t = h.index(pd.Timestamp("2021-03-05 01:00"))
    fund = h.fund.copy()
    fund[0, t + 7] = 0.01  # the short receives it
    fund[1, t + 7] = fund[2, t + 7] = 0.004  # the long basket pays it
    h = remake(h, fund=fund)
    bill = pd.Series(1e-4, pd.date_range("2021-03-01", "2021-03-20"))
    ex = dict(t=t, end=t + 72, price=1.0, fund_to=t + 72, stopped=False)
    gain = k.against_market(h, 0, ex, np.array([1, 2]), bill, k.KOREA_COST, 0.2)
    want = 0.2 * (-2 * 11.3e-4 + 0.01 - 0.004 - 1e-4 * 3)
    assert gain.sum() == pytest.approx(want)


def test_korea_one_case_a_coin_and_the_earlier_exchange():
    dates = pd.DataFrame(
        {
            "venue": "upbit",
            "coin": ["A", "B", "OLD"],
            "kind": "listing",
            "quote": "KRW",
            "first_day_utc": ["2021-05-10", "2021-06-10", "2021-06-10"],
        }
    )
    bars = {"B": pd.Timestamp("2021-02-02"), "E": pd.Timestamp("2021-08-02")}
    u = k.upbit_arrivals(dates, bars, {"OLD"}).set_index("coin").day
    assert u.to_dict() == {
        "A": pd.Timestamp("2021-05-10"),
        "B": pd.Timestamp("2021-02-01"),  # a bar long before the notice
        "E": pd.Timestamp("2021-08-01"),
    }
    bithumb = pd.DataFrame(
        {"coin": ["A", "E"], "day": pd.to_datetime(["2021-05-01", "2021-09-01"])}
    )
    young = {("E", pd.Timestamp("2021-08-01"))}
    got = k.arrivals(
        bithumb,
        k.upbit_arrivals(dates, bars, {"OLD"}),
        lambda coin, day: ("young" if (coin, day) in young else "old", coin, 40),
    ).set_index("coin")
    assert got.day["A"] == pd.Timestamp("2021-05-01") and got.venue["A"] == "bithumb"
    assert got.day["E"] == pd.Timestamp("2021-09-01")


def test_counts_need_no_gain(monkeypatch):
    h, found = korea_world(0.05)
    monkeypatch.setattr(k, "legs", None)  # a count must not reach the money
    assert k.count_korea(found, h)["months with a position"] >= 12
    dep = copy.deepcopy(deposit_frame())
    assert k.count_deposits(dep, world(noise=0.001))["blocks with a position"] == 24


def test_deposits_books_do_not_use_bars_after_the_entry_hour():
    dep = deposit_frame()
    h = world(noise=0.002)
    sides, _ = k.deposit_sides(k.readings(dep))
    first, _ = k.deposit_books(sides[sides.day == sides.day.min()], h, "side")
    e = first[0]["e"]
    open_, close = h.open.copy(), h.close.copy()
    open_[:, e + 1 :] *= 3.0
    close[:, e:] *= 0.3
    later = remake(h, open=open_, close=close, high=np.maximum(open_, close))
    again, _ = k.deposit_books(sides[sides.day == sides.day.min()], later, "side")
    assert again[0]["rows"].tolist() == first[0]["rows"].tolist()
    assert again[0]["money"].tolist() == first[0]["money"].tolist()


def run_path(monkeypatch, tmp_path, card):
    """`--run` as the lead calls it, with made-up data and the record in a scratch folder."""
    (tmp_path / "trials.csv").write_text("round,idea,purpose\n")
    monkeypatch.setattr(k.c, "SHEETS", tmp_path / "sheets.md")
    monkeypatch.setattr(k.c, "TRIALS", tmp_path / "trials.csv")
    monkeypatch.setattr(k.c, "release", lambda *a: "abc")
    monkeypatch.setattr(k.c, "bill_days", lambda days: pd.Series(1e-5, days))
    k.main([card, "--run"])
    return (tmp_path / "models-r10_looks.jsonl").read_text()


def test_the_run_reaches_the_record(monkeypatch, tmp_path):
    h, found = korea_world(0.05)
    monkeypatch.setattr(k, "load_hours", lambda: (h, 0))
    monkeypatch.setattr(k, "load_arrivals", lambda _: found)
    assert '"passed": true' in run_path(monkeypatch, tmp_path, "ca_korea_arrival")
    dep = deposit_frame()
    monkeypatch.setattr(k, "load_hours", lambda: (planted_deposit_world(dep, 0.0), 0))
    monkeypatch.setattr(k, "load_deposits", lambda: dep)
    assert "ef_deposit_rank" in run_path(monkeypatch, tmp_path, "ef_deposit_rank")
