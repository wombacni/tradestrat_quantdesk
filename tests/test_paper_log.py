"""The execution log (quantdesk/paper_log.py): the eight fields of finding 8. Each is checked as
present and right, and as ``null`` with a reason when the broker or the data do not say. No
network."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd
import pytest
from test_paper import CFG, OPEN_CLOCK, FakeAlpaca, args, paper_env  # noqa: F401

from quantdesk import paper as P
from quantdesk import paper_log as PL

D1, D2 = "2026-12-14", "2026-12-15"
NOW1 = datetime(2026, 12, 14, 22, tzinfo=UTC)
NOW2 = datetime(2026, 12, 15, 22, tzinfo=UTC)


class Quoted(FakeAlpaca):
    """The snapshot also carries the latest quote, as Alpaca's does."""

    def snapshots(self, symbols, feed):
        out = super().snapshots(symbols, feed)
        for v in out.values():
            px = v["latestTrade"]["p"]
            v["latestQuote"] = {"bp": px - 0.01, "ap": px + 0.01, "t": "2026-12-14T20:38:00Z"}
        return out


def trade(client_cls=Quoted, clock=OPEN_CLOCK, **kw):
    c = client_cls(clock, read_only=False, **kw)
    log: list[str] = []
    P.cmd_trade(CFG, args(execute=True), client=c, out=log.append)
    return c


def logs(tmp_path, day=D1):
    return PL.trade_logs(tmp_path / "paper" / "gen2", day)


# ------------------------------------------------------------------ fields written by the trade job
def test_quotes_targets_and_submit_times(paper_env, tmp_path):  # noqa: F811
    c = trade()
    (doc,) = logs(tmp_path)
    assert doc["outcome"] == "completed" and doc["in_window"] and doc["reason"] is None
    # 2: bid, ask and quote time of every symbol traded
    for o in c.submitted:
        q = doc["quotes"][o.symbol]
        assert q["ask"] - q["bid"] == pytest.approx(0.02) and q["feed"] == "iex"
        assert q["quote_time"] == "2026-12-14T20:38:00Z" and "reason" not in q
    # 5: target against whole-share weight
    assert doc["targets"]
    for t in doc["targets"]:
        assert t["whole_shares"] == int(t["target_shares"])
        assert 0 <= t["target_weight"] - t["whole_weight"] < t["target_weight"] + 1e-12
    t = next(x for x in doc["targets"] if x["symbol"] == "DIA" and x["unit"] == P.ETF)
    eq = 100_000 * CFG["books"][P.ETF]["sleeve"]
    assert t["whole_weight"] == pytest.approx(t["whole_shares"] * t["price"] / eq)
    # 3 (trade side): submit and accept times
    assert {o["client_order_id"] for o in doc["orders"]} == {o.client_order_id
                                                             for o in c.submitted}
    assert all(o["sent_at"] <= o["accepted_at"] and o["reject_reason"] is None
               and o["response_status"] == "accepted" for o in doc["orders"])


def test_no_quote_is_null_with_a_reason(paper_env, tmp_path):  # noqa: F811
    c = trade(FakeAlpaca)
    q = logs(tmp_path)[0]["quotes"][c.submitted[0].symbol]
    assert q["bid"] is None and q["ask"] is None and "quote" in q["reason"]
    assert PL.quote_row({"bp": 0, "ap": 10.0}, "iex")["bid"] is None


class Rejecting(Quoted):
    def submit(self, o):
        raise RuntimeError('alpaca POST orders -> 403: {"buying_power":"1234.56","code":40310000,'
                           '"message":"insufficient buying power of $1234.56"}')


def test_reject_reason_without_amounts(paper_env, tmp_path):  # noqa: F811
    trade(Rejecting)
    o = logs(tmp_path)[0]["orders"][0]
    assert o["accepted_at"] is None
    assert o["reject_reason"] == "HTTP 403, code 40310000, insufficient buying power of #"
    assert "1234" not in json.dumps(logs(tmp_path))


