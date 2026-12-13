import numpy as np
import pandas as pd
import pytest

from quantdesk import store
from quantdesk.providers import MissingCredentials, get_provider, month_chunks, normalise_ticker
from quantdesk.providers.alpaca import AlpacaProvider, bars_to_frame
from quantdesk.providers.bloomberg import bdh_to_canonical, bdh_to_wide, bdib_to_frame, to_bbg
from quantdesk.providers.csvdir import CsvDirProvider, parse_mapping
from quantdesk.providers.dukascopy import DukascopyProvider, candles_to_frame
from quantdesk.providers.yahoo import YahooProvider, yahoo_to_canonical


@pytest.mark.parametrize("raw,exp", [("BRK.B", "BRK-B"), ("brk/b", "BRK-B"), ("BF B", "BF-B"),
                                     ("^GSPC", "^GSPC"), ("GC=F", "GC=F"), ("SAP.DE", "SAP.DE"),
                                     ("VOD.L", "VOD.L"), (" aapl ", "AAPL"), ("BRK-B", "BRK-B")])
def test_normalise_ticker(raw, exp):
    assert normalise_ticker(raw) == exp


def test_month_chunks_cover_range_exactly():
    s = pd.Timestamp("2024-01-15 09:30", tz="America/New_York")
    e = pd.Timestamp("2024-04-02", tz="America/New_York")
    ch = month_chunks(s, e)
    assert ch[0][0] == s and ch[-1][1] == e
    assert [c[0].month for c in ch] == [1, 2, 3, 4]
    assert all(a[1] == b[0] for a, b in zip(ch, ch[1:], strict=False))


# ------------------------------------------------------------------------------- yahoo
def _yahoo_frame():
    """Hand-made yfinance output: raw closes 100,102,104,52(after a 2:1 split),53,54.

    Yahoo reports OHLC split-adjusted, so pre-split Close is raw/2. A $1 dividend goes ex on
    day 5 (raw close day 4 = 53 -> dividend factor 1 - 1/53 for all earlier days).
    """
    idx = pd.bdate_range("2024-01-01", periods=6)
    raw = np.array([100, 102, 104, 52, 53, 54.0])
    split = np.array([0, 0, 0, 2, 0, 0.0])
    after = np.array([2, 2, 2, 1, 1, 1.0])               # product of later splits
    close = raw / after                                 # split-adjusted, as Yahoo returns it
    div_f = np.where(np.arange(6) < 5, 1 - 1 / 53, 1.0)  # ex-date = day 5
    df = pd.DataFrame({
        "Open": close - 0.5, "High": close + 1, "Low": close - 1, "Close": close,
        "Adj Close": close * div_f, "Volume": [2e6, 2e6, 2e6, 1e6, 1e6, 1e6],
        "Dividends": [0, 0, 0, 0, 0, 1.0], "Stock Splits": split}, index=idx)
    return df, raw, div_f


def test_yahoo_adjustment_arithmetic_split_and_dividend():
    df, raw, div_f = _yahoo_frame()
    out = yahoo_to_canonical(df)
    assert list(out.columns) == store.DAILY_COLS
    np.testing.assert_allclose(out["close_raw"], raw)
    np.testing.assert_allclose(out["close"], df["Adj Close"])
    # one factor per day for all of OHLC
    np.testing.assert_allclose(out["open"] / out["close"], df["Open"] / df["Close"])
    np.testing.assert_allclose(out["high"], (df["Close"] + 1) * div_f)
    # the split leaves no jump in the adjusted series, the dividend only a tiny one
    r = out["close"].pct_change().dropna()
    assert r.iloc[2] == pytest.approx(0.0)        # split day: raw 104 -> 52, adjusted flat
    assert r.abs().max() < 0.05
    # total return across the dividend: (54 + 0) / 53 * ... equals adjusted return
    assert out["close"].iloc[5] / out["close"].iloc[4] == pytest.approx(54 / (53 - 1))
    assert out["volume"].iloc[0] == 2e6           # Yahoo volume is already split-adjusted
    assert store.canonical_daily(out).shape == (6, 6)


class FakeYahoo(YahooProvider):
    def __init__(self, responses, **kw):
        super().__init__(sleep=lambda s: self.sleeps.append(s), **kw)
        self.sleeps, self.calls, self.responses = [], [], list(responses)

    def _download(self, symbols, start, end):
        self.calls.append(list(symbols))
        frames, limited = self.responses.pop(0)
        avail = {s: frames[s] for s in symbols if s in frames}
        if not avail:
            return pd.DataFrame(), limited
        raw = pd.concat(avail, axis=1)              # columns (Ticker, Price): group_by=ticker
        return raw, limited


