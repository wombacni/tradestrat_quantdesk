import json
from pathlib import Path

import pandas as pd

from quantdesk.feeds import http
from quantdesk.feeds.adapters import official
from quantdesk.feeds.adapters.finnhub import Finnhub
from quantdesk.feeds.adapters.twelvedata import TwelveData, merge_daily
from quantdesk.feeds.adapters.yahoo import Yahoo, parse_daily, parse_quotes
from quantdesk.feeds.schema import Spec

FX = Path(__file__).parent / "fixtures" / "feeds"
NOW = pd.Timestamp("2026-12-21 15:38", tz="UTC")


def load(p):
    return json.loads((FX / p).read_text())


def test_td_quotes_multi_fixture():
    td = TwelveData(env={"TWELVEDATA_API_KEY": "x" * 32})
    specs = [Spec("SPY", "SPY", "ARCX"), Spec("UUP", "UUP", "ARCX"), Spec("XLK", "XLK", "ARCX")]
    q = td.parse_quotes(load("twelvedata/quote_multi.json"), specs, NOW)
    assert set(q) == {"SPY", "UUP"}
    s = q["SPY"]
    assert s.price == 597.45 and s.prev_close == 594.30 and s.currency == "USD"
    assert s.ts_utc == "2026-12-21T15:37:00Z" and s.session_date == "2026-12-21"
    assert s.volume_scope == "partial_venue" and s.mic == "ARCX" and not s.is_final
    assert abs(s.change_pct - (597.45 / 594.30 - 1)) < 1e-12      # recomputed, not vendor value
    assert "XLK" in td.not_on_plan                                  # 403 -> not_on_plan


def test_td_fx_single_and_error_json():
    td = TwelveData(env={"TWELVEDATA_API_KEY": "x" * 32})
    q = td.parse_quotes(load("twelvedata/quote_single.json"), [Spec("EURUSD", "EUR/USD", "", "fx")], NOW)
    assert q["EURUSD"].volume_scope == "none" and q["EURUSD"].price == 1.043
    out = td.parse_series(load("twelvedata/error_403.json"), [Spec("GDAXI", "GDAXI")])
    assert out == {} and "GDAXI" in td.not_on_plan and not td.key_rejected


def test_td_daily_raw_and_adjusted_merge():
    td = TwelveData(env={"TWELVEDATA_API_KEY": "x" * 32})
    spec = Spec("UUP", "UUP", "ARCX")
    raw = td.parse_series(load("twelvedata/time_series_raw.json"), [spec])["UUP"]
    adj = td.parse_series(load("twelvedata/time_series_all.json"), [spec])["UUP"]
    df = merge_daily(raw, adj, final_before="2026-12-19")
    assert list(df.index.strftime("%Y-%m-%d")) == ["2026-12-16", "2026-12-17", "2026-12-18"]
    assert df["close_raw"].iloc[-1] == 30.49 and df["close_adj"].iloc[-1] == 29.69
    assert df["final"].all()


def test_td_missing_key_makes_no_network_call():
    calls = []
    td = TwelveData(env={}, getter=lambda *a, **k: calls.append(1))
    assert not td.available
    assert td.quotes([Spec("SPY", "SPY", "ARCX")]) == {} and td.time_series([Spec("SPY", "SPY")], 5, "all") == {}
    assert not calls


def test_td_sends_key_in_header_not_url():
    seen = {}

    def getter(url, headers=None, params=None, source=""):
        seen.update(url=url, headers=headers, params=params)
        return http.Response(200, json.dumps(load("twelvedata/quote_single.json")))
    td = TwelveData(env={"TWELVEDATA_API_KEY": "k" * 32}, getter=getter)
    td.quotes([Spec("EURUSD", "EUR/USD", "", "fx")], NOW)
    assert seen["headers"]["Authorization"] == "apikey " + "k" * 32
    assert "apikey" not in seen["url"] and "apikey" not in (seen["params"] or {})


def test_td_401_marks_key_rejected():
    def getter(*a, **k):
        raise http.HttpError(401, "nope")
    td = TwelveData(env={"TWELVEDATA_API_KEY": "k" * 32}, getter=getter)
    try:
        td.quotes([Spec("SPY", "SPY", "ARCX")])
    except http.HttpError:
        pass
    assert td.key_rejected and not td.available


def test_finnhub_quote_fixture():
    fh = Finnhub(env={"FINNHUB_API_KEY": "y" * 20})
    q = fh.parse_quote(load("finnhub/quote.json"), Spec("SPY", "SPY", "ARCX"), NOW)
    assert q.price == 597.4 and q.prev_close == 594.3 and q.session_date == "2026-12-21"
    assert Finnhub(env={}).quotes([Spec("SPY", "SPY")]) == {}


def _yahoo_frames():
    idx5 = pd.date_range("2026-12-21 15:25", periods=3, freq="5min", tz="UTC")
    cols = pd.MultiIndex.from_product([["SPY"], ["Close", "Volume"]])
    intra = pd.DataFrame([[597.0, 1000], [597.2, 1500], [597.5, 900]], index=idx5, columns=cols)
    idxd = pd.to_datetime(["2026-12-17", "2026-12-18"])
    cols = pd.MultiIndex.from_product([["SPY"], ["Open", "High", "Low", "Close", "Adj Close", "Volume"]])
    daily = pd.DataFrame([[1, 2, 0.5, 593.0, 590.0, 5e7], [1, 2, 0.5, 594.3, 591.3, 6e7]],
                         index=idxd, columns=cols)
    return intra, daily


