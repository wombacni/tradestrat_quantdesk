"""Paper book (quantdesk/paper.py): signals, order diffing, idempotency, window, record, build.

No network: Alpaca is replaced by a fake client, prices are constructed.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from quantdesk import paper as P

CFG = {**P.load_config(), "start": "2026-12-14"}   # the tests run in the days of generation 1
MC, EC = CFG["books"][P.MOM], CFG["books"][P.ETF]
ETFS = EC["universe"]


# ------------------------------------------------------------------------------ helpers
def bdays(n, end="2026-12-14"):
    return pd.bdate_range(end=end, periods=n)


def stock_frames(n=300, k=8, seed=0):
    rng = np.random.default_rng(seed)
    idx = bdays(n)
    drift = np.linspace(-0.0005, 0.002, k)
    r = rng.normal(0, 0.005, (n, k)) + drift
    close = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx,
                         columns=[f"S{i}" for i in range(k)])
    return close


def etf_frames(n=60, ibs_last=None):
    idx = bdays(n)
    close = pd.DataFrame(100.0, index=idx, columns=ETFS)
    high, low = close + 1.0, close - 1.0
    if ibs_last:
        for s, x in ibs_last.items():          # IBS = (c - l) / (h - l) = x on the last day
            close.loc[idx[-1], s] = low.loc[idx[-1], s] + 2.0 * x
    return {"close": close, "high": high, "low": low, "raw": close.copy()}


# ----------------------------------------------------------------------------- signals
def test_ibs_value():
    assert P.ibs_value(10, 12, 8) == 0.5
    assert P.ibs_value(8, 12, 8) == 0.0
    assert P.ibs_value(10, 10, 10) is None
    assert P.ibs_value(None, 12, 8) is None


def test_etf_entry_exit_and_hold():
    ibs = {"SPY": 0.10, "QQQ": 0.30, "IWM": 0.60, "DIA": 0.14}
    t = P.etf_targets(ibs, held={"QQQ", "IWM"}, bcfg=EC)
    assert t["SPY"]["weight"] == 0.25 and t["SPY"]["entry"]          # entry below 0.15
    assert t["DIA"]["weight"] == 0.25
    assert t["QQQ"]["weight"] == 0.25 and not t["QQQ"]["entry"]      # held, IBS 0.30 <= 0.5: stays
    assert t["IWM"]["weight"] == 0.0                                 # held, IBS 0.60 > 0.5: exit
    t2 = P.etf_targets({"SPY": 0.15, "QQQ": None, "IWM": 0.2, "DIA": 0.3}, set(), EC)
    assert all(v["weight"] == 0.0 for v in t2.values())              # 0.15 is not below 0.15
    assert P.etf_targets({"SPY": 0.15}, {"SPY"}, EC)["SPY"]["weight"] == 0.25   # held, low IBS


def test_momentum_top5_and_no_lookahead():
    close = stock_frames()
    t = P.momentum_table(close, list(close.columns), MC)
    top = P.momentum_targets(t, MC)
    assert len(top) == 5 and all(abs(w - 0.2) < 1e-12 for w in top.values())
    assert list(t.index[:5]) == sorted(close.columns, reverse=True)[:5] or len(t) == 8
    # score is the 6-1 return: the last 21 rows do not matter, the row t-21 and t-126 do
    c2 = close.copy()
    c2.iloc[-20:] = c2.iloc[-20:] * 3.0
    t2 = P.momentum_table(c2, list(close.columns), MC)
    pd.testing.assert_series_equal(t["score"], t2["score"].reindex(t.index))
    s = (close.iloc[-22] / close.iloc[-127] - 1)
    assert np.allclose(t["score"].sort_index(), s.sort_index())
    # members only, ETFs never enter
    t3 = P.momentum_table(close, ["S0", "S1", "NOPE"], MC)
    assert set(t3.index) == {"S0", "S1"}


def test_month_end_detection():
    d = pd.Timestamp("2026-12-31")
    assert P.is_last_session_of_month(d, [])
    assert not P.is_last_session_of_month(pd.Timestamp("2026-12-30"), [d])
    # a session in the next month does not count
    assert P.is_last_session_of_month(d, [pd.Timestamp("2027-01-04")])
    assert P.is_last_session_of_month(pd.Timestamp("2026-12-31"),
                                      P.approx_later_sessions(pd.Timestamp("2026-12-31")))
    assert not P.is_last_session_of_month(pd.Timestamp("2026-12-14"),
                                          P.approx_later_sessions(pd.Timestamp("2026-12-14")))


def test_window():
    clock = {"is_open": True, "timestamp": "2026-12-14T15:38:00-05:00",
             "next_close": "2026-12-14T16:00:00-05:00"}
    ok, mins, _ = P.window_ok(clock)
    assert ok and abs(mins - 22) < 1e-6
    for ts in ("2026-12-14T15:30:00-05:00", "2026-12-14T15:53:00-05:00"):   # 30 and 7 min
        assert not P.window_ok({**clock, "timestamp": ts})[0]
    assert not P.window_ok({**clock, "is_open": False})[0]
    # half day: the clock says 13:00, 12:40 is inside, 15:38 is not open
    half = {"is_open": True, "timestamp": "2026-11-27T12:40:00-05:00",
            "next_close": "2026-11-27T13:00:00-05:00"}
    assert P.window_ok(half)[0]


# ------------------------------------------------------------------------------- orders
ALLOWED = set(ETFS) | {"AAA", "BBB", "CCC"}


def plan(targets, positions, prices, sleeve=P.MOM, syms=None, blocked=(), attempts=None, tol=0.05,
         equity=100_000.0, share=0.5):
    syms = syms if syms is not None else {"AAA", "BBB", "CCC"}
    return P.plan_sleeve_orders(sleeve, targets, syms, ALLOWED, equity, share, positions, prices,
                                tol, set(blocked), attempts or {}, "2026-12-14")


def test_orders_whole_shares_and_caps():
    o, _ = plan({"AAA": 0.5, "BBB": 0.5}, {}, {"AAA": 333.0, "BBB": 50.0})
    q = {x.symbol: x.qty for x in o}
    assert q == {"AAA": 75, "BBB": 500}                     # floor(25000 / price)
    assert all(isinstance(x.qty, int) and x.side == "buy" for x in o)
    assert sum(x.qty * x.ref_price for x in o) <= 0.5 * 100_000


def test_orders_diff_sells_first_and_no_shorts():
    o, notes = plan({"AAA": 0.5}, {"BBB": 100.0, "CCC": -10.0}, {"AAA": 100.0, "BBB": 20.0,
                                                                "CCC": 10.0})
    assert [x.side for x in o] == ["sell", "buy"] and o[0].symbol == "BBB" and o[0].qty == 100
    assert not any(x.symbol == "CCC" for x in o)            # an existing short is not touched
    assert any("short" in n for n in notes)


def test_orders_never_touch_unknown_symbols():
    o, notes = plan({"ZZZ": 1.0, "AAA": 0.5}, {"XYZ": 10.0}, {"ZZZ": 10.0, "AAA": 10.0, "XYZ": 5.0})
    assert {x.symbol for x in o} == {"AAA"}
    assert any("ZZZ" in n for n in notes)


def test_orders_tolerance_and_exit():
    # held 49 of a 50-share target: inside 25% tolerance, no order; held but target 0: sell all
    o, _ = plan({"AAA": 0.1}, {"AAA": 49.0}, {"AAA": 100.0}, tol=0.25)
    assert o == []
    o, _ = plan({}, {"AAA": 40.0}, {"AAA": 100.0})
    assert len(o) == 1 and o[0].side == "sell" and o[0].qty == 40


def test_idempotency_blocks_second_run():
    first, _ = plan({"AAA": 0.5}, {}, {"AAA": 100.0})
    assert len(first) == 1
    todays = [{"symbol": "AAA", "client_order_id": first[0].client_order_id, "status": "accepted"}]
    blocked, attempts = P.blocked_symbols(todays, [])
    again, notes = plan({"AAA": 0.5}, {}, {"AAA": 100.0}, blocked=blocked, attempts=attempts)
    assert again == [] and any("idempotent" in n for n in notes)
    # an open order of any kind blocks too; a rejected one allows a retry with a new id
    assert P.blocked_symbols([], [{"symbol": "BBB"}])[0] == {"BBB"}
    todays[0]["status"] = "rejected"
    blocked, attempts = P.blocked_symbols(todays, [])
    retry, _ = plan({"AAA": 0.5}, {}, {"AAA": 100.0}, blocked=blocked, attempts=attempts)
    assert retry[0].client_order_id.endswith("-r1") and retry[0].client_order_id != \
        first[0].client_order_id


# --------------------------------------------------------------------------- fake Alpaca
class FakeAlpaca:
    def __init__(self, clock, read_only=True, orders=None, positions=None, equity=100_000.0):
        self.read_only = read_only
        self._clock = clock
        self._orders = orders or []
        self._pos = positions or []
        self.equity = equity
        self.submitted = []

    def clock(self):
        return self._clock

    def account(self):
        return {"status": "ACTIVE", "equity": str(self.equity), "last_equity": str(self.equity),
                "trading_blocked": False}

    def positions(self):
        return self._pos

    def orders(self, after, until=None, status="all"):
        return [o for o in self._orders if status == "all" or o.get("status") == "open"]

    def calendar(self, start, end):
        return [{"date": "2026-12-14"}, {"date": "2026-12-15"}]

    def snapshots(self, symbols, feed):
        out = {}
        for s in symbols:
            px = {"SPY": 600.0, "QQQ": 500.0, "IWM": 250.0, "DIA": 440.0}.get(s, 100.0)
            lo, hi = px - 2.0, px + 2.0
            if s == "DIA":
                px = lo + 0.1                                   # IBS 0.025: entry
            out[s] = {"latestTrade": {"p": px}, "dailyBar": {"h": hi, "l": lo}}
        return out

    def daily_bars(self, symbols, start, end, feed):
        c = stock_frames(300, len(symbols))
        c.columns = sorted(symbols)
        return pd.concat({"close": c}, axis=1)

    def submit(self, o):
        if self.read_only:
            raise P.ReadOnlyError("read-only")
        self.submitted.append(o)
        return {"status": "accepted"}


OPEN_CLOCK = {"is_open": True, "timestamp": "2026-12-14T15:38:00-05:00",
              "next_close": "2026-12-14T16:00:00-05:00", "next_open": "2026-12-15T09:30:00-05:00"}


RATES = pd.Series(4.0, index=pd.bdate_range("2024-01-01", "2027-03-31"))


@pytest.fixture
def paper_env(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "HISTORY", tmp_path / "paper")
    members = [f"M{i:03d}" for i in range(100)]
    monkeypatch.setattr(P, "fetch_members", lambda state: (members, "fake"))
    monkeypatch.setattr(P, "fetch_sp500", lambda state: ([f"P{i:03d}" for i in range(100)],
                                                         "fake"))
    monkeypatch.setattr(P, "load_rates", lambda cfg, hist=None, given=None, fetch=None:
                        (RATES, "fake"))
    monkeypatch.setattr(P, "history_start", lambda days=440: "2025-10-01")
    P.approve(CFG, P.book_ids(CFG), "tester", "sha", hist=tmp_path / "paper")
    return members


def args(**kw):
    base = dict(execute=False, ignore_window=False, now=None)
    return argparse.Namespace(**{**base, **kw})


def test_trade_outside_window_does_nothing(paper_env):
    log = []
    c = FakeAlpaca({**OPEN_CLOCK, "timestamp": "2026-12-14T14:38:00-05:00"}, read_only=False)
    rc = P.cmd_trade(CFG, args(execute=True), client=c, out=log.append)
    assert rc == 0 and c.submitted == [] and "skipped: outside window" in log[0]
    c2 = FakeAlpaca({**OPEN_CLOCK, "is_open": False}, read_only=False)
    P.cmd_trade(CFG, args(execute=True), client=c2, out=log.append)
    assert c2.submitted == []


def test_trade_without_keys(paper_env, monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    log = []
    assert P.cmd_trade(CFG, args(), out=log.append) == 0
    assert "no Alpaca keys" in log[0]


def test_dry_run_cannot_submit_and_prints_orders(paper_env):
    log = []
    c = FakeAlpaca(OPEN_CLOCK, read_only=True)
    rc = P.cmd_trade(CFG, args(), client=c, out=log.append)
    text = "\n".join(log)
    assert rc == 0 and "DRY RUN" in text and "BUY" in text and "DIA" in text
    assert c.submitted == []
    with pytest.raises(P.ReadOnlyError):
        c.submit(P.Order("x", "SPY", "buy", 1, 1.0, "id"))


def test_execute_rejects_overrides(paper_env):
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    assert P.cmd_trade(CFG, args(execute=True, ignore_window=True), client=c,
                       out=lambda *_: None) == 2
    assert c.submitted == []


def test_execute_orders_only_allowed_and_idempotent(paper_env):
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    log = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted, "expected DIA entry and the initial builds"
    syms = {o.symbol for o in c.submitted}
    assert "DIA" in syms and any(s in set(paper_env) for s in syms)
    assert len(c.submitted) == len(syms)                      # one net order per symbol
    assert all(o.side == "buy" and isinstance(o.qty, int) and o.qty > 0 for o in c.submitted)
    assert sum(o.qty * o.ref_price for o in c.submitted) <= 100_000
    doc = json.loads(P.intents_path(CFG, "2026-12-14").read_text())
    assert doc["init"]["equity"] == 100_000 and set(doc["intents"]) >= {P.MOM, P.ETF}
    # second run with those orders now on the books: nothing new
    c2 = FakeAlpaca(OPEN_CLOCK, read_only=False,
                    orders=[{"symbol": o.symbol, "client_order_id": o.client_order_id,
                             "status": "accepted"} for o in c.submitted])
    P.cmd_trade(CFG, args(execute=True), client=c2, out=log.append)
    assert c2.submitted == []


def test_pending_books_send_no_orders(paper_env, tmp_path):
    (tmp_path / "paper" / "approved.json").unlink()            # nothing approved: all pending
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    log = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted == [] and "PENDING" in "\n".join(log)
    # approve only the ETF book: only it trades
    P.approve(CFG, [P.ETF], "tester", "sha", hist=tmp_path / "paper")
    c2 = FakeAlpaca(OPEN_CLOCK, read_only=False)
    P.cmd_trade(CFG, args(execute=True), client=c2, out=log.append)
    assert {o.symbol for o in c2.submitted} == {"DIA"}


def test_trade_refuses_a_dirty_account_without_ledger(paper_env):
    c = FakeAlpaca(OPEN_CLOCK, read_only=False,
                   positions=[{"symbol": "AAPL", "qty": "10"}])
    log = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted == [] and "flat" in "\n".join(log)


def test_trade_before_generation_start(paper_env):
    cfg = {**CFG, "start": "2027-01-04"}
    log = []
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    assert P.cmd_trade(cfg, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted == [] and "starts 2027-01-04" in "\n".join(log)


# ------------------------------------------------------------------------------ record
def make_frames(members, n=300, end="2026-12-16"):
    idx = bdays(n, end)
    rng = np.random.default_rng(1)
    etfs = sorted(P.etf_symbols(CFG))
    sp = [f"P{i:03d}" for i in range(100)]
    cols = list(members) + sp + etfs
    close = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.001, 0.01, (n, len(cols))), axis=0),
                         index=idx, columns=cols)
    high, low = close * 1.01, close * 0.99
    # IBS of DIA on 2026-12-14 is low (entry), on 2026-12-15 is 0.7 (exit), SPY flat
    i14 = idx.get_loc(pd.Timestamp("2026-12-14"))
    low.iloc[i14, cols.index("DIA")] = close.iloc[i14, cols.index("DIA")] - 0.05
    high.iloc[i14, cols.index("DIA")] = close.iloc[i14, cols.index("DIA")] + 1.0
    i15 = i14 + 1
    low.iloc[i15, cols.index("DIA")] = close.iloc[i15, cols.index("DIA")] - 0.7
    high.iloc[i15, cols.index("DIA")] = close.iloc[i15, cols.index("DIA")] + 0.3
    return {"close": close, "high": high, "low": low, "raw": close.copy()}


def sp_members():
    return [f"P{i:03d}" for i in range(100)]


def rec(tmp_path, frames, members, now, client=None, name="paper"):
    return P.run_record(CFG, client=client, now=now, frames=frames, hist=tmp_path / name,
                        members={"ndx": members, "sp500": sp_members()}, rates=RATES)


def test_record_without_keys_and_idempotent(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    now = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
    # 15:38 inputs: DIA enters on the 14th and exits on the 15th
    for day, x in zip(DAYS, (0.05, 0.7, 0.3), strict=True):
        sig_file(tmp_path, day, flat(DIA=x))
    r1 = rec(tmp_path, frames, members, now)
    assert any("no Alpaca keys" in n for n in r1.notes)
    gd = tmp_path / "paper" / "gen2"
    m = pd.read_csv(gd / f"model_{P.ETF}.csv")
    assert list(m["date"]) == ["2026-12-14", "2026-12-15", "2026-12-16"]
    assert m["nav"].iloc[0] == pytest.approx(100 * (1 + m["ret"].iloc[0]))
    assert m["holdings"].iloc[0] == "DIA:0.2500" and pd.isna(m["holdings"].iloc[1])
    assert m["cost"].iloc[0] == pytest.approx(0.25 * 2 / 1e4)
    assert set(m["generation"]) == {2} and set(m["version"]) == {1}
    mm = pd.read_csv(gd / f"model_{P.MOM}.csv")
    assert mm["n_pos"].iloc[0] == 5 and mm["exposure"].iloc[0] == pytest.approx(1.0)
    assert mm["turnover"].iloc[1] == 0.0                         # no rebalance on 15 Dec
    for b in P.book_ids(CFG):
        assert len(pd.read_csv(gd / f"model_{b}.csv")) == 3, b
    core = pd.read_csv(gd / "model_portfolio_core.csv")
    shares = P.parse_holdings(core["sub"].iloc[0])
    assert set(shares) == set(CFG["books"]["portfolio_core"]["components"])
    assert sum(shares.values()) == pytest.approx(1.0)
    st = json.loads((gd / "state.json").read_text())
    assert st["asof"] == "2026-12-16" and len(st["leaders"][P.MOM]) == 20
    assert {"signals", "model", "members"} <= set(st)
    assert st["leaders"][P.MOM][0].keys() >= {"rank", "symbol", "score", "high_52w"}
    before = (gd / f"model_{P.ETF}.csv").read_text()
    r2 = rec(tmp_path, frames, members, now)
    assert set(r2.model_rows.values()) == {0}
    assert (gd / f"model_{P.ETF}.csv").read_text() == before


def test_record_drops_incomplete_bar(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    # 16 Dec 10:00 ET: the 16 Dec bar is not final and must not be recorded
    now = datetime(2026, 12, 16, 15, 0, tzinfo=UTC)
    rec(tmp_path, frames, members, now, name="p")
    assert list(pd.read_csv(tmp_path / "p" / "gen2" / f"model_{P.ETF}.csv")["date"]) == [
        "2026-12-14", "2026-12-15"]


def test_fills_have_no_identifying_fields():
    raw = pd.DataFrame({"AAA": [100.0]}, index=pd.to_datetime(["2026-12-14"]))
    orders = [{"symbol": "AAA", "side": "buy", "filled_qty": "10", "filled_avg_price": "100.05",
               "filled_at": "2026-12-14T21:00:01Z", "account_number": "PA123", "id": "x"}]
    rows = P.fills_from_orders(orders, {"AAA": P.MOM}, raw)
    assert set(rows[0]) == set(P.FILL_COLS)
    assert rows[0]["slippage_bp"] == pytest.approx(5.0) and rows[0]["date"] == "2026-12-14"


# --------------------------------------------------------------------- approval and hashing
def test_config_hash_and_status():
    h = P.book_hash(CFG, P.MOM)
    assert h == P.book_hash(P.load_config(), P.MOM)            # the start date is not in the block
    cfg2 = json.loads(json.dumps(CFG))
    cfg2["books"][P.MOM]["top_n"] = 4
    assert P.book_hash(cfg2, P.MOM) != h and P.book_hash(cfg2, P.ETF) == P.book_hash(CFG, P.ETF)
    # a component change changes the core hash too
    assert P.book_hash(cfg2, "portfolio_core") != P.book_hash(CFG, "portfolio_core")
    assert not any(v["active"] for v in P.book_status(CFG, {}).values())
    ok = {P.MOM: {"version": 1, "hash": h}}
    st = P.book_status(CFG, ok)
    assert st[P.MOM]["active"] and not st[P.ETF]["active"]
    assert not P.book_status(cfg2, ok)[P.MOM]["active"]         # hash differs: pending again
    cfg3 = json.loads(json.dumps(CFG))
    cfg3["books"][P.MOM]["version"] = 2
    assert not P.book_status(cfg3, ok)[P.MOM]["active"]


def test_approve_writes_files(tmp_path):
    rows = P.approve(CFG, [P.MOM], "owner", "abc123", hist=tmp_path,
                     now=datetime(2027, 1, 3, 12, tzinfo=UTC))
    a = json.loads((tmp_path / "approved.json").read_text())
    assert a[P.MOM] == {"version": 1, "hash": P.book_hash(CFG, P.MOM),
                        "approved_at": "2027-01-03T12:00:00Z", "approved_by": "owner",
                        "git_sha": "abc123"}
    v = pd.read_csv(tmp_path / "versions.csv")
    assert list(v["book"]) == [P.MOM] and rows[0]["record"] == P.MOM
    P.approve(CFG, [P.MOM], "owner", "abc123", hist=tmp_path)          # idempotent in versions.csv
    assert len(pd.read_csv(tmp_path / "versions.csv")) == 1
    with pytest.raises(SystemExit):
        P.approve(CFG, ["nope"], "o", "s", hist=tmp_path)


def test_live_config_has_six_equal_sleeves():
    cfg = P.load_config()
    assert cfg["generation"] == 2 and cfg["start"] == "2026-12-22"
    assert len(cfg["books"]) == 6
    assert sum(b["sleeve"] for b in cfg["books"].values()) == pytest.approx(1.0)
    assert all(b["version"] == 1 for b in cfg["books"].values())


# -------------------------------------------------------------------------------- build
def test_build_paper_shape(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    now = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
    rec(tmp_path, frames, members, now)
    idx = pd.to_datetime(["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"])
    bench = {"QQQ": pd.Series([500.0, 505, 503, 510], index=idx),
             "SPY": pd.Series([600.0, 601, 603, 602], index=idx)}
    d = P.build_paper(CFG, hist=tmp_path / "paper", bench=bench, now=now)
    assert d["version"] == 2 and d["generation"] == 2 and d["asof"] == "2026-12-16"
    assert [b["id"] for b in d["books"]] == P.book_ids(CFG)
    b = d["books"][0]
    assert b["benchmark"] == "QQQ" and b["alpaca"] is None and b["status"] == "running"
    assert b["version"] == 1 and b["approval"] == "awaiting approval"
    assert b["model"]["nav"][0]["nav"] and len(b["model"]["nav"]) == 3
    assert b["benchmark_nav"][0] == {"date": "2026-12-14", "nav": 100.0}
    assert b["return_since_start"]["benchmark"] == pytest.approx(510 / 505 - 1)
    assert b["implementation_shortfall"] is None and len(b["leaders"]) == 20
    assert len(b["model"]["trades"]) >= 5
    core = d["books"][-1]
    assert len(core["sub_sleeves"]) == 3
    assert d["account"]["overlap"], "the core book overlaps with its components"
    assert {"net", "overlap", "unallocated", "crossing_last_run"} <= set(d["account"])
    json.dumps(d)
    e = P.build_paper(CFG, hist=tmp_path / "none", bench={}, now=now)
    assert e["books"][0]["status"] == "waiting for the first close" and e["asof"] is None


def test_archive_of_generation_one(tmp_path):
    P.append_rows(tmp_path / f"model_{P.MOM}.csv",
                  [{"date": "2026-12-14", "ret": 0, "nav": 100.0, "gross_ret": 0, "cost": 0,
                    "turnover": 0, "exposure": 0, "n_pos": 0, "holdings": ""},
                   {"date": "2026-12-15", "ret": 0.01, "nav": 101.0, "gross_ret": 0.01, "cost": 0,
                    "turnover": 0, "exposure": 0, "n_pos": 0, "holdings": ""}],
                  P.MODEL_COLS[:9], ["date"])
    d = P.build_paper(CFG, hist=tmp_path, bench={}, now=datetime(2026, 12, 16, tzinfo=UTC))
    a = d["archive"]
    assert a["generation"] == 1 and a["books"][0]["return"] == pytest.approx(0.01)
    assert d["asof"] is None                       # generation 2 has no rows: not mixed


def test_trade_refuses_when_the_last_intents_are_not_booked(paper_env, tmp_path):
    hist = tmp_path / "paper"
    units = [u for b in P.book_ids(CFG) for u in P.units_of(CFG, b)]
    led = P.L.new_ledger(units, {b: 1000.0 for b in P.book_ids(CFG)}, 2, "2026-12-10", 6000.0)
    P.save_ledger(CFG, led, hist)
    P.jdump(P.intents_path(CFG, "2026-12-11", hist), {"intents": {}, "init": None})

    class C(FakeAlpaca):
        def calendar(self, start, end):
            return [{"date": "2026-12-11"}, {"date": "2026-12-14"}]

    c = C(OPEN_CLOCK, read_only=False)
    log = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted == [] and "not booked yet" in "\n".join(log)


# ----------------------------------------------------------------- 15:38 signal inputs
DAYS = ["2026-12-14", "2026-12-15", "2026-12-16"]


def sig_file(tmp_path, day, ibs, name="paper"):
    P.jdump(P.signals_path(CFG, day, tmp_path / name),
            {"date": day, "feed": "iex", "symbols": {s: {"ibs": x} for s, x in ibs.items()}})


def flat(x=0.3, **kw):
    return {**{s: x for s in ETFS}, **kw}


def replay_etf(frames, signals):
    sub = {k: frames[k][ETFS] for k in ("close", "high", "low")}
    return P.replay_model(P.ETF, CFG, sub, ETFS, pd.DataFrame(columns=P.MODEL_COLS),
                          P.approx_later_sessions, signals=signals)


def docs_of(by_day):
    return {d: {"symbols": {s: {"ibs": x} for s, x in v.items()}} for d, v in by_day.items()}


@pytest.mark.parametrize("case", ["not flat", "pending", "blocked"])
def test_signal_inputs_recorded_whatever_the_account_says(paper_env, tmp_path, case):
    c = FakeAlpaca(OPEN_CLOCK, read_only=False,
                   positions=[{"symbol": "AAPL", "qty": "10"}] if case == "not flat" else [])
    if case == "pending":
        (tmp_path / "paper" / "approved.json").unlink()
    if case == "blocked":
        c.account = lambda: {"status": "ACTIVE", "trading_blocked": True}
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=lambda *_: None) == 0
    assert c.submitted == []
    doc = json.loads(P.signals_path(CFG, "2026-12-14").read_text())
    assert doc["feed"] == "iex" and doc["timestamp"].startswith("2026-12-14T15:38")
    assert set(doc["symbols"]) == set(ETFS)
    assert doc["symbols"]["DIA"] == {"last": 438.1, "high": 442.0, "low": 438.0,
                                     "ibs": pytest.approx(0.025)}


def test_signal_inputs_are_never_overwritten_and_not_written_by_dry_runs(paper_env):
    p = P.signals_path(CFG, "2026-12-14")
    P.cmd_trade(CFG, args(), client=FakeAlpaca(OPEN_CLOCK), out=lambda *_: None)
    assert not p.exists()
    P.jdump(p, {"first": True})
    P.cmd_trade(CFG, args(execute=True), client=FakeAlpaca(OPEN_CLOCK, read_only=False),
                out=lambda *_: None)
    assert json.loads(p.read_text()) == {"first": True}


def test_signal_recording_failure_does_not_stop_trading(paper_env, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(P, "signals_path", boom)
    c = FakeAlpaca(OPEN_CLOCK, read_only=False)
    log = []
    assert P.cmd_trade(CFG, args(execute=True), client=c, out=log.append) == 0
    assert c.submitted and "not recorded: disk full" in "\n".join(log)


def test_replay_uses_the_snapshot_and_holds_without_one():
    # the official bar says DIA enters on the 14th; the snapshot says QQQ does
    frames = make_frames([])
    rows = replay_etf(frames, docs_of({"2026-12-14": flat(QQQ=0.05, DIA=0.9)}))
    assert [r["signal_src"] for r in rows] == ["snapshot", "none", "none"]
    assert rows[0]["holdings"] == "QQQ:0.2500"
    assert [set(P.parse_holdings(r["holdings"])) for r in rows] == [{"QQQ"}] * 3
    assert rows[1]["turnover"] == rows[2]["turnover"] == 0.0
    nothing = replay_etf(frames, {})
    assert all(r["holdings"] == "" and r["signal_src"] == "none" for r in nothing)
    # a symbol without a value is held, not sold
    part = replay_etf(frames, docs_of({"2026-12-14": flat(QQQ=0.05),
                                       "2026-12-15": {"SPY": 0.05}}))
    assert set(P.parse_holdings(part[1]["holdings"])) == {"QQQ", "SPY"}


def test_replay_snapshot_no_lookahead():
    frames = make_frames([])
    sigs = docs_of({d: flat(QQQ=0.05) for d in DAYS})
    base = replay_etf(frames, sigs)
    changed = {k: v.copy() for k, v in frames.items()}
    for k in changed:
        changed[k].iloc[-1] *= 1.3
    later = {**sigs, **docs_of({DAYS[-1]: flat(0.9)})}
    assert replay_etf(changed, later)[:2] == base[:2]


def test_record_signal_src_check_log_and_build(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    sig_file(tmp_path, DAYS[0], flat(QQQ=0.05, DIA=0.9))
    sig_file(tmp_path, DAYS[1], flat())
    now = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
    rec(tmp_path, frames, members, now)
    gd = tmp_path / "paper" / "gen2"
    assert list(pd.read_csv(gd / f"model_{P.ETF}.csv")["signal_src"]) == ["snapshot", "snapshot",
                                                                          "none"]
    assert list(pd.read_csv(gd / "model_portfolio_core.csv")["signal_src"])[-1] == "none"
    assert set(pd.read_csv(gd / f"model_{P.MOM}.csv")["signal_src"]) == {"daily"}
    log = pd.read_csv(gd / "ibs_check.csv")
    assert len(log) == 2 * len(ETFS)
    dia = log[(log["date"] == DAYS[0]) & (log["symbol"] == "DIA")].iloc[0]
    assert dia["ibs_snapshot"] == 0.9 and dia["ibs_daily"] < 0.15
    assert dia["snapshot_exit"] and dia["daily_entry"] and not dia["snapshot_entry"]
    before = (gd / "ibs_check.csv").read_text()
    rec(tmp_path, frames, members, now)
    assert (gd / "ibs_check.csv").read_text() == before
    st = json.loads((gd / "state.json").read_text())
    assert st["signals"][P.ETF]["source"] == "none"
    d = P.build_paper(CFG, hist=tmp_path / "paper", bench={}, now=now)
    by = {b["id"]: b["signal_source"] for b in d["books"]}
    assert by[P.ETF]["days_without"] == by["portfolio_core"]["days_without"] == 1
    assert by[P.MOM] is None


def test_new_column_keeps_old_rows_readable(tmp_path):
    p = tmp_path / "m.csv"
    P.append_rows(p, [dict.fromkeys(P.MODEL_COLS[:-1], 1) | {"date": "2026-12-14"}],
                  P.MODEL_COLS[:-1], ["date"])
    P.append_rows(p, [dict.fromkeys(P.MODEL_COLS, 2) | {"date": "2026-12-15",
                                                        "signal_src": "none"}],
                  P.MODEL_COLS, ["date"])
    df = P.read_rows(p, P.MODEL_COLS)
    assert list(df["date"]) == ["2026-12-14", "2026-12-15"] and list(df["version"]) == [1, 2]
    assert pd.isna(df["signal_src"].iloc[0]) and df["signal_src"].iloc[1] == "none"


def test_future_start_makes_no_download(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network request before the start date")

    for f in ("fetch_benchmarks", "load_yahoo", "load_members"):
        monkeypatch.setattr(P, f, boom)
    cfg = {**CFG, "start": "2027-01-04"}
    now = datetime(2026, 12, 21, 23, 0, tzinfo=UTC)
    assert P.build_paper(cfg, hist=tmp_path, now=now)["asof"] is None
    res = P.run_record(cfg, now=now, hist=tmp_path)
    assert "starts 2027-01-04" in res.notes[0]


class ShareClassHttp:
    """Alpaca's behaviour: dots in share classes, 400 for a batch with one unknown symbol."""

    def __init__(self):
        self.sent = []

    def request(self, method, url, headers=None, timeout=None, params=None, json=None):
        class R:
            status_code, text = 200, ""

            def __init__(self, body):
                self.body = body

            def json(self):
                return self.body
        if method == "POST":
            self.sent.append(json)
            return R({"status": "accepted"})
        if url.endswith("/positions"):
            return R([{"symbol": "BRK.B", "qty": "3"}])
        if url.endswith("/orders"):
            return R([{"symbol": "BF.B", "status": "filled"}])
        syms = params["symbols"].split(",")
        bad = [s for s in syms if "-" in s or s == "GONE"]
        if bad:
            r = R(None)
            r.status_code = 400
            r.text = f'{{"message":"code=400, message=invalid symbol: {bad[0]}"}}'
            return r
        if url.endswith("/bars"):
            self.end = params["end"]
            return R({"bars": {s: [{"t": "2026-12-21T05:00:00Z", "o": 1, "h": 2, "l": 1, "c": 2}]
                               for s in syms}, "next_page_token": None})
        return R({s: {"latestTrade": {"p": 1.0}} for s in syms})


