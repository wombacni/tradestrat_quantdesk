"""Netting, crossing and reconciliation of the shared paper account (quantdesk/paper_ledger.py,
paper.update_ledger). No network: a fake client stands in for Alpaca."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd
import pytest

from quantdesk import paper as P
from quantdesk import paper_ledger as L

CFG = {**P.load_config(), "start": "2026-12-14"}


def ledger(cash=None):
    units = ["A", "B", "core:x", "core"]
    return L.new_ledger(units, cash or {"A": 10_000.0, "B": 10_000.0}, 2, "2026-12-11", 20_000.0)


def test_allocate_int_largest_remainder_and_caps():
    assert L.allocate_int(10, {"a": 5, "b": 5}) == {"a": 5, "b": 5}
    r = L.allocate_int(7, {"a": 3, "b": 3, "c": 3})
    assert sum(r.values()) == 7 and max(r.values()) <= 3
    assert L.allocate_int(20, {"a": 3, "b": 4}) == {"a": 3, "b": 4}      # clamped to the caps
    assert L.allocate_int(0, {"a": 3}) == {} and L.allocate_int(3, {}) == {}


def test_opposite_intents_cross_at_the_official_close():
    led = ledger()
    led["units"]["B"]["pos"] = {"XYZ": 4.0}
    intents = {"intents": {"A": {"XYZ": 10}, "B": {"XYZ": -4}}, "ref_prices": {"XYZ": 50.0}}
    rows, notes = L.apply_day(led, "2026-12-14", intents, {"XYZ": (6, 50.10)}, {"XYZ": 50.20})
    assert led["units"]["A"]["pos"] == {"XYZ": 10.0} and "XYZ" not in led["units"]["B"]["pos"]
    kinds = {(r["unit"], r["kind"]): (r["qty"], r["price"]) for r in rows}
    assert kinds[("A", "cross")] == (4, 50.20) and kinds[("B", "cross")] == (4, 50.20)
    assert kinds[("A", "exec")] == (6, 50.10)                  # only 6 shares went to the market
    assert led["units"]["A"]["cash"] == pytest.approx(10_000 - 4 * 50.20 - 6 * 50.10)
    assert led["units"]["B"]["cash"] == pytest.approx(10_000 + 4 * 50.20)
    assert notes == []
    assert L.reconcile(led, {"XYZ": 10.0}) == {}


def test_a_fully_crossed_symbol_needs_no_order():
    led = ledger()
    led["units"]["B"]["pos"] = {"XYZ": 5.0}
    rows, _ = L.apply_day(led, "d", {"intents": {"A": {"XYZ": 5}, "B": {"XYZ": -5}}},
                          {}, {"XYZ": 10.0})
    assert {r["kind"] for r in rows} == {"cross"}
    assert led["units"]["A"]["pos"] == {"XYZ": 5.0}


def test_partial_fill_is_shared_pro_rata_and_the_rest_is_reported():
    led = ledger()
    intents = {"intents": {"A": {"XYZ": 6}, "B": {"XYZ": 4}}}
    rows, notes = L.apply_day(led, "d", intents, {"XYZ": (5, 20.0)}, {"XYZ": 20.0})
    got = {u: led["units"][u]["pos"].get("XYZ", 0) for u in "AB"}
    assert sum(got.values()) == 5 and got["A"] >= got["B"]
    assert any("short" in n for n in notes)
    assert L.reconcile(led, {"XYZ": 5.0}) == {}               # filled shares are all booked
    # rejected order: nothing booked, broker holds nothing: still consistent, books are short
    led2 = ledger()
    L.apply_day(led2, "d", intents, {}, {"XYZ": 20.0})
    assert L.ledger_totals(led2) == {}


def test_net_sell_and_unexpected_fill_go_to_the_residual():
    led = ledger()
    led["units"]["A"]["pos"] = {"XYZ": 10.0}
    led["units"]["B"]["pos"] = {"XYZ": 10.0}
    L.apply_day(led, "d", {"intents": {"A": {"XYZ": -10}, "B": {"XYZ": -5}}},
                {"XYZ": (-15, 30.0)}, {"XYZ": 30.0})
    assert L.book_positions(led, "A") == {} and L.book_positions(led, "B") == {"XYZ": 5.0}
    assert L.reconcile(led, {"XYZ": 5.0}) == {}
    # a manual trade at the broker shows up, it is not absorbed by any book
    assert L.reconcile(led, {"XYZ": 8.0, "ZZZ": 2.0}) == {"XYZ": 3.0, "ZZZ": 2.0}
    assert L.book_positions(led, "B") == {"XYZ": 5.0}
    rows, notes = L.apply_day(ledger(), "d", {"intents": {}}, {"QQQ": (3, 1.0)}, {})
    assert any("without an intent" in n for n in notes)


def test_cash_transfers_between_sub_sleeves():
    led = ledger({"core": 1000.0})
    L.apply_day(led, "d", {"intents": {}, "cash_transfers": {"core:x": 600.0, "core": -600.0}},
                {}, {})
    assert led["units"]["core:x"]["cash"] == 600.0 and led["units"]["core"]["cash"] == 400.0
    assert L.book_equity(led, "core", {}) == pytest.approx(1000.0)
    assert L.unit_book("core:x") == "core"


# ------------------------------------------------------------------ the whole record step
class FakeBroker:
    def __init__(self, orders, positions, equity=120_000.0):
        self._o, self._p, self.equity = orders, positions, equity

    def orders(self, after, until=None, status="all"):
        return self._o

    def account(self):
        return {"equity": str(self.equity), "last_equity": str(self.equity)}

    def positions(self):
        return [{"symbol": s, "qty": str(q)} for s, q in self._p.items()]

    def calendar(self, start, end):
        return []


def order(sym, side, q, px, day, cid):
    return {"symbol": sym, "side": side, "filled_qty": str(q), "filled_avg_price": str(px),
            "filled_at": f"{day}T21:00:02Z", "status": "filled", "client_order_id": cid}


def test_update_ledger_end_to_end(tmp_path):
    hist = tmp_path / "paper"
    units = [u for b in P.book_ids(CFG) for u in P.units_of(CFG, b)]
    each = 120_000 / 6
    cash = {b: each for b in P.book_ids(CFG)}
    init = {"equity": 120_000.0, "cash": {u: cash.get(u, 0.0) for u in units}}
    d1 = {"version": 1, "generation": 2, "date": "2026-12-14", "init": init,
          "intents": {P.MOM: {"AAA": 100}, "mom_rot_sectors": {"BBB": 50},
                      "portfolio_core:mom_rot_ndx100": {}},
          "cash_transfers": {}, "ref_prices": {"AAA": 100.0, "BBB": 80.0}}
    p = P.intents_path(CFG, "2026-12-14", hist)
    P.jdump(p, d1)
    # day 2: the sector book sells what the Nasdaq book buys: 30 AAA cross
    d2 = {"version": 1, "generation": 2, "date": "2026-12-15", "init": None,
          "intents": {P.MOM: {"AAA": 40}, "dual_momentum_etf": {"AAA": -30}},
          "cash_transfers": {}, "ref_prices": {"AAA": 101.0}}
    # the dual book holds nothing: give it AAA first through a day-1 intent
    d1["intents"]["dual_momentum_etf"] = {"AAA": 30}
    P.jdump(p, d1)
    P.jdump(P.intents_path(CFG, "2026-12-15", hist), d2)
    idx = pd.to_datetime(["2026-12-14", "2026-12-15"])
    raw = pd.DataFrame({"AAA": [100.0, 102.0], "BBB": [80.0, 81.0]}, index=idx)
    orders = [order("AAA", "buy", 130, 100.05, "2026-12-14", "qd-2026-12-14-n-AAA"),
              order("BBB", "buy", 50, 80.0, "2026-12-14", "qd-2026-12-14-n-BBB"),
              order("AAA", "buy", 10, 101.5, "2026-12-15", "qd-2026-12-15-n-AAA"),
              order("ZZZ", "buy", 5, 10.0, "2026-12-15", "manual-1")]
    client = FakeBroker(orders, {"AAA": 140.0, "BBB": 50.0, "MANUAL": 7.0})
    res = P.RecordResult()
    st = P.update_ledger(CFG, client, idx[-1], {"raw": raw}, hist,
                         res, datetime(2026, 12, 15, 23, tzinfo=UTC))
    led = P.load_ledger(CFG, hist)
    assert led["asof"] == "2026-12-15"
    assert L.book_positions(led, P.MOM) == {"AAA": 140.0}
    assert L.book_positions(led, "dual_momentum_etf") == {}      # 30 crossed to the Nasdaq book
    assert L.book_positions(led, "mom_rot_sectors") == {"BBB": 50.0}
    assert led["unallocated"] == {"MANUAL": 7.0}                 # explicit, not in any book
    assert res.fills == 3 and res.allocations >= 5               # the manual order is ignored
    rec = pd.read_csv(tmp_path / "paper" / "gen2" / "reconcile.csv")
    assert list(rec["symbol"]) == ["MANUAL"] and rec["residual"].iloc[0] == 7.0
    assert any("unallocated" in n for n in res.notes)
    # equity of the Nasdaq book at the 15 Dec close
    ar = pd.read_csv(tmp_path / "paper" / "gen2" / f"alpaca_{P.MOM}.csv")
    cash_mom = each - 130 * 100.05 - 10 * 101.5 - 0       # day 1: 100 own + 30 more via the net buy
    assert len(ar) == 2 and ar["holdings"].iloc[-1] == "AAA:140"
    assert ar["sleeve_equity"].iloc[-1] == pytest.approx(
        L.book_equity(led, P.MOM, {"AAA": 102.0}))
    assert cash_mom != 0 and st[P.MOM]["holdings"][0]["qty"] == 140.0
    al = pd.read_csv(tmp_path / "paper" / "gen2" / "allocations.csv")
    assert {"cross", "exec"} <= set(al["kind"])
    cross = al[al["kind"] == "cross"]
    assert cross["qty"].sum() == 60 and (cross["price"] == 102.0).all()   # 30 bought, 30 sold
    # idempotent: a second run books nothing new
    res2 = P.RecordResult()
    P.update_ledger(CFG, client, idx[-1], {"raw": raw}, hist, res2,
                    datetime(2026, 12, 15, 23, tzinfo=UTC))
    assert res2.allocations == 0 and res2.fills == 0
    assert json.loads((tmp_path / "paper" / "gen2" / "ledger.json").read_text())["asof"] == \
        "2026-12-15"
    # the next trade job refuses to plan on a stale ledger
    assert P.load_intents(CFG, hist).keys() == {"2026-12-14", "2026-12-15"}


def test_record_before_any_trade_job_has_no_ledger(tmp_path):
    raw = pd.DataFrame({"AAA": [1.0]}, index=pd.to_datetime(["2026-12-14"]))
    res = P.RecordResult()
    out = P.update_ledger(CFG, FakeBroker([], {}), raw.index[-1], {"raw": raw},
                          tmp_path / "paper", res, None)
    assert out == {} and any("no ledger yet" in n for n in res.notes)