def test_yahoo_batches_retry_on_rate_limit_and_skip_missing():
    f, _, _ = _yahoo_frame()
    resp = [({"AAA": f}, True),                 # batch 1: rate limited, BRK-B missing
            ({"BRK-B": f}, False),              # retry: BRK-B arrives
            ({}, False)]                        # batch 2: DEAD has no data, not rate limited
    p = FakeYahoo(resp, batch_size=2, backoff=10, pause=1)
    got = dict(p.daily(["AAA", "BRK.B", "DEAD"], "2024-01-01"))
    assert set(got) == {"AAA", "BRK.B"}
    assert p.calls == [["AAA", "BRK-B"], ["BRK-B"], ["DEAD"]]
    assert p.sleeps == [10, 1]                  # backoff, then the polite pause between batches
    assert "DEAD" in p.errors and "BRK.B" not in p.errors


# ------------------------------------------------------------------------------ alpaca
class FakeAlpaca(AlpacaProvider):
    def __init__(self, **kw):
        super().__init__(api_key="x", secret_key="y", sleep=lambda s: None,
                         now=lambda: pd.Timestamp("2024-03-12 15:00", tz="UTC"), **kw)
        self.requests = []

    def _get_bars(self, symbols, start, end, timeframe, adjustment):
        self.requests.append((tuple(symbols), start, end, timeframe, adjustment))
        if timeframe == "1Min":
            idx = pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="1min",
                                inclusive="left")
            idx = idx[(idx.day_of_week < 5)]
            idx = idx[::7]                       # keep it light
            df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0,
                               "volume": 10.0, "trade_count": 1.0, "vwap": 1.0},
                              index=pd.MultiIndex.from_product([symbols, idx],
                                                               names=["symbol", "timestamp"]))
            return df
        days = pd.bdate_range("2024-01-02", "2024-01-05")
        ts = days.tz_localize("America/New_York").tz_convert("UTC")   # 05:00Z in winter
        rows = []
        for s in symbols:
            if s == "DEAD":
                continue
            px = 100.0 if adjustment == "raw" else 90.0
            rows.append(pd.DataFrame({"open": px, "high": px, "low": px, "close": px,
                                      "volume": 5.0}, index=pd.MultiIndex.from_product(
                [[s], ts], names=["symbol", "timestamp"])))
        return pd.concat(rows) if rows else pd.DataFrame()


def test_alpaca_intraday_month_chunks_end_cap_and_session(tmp_path):
    p = FakeAlpaca()
    chunks = list(p.intraday("QQQ", "2024-01-30", None, "US"))
    reqs = p.requests
    assert all(r[3] == "1Min" and r[4] == "split" for r in reqs)
    assert reqs[0][1] == pd.Timestamp("2024-01-30", tz="America/New_York")
    assert [r[1].month for r in reqs] == [1, 2, 3]
    # end capped at now - 20 minutes (free plan: no SIP data for the last 15 minutes)
    assert reqs[-1][2] == pd.Timestamp("2024-03-12 14:40", tz="UTC")
    for c in chunks:
        store.write_intraday("QQQ", c, "US", tmp_path)
    bars = store.read_intraday_1min("QQQ", store=tmp_path)
    t = bars.index
    assert ((t.hour * 60 + t.minute) >= 570).all() and ((t.hour * 60 + t.minute) < 960).all()
    with pytest.raises(ValueError):
        list(p.intraday("SAP", "2024-01-01", None, "EU"))


def test_alpaca_daily_combines_adjusted_and_raw():
    p = FakeAlpaca()
    got = dict(p.daily(["SPY", "BRK-B", "DEAD"], "2024-01-01"))
    assert set(got) == {"SPY", "BRK-B"}
    df = got["BRK-B"]
    assert df.index[0] == pd.Timestamp("2024-01-02")
    assert (df["close"] == 90).all() and (df["close_raw"] == 100).all()
    assert ("BRK.B" in p.requests[0][0]) and p.requests[0][4] == "all"
    assert p.requests[1][4] == "raw"
    assert "DEAD" in p.errors


