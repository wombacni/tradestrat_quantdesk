"""The desk account: arithmetic, the coin rule against the research code, late runs, own trades."""

import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk.desk_account import coin_rule, run
from quantdesk.desk_account.engine import Engine, State, cutoff, month_sessions
from quantdesk.desk_account.ledger import Book
from quantdesk.feeds import calendar

ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load(run.CONFIG.read_text())
UTC = "UTC"


def ts(x):
    return pd.Timestamp(x, tz=UTC)


# ------------------------------------------------------------------ arithmetic
def test_long_short_costs_and_funding_add_up():
    b = Book("x", 1000.0)
    b.rebalance({"a": {"L": 5.0, "S": -4.0}}, {"L": 100.0, "S": 50.0}, "2026-12-22T21:00:00Z",
                0.001, "start")
    assert b.costs == pytest.approx(0.7) and b.cash == pytest.approx(1000 - 500 + 200 - 0.7)
    assert b.value({"L": 110.0, "S": 45.0}) == pytest.approx(1000 - 0.7 + 50 + 20)
    b.pay_funding("L", 0.01, 110.0)                       # long pays, short receives
    b.pay_funding("S", 0.01, 45.0)
    assert b.funding == pytest.approx(-5.5 + 1.8)


def test_parts_are_netted_and_logged_once():
    b = Book("x", 1000.0)
    rows = b.rebalance({"p": {"A": 3.0}, "q": {"A": -1.0}}, {"A": 10.0}, "2026-12-22T21:00:00Z",
                       0.0, "start")
    assert len(rows) == 1 and rows[0]["qty"] == 2.0 and b.net() == {"A": 2.0}
    assert b.rebalance({"q": {}}, {"A": 12.0}, "2026-12-23T21:00:00Z", 0.0, "x")[0]["qty"] == 1.0
    assert b.entry["A"]["price"] == pytest.approx((2 * 10 + 1 * 12) / 3)


def test_a_dividend_or_split_changes_no_value():
    b = Book("x", 0.0, {"p": {"A": 10.0}}, {"A": {"price": 90.0, "date": "2026-12-22"}})
    b.rescale("A", 0.5)                                   # two for one
    assert b.net()["A"] * 50.0 == pytest.approx(1000.0) and b.entry["A"]["price"] == 45.0


# ------------------------------------------------------------------ the coin rule
def test_same_weights_as_the_research_code():
    sys.path.insert(0, str(ROOT / "scripts/research/neutral"))
    import crypto_books as cb
    import crypto_signals as cs

    rng = np.random.default_rng(3)
    ix = pd.date_range("2025-01-01", periods=300)
    cols = [f"C{i}" for i in range(70)]
    close = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.04, (300, 70)), 0)), ix, cols)
    close.iloc[:150, 3] = np.nan
    quote = pd.DataFrame(np.exp(rng.normal(17, 0.8, (300, 70))), ix, cols).where(close.notna())
    zero = close * 0
    P = {"close": close, "quote": quote, "hs": zero + 1e-4, "fill_last": close.ffill(),
         "funding_day": zero, "buy": quote / 2, "oi": zero + 1, "ls_all": zero + 1,
         "ls_top": zero + 1}
    cfg = {**CFG["books"]["coin_trend"], "least_usd_day": cs.U["least_usd_day"]}
    old = cb.scaled(cb.raw_weights(P)[0]["trend"], P, cs.returns(P))
    new = coin_rule.weights(close, quote, cfg)
    assert old.iloc[-1].abs().sum() > 0.05
    pd.testing.assert_frame_equal(old, new, check_exact=False, atol=1e-12)


# ------------------------------------------------------------------ made-up markets
class Stocks:
    def __init__(self, now, live=None):
        self.now, self._live = ts(now), live or {}
        days = [d for d in pd.date_range("2026-05-20", "2027-03-31")
                if calendar.is_session("XNYS", d.date())]
        rng = np.random.default_rng(1)
        names = ["SPY", *{s for p in CFG["books"]["best_three"]["first_picks"].values() for s in p}]
        self.names = sorted(names) + [f"M{i}" for i in range(20)]
        walk = np.exp(np.cumsum(rng.normal(0.0004, 0.02, (len(days), len(self.names))), 0))
        self.all = pd.DataFrame(100 * walk, days, self.names)

    def daily(self, symbols, start):
        done = [d for d in self.all.index if cutoff(d) + pd.Timedelta(minutes=20) <= self.now]
        return self.all.loc[pd.Timestamp(start):done[-1]].reindex(columns=symbols)

    def is_open(self):
        return calendar.is_open("XNYS", self.now)

    def live(self, symbols):
        return {s: self._live.get(s, float(self.daily([s], "2026-06-01")[s].iloc[-1]))
                for s in symbols if s in self.names} if self.is_open() else {}