def test_a_skipped_run_says_why_and_dry_runs_write_nothing(paper_env, tmp_path):  # noqa: F811
    trade(clock={**OPEN_CLOCK, "timestamp": "2026-12-14T14:38:00-05:00"})
    (doc,) = logs(tmp_path)
    assert doc["outcome"] == "skipped" and not doc["in_window"]
    assert "outside window" in doc["reason"] and doc["orders"] == []
    P.cmd_trade(CFG, args(), client=Quoted(OPEN_CLOCK), out=lambda *_: None)
    assert len(logs(tmp_path)) == 1


def test_a_crashed_run_is_on_file(paper_env, tmp_path):  # noqa: F811
    class Down(Quoted):
        def account(self):
            raise RuntimeError("secret body")

    with pytest.raises(RuntimeError):
        trade(Down)
    (doc,) = logs(tmp_path)
    assert doc["outcome"] == "failed" and doc["reason"] == "the run stopped with RuntimeError"


def test_a_broken_log_does_not_stop_trading(paper_env, monkeypatch):  # noqa: F811
    def boom(*a, **k):
        raise OSError("disk")

    monkeypatch.setattr(PL.json, "dump", boom)
    assert trade().submitted


# ------------------------------------------------------------------ fields written by the close job
class Broker(Quoted):
    """Orders as the broker reports them after the close, plus the market data of the log."""

    def __init__(self, sent, status="filled", positions=(), dividends=()):
        orders = []
        for o in sent:
            done = o.qty if status == "filled" else o.qty // 2
            orders.append({
                "symbol": o.symbol, "side": o.side, "qty": str(o.qty), "filled_qty": str(done),
                "filled_avg_price": str(o.ref_price), "status": status,
                "client_order_id": o.client_order_id, "time_in_force": "day",
                "created_at": "2026-12-14T20:38:01Z", "submitted_at": "2026-12-14T20:38:02Z",
                "filled_at": "2026-12-14T20:39:00Z", "expired_at": "2026-12-14T21:00:00Z"})
        super().__init__(None, orders=orders, positions=list(positions))
        self._div = list(dividends)

    def bars(self, symbols, timeframe, start, end, feed):
        if timeframe == "1Day":
            return {s: [{"t": "2026-12-15T05:00:00Z", "o": 101.5}] for s in symbols}
        mk = lambda t, h, lo, c: {"t": t, "h": h, "l": lo, "c": c}  # noqa: E731
        return {s: [mk("2026-12-14T14:30:00Z", 103, 99, 100),
                    mk("2026-12-14T20:37:00Z", 102, 100, 101),
                    mk("2026-12-14T20:38:00Z", 999, 1, 500)]      # not complete at 15:38
                for s in symbols}

    def auctions(self, symbols, start, end, feed):
        return {s: [{"d": D1, "c": [{"c": "M", "p": 100.4, "s": 100, "t": "x", "x": "P"},
                                    {"c": "6", "p": 100.5, "s": 12000, "t": "y", "x": "P"}]}]
                for s in symbols}

    def cash_dividends(self, symbols, day):
        return self._div


def frames(symbols, days, rows=None):
    idx = pd.DatetimeIndex(days)
    close = pd.DataFrame(100.0, index=idx, columns=sorted(symbols))
    return {"close": close, "raw": close.copy(), "high": close, "low": close}


def close_job(tmp_path, client, symbols, days, now):
    """The ledger as the close job books it, then the log."""
    hist = tmp_path / "paper"
    f = frames(symbols, days)
    P.update_ledger(CFG, client, pd.Timestamp(days[-1]), f, hist, P.RecordResult(), now)
    PL.write_exec_logs(CFG, client, pd.Timestamp(days[-1]), f, hist, now)
    return f


def exec_log(tmp_path, day=D1):
    return json.loads((tmp_path / "paper" / "gen2" / "exec_log" / f"{day}.json").read_text())


def day_one(tmp_path, **kw):
    sent = trade().submitted
    syms = {o.symbol for o in sent} | set(P.reversal_universe(CFG))
    pos = [{"symbol": o.symbol, "qty": str(o.qty)} for o in sent]
    client = Broker(sent, positions=pos, **kw)
    close_job(tmp_path, client, syms, [D1], NOW1)
    return sent, syms, client


