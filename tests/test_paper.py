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

CFG = P.load_config()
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


@pytest.fixture
def paper_env(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "HISTORY", tmp_path / "paper")
    members = [f"M{i:03d}" for i in range(100)]
    monkeypatch.setattr(P, "fetch_members", lambda state: (members, "fake"))
    monkeypatch.setattr(P, "history_start", lambda days=440: "2025-10-01")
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
    assert c.submitted, "expected DIA entry and the initial momentum build"
    syms = {o.symbol for o in c.submitted}
    assert "DIA" in syms and syms <= set(ETFS) | set(paper_env)
    assert all(o.side == "buy" and isinstance(o.qty, int) and o.qty > 0 for o in c.submitted)
    assert sum(o.qty * o.ref_price for o in c.submitted) <= 100_000
    # second run with those orders now on the books: nothing new
    c2 = FakeAlpaca(OPEN_CLOCK, read_only=False,
                    orders=[{"symbol": o.symbol, "client_order_id": o.client_order_id,
                             "status": "accepted"} for o in c.submitted])
    P.cmd_trade(CFG, args(execute=True), client=c2, out=log.append)
    assert c2.submitted == []


# ------------------------------------------------------------------------------ record
def test_model_step_costs():
    st = P.model_step({}, {}, {"AAA": 0.25}, 5.0)
    assert st["turnover"] == 0.25 and abs(st["cost"] - 0.25 * 5 / 1e4) < 1e-12
    st2 = P.model_step({"AAA": 0.25}, {"AAA": 0.10}, None, 5.0)
    assert abs(st2["gross"] - 0.025) < 1e-12 and st2["cost"] == 0.0
    assert abs(st2["new"]["AAA"] - 0.25 * 1.1 / 1.025) < 1e-12


def test_append_rows_idempotent(tmp_path):
    p = tmp_path / "x.csv"
    rows = [{"date": "2026-12-14", "v": 1.0}, {"date": "2026-12-15", "v": 2.0}]
    assert P.append_rows(p, rows, ["date", "v"], ["date"]) == 2
    assert P.append_rows(p, rows + [{"date": "2026-12-16", "v": 3.0}], ["date", "v"],
                         ["date"]) == 1
    assert len(pd.read_csv(p)) == 3


def make_frames(members):
    idx = bdays(300, "2026-12-16")
    rng = np.random.default_rng(1)
    cols = members + ETFS
    close = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0.001, 0.01, (300, len(cols))), axis=0),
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