def test_alpaca_requires_keys(monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ALPACA_API_KEY"):
        AlpacaProvider()._client()
    with pytest.raises(MissingCredentials):
        AlpacaProvider().check_ready()
    AlpacaProvider(api_key="k", secret_key="s").check_ready()


@pytest.mark.parametrize("exc,calls", [
    (MissingCredentials("no keys"), 1),
    (RuntimeError('{"message": "forbidden."}'), 1),
    (RuntimeError("subscription does not permit querying recent SIP data"), 1),
    (TimeoutError("read timed out"), 3),           # transient: retried, then raised
])
def test_alpaca_retries_only_transient_errors(exc, calls):
    sleeps = []

    class Failing(AlpacaProvider):
        n = 0

        def _get_bars(self, *a):
            Failing.n += 1
            raise exc
    p = Failing(api_key="k", secret_key="s", max_retries=2, sleep=sleeps.append)
    with pytest.raises(type(exc)):
        p._get_with_retry(["QQQ"], None, None, "1Min", "split")
    assert Failing.n == calls and len(sleeps) == calls - 1


def test_alpaca_bars_real_layout_premarket_dropped_by_store(tmp_path):
    """BarSet.df as returned live: MultiIndex (symbol, timestamp UTC), extra trade_count/vwap,
    extended hours from 04:00 to 20:00 New York time."""
    ts = pd.date_range("2024-11-01 08:00", "2024-11-02 00:59", freq="1min", tz="UTC")
    df = pd.DataFrame({"open": 486.0, "high": 486.5, "low": 485.5, "close": 486.2,
                       "volume": 100.0, "trade_count": 3.0, "vwap": 486.1},
                      index=pd.MultiIndex.from_product([["QQQ"], ts],
                                                       names=["symbol", "timestamp"]))
    out = bars_to_frame(df, "QQQ")
    assert list(out.columns) == ["open", "high", "low", "close", "volume"]
    store.write_intraday("QQQ", out, "US", tmp_path)
    b = store.read_intraday_1min("QQQ", store=tmp_path)
    assert len(b) == 390
    assert b.index[0] == pd.Timestamp("2024-11-01 09:30") and \
        b.index[-1] == pd.Timestamp("2024-11-01 15:59")


# --------------------------------------------------------------------------- dukascopy
class FakeDuka(DukascopyProvider):
    def __init__(self):
        super().__init__(sleep=lambda s: None,
                         now=lambda: pd.Timestamp("2024-04-03 12:00", tz="UTC"))
        self.calls = []

    def _fetch(self, instrument, start, end):
        self.calls.append((instrument, start, end))
        idx = pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="1min",
                            inclusive="left", name="timestamp")
        return pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 3.0,
                             "time_unit": "minute", "interval": 1}, index=idx)


def test_dukascopy_instrument_tz_and_session(tmp_path):
    p = FakeDuka()
    for c in p.intraday("^GDAXI", "2024-03-27", None, "EU"):
        store.write_intraday("^GDAXI", c, "EU", tmp_path)
    assert {c[0] for c in p.calls} == {"DEU.IDX-EUR"}
    assert all(c[1].tzinfo is not None for c in p.calls)
    b = store.read_intraday("^GDAXI", interval="5min", market="EU", store=tmp_path)
    for d in ("2024-03-28", "2024-04-02"):      # either side of the EU DST switch
        g = b[b.index.normalize() == pd.Timestamp(d)]
        assert g.index[0].strftime("%H:%M") == "09:00" and g.index[-1].strftime("%H:%M") == "17:25"
    assert b.index.day_of_week.max() < 5
    assert "CFD" in p.notes["intraday_eu"]


def test_dukascopy_instrument_constant_exists_in_installed_package():
    inst = pytest.importorskip("dukascopy_python.instruments")
    assert inst.I_DEU_IDX_EUR == "DEU.IDX-EUR"
    assert inst.INSTRUMENT_CODE_TO_DATA[inst.I_DEU_IDX_EUR]["name"] == "DEU.IDX/EUR"


# ------------------------------------------------------------------------------ csvdir
def test_csvdir_per_ticker_files_and_stooq_format(tmp_path):
    (tmp_path / "aapl.us.txt").write_text(
        "<TICKER>,<PER>,<DATE>,<TIME>,<OPEN>,<HIGH>,<LOW>,<CLOSE>,<VOL>,<OPENINT>\n"
        "AAPL.US,D,20240102,000000,10,11,9,10.5,1000,0\n"
        "AAPL.US,D,20240103,000000,10.5,12,10,11.5,1100,0\n")
    (tmp_path / "MSFT.csv").write_text(
        "Date,Open,High,Low,Close,Volume\n2024-01-02,1,2,0.5,1.5,10\n")
    p = CsvDirProvider(tmp_path, strip_suffix=".US")
    got = dict(p.daily(None))
    assert set(got) == {"AAPL", "MSFT"}
    a = got["AAPL"]
    assert a.index[0] == pd.Timestamp("2024-01-02") and a["close"].iloc[-1] == 11.5
    assert (a["close_raw"] == a["close"]).all()       # adjusted file without a raw column
    store.write_daily("AAPL", a, tmp_path / "store")