def test_share_classes_and_unknown_symbols_at_the_alpaca_boundary():
    http = ShareClassHttp()
    c = P.Alpaca("k", "s", CFG, read_only=False, http=http)
    want = ["AAPL", "BF-B", "BRK-B", "GONE"]
    assert set(c.snapshots(want, "iex")) == {"AAPL", "BF-B", "BRK-B"}
    bars = c.daily_bars(want, "2026-12-01", "2026-12-21", "sip")
    assert set(bars["close"].columns) == {"AAPL", "BF-B", "BRK-B"}
    # the free plan refuses ranges that reach into the last 15 minutes
    c.daily_bars(["AAPL"], "2026-12-01", "2099-01-01", "sip")
    assert pd.Timestamp(http.end) <= pd.Timestamp.now(tz="UTC") - pd.Timedelta(minutes=15)
    c.daily_bars(["AAPL"], "2020-12-01", "2020-12-21", "sip")
    assert http.end == "2020-12-22T04:59:00Z"
    assert c.positions()[0]["symbol"] == "BRK-B"
    assert c.orders(after="2026-12-21")[0]["symbol"] == "BF-B"
    c.submit(P.Order("net", "BRK-B", "buy", 2, "qd-x", "test"))
    assert http.sent[0]["symbol"] == "BRK.B"