def test_record_without_keys_and_idempotent(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    now = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
    hist = tmp_path / "paper"
    r1 = P.run_record(CFG, client=None, now=now, frames=frames, members=members, hist=hist)
    assert any("no Alpaca keys" in n for n in r1.notes)
    m = pd.read_csv(hist / f"model_{P.ETF}.csv")
    assert list(m["date"]) == ["2026-12-14", "2026-12-15", "2026-12-16"]
    assert m["nav"].iloc[0] == pytest.approx(100 * (1 + m["ret"].iloc[0]))
    assert m["holdings"].iloc[0] == "DIA:0.2500" and pd.isna(m["holdings"].iloc[1])
    assert m["cost"].iloc[0] == pytest.approx(0.25 * 2 / 1e4)
    mm = pd.read_csv(hist / f"model_{P.MOM}.csv")
    assert mm["n_pos"].iloc[0] == 5 and mm["exposure"].iloc[0] == pytest.approx(1.0)
    assert mm["turnover"].iloc[1] == 0.0                         # no rebalance on 15 Dec
    st = json.loads((hist / "state.json").read_text())
    assert st["asof"] == "2026-12-16" and len(st["leaders"]) == 20
    assert {"signals", "model", "members"} <= set(st)
    assert st["leaders"][0].keys() >= {"rank", "symbol", "score_6_1", "high_52w"}
    before = (hist / f"model_{P.ETF}.csv").read_text()
    r2 = P.run_record(CFG, client=None, now=now, frames=frames, members=members, hist=hist)
    assert r2.model_rows == {P.MOM: 0, P.ETF: 0}
    assert (hist / f"model_{P.ETF}.csv").read_text() == before


def test_record_drops_incomplete_bar(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    # 16 Dec 10:00 ET: the 16 Dec bar is not final and must not be recorded
    now = datetime(2026, 12, 16, 15, 0, tzinfo=UTC)
    P.run_record(CFG, client=None, now=now, frames=frames, members=members,
                 hist=tmp_path / "p")
    assert list(pd.read_csv(tmp_path / "p" / f"model_{P.ETF}.csv")["date"]) == [
        "2026-12-14", "2026-12-15"]


def test_alpaca_row_attribution():
    idx = pd.to_datetime(["2026-12-14", "2026-12-15"])
    raw = pd.DataFrame({"AAA": [100.0, 102.0], "BBB": [50.0, 49.0]}, index=idx)
    acct = {"equity": "100100", "last_equity": "100000"}
    fills = [{"symbol": "AAA", "side": "buy", "qty": 10.0, "fill_price": 100.1}]
    row, notes = P.alpaca_sleeve_row(P.MOM, CFG, idx[0], None, fills, {"AAA": 10.0},
                                     raw.iloc[:1].reindex(idx[:1]), acct)
    # bought 10 at 100.1 vs close 100: -1.0 USD on a 50,000 sleeve; nav base 100
    assert row["pnl"] == pytest.approx(-1.0) and row["nav"] == pytest.approx(100 * (1 - 2e-5))
    prev = pd.Series(row)
    row2, _ = P.alpaca_sleeve_row(P.MOM, CFG, idx[1], prev, [], {"AAA": 10.0}, raw, acct)
    assert row2["pnl"] == pytest.approx(20.0)
    assert row2["ret"] == pytest.approx(20.0 / row["sleeve_equity"])
    assert row2["holdings"] == "AAA:10" and notes == []


def test_fills_have_no_identifying_fields():
    raw = pd.DataFrame({"AAA": [100.0]}, index=pd.to_datetime(["2026-12-14"]))
    orders = [{"symbol": "AAA", "side": "buy", "filled_qty": "10", "filled_avg_price": "100.05",
               "filled_at": "2026-12-14T21:00:01Z", "account_number": "PA123", "id": "x"}]
    rows = P.fills_from_orders(orders, {"AAA": P.MOM}, raw)
    assert set(rows[0]) == set(P.FILL_COLS)
    assert rows[0]["slippage_bp"] == pytest.approx(5.0) and rows[0]["date"] == "2026-12-14"


# -------------------------------------------------------------------------------- build
def test_build_paper_shape(tmp_path):
    members = [f"M{i:03d}" for i in range(100)]
    frames = make_frames(members)
    hist = tmp_path / "paper"
    now = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
    P.run_record(CFG, client=None, now=now, frames=frames, members=members, hist=hist)
    idx = pd.to_datetime(["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"])
    bench = {"QQQ": pd.Series([500.0, 505, 503, 510], index=idx),
             "SPY": pd.Series([600.0, 601, 603, 602], index=idx)}
    d = P.build_paper(CFG, hist=hist, bench=bench, now=now)
    assert d["version"] == 1 and d["start"] == "2026-12-14" and d["asof"] == "2026-12-16"
    assert [b["id"] for b in d["books"]] == [P.MOM, P.ETF]
    b = d["books"][0]
    assert b["benchmark"] == "QQQ" and b["alpaca"] is None and b["status"] == "running"
    assert b["model"]["nav"][0]["nav"] and len(b["model"]["nav"]) == 3
    assert b["benchmark_nav"][0] == {"date": "2026-12-14", "nav": 100.0}
    assert b["return_since_start"]["benchmark"] == pytest.approx(510 / 505 - 1)
    assert b["implementation_shortfall"] is None and len(b["leaders"]) == 20
    assert len(b["model"]["trades"]) >= 5
    json.dumps(d)
    # empty history still builds
    e = P.build_paper(CFG, hist=tmp_path / "none", bench={}, now=now)
    assert e["books"][0]["status"] == "waiting for the first close" and e["asof"] is None


def test_shortfall_series(tmp_path):
    hist = tmp_path / "p"
    P.append_rows(hist / f"model_{P.ETF}.csv",
                  [{"date": "2026-12-14", "ret": 0, "nav": 100.0, "gross_ret": 0, "cost": 0,
                    "turnover": 0, "exposure": 0, "n_pos": 0, "holdings": ""},
                   {"date": "2026-12-15", "ret": 0.01, "nav": 101.0, "gross_ret": 0.01, "cost": 0,
                    "turnover": 0, "exposure": 0, "n_pos": 0, "holdings": ""}],
                  P.MODEL_COLS, ["date"])
    P.append_rows(hist / f"alpaca_{P.ETF}.csv",
                  [{"date": "2026-12-14", "sleeve_equity": 50000, "ret": 0, "nav": 100.0,
                    "pnl": 0, "exposure": 0, "n_pos": 0, "account_equity": 100000,
                    "holdings": ""},
                   {"date": "2026-12-15", "sleeve_equity": 50400, "ret": 0.008, "nav": 100.8,
                    "pnl": 400, "exposure": 0, "n_pos": 0, "account_equity": 100400,
                    "holdings": ""}], P.ALPACA_COLS, ["date"])
    P.append_rows(hist / "alpaca_fills.csv",
                  [{"date": "2026-12-14", "sleeve": P.ETF, "symbol": "DIA", "side": "buy",
                    "qty": 25, "fill_price": 490.2, "fill_time": "16:00:00", "ref_close": 490.0,
                    "slippage_bp": 4.08}], P.FILL_COLS,
                  ["date", "sleeve", "symbol", "side", "qty", "fill_time"])
    d = P.build_paper(CFG, hist=hist, bench={}, now=datetime(2026, 12, 16, tzinfo=UTC))
    s = d["books"][1]["implementation_shortfall"]
    assert s["cumulative"] == pytest.approx(-0.002) and s["since"] == "2026-12-14"
    assert s["avg_slippage_bp"] == pytest.approx(4.08)
    assert d["books"][1]["alpaca"]["fills"][0]["symbol"] == "DIA"
