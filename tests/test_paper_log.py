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
    assert doc["in_window"] and doc["mode"] == "rule"
    assert set(doc["quotes"]) == {o.symbol for o in c.submitted}      # traded ones only
    # 2: bid, ask and quote time of every symbol traded
    for o in c.submitted:
        q = doc["quotes"][o.symbol]
        assert q["ask"] - q["bid"] == pytest.approx(0.02) and q["source"].endswith("iex")
        assert q["half_spread_bp"] == pytest.approx(0.01 / ((q["bid"] + q["ask"]) / 2) * 1e4,
                                                    abs=1e-3)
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
    assert q["bid"] is None and q["ask"] is None and q["reason"] == "no_quote"
    assert PL.quote_row({"bp": 0, "ap": 10.0}, "iex")["bid"] is None
    for junk in ("text", [1], {"bp": "x", "ap": {}, "t": 5}, 3.0):
        assert PL.quote_row(junk, "iex")["half_spread_bp"] is None


MARKER = "SECRETMARKER-1234567.89"


class Response:
    status_code = 403
    text = '{"code": 40310000, "message": "' + MARKER + '", "buying_power": "' + MARKER + '"}'

    def json(self):
        return json.loads(self.text)


class Refusing:
    def request(self, *a, **k):
        return Response()


class Rejecting(Quoted):
    """Submit goes through the real client against a refusing server."""

    def submit(self, o):
        return P.Alpaca("k", "s", CFG, read_only=False, http=Refusing()).submit(o)


def test_a_refused_order_prints_status_and_code_only(paper_env, tmp_path, capsys, caplog):  # noqa: F811
    c = Rejecting(OPEN_CLOCK, read_only=False)
    log: list[str] = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 1
    printed = "\n".join(log) + "".join(capsys.readouterr()) + caplog.text
    assert "-> 403 (code 40310000)" in printed and MARKER not in printed
    assert logs(tmp_path)[0]["orders"][0]["reject_reason"] == "http_403 code_40310000"
    everything = "".join(p.read_text() for p in (tmp_path / "paper").rglob("*.json"))
    assert MARKER not in everything


def test_every_request_of_the_client_hides_the_body():
    c = P.Alpaca("k", "s", CFG, http=Refusing())
    for call in (lambda: c.account(), lambda: c.bars(["SPY"], "1Min", "a", "b", "sip"),
                 lambda: c.auctions(["SPY"], "a", "b", "sip"),
                 lambda: c.cash_dividends(["SPY"], "d"), lambda: c.day_orders("a", "b")):
        with pytest.raises(P.AlpacaError) as e:
            call()
        assert MARKER not in str(e.value) and PL.reason_code(e.value) == "http_403"


def _tree(tmp_path):
    return {p.relative_to(tmp_path): p.read_bytes()
            for p in sorted((tmp_path / "paper").rglob("*")) if p.is_file()}


@pytest.mark.parametrize("case", ["outside window", "market closed", "account blocked"])
def test_a_skipped_run_leaves_the_tree_as_before(paper_env, tmp_path, case):  # noqa: F811
    class Blocked(Quoted):
        def account(self):
            return {"status": "ACTIVE", "equity": "1", "trading_blocked": True}

    clock = {"outside window": {**OPEN_CLOCK, "timestamp": "2026-12-14T14:38:00-05:00"},
             "market closed": {**OPEN_CLOCK, "is_open": False},
             "account blocked": OPEN_CLOCK}[case]
    before = _tree(tmp_path)
    trade(Blocked if case == "account blocked" else Quoted, clock=clock)
    added = set(_tree(tmp_path)) - set(before)
    # the signal inputs of an in-window run are written as before; nothing of the log is
    assert {p.parts[-2] for p in added} <= ({"signals"} if case == "account blocked" else set())
    assert not (tmp_path / "paper" / "gen2" / "trade_log").exists()


def test_a_second_run_with_nothing_to_do_and_a_dry_run_write_nothing(paper_env, tmp_path):  # noqa: F811
    c = trade()
    done = [{"symbol": o.symbol, "client_order_id": o.client_order_id, "status": "filled"}
            for o in c.submitted]
    before = _tree(tmp_path)
    again = trade(orders=done)
    assert again.submitted == []
    P.cmd_trade(CFG, args(), client=Quoted(OPEN_CLOCK), out=lambda *_: None)
    # no new file (the intents file is rewritten by the job itself, as before)
    assert set(_tree(tmp_path)) == set(before)


def test_a_broken_log_does_not_stop_trading(paper_env, tmp_path, monkeypatch):  # noqa: F811
    def boom(*a, **k):
        raise OSError("disk")

    monkeypatch.setattr(PL, "quote_row", boom)
    assert trade().submitted
    assert logs(tmp_path) == []