def test_yahoo_parse_quotes_and_daily():
    intra, daily = _yahoo_frames()
    q = parse_quotes(intra, daily, [Spec("SPY", "SPY", "ARCX")], NOW)["SPY"]
    assert q.price == 597.5 and q.prev_close == 594.3 and q.session_date == "2026-12-21"
    assert q.ts_utc == "2026-12-21T15:35:00Z" and q.volume_scope == "none"
    d = parse_daily(daily, "SPY", final_before="2026-12-19")
    assert d["close_raw"].iloc[-1] == 594.3 and d["close_adj"].iloc[-1] == 591.3
    y = Yahoo(downloader=lambda syms, **kw: intra if kw.get("interval") == "5m" else daily)
    assert y.quotes([Spec("SPY", "SPY", "ARCX")], NOW)["SPY"].price == 597.5


def test_official_parsers_and_missing_fred_key():
    s = official.parse_fred(load("official/fred_dgs10.json"))
    assert list(s.values) == [4.40, 4.42, 4.45]                     # "." dropped
    e = official.parse_ecb((FX / "official/ecb_exr.csv").read_text())
    assert e.iloc[-1] == 1.0431 and e.index[-1] == pd.Timestamp("2026-12-21")
    n = official.parse_nyfed(load("official/nyfed_effr.json"))
    assert n["effr"] == 4.09 and n["target_to"] == 4.25
    from quantdesk.world import parse_bundesbank, parse_treasury
    b = parse_bundesbank((FX / "official/bundesbank.csv").read_text())
    assert list(b.values) == [2.31, 2.35]                           # "." row skipped
    t = parse_treasury((FX / "official/treasury_2026.csv").read_text(), "10 Yr")
    assert t.iloc[-1] == 4.45
    calls = []
    o = official.Official(env={}, getter=lambda *a, **k: calls.append(1))
    assert len(o.fetch_fred("DGS10", "2026-01-01")) == 0 and not calls


def test_fixtures_contain_no_key_shaped_strings():
    import re
    pat = re.compile(r"(?i)(apikey|api_key|token)\W{0,6}[0-9a-f]{32}")
    for f in FX.rglob("*"):
        if f.is_file():
            assert not pat.search(f.read_text()), f


def test_dates_served_twice_keep_one_row():
    """Twelve Data returned 157 EEM dates twice (equal closes, high or volume a hair apart)."""
    from quantdesk.feeds.schema import daily_frame
    spec = Spec(id="EEM", symbol="EEM", mic="ARCX", asset_class="etf", currency="USD")
    row = {"open": "52.4", "high": "53.32", "low": "52.16", "close": "53.27", "volume": "142402800"}
    data = {"values": [{"datetime": "2021-03-25", **row}, {"datetime": "2021-03-26", **row},
                       {"datetime": "2021-03-26", **row, "volume": "142402751"}]}
    raw = TwelveData(env={}).parse_series(data, [spec])["EEM"]
    assert list(raw.index.strftime("%m-%d")) == ["03-25", "03-26"]
    twice = pd.concat([raw, raw]).rename(columns={"close": "close_raw"})
    assert daily_frame(twice).index.is_unique


def _bars(rows, tz="America/New_York"):
    """5-minute bars from {"YYYY-MM-DD HH:MM": (high, low, close)} in New York time."""
    ix = pd.DatetimeIndex([pd.Timestamp(k, tz=tz) for k in rows]).tz_convert("UTC")
    return pd.DataFrame({"High": [v[0] for v in rows.values()], "Low": [v[1] for v in rows.values()],
                         "Close": [v[2] for v in rows.values()], "Volume": 1.0}, index=ix)


def _brent(day_high=92.02):
    """22 Dec 2026: Yahoo's daily BZ=F is February up to the 21st, March on the 22nd."""
    intra = _bars({"2026-12-21 14:20": (88.6, 88.4, 88.50), "2026-12-21 14:25": (88.6, 88.4, 88.55),
                   "2026-12-21 14:30": (88.7, 88.5, 88.61), "2026-12-21 18:00": (88.9, 88.13, 88.5),
                   "2026-12-22 08:10": (92.02, 91.5, 91.9), "2026-12-22 11:50": (91.1, 90.9, 90.97)})
    daily = pd.DataFrame({"High": [88.85, day_high], "Low": [87.22, 88.13], "Close": [90.61, 90.97]},
                         index=pd.to_datetime(["2026-12-21", "2026-12-22"]))
    spec = Spec(id="BZ=F", symbol="BZ=F", mic="CME", asset_class="future")
    return parse_quotes(intra, daily, [spec], pd.Timestamp("2026-12-22 17:00", tz="UTC"))["BZ=F"]


def test_a_future_is_compared_with_its_own_contract():
    q = _brent()
    assert q.contract_prev == 88.55 and q.prev_close == 88.55   # the last bar before 14:30
    assert abs(q.change_pct - (90.97 / 88.55 - 1)) < 1e-12      # +2.7 %, not +0.4 %


def test_the_high_of_the_day_needs_the_daily_bar_to_confirm_it():
    r = _brent().day_range
    assert (r["high"], r["high_at"]) == (92.02, "2026-12-22T13:10:00Z")
    assert (r["low"], r["low_at"]) == (88.13, "2026-12-21T23:00:00Z")   # the evening session counts
    assert _brent(day_high=91.2).day_range is None                      # a bad print stays out