class Coins:
    COINS = ["BTCUSDT", *[f"C{i}USDT" for i in range(24)]]

    def __init__(self, now):
        self.now = ts(now)
        ix = pd.date_range(ts("2026-04-01"), ts("2027-02-01"), freq="1h")
        rng = np.random.default_rng(2)
        walk = np.cumsum(rng.normal(0, 0.006, (len(ix), len(self.COINS))), 0)
        self.h = pd.DataFrame(100 * np.exp(walk), ix, self.COINS)

    def tickers(self):
        last = self.h.loc[:self.now].iloc[-1]
        return {s: {"last": last[s], "bid": last[s] * 0.999, "ask": last[s] * 1.001,
                    "usd": 5e7 - i} for i, s in enumerate(self.COINS)}

    def six_hours(self, symbols, start):
        c = self.h.loc[start:self.now, [s for s in symbols if s in self.COINS]]
        c = c[c.index.hour % 6 == 0]
        return c, c * 0 + 1e7

    def price_at(self, s, at, start):
        assert at <= self.now, "a price of the future was asked for"
        return float(self.h[s].loc[:at].iloc[-1]) if s in self.COINS else None

    def funding(self, s, since):
        ix = self.h.index[self.h.index.hour % 8 == 0]
        return pd.Series(0.0001, ix).loc[:self.now]


def go(now, state=None, orders=(), live=None):
    st = Stocks(now, live)
    e = Engine(CFG, copy.deepcopy(state), st, Coins(now), orders, lambda: st.names[:], ts(now))
    e.run()
    return e


def test_a_late_run_ends_where_many_runs_do():
    once = go("2027-01-06 21:40").state
    many = None
    for t in ("2026-12-22 21:30", "2026-12-23 02:07", "2026-12-24 19:07", "2026-12-28 07:07",
              "2027-01-03 12:37", "2027-01-05 01:37", "2027-01-06 21:40"):
        many = go(t, many).state
    for k in ("best_three", "coin_trend"):
        assert many.daily[k] == once.daily[k] and len(many.daily[k]) == 16
        assert [t["qty"] for t in many.trades if t["book"] == k] == pytest.approx(
            [t["qty"] for t in once.trades if t["book"] == k])
        assert many.books[k].cash == pytest.approx(once.books[k].cash)
        assert many.books[k].funding == pytest.approx(once.books[k].funding)
    assert once.books["coin_trend"].funding != 0


def test_a_month_later_one_part_is_chosen_from_the_past_half_year():
    e = go("2027-01-04 21:40")
    signal, fill = month_sessions(pd.Period("2026-12"))
    assert (str(signal.date()), str(fill.date())) == ("2026-12-31", "2027-01-04")
    base, _ = month_sessions(pd.Period("2026-06"))
    r = e.stocks.all.loc[signal] / e.stocks.all.loc[base]
    b = e.state.books["best_three"]
    assert set(b.parts["2026-12"]) == set(r.nlargest(3).index) and "2026-06" not in b.parts
    assert len(b.parts) == 6 and abs(b.cash) < 10 * 0.01 * 5
    assert all(t["time"][:10] in ("2026-12-22", "2027-01-04") for t in e.state.trades
               if t["book"] == "best_three")


def test_running_twice_changes_nothing_and_the_state_survives_the_disk(tmp_path):
    a = go("2026-12-29 15:07").state
    run.save_state(a, tmp_path)
    kept = run.load_state((tmp_path,))
    b = go("2026-12-29 15:07", kept).state
    assert b.daily == a.daily and len(b.trades) == len(a.trades)
    assert b.books["coin_trend"].cash == pytest.approx(a.books["coin_trend"].cash)


def test_a_book_that_fails_keeps_its_state_and_the_others_go_on(monkeypatch):
    before = go("2026-12-28 16:07").state

    def broken(*_):
        raise ConnectionError("no answer")

    monkeypatch.setattr(Coins, "six_hours", broken)
    e = go("2026-12-29 16:07", before)
    assert e.state.daily["coin_trend"] == before.daily["coin_trend"]
    assert e.state.books["coin_trend"].cash == before.books["coin_trend"].cash
    assert len(e.state.daily["best_three"]) == len(before.daily["best_three"]) + 1
    assert any("Coin trend" in n for n in e.notes)