# ------------------------------------------------------------------ fields written by the close job
class Broker(Quoted):
    """Orders as the broker reports them after the close, plus the market data of the log."""

    def day_orders(self, after, until):
        return self.orders(after=after, until=until)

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
    assert set(doc["symbols"]) == {o.symbol for o in sent}          # traded instruments only
    # 1: consolidated tape at the decision time, and the feed's gap to it
    t = s["tape"]
    assert (t["high"], t["low"], t["last"]) == (103, 99, 101)
    assert t["at"] == "2026-12-14T15:38:00-05:00" and t["source"].endswith("sip")
    feed_last = P.load_intents(CFG)[D1]["ref_prices"][sent[0].symbol]
    assert t["feed_vs_tape_last_bp"] == pytest.approx((feed_last / 101 - 1) * 1e4, abs=1e-3)
    # 4: auction price and size; the next open is not known yet
    a = s["auction"]
    assert (a["price"], a["size"], a["time"], a["exchange"]) == (100.5, 12000, "y", "P")
    assert s["next_open"]["price"] is None
    assert s["next_open"]["reason"] == "next_session_not_closed"
    # the fill's gaps, positive = worse for the account
    o = next(x for x in doc["orders"] if x["client_order_id"] == sent[0].client_order_id)
    fill, sign = sent[0].ref_price, 1 if sent[0].side == "buy" else -1
    assert o["fill_vs_auction_bp"] == pytest.approx(sign * (fill / 100.5 - 1) * 1e4, abs=1e-3)
    assert o["fill_vs_tape_last_bp"] == pytest.approx(sign * (fill / 101 - 1) * 1e4, abs=1e-3)
    assert o["mid_to_fill_bp"] == pytest.approx(0, abs=1e-6)        # quote centred on the price
    assert o["fill_share_of_auction"] == pytest.approx(sent[0].qty / 12000)
    assert o["next_open_vs_fill_bp"] is None
    assert o["gap_reasons"] == {"next_open_vs_fill_bp": "next_session_not_closed"}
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
    assert doc["window"] == {"missed": False, "reason": None}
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
    for part, key in (("tape", "last"), ("auction", "price")):
        v = doc["symbols"][sent[0].symbol][part]
        assert v[key] is None and v["reason"] == "bad_response"


def test_next_open_is_filled_later_and_values_are_never_overwritten(paper_env, tmp_path):  # noqa: F811
    sent, syms, client = day_one(tmp_path)
    sym = sent[0].symbol
    before = exec_log(tmp_path)
    client.auctions = lambda *a: {}                  # a later answer must not erase the price
    close_job(tmp_path, client, syms, [D1, D2], NOW2)
    after = exec_log(tmp_path)
    nxt = after["symbols"][sym]["next_open"]
    assert (nxt["price"], nxt["date"]) == (101.5, D2) and "reason" not in nxt
    for key in ("window", "fees", "backtest_trades"):
        assert after[key] == before[key]
    assert after["symbols"][sym]["auction"] == before["symbols"][sym]["auction"]
    for a, b in zip(before["orders"], after["orders"], strict=True):
        assert all(b[k] == v for k, v in a.items() if v is not None and k != "gap_reasons")
        assert b["next_open_vs_fill_bp"] is not None and b["gap_reasons"] == {}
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
    rows, why = PL._dividends(client, CFG, gd, D2, float("inf"))
    assert rows is None and why == "error"


def test_missed_window(paper_env, tmp_path):  # noqa: F811
    gd = tmp_path / "paper" / "gen2"
    trade(clock={**OPEN_CLOCK, "timestamp": "2026-12-14T15:58:00-05:00"})
    assert PL._window(gd, D1, logs(tmp_path)) == {"missed": True, "reason": "no_run_in_window"}
    trade()                                          # a second start made it in time
    assert PL._window(gd, D1, logs(tmp_path)) == {"missed": False, "reason": None}


# ------------------------------------------------------------------ nothing the log asks may hurt
class Timeout(Exception):
    pass


@pytest.mark.parametrize("call", ["bars", "auctions", "cash_dividends", "day_orders"])
@pytest.mark.parametrize("fault", [RuntimeError(MARKER), Timeout(), "junk"])
def test_a_failing_provider_call_leaves_nulls(paper_env, tmp_path, call, fault, caplog):  # noqa: F811
    sent, syms, client = day_one(tmp_path)
    (tmp_path / "paper" / "gen2" / "exec_log" / f"{D1}.json").unlink()
    sym = next(o.symbol for o in sent if o.sleeve == "net")

    def broken(*a, **k):
        if fault == "junk":
            return [None] if call in ("cash_dividends", "day_orders") else {sym: [None]}
        raise fault

    setattr(client, call, broken)
    records = {p: v for p, v in _tree(tmp_path).items() if "exec_log" not in p.parts}
    f = frames(syms, [D1, D2])
    P.update_ledger(CFG, Broker(sent), pd.Timestamp(D2), f, tmp_path / "paper",
                    P.RecordResult(), NOW2)
    records = {p: v for p, v in _tree(tmp_path).items() if "exec_log" not in p.parts}
    assert PL.write_exec_logs(CFG, client, pd.Timestamp(D2), f, tmp_path / "paper", NOW2)
    assert {p: v for p, v in _tree(tmp_path).items() if "exec_log" not in p.parts} == records
    text = json.dumps(exec_log(tmp_path, D2))
    assert MARKER not in text and MARKER not in caplog.text
    assert "timeout" not in client.__dict__ and "deadline" not in client.__dict__


def test_the_time_budget_skips_the_requests_with_a_reason(paper_env, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(PL, "BUDGET", 0)
    sent, _, _ = day_one(tmp_path)
    doc = exec_log(tmp_path)
    assert doc["orders"] is None and doc["orders_reason"] == "time_budget"
    assert doc["symbols"][sent[0].symbol]["auction"]["reason"] == "time_budget"
    assert doc["fees"] is not None and PL.pending(doc)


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
    assert (other["symbol"], other["net_ret"], other["reason"]) == ("XYZ", None, "no_model_exit")
    (t,) = PL._backtest_trades(CFG, gd, "2026-12-16", close.iloc[1:], set())
    assert t["net_ret"] is None and t["reason"] == "no_close"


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
    assert c.timeout == 30 and c.deadline is None
    assert all(u.startswith("https://data.alpaca.markets/") for u in Http.urls)