def test_tape_auction_orders_fees_and_window(paper_env, tmp_path):  # noqa: F811
    sent, _, _ = day_one(tmp_path)
    doc = exec_log(tmp_path)
    s = doc["symbols"][sent[0].symbol]
    # 1: consolidated tape at the decision time
    assert s["consolidated"] == {"high": 103, "low": 99, "last": 101, "feed": "sip",
                                 "at": "2026-12-14T15:38:00-05:00"}
    # 4: auction price and size; the next open is not known yet
    assert s["auction"] == {"price": 100.5, "size": 12000, "time": "y", "exchange": "P"}
    assert s["next_open"]["price"] is None and "not known yet" in s["next_open"]["reason"]
    # 3: times, quantities, reason
    o = next(x for x in doc["orders"] if x["client_order_id"] == sent[0].client_order_id)
    assert o["ordered_qty"] == o["filled_qty"] == sent[0].qty and o["expired_qty"] == 0
    assert o["submitted_at"] == "2026-12-14T20:38:02Z" and o["accepted_at"]
    assert o["final_at"] == "2026-12-14T20:39:00Z" and o["reject_reason"] is None
    # 6: modelled fees (dividends: nothing was held at the close before)
    assert doc["dividends"] == []
    f = next(x for x in doc["fees"] if x["unit"] == P.MOM)
    assert f["fee_bp"] == 5 and f["fee_usd"] > 0
    # 7
    assert doc["window"] == {"missed": False, "reason": None, "not_traded_reason": None}
    # 8: nothing was closed
    assert doc["backtest_trades"] == []


def test_expired_quantity_and_unknown_values(paper_env, tmp_path):  # noqa: F811
    sent = trade().submitted
    client = Broker(sent, status="expired")
    client.bars = client.auctions = None            # no market data at all
    close_job(tmp_path, client, {o.symbol for o in sent}, [D1], NOW1)
    doc = exec_log(tmp_path)
    o = next(x for x in doc["orders"] if x["symbol"] == sent[0].symbol)
    assert o["expired_qty"] == sent[0].qty - sent[0].qty // 2
    assert o["final_at"] == "2026-12-14T21:00:00Z"
    for part in ("consolidated", "auction"):
        v = doc["symbols"][sent[0].symbol][part]
        assert v.get("last", v.get("price")) is None and v["reason"].startswith("request failed")


def test_next_open_is_filled_later_and_values_are_never_overwritten(paper_env, tmp_path):  # noqa: F811
    sent, syms, client = day_one(tmp_path)
    sym = sent[0].symbol
    before = exec_log(tmp_path)
    client.auctions = lambda *a: {}                  # a later answer must not erase the price
    close_job(tmp_path, client, syms, [D1, D2], NOW2)
    after = exec_log(tmp_path)
    assert after["symbols"][sym]["next_open"] == {"price": 101.5, "date": D2}
    for key in ("orders", "window", "fees", "backtest_trades"):
        assert after[key] == before[key]
    assert after["symbols"][sym]["auction"] == before["symbols"][sym]["auction"]
    assert (tmp_path / "paper" / "gen2" / "exec_log" / f"{D2}.json").exists()


def test_dividends_on_the_shares_held(paper_env, tmp_path):  # noqa: F811
    sent, syms, client = day_one(tmp_path)
    sym = next(o.symbol for o in sent if o.sleeve == "net")
    client._div = [{"symbol": sym, "rate": 0.5, "ex_date": D2, "payable_date": "2026-12-30"}]
    close_job(tmp_path, client, syms, [D1, D2], NOW2)
    rows = exec_log(tmp_path, D2)["dividends"]
    assert rows and all(r["amount_usd"] == pytest.approx(r["qty"] * 0.5) for r in rows)
    gd = tmp_path / "paper" / "gen2"

    def boom(*a):
        raise RuntimeError("alpaca GET corporate-actions -> 403: no")

    client.cash_dividends = boom
    rows, why = PL._dividends(client, CFG, gd, D2)
    assert rows is None and why == "request failed (HTTP 403)"


