import json

import numpy as np
import pandas as pd
import pytest

from quantdesk.feeds import calendar, planner, run
from quantdesk.feeds import config as cfgmod
from quantdesk.feeds.adapters.finnhub import Finnhub
from quantdesk.feeds.adapters.official import Official
from quantdesk.feeds.adapters.twelvedata import TwelveData
from quantdesk.feeds.adapters.yahoo import Yahoo
from quantdesk.feeds.budget import DailyLedger
from quantdesk.feeds.cache import Cache
from quantdesk.feeds.schema import Quote

SRC = cfgmod.load()
KEY = "0123456789abcdef0123456789abcdef"


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def hist(n, last, final=True, base=100.0):
    idx = pd.bdate_range(end=last, periods=n)
    px = base * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, n)))
    return pd.DataFrame({"open": px, "high": px, "low": px, "close_raw": px, "close_adj": px,
                         "volume": 1e6, "final": final}, index=idx)


def warm(cache: Cache, now, fetched_ago_min=600):
    """A cache as the previous run left it: full histories, final quotes of the last session."""
    now = ts(now)
    for a in SRC.assets.values():
        last = pd.Timestamp(planner.last_closed_session(planner.mic_of(a), now))
        if a.td:
            cache.write_daily("twelvedata", a.id, hist(1300, last))
        if "yahoo" in a.daily:
            cache.write_daily("yahoo", a.id, hist(1300, last))
    for source in ("twelvedata", "yahoo", "finnhub"):
        qs = {}
        for a in [*SRC.assets.values(), *SRC.yield_live()]:
            if source not in a.live or (source == "twelvedata" and not a.td):
                continue
            mic = planner.mic_of(a)
            d = planner.last_closed_session(mic, now)
            close = calendar.session(mic, d)[1]
            qs[a.id] = Quote(id=a.id, source=source, source_symbol=a.id, price=100.0,
                             prev_close=99.0, asset_class=a.cls, mic=mic, session_date=str(d),
                             ts_utc=close.strftime("%Y-%m-%dT%H:%M:%SZ"), is_final=True,
                             fetched_utc=(now - pd.Timedelta(minutes=fetched_ago_min))
                             .strftime("%Y-%m-%dT%H:%M:%SZ"))
        cache.write_quotes(source, qs)
    for y in SRC.yields.values():
        for spec in [y["history"], *y.get("checks", [])]:
            exp = planner.expected_date(spec, now)
            idx = pd.bdate_range(end=pd.Timestamp(exp), periods=60)
            cache.write_official(planner._official_name(spec),
                                 pd.Series(4.0 + np.arange(60) * 0.001, index=idx))
    cache.save_state()


def mk(tmp_path, now, spent=0):
    cache = Cache(tmp_path / "c")
    warm(cache, now)
    ledger = DailyLedger(tmp_path / "c" / "budget.json", 640, 40, today=str(ts(now).date()))
    if spent:
        ledger.spend(spent)
    return cache, ledger


AVAIL = {"twelvedata": True, "yahoo": True, "finnhub": False}