def test_csvdir_long_file_with_mapping_and_unadjusted_prices(tmp_path):
    f = tmp_path / "export.csv"
    f.write_text("Security,Dt,PX_OPEN,PX_HIGH,PX_LOW,PX_LAST,Adj,PX_VOLUME\n"
                 "AAPL US Equity,2024-01-02,10,11,9,10,5,100\n"
                 "AAPL US Equity,2024-01-03,10,11,9,10,5,100\n"
                 "MSFT US Equity,2024-01-02,20,21,19,20,20,50\n")
    mapping = parse_mapping("Dt=date,PX_OPEN=open,PX_HIGH=high,PX_LOW=low,PX_LAST=close,"
                            "Adj=adj_close,PX_VOLUME=volume")
    p = CsvDirProvider(f, mapping=mapping, ticker_column="Security", adjusted=False,
                       strip_suffix=" US EQUITY")
    got = dict(p.daily(None))
    assert set(got) == {"AAPL", "MSFT"}
    a = got["AAPL"]
    assert (a["close"] == 5).all() and (a["close_raw"] == 10).all() and (a["high"] == 5.5).all()


def test_csvdir_intraday_end_labels_and_timezone(tmp_path):
    f = tmp_path / "QQQ.csv"
    rows = ["timestamp,open,high,low,close,volume"]
    for t in pd.date_range("2024-03-11 09:31", "2024-03-11 16:00", freq="1min"):
        rows.append(f"{t},1,1,1,1,1")
    f.write_text("\n".join(rows))
    p = CsvDirProvider(tmp_path, bar_label="end")
    for c in p.intraday("QQQ", market="US"):
        store.write_intraday("QQQ", c, "US", tmp_path / "s")
    b = store.read_intraday_1min("QQQ", store=tmp_path / "s")
    assert b.index[0] == pd.Timestamp("2024-03-11 09:30") and len(b) == 390


# --------------------------------------------------------------------------- bloomberg
def test_bloomberg_conversions_without_a_terminal():
    assert to_bbg("AAPL") == "AAPL US Equity"
    assert to_bbg("BRK-B") == "BRK/B US Equity"
    assert to_bbg("^GDAXI") == "DAX Index"
    assert to_bbg("X", {"X": "X LN Equity"}) == "X LN Equity"
    long = pd.DataFrame({
        "ticker": ["AAPL US Equity"] * 4, "date": ["2024-01-02"] * 2 + ["2024-01-03"] * 2,
        "field": ["PX_LAST", "PX_VOLUME"] * 2, "value": ["10", "100", "11", "120"]})
    raw = pd.DataFrame({"ticker": ["AAPL US Equity"] * 2, "date": ["2024-01-02", "2024-01-03"],
                        "field": ["PX_LAST"] * 2, "value": ["40", "44"]})
    w = bdh_to_wide(long)["AAPL US Equity"]
    out = bdh_to_canonical(w, bdh_to_wide(raw)["AAPL US Equity"])
    assert list(out["close"]) == [10, 11] and list(out["close_raw"]) == [40, 44]
    assert list(out.columns) == ["open", "high", "low", "close", "volume", "close_raw"]
    ib = bdib_to_frame(pd.DataFrame({"time": pd.date_range("2024-01-02 14:30", periods=3,
                                                           freq="1min", tz="UTC"),
                                     "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}),
                       "US")
    assert ib.index.tz is not None and len(ib) == 3


def test_bloomberg_gives_install_hint_when_unavailable():
    p = get_provider("bloomberg")
    try:
        p._blp()
    except RuntimeError as exc:
        assert "pip install xbbg" in str(exc)


def test_dukascopy_real_frame_layout():
    """dukascopy_python.to_dataframe output as seen live: index 'timestamp' datetime64[us, UTC],
    extra time_unit/interval columns, fractional volume, prices at index level."""
    idx = pd.DatetimeIndex(["2024-10-25 06:59", "2024-10-25 07:00", "2024-10-28 08:00"],
                           tz="UTC", name="timestamp").as_unit("us")
    raw = pd.DataFrame({"open": [19410.6, 19401.6, 19525.7], "high": [19411.0, 19413.0, 19530.0],
                        "low": [19400.0, 19399.0, 19520.0], "close": [19403.1, 19412.1, 19528.8],
                        "volume": [0.0028, 0.0049, 0.0012], "time_unit": "TimeUnit.MINUTE",
                        "interval": 1}, index=idx)
    out = candles_to_frame(raw)
    assert list(out.columns) == ["open", "high", "low", "close", "volume"]
    local = out.tz_convert("Europe/Berlin").index.strftime("%Y-%m-%d %H:%M").tolist()
    # summer time on 25 Oct (UTC+2), winter time on 28 Oct (UTC+1): both are the 09:00 open
    assert local == ["2024-10-25 08:59", "2024-10-25 09:00", "2024-10-28 09:00"]
