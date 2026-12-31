# ruff: noqa: E501
"""crypto-r10: the program on made-up prices with a known answer. No file of the store is opened."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r10_look as r  # noqa: E402

DAY, START = 288, 2 * 288


def coin(days: int, quote: float = 200_000.0, price: float = 100.0) -> dict:
    n = days * DAY
    c = {k: np.full(n, price) for k in ("open", "high", "low", "close")}
    return c | {"quote": np.full(n, quote)}


def fall(c: dict, b: int, low: float, after: float, later: float) -> None:
    """In bar b the price falls to `low` and closes at `after`; from the next bar on it is `later`."""
    c["low"][b], c["close"][b] = low, after
    for k in ("open", "high", "low", "close"):
        c[k][b + 1 :] = later


def made(coins: list, spot: dict | None = None, still=None) -> dict:
    n = len(coins[0]["close"])
    return {"names": [f"C{i}" for i in range(len(coins))], "bars": lambda i: (coins[i], (spot or {}).get(i)), "btc": 0,
            "still": np.zeros(n, bool) if still is None else still, "funding": lambda i, b, s: 0.0}


def whole(w: dict, draws: int = 200):
    stop = len(w["still"])
    f, no, may, hours = r.gather(w, START, stop)
    f = r.add_sales(f, w, stop)
    return f, no, may, hours, r.lots(f, may, START, draws, 1)


def crash(later: float, n: int = 40, falls: int = 30, times=(3, 6, 9, 12, 15, 18, 21, 24)) -> dict:
    """`falls` of `n` coins fall 20% at each time and stand at `later` x the price before four hours on."""
    coins = [coin(28) for _ in range(n)]
    for c in coins[1 : falls + 1]:
        p = 100.0
        for d in times:
            fall(c, d * DAY + 3, p * 0.80, p * 0.82, p * later)
            p *= later
    return made(coins)


def test_planted_rebound_is_found_to_the_cent():
    w = crash(0.95)
    f, _, _, _, picks = whole(w)
    f, paths = r.results(f, w)
    s, ok = r.verdict(f, picks)
    assert len(f) == 240 and f.event.max() == 7
    assert s["mean"] == pytest.approx(0.95 / 0.85 - 1 - 0.0015)          # 30 fills an hour: no extra cost
    assert all(ok.values()) and r.words(s, ok).startswith("PASSED")
    assert s["btc"] == pytest.approx(-0.0015)
    t = r.accounts(f, paths, picks, 1.0)
    assert t.dollars.mean() == pytest.approx(1000 * s["mean"] * t.fills.mean())
    assert (t.most <= 25).all() and t.fills.mean() == pytest.approx(8 * 25 * 30 / 40, rel=0.03)
    assert t.loss.max() == pytest.approx(25 * 1000 * (1 - 0.82 / 0.85 + 0.0015 / 2) / 25000, rel=0.35)


def test_planted_fall_that_goes_on_is_dead():
    w = crash(0.75)
    f, _, _, _, picks = whole(w)
    f, _ = r.results(f, w)
    s, ok = r.verdict(f, picks)
    assert s["mean"] == pytest.approx(0.75 / 0.85 - 1 - 0.0015)
    assert not ok[1] and not ok[2] and not ok[3] and r.words(s, ok).startswith("DEAD by line 1")


def test_five_lucky_events_do_not_carry_it():
    coins = [coin(40) for _ in range(30)]
    for e, d in enumerate(range(3, 39, 3)):                                 # 12 events, five of them good
        for c in coins[1:]:
            p = c["close"][d * DAY]
            fall(c, d * DAY + 3, p * 0.8, p * 0.8, p * (1.3 if e < 5 else 0.83))
    w = made(coins)
    f, _, _, _, picks = whole(w)
    f, _ = r.results(f, w)
    s, ok = r.verdict(f, picks)
    assert ok[1] and not ok[2] and "hangs on five events" in r.words(s, ok)


def test_bitcoin_as_good_is_dead():
    w = crash(0.95)
    b = w["bars"](0)[0]
    for d in (3, 6, 9, 12, 15, 18, 21, 24):
        for k in ("open", "high", "low", "close"):
            b[k][d * DAY + 4 :] *= 1.2
    f, _, _, _, picks = whole(w)
    f, _ = r.results(f, w)
    s, ok = r.verdict(f, picks)
    assert ok[1] and not ok[3] and "Bitcoin" in r.words(s, ok)


def test_touch_thin_bar_and_standstill_are_no_fills():
    coins = [coin(6) for _ in range(5)]
    b = 3 * DAY + 5
    for c, low in zip(coins[1:], (84.9, 84.5, 84.5, 84.5), strict=True):
        c["low"][b] = low                                                     # the line is 85 x 0.995 = 84.575
    coins[2]["quote"][b] = 99_000
    coins[3]["quote"][b - 1] = 0
    f, no, *_ = whole(made(coins))
    assert list(f.coin) == [4] and set(no.why) == {"touch", "thin bar", "contract stood still"}
    still = np.zeros(6 * DAY, bool)
    still[b - 2] = True
    f, no, *_ = whole(made(coins, still=still))
    assert not len(f) and "standstill" in set(no.why)


def test_only_the_twelve_bars_of_the_hour_can_fill():
    coins = [coin(6), coin(6)]
    h = 3 * DAY
    coins[1]["low"][h - 1] = 50.0                                           # belongs to the bid of the hour before
    f, *_ = whole(made(coins))
    assert list(f.hour) == [h - 12] and list(f.bar) == [h - 1]
    coins[1]["low"][h - 1], coins[1]["low"][h + 11] = 100.0, 50.0           # the last bar of the hour still counts
    f, *_ = whole(made(coins))
    assert list(f.bar) == [h + 11] and f.bid[0] == 85.0 and f.sale[0] == h + 11 + 1 + 48


def test_hole_and_new_unit_make_no_fill():
    coins = [coin(8), coin(8), coin(8)]
    a, b = 3 * DAY + 7, 5 * DAY + 7
    for k in ("open", "high", "low", "close"):
        coins[1][k][a:b] = np.nan                                              # no bars for two days, then a tenth of the price
        coins[1][k][b:] = 10.0
        coins[2][k][a:] = 10.0                                                 # a unit that changes without a hole IS seen as a fall
    coins[1]["quote"][a:b] = 0
    f, *_ = whole(made(coins))
    assert list(f.coin) == [2] and f.fall[0] == pytest.approx(-0.9)       # and is named by the count: 40% and more


def test_contract_that_ends_is_a_total_loss_and_a_halt_is_sold_at_the_first_trade():
    coins = [coin(8), coin(8), coin(8)]
    b = 3 * DAY + 4
    for c in coins[1:]:
        fall(c, b, 80.0, 82.0, 82.0)
    coins[1]["quote"][b + 20 :] = 0
    coins[2]["quote"][b + 40 : b + 100] = 0
    coins[2]["open"][b + 100] = 70.0
    w = made(coins)
    f, *_ = whole(w)
    f, paths = r.results(f, w)
    x = f.set_index("coin")
    assert x.ended[1] and x.net[1] == pytest.approx(-1.0015) and x.last_price[1] == pytest.approx(82 / 85 - 1)
    assert not x.ended[2] and x.late[2] == 100 - 49 and x.gross[2] == pytest.approx(70 / 85 - 1)


def test_extra_cost_only_above_fifty_fills():
    w = crash(0.95, n=60, falls=51)
    f, *_ = whole(w)
    f, _ = r.results(f, w)
    assert set(f.cost.round(6)) == {0.0115}


def test_events_are_chained_within_a_day():
    h = np.array([0, 0, 12, 12 * 25, 12 * 49, 12 * 74])
    assert list(r.events(h)) == [0, 0, 0, 0, 0, 1]


def test_places_are_never_more_than_the_money_and_a_held_contract_is_not_bought_again():
    n, days = 30, 6
    coins = [coin(days) for _ in range(n)]
    for c in coins[1:]:
        p = 100.0
        for k in range(8):                                                   # a fall in every one of eight hours
            fall(c, 3 * DAY + 12 * k + 3, p * 0.8, p * 0.8, p * 0.8)
            p *= 0.8
    w = made(coins)
    f, _, _, _, picks = whole(w)
    for p in picks[:50]:
        for h in range(3 * DAY, 3 * DAY + 100, 12):
            g = f.loc[p][(f.loc[p].hour <= h) & (f.loc[p].sale >= h)]
            assert len(g) <= 25 and g.coin.is_unique


def test_lone_fall_is_met_as_often_as_the_lot_says():
    coins = [coin(6) for _ in range(100)]
    fall(coins[7], 3 * DAY + 3, 80.0, 82.0, 90.0)
    f, _, _, _, picks = whole(made(coins), draws=4000)
    assert np.mean([len(p) for p in picks]) == pytest.approx(0.25, abs=0.03)


def test_crowd_and_spot_are_known_at_the_end_of_the_fill_bar():
    coins = [coin(6) for _ in range(8)]
    b = 3 * DAY + 3
    for i in range(1, 8):
        fall(coins[i], b + (0 if i < 4 else 2), 80.0, 82.0, 90.0)
    spot = {i: {"low": np.full(6 * DAY, 100.0), "close": np.full(6 * DAY, 100.0)} for i in (1, 2)}
    spot[1]["low"][b] = 80.0                                                 # fell with it
    spot[2]["low"][b + 1] = 80.0                                             # fell a bar later: not known, so out of step
    f, *_ = whole(made(coins, spot))
    x = f.set_index("coin")
    assert list(x.crowd_seen.sort_index()) == [3, 3, 3, 7, 7, 7, 7]
    assert x.gap[1] == pytest.approx(0) and x.gap[2] == pytest.approx(-0.2) and np.isnan(x.gap[3])


def test_nothing_after_the_fill_bar_changes_fills_or_lots():
    rng = np.random.default_rng(0)
    w = crash(0.95)
    f, _, may, _, picks = whole(w)
    b = 24 * DAY + 3
    for i in range(1, 40):
        for k in ("open", "high", "low", "close"):
            w["bars"](i)[0][k][b + 1 :] *= rng.uniform(0.5, 2)
    g, _, may2, _, picks2 = whole(w)
    cut = 24 * DAY + r.HOUR
    known = ["hour", "bar", "coin", "bid", "gap", "crowd_seen", "event"]
    pd.testing.assert_frame_equal(f[f.bar <= b][known], g[g.bar <= b][known])
    assert (may[:, : (cut - START) // 12] == may2[:, : (cut - START) // 12]).all()
    assert all(np.array_equal(p[f.bar.to_numpy()[p] <= b], q[g.bar.to_numpy()[q] <= b]) for p, q in zip(picks, picks2, strict=True))


def test_last_bid_leaves_room_for_its_sale():
    c = [coin(6), coin(6)]
    c[1]["low"][:] = np.tile(np.r_[np.full(11, 100.0), 50.0], 6 * DAY // 12)
    f, *_ = whole(made(c))
    assert f.sale.max() <= 6 * DAY - 1


def test_half_two_stays_closed_and_a_commit_must_be_named(monkeypatch, tmp_path):
    monkeypatch.setattr(r, "OUT", tmp_path)
    monkeypatch.setattr(r, "NOTES", tmp_path)
    monkeypatch.setattr(sys, "argv", ["x", "run", "2", "abcdef123456"])
    with pytest.raises(SystemExit, match="first half comes first"):
        r.main()
    (tmp_path / "look1.json").write_text('{"passed": false}')
    with pytest.raises(SystemExit, match="stays closed"):
        r.main()
    monkeypatch.setattr(sys, "argv", ["x", "run", "1", "abcdef123456"])
    with pytest.raises(SystemExit, match="runs once"):
        r.main()
    with pytest.raises(SystemExit, match="number"):
        r.frozen("HEAD")


def test_half_two_wants_the_commit_and_the_files_of_half_one():
    one = {"passed": True, "commit": "a" * 40, "inputs": {"x": "1"}}
    r.same(one, {"commit": "a" * 40, "inputs": {"x": "1"}})
    for now in ({"commit": "b" * 40, "inputs": {"x": "1"}}, {"commit": "a" * 40, "inputs": {"x": "2"}}):
        with pytest.raises(SystemExit, match="first half"):
            r.same(one, now)


def test_the_whole_report_runs_and_says_what_was_planted():
    for later, word in ((0.95, "PASSED"), (0.75, "DEAD by line 1")):
        w = crash(later)
        f, no, may, hours, picks = whole(w)
        lines: list[str] = []
        r.describe(f, no, may, hours, picks, w, lines.append)
        f, paths = r.results(f, w)
        out = r.report(f, paths, picks, START, len(w["still"]), 1.0, lines.append)
        text = "\n".join(lines)
        assert word in text and out["passed"] == (word == "PASSED") and "MEAN PER FILL" in text
        assert f"{later / 0.85 - 1 - 0.0015:.2%}" in text and "nan" not in text.split("===")[1]


def test_words_name_both_faults():
    s = {"range": (0.0, 0.05), "mean": 0.02}
    t = r.words(s, {1: True, 2: False, 3: False})
    assert "five events" in t and "Bitcoin" in t