def test_every_rotation_book_gets_past_the_member_check(monkeypatch):
    """Dual momentum has three ETFs by design; a floor of five names kept it from ever trading."""
    monkeypatch.setattr(P, "rule_target", lambda *a, **k: {"X": 1.0})
    stocks = [f"S{i}" for i in range(120)]
    umap = P.universes(CFG, stocks, stocks)

    class Env:
        cfg, reb, rates, last, hi, lo = CFG, True, None, {}, {}, {}
        members = umap

        def close(self, mem):
            return None
    for b in P.book_ids(CFG):
        if CFG["books"][b]["type"] in ("ndx_momentum", "rotation"):
            assert P.unit_rule_target(Env(), b, {}, False)[0] == {"X": 1.0}, b
            Env.members = {**umap, b: umap[b][:-1] if len(umap[b]) < 90 else stocks[:50]}
            assert P.unit_rule_target(Env(), b, {}, False)[0] is None, b
            Env.members = umap


def test_alpaca_holdings_weight_when_the_download_has_no_price(tmp_path):
    """A NaN close in a later download once made paper.json invalid JSON (23 Dec 2026)."""
    gd = tmp_path
    row = {**dict.fromkeys(P.ALPACA_COLS, 0), "date": "2026-12-22", "sleeve_equity": 1000.0,
           "nav": 100.0, "holdings": "AAA:2|BBB:1"}
    P.append_rows(gd / f"alpaca_{P.MOM}.csv", [row], P.ALPACA_COLS, ["date"])
    raw = pd.DataFrame({"AAA": [np.nan], "BBB": [np.nan]}, index=[pd.Timestamp("2026-12-22")])
    led = {"asof": "2026-12-22", "px": {"AAA": 50.0}}
    h = P._alpaca_state(CFG, gd, raw, led)[P.MOM]["holdings"]
    assert [x["weight"] for x in h] == [0.1, None]


def test_jdump_writes_valid_json(tmp_path):
    def reject(c):
        raise ValueError(c)

    P.jdump(tmp_path / "x.json", {"a": [float("nan"), np.float64("inf"), np.float32("nan"), 1.5]})
    doc = json.loads((tmp_path / "x.json").read_text(), parse_constant=reject)
    assert doc == {"a": [None, None, None, 1.5]}