# ------------------------------------------------------------------ found in review, 28 Dec 2026
def test_a_day_is_not_booked_before_its_closing_price_is_there():
    early = go("2026-12-23 21:07").state                  # seven minutes after the bell
    assert [d[0] for d in early.daily["best_three"]] == ["2026-12-22"]
    later = go("2026-12-23 21:45", early).state
    assert later.daily == go("2026-12-23 23:07").state.daily
    fill = go("2027-01-04 21:07").state
    assert "2026-12" not in fill.books["best_three"].parts


def test_an_empty_own_book_owes_no_funding():
    empty = go("2026-12-28 15:07").state
    o = [order(1, "BTC", "coin", "buy", "5000")]
    bought = go("2026-12-28 17:07", empty, o).state
    assert go("2026-12-28 17:37", bought, o).state.books["own"].funding == 0
    assert go("2026-12-29 00:37", bought, o).state.books["own"].funding == pytest.approx(-0.5,
                                                                                         rel=0.2)


def test_a_stock_bought_again_is_not_restated_by_old_news(monkeypatch):
    o = [order(1, "SPY", "stock", "buy"), order(2, "SPY", "stock", "close"),
         order(3, "SPY", "stock", "buy")]
    a = go("2026-12-28 15:07", None, o[:1]).state
    b = go("2026-12-28 15:37", a, o[:2]).state
    make = Stocks.__init__

    def split(self, *args):
        make(self, *args)
        self.all["SPY"] /= 2                              # two for one, all closes restated

    monkeypatch.setattr(Stocks, "__init__", split)
    c = go("2026-12-29 15:07", b, o, {"SPY": 50.0})
    assert c.state.books["own"].net()["SPY"] == pytest.approx(1000 / 50)
    plain = b.daily["best_three"][-1][2]
    assert c.state.daily["best_three"][-1][2] == pytest.approx(plain, rel=0.1)   # the benchmark


def test_a_coin_that_disappears_does_not_stop_the_book(monkeypatch):
    before = go("2026-12-28 16:07").state
    gone = next(s for s in before.books["coin_trend"].net())
    monkeypatch.setattr(Coins, "COINS", [c for c in Coins.COINS if c != gone])
    soon = go("2026-12-29 16:07", before)
    assert not soon.notes and soon.state.daily["coin_trend"][-1][0] == "2026-12-28"
    late = go("2027-01-05 16:07", soon.state)
    assert gone not in late.state.books["coin_trend"].net() and not late.notes


def test_one_dead_source_leaves_the_other_books_alone(monkeypatch):
    before = go("2026-12-28 16:07").state

    def broken(*_):
        raise ConnectionError("no answer")

    monkeypatch.setattr(Stocks, "daily", broken)
    e = go("2026-12-29 16:07", before)
    assert e.state.daily["coin_trend"][-1][0] == "2026-12-28"
    assert e.state.daily["best_three"] == before.daily["best_three"]
    assert e.state.books["best_three"].net() == before.books["best_three"].net()
    d = run.view(e)
    assert "coin_trend" in [b["id"] for b in d["books"]]


def test_the_public_record_holds_no_prices_and_is_enough_to_go_on(tmp_path):
    a = go("2026-12-28 21:45").state
    run.save_state(a, tmp_path, public=True)
    d = json.loads((tmp_path / "state.json").read_text())
    assert not d["prices"] and not d["course"] and not d["refs"] and not d["last"]
    b = go("2026-12-30 21:45", run.load_state((tmp_path,))).state
    c = go("2026-12-30 21:45", a).state
    for k in ("best_three", "coin_trend"):
        assert b.books[k].cash == pytest.approx(c.books[k].cash)
        assert [x[1] for x in b.daily[k]] == pytest.approx([x[1] for x in c.daily[k]])


def test_a_share_class_has_one_name():
    text = "symbol: BRK.B\nkind: stock\nside: buy\nusd: 100"
    assert run.parse_order(text, "5", "2026-12-28T10:00:00Z")["symbol"] == "BRK-B"


# ------------------------------------------------------------------ own trades
def order(i, symbol, kind, side, usd="1000"):
    return {"id": str(i), "time": "2026-12-28T10:00:00Z", "symbol": symbol, "kind": kind,
            "side": side, "usd": usd}


