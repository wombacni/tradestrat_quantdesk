"""Offline end-to-end: `fetch_data.py all` with fake providers -> pipeline --source local,
pack/unpack round trip, quality checks."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import bundle, fetch, pipeline, quality, store
from quantdesk.providers import DAILY, INTRADAY_EU, INTRADAY_US

FIX = Path(__file__).parent / "fixtures"


class FakeProvider:
    """Deterministic data for any ticker; 'DEAD*' tickers have none."""

    name = "fake"
    supports = frozenset({DAILY, INTRADAY_US, INTRADAY_EU})

    def __init__(self, sessions: int = 40, **_):
        self.errors, self.notes = {}, {DAILY: "fake daily", INTRADAY_EU: "fake CFD"}
        self.sessions = sessions
        self.daily_calls = []

    def daily(self, tickers, start, end=None):
        self.daily_calls.append((list(tickers), start))
        full = pd.bdate_range("2015-01-01", "2026-12-11")      # one history, whatever is asked
        idx = full[full >= start]
        for t in tickers:
            if t.startswith("DEAD"):
                self.errors[t] = "delisted"
                continue
            rng = np.random.default_rng(sum(map(ord, t)))
            c = 50 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, len(full))))
            yield t, pd.DataFrame({"open": c * 0.999, "high": c * 1.01, "low": c * 0.99,
                                   "close": c, "volume": rng.uniform(1e6, 5e6, len(full)),
                                   "close_raw": c * 1.1}, index=full).loc[idx]

    def intraday(self, symbol, start, end, market):
        tz = "Europe/Berlin" if market == "EU" else "America/New_York"
        days = pd.bdate_range(end="2026-12-11", periods=self.sessions)
        rng = np.random.default_rng(5)
        px = 100.0
        for _month, mdays in pd.Series(days, index=days).groupby(days.to_period("M")):
            parts = []
            for d in mdays:
                idx = pd.date_range(f"{d.date()} 07:00", f"{d.date()} 18:00", freq="1min",
                                    inclusive="left", tz=tz).tz_convert("UTC")
                r = rng.normal(0, 0.0004, len(idx))
                c = px * np.exp(np.cumsum(r))
                px = c[-1]
                parts.append(pd.DataFrame({"open": c, "high": c * 1.0003, "low": c * 0.9997,
                                           "close": c, "volume": 100.0}, index=idx))
            yield pd.concat(parts)


def fake_get(url):
    if "nasdaqlisted" in url:
        return (FIX / "nasdaqlisted_sample.txt").read_text()
    if "otherlisted" in url:
        return (FIX / "otherlisted_sample.txt").read_text()
    if "fred" in url:
        return "observation_date,DTB3\n2024-01-02,5.2\n2024-01-03,.\n2024-01-04,5.21\n"
    if "github" in url and "contents" in url:
        raise OSError("api blocked")
    if "githubusercontent" in url:
        return (FIX / "sp500_components_sample.csv").read_text()
    raise OSError(f"blocked: {url}")          # iShares etc.


@pytest.fixture(scope="module")
def filled_store(tmp_path_factory):
    root = tmp_path_factory.mktemp("store")
    strat = yaml.safe_load(open("config/strategies.yaml"))
    tick = {"SPY", "QQQ"}
    for s in strat["strategies"]:
        p = s["params"]
        tick.update(p.get("universe", []))
        for a, b in p.get("pairs", []):
            tick.update([a, b])
    uf = root.parent / "universe_user.csv"
    pd.DataFrame({"ticker": sorted(tick) + ["DEAD1"]}).to_csv(uf, index=False)
    cfg = yaml.safe_load(open("config/data.yaml"))
    cfg["etfs"], cfg["indices"], cfg["extra_tickers"] = ["SPY", "XLK", "XLF"], ["^VIX"], []
    cfgf = root.parent / "data_test.yaml"
    cfgf.write_text(yaml.safe_dump(cfg))
    provs = {}

    def factory(name, **kw):
        provs.setdefault(name, FakeProvider())
        return provs[name]
    rc = fetch.main(["all", "--store", str(root), "--config", str(cfgf), "--start", "2019-01-01",
                     "--universe-file", str(uf)], provider_factory=factory, get=fake_get)
    assert rc == 0
    return root, cfgf, factory, provs


def test_fetch_all_fills_store(filled_store):
    root, _, _, provs = filled_store
    assert "AAPL" in store.list_daily(root) and "XOM" in store.list_daily(root)
    assert set(store.list_intraday(root)) == {"QQQ", "SPY", "^GDAXI"}
    man = store.read_manifest(root)["datasets"]
    assert man["intraday/^GDAXI"]["market"] == "EU" and man["daily"]["provider"] == "fake"
    assert man["sp500_membership"]["tickers"] > 3 and man["rates"]["rows"] == 2
    fails = pd.read_csv(root / "meta" / "failures.csv")
    assert "DEAD1" in set(fails["ticker"])
    assert (root / "meta" / "quality.csv").exists()
    uni = store.read_universe(root)
    assert {"AAPL", "BRK-B", "SPY", "^VIX"} <= set(uni["ticker"])
    # DAX bars stored in Berlin time, 09:00-17:30
    dax = store.read_intraday_1min("^GDAXI", store=root)
    assert dax.index.min().strftime("%H:%M") == "09:00"
    assert dax.index.max().strftime("%H:%M") == "17:29"


def test_rerun_skips_up_to_date_and_resumes(filled_store):
    root, cfgf, factory, provs = filled_store
    fake = provs["yahoo"]
    n_before = len(fake.daily_calls)
    cfg = yaml.safe_load(cfgf.read_text())
    today = pd.Timestamp("2026-12-12")
    res = fetch.cmd_daily(cfg, ["AAPL", "NEWCO"], root, provider=fake, start="2019-01-01",
                          today=today)
    assert res["skipped"] == 1 and res["ok"] == ["NEWCO"]
    assert fake.daily_calls[n_before:] == [(["NEWCO"], "2019-01-01")]
    # stale ticker: incremental fetch from (last date - overlap), history kept
    old = store.read_daily_one("XOM", root)
    store._atomic_write_parquet(old.iloc[:-30].astype("float32"), store.daily_path("XOM", root))
    res = fetch.cmd_daily(cfg, ["XOM"], root, provider=fake, start="2019-01-01", today=today)
    assert res["ok"] == ["XOM"]
    start = fake.daily_calls[-1][1]
    assert pd.Timestamp(start) < old.index[-31] and pd.Timestamp(start) > old.index[-60]
    new = store.read_daily_one("XOM", root)
    assert new.index.min() == old.index.min() and len(new) == len(old)
    # an earlier start than ever requested back-fills once, then the ticker is up to date
    res = fetch.cmd_daily(cfg, ["AAPL"], root, provider=fake, start="2015-01-01", today=today)
    assert res["ok"] == ["AAPL"] and fake.daily_calls[-1] == (["AAPL"], "2015-01-01")
    assert store.read_daily_one("AAPL", root).index.min() == pd.Timestamp("2015-01-01")
    res = fetch.cmd_daily(cfg, ["AAPL"], root, provider=fake, start="2015-01-01", today=today)
    assert res["skipped"] == 1


def test_needs_backfill_rules():
    first = pd.Timestamp("2024-11-01")
    assert fetch.needs_backfill("k", first, "2016-01-01", {}, 7)
    assert not fetch.needs_backfill("k", first, "2016-01-01", {"k": "2016-01-01"}, 7)
    assert fetch.needs_backfill("k", first, "2016-01-01", {"k": "2024-11-01"}, 7)
    assert not fetch.needs_backfill("k", pd.Timestamp("2016-01-04"), "2016-01-01", {}, 7)
    assert not fetch.needs_backfill("k", None, "2016-01-01", {}, 7)


def test_pipeline_source_local(filled_store, tmp_path, monkeypatch):
    root, *_ = filled_store
    monkeypatch.setenv("QUANTDESK_STORE", str(root))
    monkeypatch.setattr("sys.argv", ["pipeline", "--source", "local", "--out", str(tmp_path)])
    pipeline.main()
    man = json.loads((tmp_path / "manifest.json").read_text())
    assert man["data_source"] == "local" and man["synthetic"] is False
    assert man["data_store"]["datasets"]["daily"]["provider"] == "fake"
    ids = {s["id"] for s in man["strategies"]}
    assert {"pairs_classic", "pullback_stocks_st", "open_us_orb", "open_eu_orb"} <= ids
    d = json.loads((tmp_path / "strategies" / "open_eu_orb.json").read_text())
    assert d["data_source"] == "local" and d["data_store"]["dataset"] == "intraday/^GDAXI"
    assert "CFD" in d["data_store"]["note"]


def test_load_panel_and_intraday_store_local(filled_store, monkeypatch):
    from quantdesk import data

    root, *_ = filled_store
    monkeypatch.setenv("QUANTDESK_STORE", str(root))
    p = data.load_panel(["AAPL", "SPY"], "2024-01-01", source="local")
    assert set(p) == set(data.PANEL_FIELDS) and list(p["close"].columns) == ["AAPL", "SPY"]
    bars = data.load_intraday_store("QQQ", "US", source="local")
    assert list(bars.columns) == ["open", "high", "low", "close", "volume"]
    assert bars.index.tz is None and bars.index[0].strftime("%H:%M") == "09:30"
    assert (bars.index.minute % 5 == 0).all()
    syn = data.load_panel(["AAA", "^VIX"], "2024-01-01", source="synthetic")
    assert (syn["high"] >= syn["low"]).all().all()
    assert (syn["close_raw"].iloc[0] > syn["close"].iloc[0]).all()
    assert syn["volume"]["^VIX"].isna().all()


def test_pack_unpack_round_trip(filled_store, tmp_path):
    root, *_ = filled_store
    files = bundle.pack(root, tmp_path / "bundle", part_size=200_000)   # force split parts
    names = {f.name for f in files}
    assert "bundle.json" in names and any(".part" in n for n in names)
    assert any(n.startswith("intraday_") for n in names)
    t = pd.read_parquet(bundle.join_parts(tmp_path / "bundle", "daily.parquet", tmp_path))
    assert list(t.columns) == ["date", "ticker", *store.DAILY_COLS]
    assert t["close"].dtype == "float32"
    assert t.equals(t.sort_values(["ticker", "date"]).reset_index(drop=True))
    new = tmp_path / "rebuilt"
    res = bundle.unpack(tmp_path / "bundle", new)
    assert res["daily"] == len(store.list_daily(root))
    for tk in store.list_daily(root):
        pd.testing.assert_frame_equal(pd.read_parquet(store.daily_path(tk, root)),
                                      pd.read_parquet(store.daily_path(tk, new)), check_exact=True)
    for sym in store.list_intraday(root):
        assert store.intraday_years(sym, root) == store.intraday_years(sym, new)
        for y in store.intraday_years(sym, root):
            f = f"{y}.parquet"
            pd.testing.assert_frame_equal(pd.read_parquet(store.intraday_dir(sym, root) / f),
                                          pd.read_parquet(store.intraday_dir(sym, new) / f),
                                          check_exact=True, check_names=False)
    assert (new / "meta" / "manifest.json").read_text() == \
        (root / "meta" / "manifest.json").read_text()
    # a corrupted part is detected
    part = next(p for p in (tmp_path / "bundle").iterdir() if ".part" in p.name)
    part.write_bytes(part.read_bytes()[:-1])
    with pytest.raises(ValueError, match="checksum"):
        bundle.unpack(tmp_path / "bundle", tmp_path / "again")


def test_release_command():
    cmd = bundle.release_command("data/bundle", "wombacni/tradestrat_quantdesk", "data-v1")
    assert cmd.startswith("gh release create data-v1 data/bundle/* --repo "
                          "wombacni/tradestrat_quantdesk --title")


def test_status_and_import_csv(filled_store, tmp_path):
    root, *_ = filled_store
    txt = fetch.cmd_status(root)
    assert "daily:" in txt and "intraday ^GDAXI" in txt
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "ZZZ.csv").write_text("Date,Close,Volume\n2024-01-02,5,1\n2024-01-03,6,2\n")
    res = fetch.cmd_import_csv(str(tmp_path / "in"), "daily", tmp_path / "s2")
    assert res["ok"] == ["ZZZ"]
    df = store.read_daily_one("ZZZ", tmp_path / "s2")
    assert list(df["close"]) == [5, 6] and (df["open"] == df["close"]).all()


# ------------------------------------------------------------------------------ quality
def test_quality_flags():
    idx = pd.bdate_range("2024-01-01", periods=300)
    c = pd.Series(100.0, index=idx)
    c.iloc[100] = 300                     # +200 % with no corporate action
    df = pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
                       "volume": 1e6, "close_raw": c})
    df.iloc[50, df.columns.get_loc("high")] = 50          # high < low
    df.iloc[60, df.columns.get_loc("close_raw")] = -1     # non-positive
    df.iloc[200:215, df.columns.get_loc("volume")] = 0    # zero-volume run
    issues = {r["issue"]: r for r in quality.check_daily(
        "X", df, newest=idx[-1] + pd.offsets.BDay(10))}
    assert {"big_move", "high_below_low", "non_positive_price", "zero_volume_run",
            "stale"} <= set(issues)
    assert "short_history" not in issues
    assert issues["big_move"]["count"] == 1        # +200 %; the -67 % back is below 80 %
    assert quality.check_daily("^VIX", df.assign(volume=0.0).iloc[:100])[-1]["issue"] == \
        "short_history"


def test_intraday_resume_and_backfill(tmp_path):
    class Rec(FakeProvider):
        def __init__(self):
            super().__init__(sessions=3)
            self.ranges = []

        def intraday(self, symbol, start, end, market):
            self.ranges.append((start, end))
            yield from super().intraday(symbol, start, end, market)
    rec = Rec()
    cfg = {"intraday": {"us": {"provider": "x", "start": "2024-11-01", "symbols": ["QQQ"]}}}
    fetch.cmd_intraday(cfg, ["us"], tmp_path, lambda name, **kw: rec)
    assert rec.ranges == [("2024-11-01", None)]
    last = store.last_intraday_ts("QQQ", tmp_path)
    cfg["intraday"]["us"]["start"] = "2016-01-01"          # full run after a smoke test
    fetch.cmd_intraday(cfg, ["us"], tmp_path, lambda name, **kw: rec)
    first = store.read_intraday_1min("QQQ", store=tmp_path).index.min()
    assert rec.ranges[1:] == [("2016-01-01", first.strftime("%Y-%m-%d")),
                              (last.strftime("%Y-%m-%d"), None)]
    fetch.cmd_intraday(cfg, ["us"], tmp_path, lambda name, **kw: rec)
    assert rec.ranges[-1] == (last.strftime("%Y-%m-%d"), None) and len(rec.ranges) == 4


def test_intraday_without_credentials_is_skipped_not_marked_done(tmp_path, monkeypatch):
    """No Alpaca keys: the US region is skipped at once (no retries), other regions run, the
    skip is listed in failures.csv, and a later run with keys fetches the full range."""
    from quantdesk.providers.alpaca import AlpacaProvider

    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    sleeps = []
    eu = FakeProvider(sessions=3)

    def factory(name, **kw):
        if name == "alpaca":
            return AlpacaProvider(sleep=sleeps.append, **kw)
        return eu
    cfg = {"intraday": {"us": {"provider": "alpaca", "feed": "sip", "start": "2024-11-01",
                               "symbols": ["QQQ", "SPY"]},
                        "eu": {"provider": "dukascopy", "start": "2024-11-01",
                               "symbols": ["^GDAXI"]}}}
    res = fetch.cmd_intraday(cfg, ["us", "eu"], tmp_path, factory)
    assert sleeps == [] and "QQQ" not in res and res["^GDAXI"] > 0
    assert store.list_intraday(tmp_path) == ["^GDAXI"]
    fails = pd.read_csv(tmp_path / "meta" / "failures.csv")
    skipped = fails[fails["reason"].str.startswith("skipped")]
    assert set(skipped["ticker"]) == {"QQQ", "SPY"}
    assert set(fetch.load_starts(tmp_path)) == {"intraday/^GDAXI"}

    class Keyed(FakeProvider):                 # keys present now
        def __init__(self):
            super().__init__(sessions=3)
            self.ranges = []

        def check_ready(self):
            pass

        def intraday(self, symbol, start, end, market):
            self.ranges.append((symbol, start, end))
            yield from super().intraday(symbol, start, end, market)
    us = Keyed()
    fetch.cmd_intraday(cfg, ["us"], tmp_path, lambda name, **kw: us)
    assert us.ranges == [("QQQ", "2024-11-01", None), ("SPY", "2024-11-01", None)]
    fails = pd.read_csv(tmp_path / "meta" / "failures.csv")
    assert not fails["ticker"].isin(["QQQ", "SPY"]).any()      # cleared by the success


def test_daily_without_credentials_is_skipped(tmp_path, monkeypatch):
    from quantdesk.providers.alpaca import AlpacaProvider

    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    res = fetch.cmd_daily({}, ["AAPL"], tmp_path, provider=AlpacaProvider())
    assert res["missing_credentials"] and res["ok"] == [] and store.list_daily(tmp_path) == []
