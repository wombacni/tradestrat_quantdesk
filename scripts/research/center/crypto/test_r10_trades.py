# ruff: noqa: E501
"""crypto-r10, single trades: made-up trades with a known answer. No file of the store is opened."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r10_load as l  # noqa: E402
import r10_trades as q  # noqa: E402

H = l.ms(12 * 1000)                                       # a full hour
END = H + 20 * 60_000                                     # the fill bar is the fourth of the hour


def tape(rows: list[tuple]) -> pd.DataFrame:
    """(seconds after the hour, price, dollars, a seller was in a hurry)"""
    t = pd.DataFrame(rows, columns=["s", "price", "usd", "buyer_is_maker"])
    t["time"], t["quantity"], t["id"] = (H + t.s * 1000).astype(np.int64), t.usd / t.price, range(len(t))
    return t[["time", "price", "quantity", "buyer_is_maker", "id"]]


BEFORE = [(-60, 100.0, 5e4, True), (-30, 100.1, 5e4, False)]


def test_trades_at_our_price_count_nothing():
    t = tape(BEFORE + [(900, 85.0, 9e6, True), (901, 85.1, 9e6, True)])
    o = q.served(t, 85.0, H, END)
    assert not o["real"] and o["at_1000"] is None and o["dollars_below"] == 0


def test_served_at_the_trade_that_makes_ten_thousand_below():
    t = tape(BEFORE + [(900, 84.9, 6000, True), (901, 85.0, 9e6, True), (902, 84.8, 3999, True), (903, 84.8, 2, True)])
    o = q.served(t, 85.0, H, END)
    assert o["real"] and o["at_10000"] == H + 903_000 and o["at_1000"] == H + 900_000 and o["at_100000"] is None
    assert o["to_served"] == 3 and o["real_1000"] and not o["real_100000"]


def test_only_hurried_sellers_count():
    """A buyer who hits a resting offer below our price proves nothing about the queue of bids."""
    t = tape(BEFORE + [(900, 84.0, 9e6, False)])
    assert not q.served(t, 85.0, H, END)["real"]
    t = tape(BEFORE + [(900, 84.0, 9e6, True)])
    assert q.served(t, 85.0, H, END)["real"]


def test_the_side_is_read_as_the_archive_writes_it():
    import r06_load as old
    f = pd.DataFrame({"agg_trade_id": [1, 2], "price": [1.0, 1.0], "quantity": [1.0, 1.0], "first_trade_id": [1, 2], "last_trade_id": [1, 2], "transact_time": [1, 2], "is_buyer_maker": ["true", "false"]})
    assert list(old.normal(f, "aggTrades")["buyer_is_maker"]) == [True, False]


def test_nothing_before_the_order_came_or_after_it_ended():
    t = tape(BEFORE + [(0, 80.0, 9e6, True), (4.9, 80.0, 9e6, True), (3600, 80.0, 9e6, True)])
    o = q.served(t, 85.0, H, END)
    assert not o["real"] and o["at_1000"] is None and o["below_on_arrival"]
    t = tape(BEFORE + [(3, 80.0, 9e6, True), (5, 80.0, 1e4, True)])           # price already below: the same rule
    o = q.served(t, 85.0, H, END)
    assert o["real"] and o["below_on_arrival"] and o["at_10000"] == H + 5000


def test_served_after_the_fill_bar_is_no_real_fill():
    t = tape(BEFORE + [(900, 84.9, 5000, True), (1500, 84.9, 9e4, True)])
    o = q.served(t, 85.0, H, END)
    assert not o["real"] and o["later"]


def test_the_order_stands_on_the_grid():
    """Bid 85.04 on a grid of 0.1: the order stands at 85.0, trades at 85.0 are at our price."""
    t = tape(BEFORE + [(900, 85.0, 9e6, True), (901, 85.1, 9e6, True)])
    assert q.tick(t.price.to_numpy()) == pytest.approx(0.1)
    assert q.order_price(85.04, 0.1) == pytest.approx(85.0) and q.order_price(85.0, 0.1) == pytest.approx(85.0)
    assert not q.served(t, 85.04, H, END)["real"]


def test_how_long_the_price_stayed_below():
    t = tape(BEFORE + [(900, 84.0, 5e4, True), (910, 84.5, 1e3, False), (930, 85.0, 1e3, False), (940, 84.0, 1e3, True)])
    assert q.served(t, 85.0, H, END)["stayed_below"] == 30


def test_sale_takes_what_hurried_sellers_got_until_ten_thousand():
    t = tape([(4, 50.0, 9e6, True), (5, 99.0, 9e6, False), (6, 90.0, 5000, True), (7, 80.0, 1e6, True)])
    want = 10_000 / (5000 / 90 + 5000 / 80)
    assert q.hurried(t, H + 5000, True) == pytest.approx(want)
    assert q.hurried(t, H + 5000, False) == 99.0


def test_sale_window_of_sixty_seconds_and_the_first_trade_after():
    t = tape([(10, 90.0, 100, True), (65, 10.0, 1e6, True)])                    # 60 seconds end at 65
    assert q.hurried(t, H + 5000, True) == 90.0
    assert q.hurried(tape([(70, 88.0, 5, True), (71, 10.0, 1e6, True)]), H + 5000, True) == 88.0
    assert np.isnan(q.hurried(tape([(70, 88.0, 5, False)]), H + 5000, True))


def test_a_standstill_is_seen_over_all_contracts_together():
    a, b = np.arange(H, H + 1_000_000, 1000), np.arange(H + 1_045_000, H + q.HOUR_MS, 1000)
    assert q.longest_pause(np.r_[a, b], H, H + q.HOUR_MS) == 46_000
    assert q.longest_pause(np.r_[a, b, H + 1_020_000], H, H + q.HOUR_MS) < q.PAUSE
    assert q.longest_pause(a, H, H + q.HOUR_MS) > 2_000_000                       # until the end of the hour


def test_a_file_with_a_missing_piece_does_not_agree_with_the_bars():
    s = np.arange(0, 3600, 10)
    t = tape([(x, 100.0 - (x == 600), 1000.0, True) for x in s])
    low, quote = np.full(12, 100.0), np.full(12, 30_000.0)
    low[2] = 99.0
    assert l.bars_agree(t, 12_000, low, quote)
    assert not l.bars_agree(t[(t.time < H + 1_500_000) | (t.time >= H + 1_560_000)], 12_000, low, quote)      # a minute gone
    assert not l.bars_agree(t[t.time < H + 3_300_000], 12_000, low, quote)                                      # a bar gone
    assert not l.bars_agree(t[t.price == 100], 12_000, low, quote)                                              # the low gone
    quote[11] = 0
    assert not l.bars_agree(t, 12_000, low, quote)


def test_the_cut_keeps_only_its_pieces():
    t = tape([(x, 1.0, 1.0, True) for x in range(100)])
    assert len(l.cut(t, [(H + 10_000, H + 20_000), (H + 15_000, H + 30_000)])) == 20


def _lb(n: int, k: int) -> float:
    from math import comb, log
    return log(comb(n, k))


def test_lone_falls_feel_the_served_share():
    """30 events of a single fill, 20 of +8%, 10 of -20%: winners served three times in ten must turn the figure."""
    f = pd.DataFrame({"event": range(30), "gross": [0.08] * 20 + [-0.2] * 10, "cost": 0.0})
    f["net"] = f.gross
    got = q.redone(f, [np.arange(30)] * 2000, 0.3, 1, 0.0)
    assert got["event"] == pytest.approx((6 * 0.08 - 10 * 0.2) / 16, abs=0.002) and got["weighted"] == pytest.approx((20 * 0.08 - 2) / 30)


def fills_of_a_look(n_events: int = 20) -> tuple[pd.DataFrame, list]:
    """In every event nine fills of +8% and one of -20% before cost; every lot holds them all."""
    f = pd.DataFrame({"event": np.repeat(np.arange(n_events), 10), "gross": np.tile([0.08] * 9 + [-0.20], n_events)})
    f["cost"] = 0.0015
    f["net"] = f.gross - f.cost
    return f, [np.arange(len(f))] * 5


def test_the_look_redone():
    f, p = fills_of_a_look()
    assert q.redone(f, p, 1, 1, 0.0)["event"] == pytest.approx(f.net.mean())
    half = q.redone(f, p * 400, 0.5, 1, 0.0)
    assert half["weighted"] == pytest.approx((4.5 * 0.0785 - 0.2015) / 5.5) == pytest.approx(half["fill"])
    assert half["event"] == pytest.approx(sum(np.exp(_lb(9, k)) / 2**9 * (k * 0.0785 - 0.2015) / (k + 1) for k in range(10)), abs=0.002)
    assert half["dollars"] == pytest.approx(1000 * 20 * (4.5 * 0.0785 - 0.2015))
    assert q.redone(f, p, 1, 1, -0.02)["event"] == pytest.approx((0.9 * 1.08 + 0.1 * 0.8) * 0.98 - 1 - 0.0015)
    assert q.redone(f, p, 1, 1, +0.02)["event"] == pytest.approx(f.net.mean())      # a better sale is not credited
    assert q.redone(f, p, 0, 1, 0.0)["event"] == pytest.approx(-0.2015)


def drawn(win: float, lose: float, hours: int = 20) -> pd.DataFrame:
    """Ten crowd fills an hour, eight winners and two losers, served by these shares in every hour."""
    rows = []
    for h in range(hours):
        for i in range(10):
            w = i < 8
            rows.append({"group": "crowd", "hour": h * 300, "net": 0.08 if w else -0.1, "real": (i < round(8 * win)) if w else (i - 8 < round(2 * lose)), "sale_gap": 0.0, "sale_agrees": True})
    return pd.DataFrame(rows)


@pytest.mark.parametrize(("win", "lose", "want"), [
    (1, 1, {"a": True, "b": True, "c": True}),
    (0.25, 1, {"a": False, "b": False, "c": False}),       # only the losers and few winners
    (0.5, 1, {"a": True, "b": True, "c": True}),
    (0.5, 0, {"a": False, "b": True, "c": True}),
])
def test_the_three_lines(win, lose, want):
    look = {1: fills_of_a_look(), 2: fills_of_a_look()}
    assert q.lines(drawn(win, lose), look)[1] == want


def test_a_bad_sale_kills_by_line_c_alone():
    d = drawn(1, 1).assign(sale_gap=-0.06)
    assert q.lines(d, {1: fills_of_a_look(), 2: fills_of_a_look()})[1] == {"a": True, "b": True, "c": False}


def test_a_sale_whose_bar_differs_is_left_out_of_the_gap():
    d = drawn(1, 1)
    d.loc[:9, ["sale_gap", "sale_agrees"]] = [-0.5, False]
    assert q.lines(d, {1: fills_of_a_look()})[0]["gap"] == 0


def test_price_on_arrival_and_early_service():
    t = tape(BEFORE + [(3, 60.0, 1e3, True), (20, 60.0, 1e5, True), (1000, 60.0, 1e3, True)])
    o = q.served(t, 85.0, H, END)
    assert o["arrival"] == pytest.approx(60 / 85 - 1) and o["minute"] and o["early"] and o["real"]


def test_whole_way_on_made_up_trades():
    """Two hours of two contracts: one served and sold at the opening price, one only touched."""
    rows, tapes = [], {}
    for k, hour in enumerate((12_000, 24_000)):
        for sym, price in (("A", 84.0), ("B", 85.0)):
            h, due = l.ms(hour), l.ms(hour + 3 + 1 + 48)
            t = [(h - 1000 * s, 100.0 + s % 20 / 100, 1e4, True) for s in range(600, 0, -10)] + [(h + 1000 * s, 100.0 if s < 900 else price, 1e4, s % 20 == 0) for s in range(0, 3900, 5)]
            t += [(due + 1000 * s, 93.0, 1e4, True) for s in range(-60, 900, 5)]
            x = pd.DataFrame(t, columns=["time", "price", "usd", "buyer_is_maker"]).astype({"time": np.int64})
            tapes.setdefault(sym, []).append(x.assign(quantity=x.usd / x.price, id=range(len(x))))
            rows.append({"group": "crowd", "half": 1 + k, "symbol": sym, "hour": hour, "bar": hour + 3, "due": hour + 52, "bid": 85.0, "gross": 93 / 85 - 1, "net": 93 / 85 - 1.0015, "next_open": price, "ended": False, "hour_agrees": True, "sale_agrees": True})
    tapes = {k: pd.concat(v, ignore_index=True) for k, v in tapes.items()}
    d = q.measure(pd.DataFrame(rows), lambda s, a, b: tapes[s][(tapes[s].time >= a) & (tapes[s].time < b)].reset_index(drop=True))
    assert list(d.real) == [True, False, True, False]
    assert d.sale_gap.abs().max() < 1e-9 and d.buy.abs().max() < 1e-9 and (d.pause <= 5000).all()
    said: list[str] = []
    out = q.report(d, {1: fills_of_a_look(), 2: fills_of_a_look()}, said.append)
    assert out["lines"]["a"] and "50%" in said[1] and len(said) > 8


def test_it_runs_once_and_wants_a_commit(monkeypatch, tmp_path):
    monkeypatch.setattr(q.r, "OUT", tmp_path)
    monkeypatch.setattr(q.r, "NOTES", tmp_path)
    monkeypatch.setattr(sys, "argv", ["x", "run", "HEAD"])
    with pytest.raises(SystemExit, match="number"):
        q.main()
    (tmp_path / "trades.json").write_text("{}")
    with pytest.raises(SystemExit, match="runs once"):
        q.main()