def test_own_trades_wait_for_the_market_and_are_booked_once():
    orders = [order(1, "SPY", "stock", "buy"), order(2, "BTC", "coin", "sell")]
    night = go("2026-12-28 10:07", None, orders)
    assert [w["symbol"] for w in night.waiting] == ["SPY"]
    assert set(night.state.books["own"].net()) == {"BTCUSDT"}
    day = go("2026-12-28 15:07", night.state, orders, {"SPY": 200.0})
    assert day.state.books["own"].net()["SPY"] == pytest.approx(5.0) and not day.waiting
    again = go("2026-12-28 15:37", day.state, orders)
    assert again.state.books["own"].net() == day.state.books["own"].net()
    closed = go("2026-12-28 16:07", again.state, [*orders, order(3, "BTC", "coin", "close")])
    assert set(closed.state.books["own"].net()) == {"SPY"}


def test_own_trades_beyond_the_money_or_unknown_are_refused():
    e = go("2026-12-28 15:07", None, [order(1, "BTC", "coin", "buy", "20000"),
                                      order(2, "NOPE", "coin", "buy"),
                                      order(3, "SPY", "stock", "close")])
    assert not e.state.books["own"].net() and len(e.state.refused) == 3


def test_an_issue_is_read_strictly():
    text = "symbol: nvda\nkind: stock\nside: buy\nusd: 1500\n"
    o = run.parse_order(text, "91", "2026-12-28T10:00:00Z")
    assert (o["symbol"], o["side"], o["usd"], o["id"]) == ("NVDA", "buy", "1500", "91")
    for bad in ("", text.replace("nvda", "$(id)"), text.replace("1500", "-5"),
                text.replace("buy", "steal"), text.replace("stock", "bond"),
                text.replace("nvda", "../x")):
        with pytest.raises(ValueError):
            run.parse_order(bad, "91", "2026-12-28T10:00:00Z")


# ------------------------------------------------------------------ the file of the site
def test_the_site_file_has_the_agreed_form():
    d = json.loads(json.dumps(run.view(go("2026-12-29 15:07", None,
                                          [order(1, "BTC", "coin", "buy")]))))
    assert d["schema"] == 1 and [b["id"] for b in d["books"]] == ["best_three", "coin_trend", "own"]
    assert d["equity"] == pytest.approx(sum(b["equity"] for b in d["books"]), abs=0.02)
    for b in d["books"]:
        assert b["cash"] + b["long"] + b["short_"] == pytest.approx(b["equity"], abs=0.05)
        assert b["daily"][0] == ["2026-12-22", 10000.0] and b["daily"][-1][0] == "2026-12-28"
        assert {"market", "asof", "next", "waiting", "trades", "course"} <= set(b)
        assert all(p["side"] == ("long" if p["value"] > 0 else "short") for p in b["positions"])
    own = d["books"][2]["positions"][0]
    assert own["kind"] == "coin" and d["books"][0]["positions"][0]["kind"] == "stock"
    assert own["today_usd"] == pytest.approx(own["pnl_usd"])      # opened today: from the entry


def test_state_goes_through_json():
    s = go("2026-12-28 16:07").state
    assert State.load(json.loads(json.dumps(s.dump()))).daily == s.daily


def test_a_waiting_run_takes_a_later_trade_along():
    """desk-trade.yml starts no second run while one waits; so that one must read the newest."""
    flows = Path(__file__).resolve().parents[1] / ".github/workflows"
    asked = (flows / "desk-trade.yml").read_text()
    assert "bash scripts/start_build.sh" in asked and "workflow run pages.yml" not in asked
    first = yaml.safe_load((flows / "pages.yml").read_text())["jobs"]["build"]["steps"][0]
    assert first["uses"].startswith("actions/checkout")
    assert first["with"]["ref"] == "${{ github.ref }}"  # the branch, not the commit of the request


def test_a_refused_trade_is_named_until_the_owner_has_gone_on():
    now = pd.Timestamp("2026-12-28T20:00:00Z")
    state = SimpleNamespace(trades=[], refused=[])
    state.refused = [{"time": "2026-12-28T18:52:00Z", "symbol": "NVDIA", "why": "no price"}]
    assert run.refusals(state, now) == ["Own trade in NVDIA not booked: no price."]
    assert run.refusals(state, now + pd.Timedelta(days=1)) == []
    state.trades = [{"time": "2026-12-28T19:00:00Z", "why": "decision"}]
    assert len(run.refusals(state, now)) == 1               # another book's trade says nothing
    state.trades.append({"time": "2026-12-28T19:00:00Z", "why": "own trade"})
    assert run.refusals(state, now) == []