def test_missed_window(paper_env, tmp_path):  # noqa: F811
    gd = tmp_path / "paper" / "gen2"
    assert PL._window(gd, D1, []) == {
        "missed": True, "reason": "no trade job run on file for this session",
        "not_traded_reason": None}
    trade(clock={**OPEN_CLOCK, "timestamp": "2026-12-14T15:58:00-05:00"})
    w = PL._window(gd, D1, logs(tmp_path))
    assert w["missed"] and "outside window" in w["reason"]
    trade()                                          # a second start made it in time
    assert PL._window(gd, D1, logs(tmp_path))["missed"] is False


def test_return_of_the_same_trade_in_the_backtest(tmp_path):
    gd = tmp_path / "gen2"
    rows = [dict.fromkeys(P.MODEL_COLS, 0) | {"date": d, "holdings": h}
            for d, h in (("2026-12-14", "SPY:0.2500"), (D2, "SPY:0.2500"), ("2026-12-16", ""))]
    P.append_rows(gd / f"model_{P.ETF}.csv", rows, P.MODEL_COLS, ["date"])
    close = pd.DataFrame({"SPY": [100.0, 101.0, 102.0]},
                         index=pd.DatetimeIndex([D1, D2, "2026-12-16"]))
    (t, other) = PL._backtest_trades(CFG, gd, "2026-12-16", close,
                                     {(P.ETF, "SPY"), (P.MOM, "XYZ")})
    bp = CFG["books"][P.ETF]["cost_bps"]["SPY"]
    assert (t["entry_date"], t["exit_date"]) == (D1, "2026-12-16")
    assert t["gross_ret"] == pytest.approx(0.02)
    assert t["net_ret"] == pytest.approx(0.02 - 2 * bp / 1e4)
    assert other["symbol"] == "XYZ" and other["net_ret"] is None and "did not close" in \
        other["reason"]
    (t,) = PL._backtest_trades(CFG, gd, "2026-12-16", close.iloc[1:], set())
    assert t["net_ret"] is None and "no close" in t["reason"]


def test_history_without_the_log_still_loads(paper_env, tmp_path):  # noqa: F811
    """The files of 22 and 23 Dec have no log beside them: every reader works, and the site data is
    the same with and without one."""
    sent, syms, client = day_one(tmp_path)
    hist = tmp_path / "paper"
    with_log = P.build_paper(CFG, hist=hist, bench={}, now=NOW1)
    full = P.full_records(CFG, hist)
    for folder in ("trade_log", "exec_log"):
        for p in (hist / "gen2" / folder).glob("*.json"):
            p.unlink()
    assert P.build_paper(CFG, hist=hist, bench={}, now=NOW1) == with_log
    assert P.full_records(CFG, hist) == full
    assert P.load_intents(CFG, hist) and P.load_signals(CFG, hist) and P.load_ledger(CFG, hist)
    # the next close job starts the log at its own day and leaves older records alone
    old = {p: p.read_bytes() for p in (hist / "gen2" / "intents").glob("*.json")}
    close_job(tmp_path, client, syms, [D1, D2], NOW2)
    assert [p.stem for p in (hist / "gen2" / "exec_log").glob("*.json")] == [D2]
    assert all(p.read_bytes() == b for p, b in old.items())
    assert exec_log(tmp_path, D2)["orders"] == []


def test_client_reads_the_new_endpoints():
    class Http:
        urls: list = []

        def request(self, method, url, **kw):
            assert method == "GET"
            Http.urls.append(url)
            body = {"corporate_actions": {"cash_dividends": [{"symbol": "BF.B", "rate": 1}]}} \
                if "corporate" in url else {"bars": {"BF.B": [{"t": "x"}]}} if "bars" in url \
                else {"auctions": {"BF.B": [{"d": "x"}]}}

            class R:
                status_code = 200

                def json(self):
                    return body
            return R()

    c = P.Alpaca("k", "s", CFG, http=Http())
    assert c.bars(["BF-B"], "1Min", "a", "b", "sip") == {"BF-B": [{"t": "x"}]}
    assert c.auctions(["BF-B"], "a", "b", "sip") == {"BF-B": [{"d": "x"}]}
    assert c.cash_dividends(["BF-B"], "d")[0]["symbol"] == "BF-B"
    assert all(u.startswith("https://data.alpaca.markets/") for u in Http.urls)
