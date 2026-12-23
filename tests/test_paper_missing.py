"""Shares that were ordered and not filled (22 Dec 2026: 5 of 449) are kept in the ledger and sent
again by the next trade job; a new decision replaces them. No network."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd
import pytest
from test_paper import CFG, OPEN_CLOCK, FakeAlpaca, args, paper_env  # noqa: F401

from quantdesk import paper as P
from quantdesk import paper_books as PB
from quantdesk import paper_ledger as L
from quantdesk import refdata

DAY2 = {"is_open": True, "timestamp": "2026-12-15T15:38:00-05:00",
        "next_close": "2026-12-15T16:00:00-05:00", "next_open": "2026-12-16T09:30:00-05:00"}


class Day2(FakeAlpaca):
    def calendar(self, start, end):
        return [{"date": d} for d in ("2026-12-14", "2026-12-15", "2026-12-16")]


def book(day, orders, filled, now, hist):
    """The close job on ``day``: ``filled`` = {symbol: shares}; everything else expired."""
    out = []
    for o in orders:
        q = filled.get(o.symbol, 0)
        out.append({"symbol": o.symbol, "side": o.side, "qty": str(o.qty), "filled_qty": str(q),
                    "filled_avg_price": str(o.ref_price) if q else None,
                    "filled_at": f"{day}T20:39:00Z" if q else None, "time_in_force": "day",
                    "status": "filled" if q == o.qty else "expired",
                    "client_order_id": o.client_order_id})
    raw = pd.DataFrame({o.symbol: [o.ref_price] for o in orders}, index=[pd.Timestamp(day)])
    pos: dict = {}
    led = P.load_ledger(CFG, hist)
    if led:
        pos = L.ledger_totals(led)
    for o in orders:
        pos[o.symbol] = pos.get(o.symbol, 0) + filled.get(o.symbol, 0) * (
            1 if o.side == "buy" else -1)
    c = FakeAlpaca(None, orders=out, positions=[{"symbol": s, "qty": str(q)}
                                                for s, q in pos.items() if q])
    res = P.RecordResult()
    P.update_ledger(CFG, c, pd.Timestamp(day), {"raw": raw}, hist, res, now)
    return res, c.positions()


def first_day(tmp_path, share):
    """Trade day 1, then fill ``share(order)`` shares of every order."""
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    P.cmd_trade(CFG, args(execute=True), client=c, out=lambda *_: None)
    got = {o.symbol: share(o) for o in c.submitted}
    res, pos = book("2026-12-14", c.submitted, got, datetime(2026, 12, 14, 22, tzinfo=UTC),
                    tmp_path / "paper")
    return c.submitted, got, res, pos


@pytest.mark.parametrize("part", [0, 1])
def test_missing_shares_are_sent_again_and_complete_the_books(paper_env, tmp_path, part):  # noqa: F811
    hist = tmp_path / "paper"
    sent, got, res, pos = first_day(tmp_path, lambda o: min(part, o.qty))
    led = P.load_ledger(CFG, hist)
    plan = P.load_intents(CFG, hist)["2026-12-14"]
    want = {u: d for u, d in plan["intents"].items() if d}
    assert {u: L.intended_positions(led["units"][u]) for u in want} == want
    miss = sum(o.qty - got[o.symbol] for o in sent)
    assert P.open_view(CFG, led)["shares"] == miss > 0
    assert any("sent again" in n for n in res.notes)
    o = pd.read_csv(hist / "gen2" / "orders.csv")
    assert set(o["status"]) <= {"expired", "filled"} and "expired" in set(o["status"])

    # next session, no rebalance: exactly the missing shares, also for books that own a few already
    c2 = Day2(DAY2, read_only=False, positions=pos)
    log: list = []
    assert P.cmd_trade(CFG, args(execute=True), client=c2, out=log.append) == 0
    etf = set(CFG["books"][P.ETF]["universe"])               # the reversal decides every day
    again = {x.symbol: x.qty for x in c2.submitted if x.symbol not in etf}
    exp = {x.symbol: x.qty - got[x.symbol] for x in sent if x.symbol not in etf}
    assert again == {s: q for s, q in exp.items() if q}
    assert "initial build" not in "\n".join(log)
    assert len(c2.submitted) == len({x.symbol for x in c2.submitted})

    # all filled now: every book holds what it decided on day 1 and nothing is open
    book("2026-12-15", c2.submitted, {x.symbol: x.qty for x in c2.submitted},
         datetime(2026, 12, 15, 22, tzinfo=UTC), hist)
    led = P.load_ledger(CFG, hist)
    assert P.open_view(CFG, led) is None and led["unallocated"] == {}
    for u, d in want.items():
        assert {s: int(q) for s, q in led["units"][u]["pos"].items() if s not in etf} == \
            {s: q for s, q in d.items() if s not in etf}
    assert all(st["cash"] >= -1e-6 for st in led["units"].values())


def test_a_full_fill_leaves_nothing_open_and_nothing_to_send(paper_env, tmp_path):  # noqa: F811
    _, _, _, pos = first_day(tmp_path, lambda o: o.qty)
    assert P.open_view(CFG, P.load_ledger(CFG, tmp_path / "paper")) is None
    c2 = Day2(DAY2, read_only=False, positions=pos)
    P.cmd_trade(CFG, args(execute=True), client=c2, out=lambda *_: None)
    assert c2.submitted == []


def test_a_rerun_does_not_repeat_the_missing_shares_twice(paper_env, tmp_path):  # noqa: F811
    _, _, _, pos = first_day(tmp_path, lambda o: 0)
    c2 = Day2(DAY2, read_only=False, positions=pos)
    P.cmd_trade(CFG, args(execute=True), client=c2, out=lambda *_: None)
    c3 = Day2(DAY2, read_only=False, positions=pos, orders=[
        {"symbol": o.symbol, "client_order_id": o.client_order_id, "status": "filled"}
        for o in c2.submitted])
    before = P.load_intents(CFG)["2026-12-15"]["intents"]
    P.cmd_trade(CFG, args(execute=True), client=c3, out=lambda *_: None)
    assert c2.submitted and c3.submitted == []
    assert P.load_intents(CFG)["2026-12-15"]["intents"] == before


def test_a_month_end_decision_replaces_what_was_open(paper_env, tmp_path):  # noqa: F811
    _, _, _, pos = first_day(tmp_path, lambda o: 0)
    hist = tmp_path / "paper"
    led = P.load_ledger(CFG, hist)
    led["units"][P.MOM]["open"] = {"GONE": 7}
    P.save_ledger(CFG, led, hist)

    class MonthEnd(Day2):
        def calendar(self, start, end):
            return [{"date": d} for d in ("2026-12-14", "2026-12-15")]

    c = MonthEnd(DAY2, read_only=False, positions=pos)
    P.cmd_trade(CFG, args(execute=True), client=c, out=lambda *_: None)
    doc = P.load_intents(CFG)["2026-12-15"]
    assert P.MOM in doc["decided"] and "GONE" not in doc["intents"][P.MOM]
    assert "GONE" not in {o.symbol for o in c.submitted}


def test_retry_limits():
    st = {"cash": 1000.0, "pos": {"OLD": 5.0}, "open": {"OLD": -8, "NEW": 30, "NOPX": 4}}
    o, notes = P.retry_orders("A", st, {"OLD": 100.0, "NEW": 60.0}, set(), {}, "d")
    assert [(x.side, x.symbol, x.qty) for x in o] == [("sell", "OLD", 5), ("buy", "NEW", 25)]
    assert any("NOPX" in n for n in notes) and any("fit the cash" in n for n in notes)
    assert P.retry_orders("A", st, {"OLD": 100.0, "NEW": 60.0}, {"OLD", "NEW"}, {}, "d")[0] == []


def test_open_shares_without_a_price_stay_open_and_decisions_clear():
    led = L.new_ledger(["A", "B"], {"A": 1e4, "B": 1e4}, 2, "2026-12-11", 2e4)
    led["units"]["A"]["open"] = {"X": 5, "NOPX": 4}
    led["units"]["B"]["open"] = {"Y": 3}
    doc = {"decided": ["B"], "intents": {"A": {"X": 5}}}
    L.apply_day(led, "2026-12-14", doc, {"X": (2, 10.0)}, {"X": 10.0})
    assert led["units"]["A"]["open"] == {"X": 3, "NOPX": 4} and led["units"]["B"]["open"] == {}


def test_ledger_written_before_the_change_gets_its_missing_shares(paper_env, tmp_path):  # noqa: F811
    first_day(tmp_path, lambda o: min(1, o.qty))
    p = tmp_path / "paper" / "gen2" / "ledger.json"
    now = json.loads(p.read_text())
    old = json.loads(p.read_text())
    for st in old["units"].values():
        del st["open"]
    p.write_text(json.dumps(old))
    assert P.load_ledger(CFG, tmp_path / "paper")["units"] == now["units"]


def test_reversal_exit_that_was_not_filled_is_sent_again(paper_env, tmp_path):  # noqa: F811
    """An unfilled exit is an exit: at a middling IBS a held fund would otherwise be kept."""
    st = {"cash": 0.0, "pos": {"SPY": 5.0}, "open": {"SPY": -5}, "ever_traded": True}
    held = L.intended_positions(st)
    assert held == {}
    assert P.etf_targets({"SPY": 0.4}, set(held), CFG["books"][P.ETF])["SPY"]["weight"] == 0
    st = {"cash": 0.0, "pos": {}, "open": {"SPY": 5}, "ever_traded": False}
    assert P.etf_targets({"SPY": 0.4}, set(L.intended_positions(st)),
                         CFG["books"][P.ETF])["SPY"]["weight"] > 0


def test_orders_are_normal_market_orders():
    class Http:
        sent = None

        def request(self, method, url, **kw):
            Http.sent = kw["json"]

            class R:
                status_code = 200

                def json(self):
                    return {"status": "accepted"}
            return R()

    c = P.Alpaca("k", "s", CFG, read_only=False, http=Http())
    c.submit(P.Order("net", "AGG", "buy", 174, 95.3, "qd-x"))
    assert Http.sent["type"] == "market" and Http.sent["time_in_force"] == "day"
    with pytest.raises(ValueError):
        P.Alpaca("k", "s", {**CFG, "alpaca": {**CFG["alpaca"], "order_time_in_force": "gtc"}})


def test_site_data_says_that_shares_are_missing(paper_env, tmp_path):  # noqa: F811
    sent, _, _, _ = first_day(tmp_path, lambda o: 0)
    d = P.build_paper(CFG, hist=tmp_path / "paper", bench={})
    assert d["account"]["open"]["shares"] == sum(o.qty for o in sent)
    assert d["notes"][0].startswith("Orders not filled:")


def test_site_data_separates_what_is_held_from_what_is_targeted(paper_env, tmp_path):  # noqa: F811
    sent, got, _, _ = first_day(tmp_path, lambda o: min(1, o.qty))
    d = P.build_paper(CFG, hist=tmp_path / "paper", bench={})
    held = d["account"]["held"]
    assert {r["symbol"]: r["qty"] for r in held["rows"]} == {s: q for s, q in got.items() if q}
    assert held["asof"] == "2026-12-14"
    assert held["cash"] + held["invested"] == pytest.approx(held["equity"])
    assert held["equity"] == pytest.approx(d["account"]["equity"])
    assert held["invested"] == pytest.approx(sum(r["value"] for r in held["rows"]))
    assert all(h["weight"] is not None for b in d["books"] if b["alpaca"]
               for h in b["alpaca"]["holdings"])


def test_a_holding_without_a_recorded_weight_gets_it_from_the_ledger():
    led = {"asof": "2026-12-22", "px": {"MRNA": 250.0},
           "units": {"a": {"cash": 9500.0, "pos": {"MRNA": 2.0}}}}
    st = {"holdings": [{"symbol": "MRNA", "qty": 2.0, "weight": float("nan")}]}
    assert P.holding_weights(led, "a", st, "2026-12-22")[0]["weight"] == pytest.approx(0.05)
    assert P.holding_weights(led, "a", st, "2026-12-21") == st["holdings"]


def test_sp500_members_without_the_github_listing():
    """The listing is rate limited on shared runners; the file's current name must be known."""
    text = 'date,tickers\n2026-12-01,"' + ",".join(f"T{i:03d}" for i in range(450)) + '"\n'

    def get(url):
        if "api.github" in url:
            raise RuntimeError("403 rate limit exceeded")
        if url.endswith("/S%26P%20500%20Historical%20Components.csv"):
            return text
        raise RuntimeError("404")

    assert refdata.pick_membership_file(
        ["S&P 500 Current Components.csv", "S&P 500 Historical Components.csv",
         "S&P 500 Ticker Intervals.csv"]) == "S&P 500 Historical Components.csv"
    cur, src = PB.fetch_sp500_members(get=get, today=pd.Timestamp("2026-12-22"))
    assert len(cur) == 450 and src == "membership file"