def test_plan_us_afternoon(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    p = planner.plan(SRC, cache, ts("2026-12-21 15:37"), "intraday", ledger, AVAIL)
    assert len([a for a in p.td_quotes if a.cls == "etf"]) == 27
    assert len([a for a in p.td_quotes if a.cls == "fx"]) == 3
    assert p.td_credits == 30 and not p.td_backfill and not p.td_final
    ids = {a.id for a in p.yahoo_live}
    assert {"^GSPC", "SPY", "^VIX", "^GDAXI", "GC=F"} <= ids and "^N225" not in ids
    assert "US10Y" in ids                     # Yahoo CBOE yield index
    assert not p.official and not p.noop


def test_plan_europe_morning_only_fx_on_td(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 09:07")
    p = planner.plan(SRC, cache, ts("2026-12-21 09:07"), "intraday", ledger, AVAIL)
    assert {a.cls for a in p.td_quotes} == {"fx"} and p.td_credits == 3
    ids = {a.id for a in p.yahoo_live}
    assert {"^STOXX50E", "^GDAXI", "^FTSE"} <= ids and "SPY" not in ids and "^N225" not in ids


@pytest.mark.parametrize("now", ["2026-12-19 15:37", "2026-12-25 15:37", "2026-12-20 08:07"])
def test_plan_weekend_and_holiday_is_noop(tmp_path, now):
    cache, ledger = mk(tmp_path, now)
    p = planner.plan(SRC, cache, ts(now), "intraday", ledger, AVAIL)
    assert p.noop, (p.td_quotes[:3], [a.id for a in p.yahoo_live][:5], p.official)


def test_full_day_budget_under_cap(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 06:00")
    total, runs = 0, 0
    t = ts("2026-12-21 06:07")
    while t <= ts("2026-12-21 21:37"):
        p = planner.plan(SRC, cache, t, "intraday", ledger, AVAIL)
        total += p.td_credits
        ledger.spend(p.td_credits)
        for source, assets in (("twelvedata", p.td_quotes), ("yahoo", p.yahoo_live)):
            qs = cache.read_quotes(source)
            for a in assets:
                mic = planner.mic_of(a)
                d = calendar.last_session(mic, t)
                q = Quote(id=a.id, source=source, source_symbol=a.id, price=100, mic=mic,
                          session_date=str(d), ts_utc=t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          fetched_utc=t.strftime("%Y-%m-%dT%H:%M:%SZ"))
                qs[a.id] = run.mark_final(q, mic, t)
            cache.write_quotes(source, qs)
        runs += 1
        t += pd.Timedelta(minutes=30)
    assert runs == 32 and total <= 640
    assert 350 <= total <= 560, total        # design arithmetic: about 480 plus post-close quotes


def test_ledger_near_cap_keeps_priority_only(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 15:37", spent=630)
    p = planner.plan(SRC, cache, ts("2026-12-21 15:37"), "intraday", ledger, AVAIL)
    assert p.td_credits <= 10 and p.dropped
    assert not p.td_backfill


def test_backfill_when_history_missing_is_low_priority(tmp_path):
    cache = Cache(tmp_path / "c")
    ledger = DailyLedger(tmp_path / "c" / "budget.json", 640, 40, today="2026-12-21")
    p = planner.plan(SRC, cache, ts("2026-12-21 15:37"), "intraday", ledger, AVAIL)
    assert len(p.td_backfill) == planner.BACKFILL_PER_RUN and p.td_credits >= 30


class Boom:
    def __getattr__(self, name):
        raise AssertionError(f"adapter touched: {name}")


def test_cache_only_makes_zero_adapter_calls(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    ad = run.Adapters(td=Boom(), yahoo=Boom(), finnhub=Boom(), official=Boom())
    p = run.refresh(SRC, cache, ad, ts("2026-12-21 15:37"), "cache-only", ledger)
    assert p.noop


def test_missing_key_means_no_td_plan(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    p = planner.plan(SRC, cache, ts("2026-12-21 15:37"), "intraday", ledger,
                     {"twelvedata": False, "yahoo": True, "finnhub": False})
    assert p.td_credits == 0 and p.yahoo_live


# ------------------------------------------------------------------ refresh end to end (fakes)
class FakeTD(TwelveData):
    def __init__(self):
        super().__init__(env={"TWELVEDATA_API_KEY": KEY})
        self.calls = []

    def quotes(self, specs, now=None):
        self.calls.append([s.id for s in specs])
        return {s.id: Quote(id=s.id, source="twelvedata", source_symbol=s.symbol, price=101.0,
                            prev_close=100.0, asset_class=s.asset_class, mic=s.mic,
                            ts_utc="2026-12-21T15:36:00Z", session_date="2026-12-21",
                            fetched_utc="2026-12-21T15:37:30Z") for s in specs}


class FakeYahoo(Yahoo):
    def quotes(self, specs, now=None):
        self.last_daily = None
        return {s.id: Quote(id=s.id, source="yahoo", source_symbol=s.symbol, price=101.02,
                            prev_close=100.0, asset_class=s.asset_class, mic=s.mic,
                            ts_utc="2026-12-21T15:35:00Z", session_date="2026-12-21",
                            fetched_utc="2026-12-21T15:37:40Z") for s in specs}


def test_refresh_writes_cache_ledger_and_no_key(tmp_path, monkeypatch):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    td = FakeTD()
    ad = run.Adapters(td=td, yahoo=FakeYahoo(env={}), finnhub=Finnhub(env={}),
                      official=Official(env={}))
    p = run.refresh(SRC, cache, ad, ts("2026-12-21 15:37"), "intraday", ledger)
    assert sum(len(c) for c in td.calls) == 30 and p.td_credits == 30
    assert DailyLedger(tmp_path / "c" / "budget.json", 640, 40, today="2026-12-21").used() == 30
    q = cache.read_quotes("twelvedata")["SPY"]
    assert q.price == 101.0 and not q.is_final
    # the deviations log has one row per compared pair, none carries a key
    dev = cache.read_deviations("2026-12-21")
    assert len(dev) > 20 and (dev["a"] == "twelvedata").any()
    res, _ = run.resolve_all(SRC, cache, ts("2026-12-21 15:40"))
    assert res["SPY"].quote.source == "twelvedata" and res["SPY"].flag == "ok"
    assert res["SPY"].n == 2 and res["^GSPC"].flag == "single_source"
    blob = "".join(p.read_text() for p in (tmp_path / "c").rglob("*") if p.is_file()
                   and p.suffix in (".json", ".csv"))
    assert KEY not in blob


def test_market_frames_overlay_and_quality(tmp_path, monkeypatch):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    import yaml
    mk_cfg = yaml.safe_load(open("config/market.yaml"))
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    ad = run.Adapters(td=FakeTD(), yahoo=FakeYahoo(env={}), finnhub=Finnhub(env={}),
                      official=Official(env={}))
    run.refresh(SRC, cache, ad, ts("2026-12-21 15:37"), "intraday", ledger)
    fr = run.market_frames(mk_cfg, SRC, cache, ts("2026-12-21 15:40"))
    close = fr["daily"]["close"]
    assert close.index[-1] == pd.Timestamp("2026-12-21") and close["SPY"].iloc[-1] == 101.0
    assert "EURUSD=X" in fr["world_close"] and "^GSPC" in fr["world_close"]
    assert set(fr["yields"]) == {"US2Y", "US10Y", "US30Y", "DE2Y", "DE10Y"}
    assert fr["src"]["SPY"]["id"] == "twelvedata" and fr["src"]["SPY"]["vs"] == ["yahoo"]
    dq = fr["data_quality"]
    assert dq["primary"] == "twelvedata" and "twelvedata" in dq["live"] and dq["td_status"] == "ok"
    assert dq["inactive"].get("finnhub") == "no key" or "FINNHUB_API_KEY" in __import__("os").environ
    json.dumps(dq)


def test_display_false_never_shows_twelvedata(tmp_path, monkeypatch):
    import copy
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    src = copy.deepcopy(SRC)
    src.raw["twelvedata"]["display"] = False
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    ad = run.Adapters(td=FakeTD(), yahoo=FakeYahoo(env={}), finnhub=Finnhub(env={}),
                      official=Official(env={}))
    run.refresh(src, cache, ad, ts("2026-12-21 15:37"), "intraday", ledger)
    res, _ = run.resolve_all(src, cache, ts("2026-12-21 15:40"))
    assert res["SPY"].quote.source == "yahoo" and "twelvedata" in res["SPY"].vs


def test_fx_session_is_the_london_date_whatever_the_vendor_label():
    f = calendar.fx_session_date
    assert str(f("2026-12-21T21:38:00Z")) == "2026-12-21"      # after 17:00 New York, same day
    assert str(f("2026-12-22T00:05:00Z")) == "2026-12-22"
    assert str(f("2026-12-20T22:30:00Z")) == "2026-12-21"      # Sunday evening belongs to Monday
    assert str(f("2026-07-01T23:30:00Z")) == "2026-07-02"      # London summer time
    spec = SRC.assets["EURUSD=X"].spec("twelvedata")
    stamp = int(ts("2026-12-21 21:38").timestamp())
    q = TwelveData(env={}).parse_quotes({"symbol": "EUR/USD", "close": "1.06992",
                                         "previous_close": "1.07034", "datetime": "2026-12-22",
                                         "timestamp": stamp}, [spec])["EURUSD=X"]
    assert q.session_date == "2026-12-21"


def test_fx_history_has_one_vendor_and_spends_no_backfill_credits(tmp_path):
    cache = Cache(tmp_path / "c")
    ledger = DailyLedger(tmp_path / "c" / "budget.json", 640, 40, today="2026-12-21")
    p = planner.plan(SRC, cache, ts("2026-12-21 15:37"), "intraday", ledger, AVAIL)
    assert SRC.assets["EURUSD=X"].daily == ["yahoo"]
    assert all(a.cls != "fx" for a in [*p.td_backfill, *p.td_final])
    assert any(a.id == "EURUSD=X" for a in p.td_quotes)


def _uup_day(cache, adjusted):
    """21 Dec 2026: UUP pays out, falls 2.6 % while the dollar index is flat; close is final."""
    now = ts("2026-12-21 22:30")
    d = pd.Timestamp("2026-12-21")
    for sym, px in (("UUP", 29.69), ("DX-Y.NYB", 106.19)):
        h = hist(1300, d, base=30.0 if sym == "UUP" else 106.0)
        prev = 30.49 if sym == "UUP" else 106.29
        h.iloc[-2, h.columns.get_indexer(["close_raw", "close_adj"])] = prev
        h.iloc[-1, h.columns.get_indexer(["close_raw", "close_adj"])] = px
        if sym == "UUP" and adjusted:
            h.iloc[:-1, h.columns.get_loc("close_adj")] *= 1 - 0.77 / 30.49
        cache.write_daily("yahoo", sym, h)
        cache.write_daily("twelvedata", sym, h.iloc[:0])
        for source in SRC.assets[sym].live:
            if source == "finnhub":
                continue
            qs = cache.read_quotes(source)
            qs[sym] = Quote(id=sym, source=source, source_symbol=sym, price=px, prev_close=prev,
                            asset_class=SRC.assets[sym].cls, mic=planner.mic_of(SRC.assets[sym]),
                            ts_utc="2026-12-21T21:00:00Z", session_date="2026-12-21",
                            is_final=True, fetched_utc="2026-12-21T22:25:00Z")
            cache.write_quotes(source, qs)
    return run.resolve_all(SRC, cache, now)[0]["UUP"]


def test_final_close_on_a_payout_day_is_flagged_until_the_history_is_adjusted(tmp_path):
    cache, _ = mk(tmp_path, "2026-12-21 22:20")
    assert "suspected_distribution" in _uup_day(cache, adjusted=False).extra_flags
    assert "suspected_distribution" not in _uup_day(cache, adjusted=True).extra_flags


def test_build_step_without_secrets_reports_the_last_runs_sources(tmp_path, monkeypatch):
    import yaml
    monkeypatch.delenv("TWELVEDATA_API_KEY", raising=False)
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    ad = run.Adapters(td=FakeTD(), yahoo=FakeYahoo(env={}), finnhub=Finnhub(env={}),
                      official=Official(env={}))
    run.refresh(SRC, cache, ad, ts("2026-12-21 15:37"), "intraday", ledger)
    fr = run.market_frames(yaml.safe_load(open("config/market.yaml")), SRC,
                           Cache(tmp_path / "c"), ts("2026-12-21 15:40"))
    dq = fr["data_quality"]
    assert dq["td_status"] == "ok" and "twelvedata" not in dq["inactive"]
    assert dq["inactive"]["finnhub"] == "no key"


def test_juneteenth_is_an_nyse_holiday_only_from_2022():
    from datetime import date
    assert all(calendar.is_session("XNYS", date(y, 6, 19)) for y in (2009, 2014, 2018, 2019, 2020))
    assert calendar.is_session("XNYS", date(2021, 6, 18))         # 19 June 2021 was a Saturday
    assert not calendar.is_session("XNYS", date(2022, 6, 20))     # observed on Monday
    assert not calendar.is_session("XNYS", date(2026, 6, 19))
    # from 2022 on nothing changed: ten full-day holidays, nine when New Year is on a Saturday
    assert {y: len(calendar.holidays("XNYS", y)) for y in range(2022, 2030)} == {
        2022: 9, 2023: 10, 2024: 10, 2025: 10, 2026: 10, 2027: 10, 2028: 9, 2029: 10}


def test_a_payout_only_yahoo_has_recorded_is_applied_to_the_history():
    """21 Dec 2026: XLP pays 0.891; Twelve Data's adjusted series does not carry it yet."""
    days = pd.bdate_range(end="2026-12-21", periods=30)
    raw = pd.Series(89.14, index=days)
    raw.iloc[-1] = 87.29
    td = pd.DataFrame({"close_raw": raw, "close_adj": raw, "final": True})
    yh = td.copy()
    yh.loc[yh.index[:-1], "close_adj"] *= 1 - 0.891 / 89.14
    out = run.with_recent_payouts(td, yh)["close_adj"]
    assert abs(out.iloc[-1] / out.iloc[-2] - 1 - (87.29 / (89.14 - 0.891) - 1)) < 1e-9
    assert out.iloc[-1] == 87.29
    # once Twelve Data has it, or when Yahoo has nothing, the series stays as it is
    pd.testing.assert_frame_equal(run.with_recent_payouts(yh, yh), yh)
    pd.testing.assert_frame_equal(run.with_recent_payouts(td, td), td)
    # a 2-for-1 split is not a payout, and old differences are not touched
    split = td.copy()
    split.loc[split.index[:-1], "close_adj"] /= 2
    pd.testing.assert_frame_equal(run.with_recent_payouts(td, split), td)
    old = td.copy()
    old.loc[old.index[:5], "close_adj"] *= 0.99
    pd.testing.assert_frame_equal(run.with_recent_payouts(td, old), td)


def test_a_change_of_contract_is_no_market_move():
    days = pd.to_datetime(["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"])
    px = pd.Series([90.02, 90.61, 90.97, 92.0], index=days)
    out = run.join_contracts(px, {"2026-12-22": 88.55, "2026-12-23": 90.95})
    r = out.pct_change()
    assert abs(r.iloc[2] - (90.97 / 88.55 - 1)) < 1e-12      # the return of one contract
    assert abs(r.iloc[1] - (90.61 / 90.02 - 1)) < 1e-12      # earlier returns are untouched
    assert out.iloc[-1] == 92.0 and abs(r.iloc[3] - (92.0 / 90.97 - 1)) < 1e-12  # rounding ignored
    pd.testing.assert_series_equal(run.join_contracts(px, {}), px)
