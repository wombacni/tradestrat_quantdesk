"""Alpaca minute archive: plan, resumable pull, events and loader, on made-up data (no network)."""

import importlib.util
import json
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import minute_archive as ma
from quantdesk import minute_store as ms
from quantdesk.providers import alpaca as al

_P = Path(__file__).resolve().parent.parent / "scripts" / "data" / "alpaca_minutes.py"
_spec = importlib.util.spec_from_file_location("alpaca_minutes", _P)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

T = pd.Timestamp
TODAY = T("2020-04-15")


class FakeProvider:
    """Serves one bar at 10:00 on every weekday, price = the symbol's own number."""

    price = {"FB": 1.0, "META": 2.0, "AAA": 5.0}

    def __init__(self, fail=()):
        self.calls, self.requests, self.limited, self.fail = [], 0, 0, set(fail)

    def check_ready(self):
        pass

    def raw_minute_bars(self, symbol, start, end, asof=None):
        self.calls.append((symbol, str(start.date()), str(end.date()), asof))
        self.requests += 1
        if start.year in self.fail:
            raise ConnectionError("made up")
        days = pd.bdate_range(start, min(end, TODAY) - pd.Timedelta(days=1))
        p = self.price[symbol]
        return pd.DataFrame({"ts": days + pd.Timedelta(hours=10), "open": p, "high": p, "low": p,
                             "close": p, "volume": 100, "trades": 1, "vwap": p})


def one(label="AAA", a="2019-11-01", b=None):
    return ma.Series(label, "stock", "", [(label, T(a), T(b) if b else ma.FAR)])


def run(prov, s, store, today=TODAY, **kw):
    return ma.pull(prov, [s], store, workers=2, now=lambda: today, **kw)


# ------------------------------------------------------------------------------------- resume
def test_second_run_pulls_only_the_open_months(tmp_path):
    p, s = FakeProvider(), one()
    r = run(p, s, tmp_path)
    assert r["why"] == "finished" and r["months"] == 6 and len(p.calls) == 2      # one per year
    st = json.loads(ma.state_path("AAA", tmp_path).read_text())["months"]
    assert st["2020-03"]["complete"] and not st["2020-04"]["complete"]
    assert run(p, s, tmp_path)["years"] == 0                       # same day: nothing to do
    run(p, s, tmp_path, today=TODAY + pd.Timedelta(days=1))
    assert len(p.calls) == 3 and p.calls[-1][1] == "2020-04-01"    # the running month only
    df = pd.read_parquet(ma.label_dir("AAA", tmp_path) / "2020.parquet")
    assert df["ts"].is_unique and df["ts"].is_monotonic_increasing
    assert df["ts"].dt.month.unique().tolist() == [1, 2, 3, 4]     # earlier months kept


def test_failed_year_stays_missing_and_is_pulled_later(tmp_path):
    s = one()
    r = run(FakeProvider(fail=[2019]), s, tmp_path)
    assert [f["year"] for f in r["failed"]] == [2019] and r["years_left"] == 1
    p = FakeProvider()
    assert run(p, s, tmp_path)["years"] == 1 and p.calls[0][1] == "2019-11-01"


def test_stop_and_time_limit_end_the_run_cleanly(tmp_path):
    stop = threading.Event()
    stop.set()
    assert run(FakeProvider(), one(), tmp_path, stop=stop)["why"] == "interrupted"
    r = run(FakeProvider(), one(), tmp_path, max_hours=-1)
    assert r["why"] == "time limit" and r["years_left"] == 2


def test_empty_months_are_done_and_counted(tmp_path):
    p = FakeProvider()
    p.raw_minute_bars = lambda *a, **k: al.raw_bars_to_frame([])
    run(p, one(), tmp_path)
    assert ma.missing_months(one(), ma.read_state(one(), tmp_path), TODAY) == {}
    m = ma.manifest([one()], "sip", tmp_path)
    assert m.loc[0, "rows"] == 0 and m.loc[0, "months_empty"] == 6


def test_changed_definition_starts_again(tmp_path):
    run(FakeProvider(), one(), tmp_path)
    s = one(a="2020-01-10")
    assert ma.read_state(s, tmp_path)["months"] == {}
    assert not list(ma.label_dir("AAA", tmp_path).glob("*.parquet"))


# -------------------------------------------------------------------------- renames and cuts
CH = pd.DataFrame({"old": ["FB", "FI", "BHGE"], "new": ["META", "FISV", "BKR"],
                   "start": pd.to_datetime(["2013-12-23", "2023-06-07", "2017-07-03"]),
                   "end": pd.to_datetime(["2022-06-09", "2025-11-11", "2019-10-18"])})
START = T("2016-01-01")


def test_tape_parts_follow_the_renames():
    f = [x[0] for x in ma.tape_parts("FISV", START, CH, own=True)]
    assert f == ["FISV", "FI", "FISV"]
    b = ma.tape_parts("BKR", START, CH, own=False)     # BKR was not its symbol before BHGE
    assert [x[0] for x in b] == ["BHGE", "BKR"] and b[0][1] == T("2017-07-03")
    o = ma.tape_parts("AXON", START, CH, True, [["AAXN", None, "2021-01-26"],
                                                ["AXON", "2021-01-26", None]])
    assert o == [("AAXN", START, T("2021-01-26")), ("AXON", T("2021-01-26"), ma.FAR)]


def test_rename_is_joined_and_each_part_asked_as_of_its_own_time(tmp_path):
    s = ma.Series("META", "stock", "", [("FB", T("2020-01-01"), T("2020-02-10")),
                                        ("META", T("2020-02-10"), ma.FAR)])
    p = FakeProvider()
    run(p, s, tmp_path)
    assert p.calls == [("FB", "2020-01-01", "2020-02-10", "2020-02-09"),
                       ("META", "2020-02-10", "2020-05-01", "2020-04-14")]
    df = pd.read_parquet(ma.label_dir("META", tmp_path) / "2020.parquet").set_index("ts")["close"]
    assert (df[:"2020-02-09"] == 1).all() and (df["2020-02-10":] == 2).all()


def test_reused_symbol_is_cut_at_the_end_of_the_company():
    new = T("2026-12-11")
    old = pd.bdate_range("2011-01-03", "2018-11-02")
    later = pd.bdate_range("2024-01-02", "2026-12-11")       # another company, same symbol
    a, b = T("1996-01-02"), T("2018-11-06")
    assert ma.keep_span(a, b, later, old.append(later), START, new) == (START, T("2018-11-03"))
    assert ma.keep_span(a, b, later, later, START, new) == (START, b)      # no reference: the span
    # left the index, trades on: kept to today
    on = pd.bdate_range("2011-01-03", "2026-12-11")
    assert ma.keep_span(a, b, on, old[:0], START, new) == (START, ma.FAR)
    # listed in 2020, still a member
    ipo = pd.bdate_range("2020-12-10", "2026-12-11")
    assert ma.keep_span(T("2020-12-12"), ma.FAR, ipo, old[:0], START, new) == (ipo[0], ma.FAR)


def test_config_list():
    cfg = ma.load_config()
    names = [t for v in cfg["etfs"].values() for t in v]
    assert len(names) == len(set(names)) == 300
    assert {k.split("/")[0] for k in cfg["etfs"]} >= {"equity", "bond", "commodity", "currency",
                                                      "volatility", "real_estate"}
    assert all(isinstance(t, str) for t in names + cfg["sample"])


# --------------------------------------------------------------------------------- provider
def test_raw_bars_pages_and_time_zone():
    p = al.AlpacaProvider("k", "s", limiter=al.RateLimiter(1e9), sleep=lambda _: None,
                          now=lambda: T("2024-06-05", tz="UTC"))
    seen = []

    def page(path, params, version):
        seen.append(params)
        t = "2024-06-03T13:30:00Z" if "page_token" not in params else "2024-06-03T13:31:00Z"
        return {"bars": {"BRK.B": [{"t": t, "o": 1, "h": 2, "l": 1, "c": 2, "v": 10, "n": 3,
                                    "vw": 1.5}]},
                "next_page_token": None if "page_token" in params else "x"}

    p._get_json = page
    df = p.raw_minute_bars("BRK-B", T("2024-06-03"), T("2024-06-04"), "2024-06-03")
    assert df["ts"].tolist() == [T("2024-06-03 09:30"), T("2024-06-03 09:31")]
    assert seen[0]["adjustment"] == "raw" and seen[0]["asof"] == "2024-06-03"
    assert seen[0]["start"] == "2024-06-03T04:00:00Z" and seen[0]["end"] == "2024-06-04T03:59:59Z"


class Http(Exception):
    def __init__(self, status):
        super().__init__("x")
        self.status_code = status


def test_429_holds_everyone_until_the_reset_and_bad_requests_are_not_repeated():
    held = []
    lim = al.RateLimiter(1e9)
    lim.hold = held.append
    p = al.AlpacaProvider("k", "s", limiter=lim, sleep=lambda _: None, now=lambda: T(1000, unit="s",
                                                                                     tz="UTC"))
    p.rate = {"x-ratelimit-reset": "1012"}
    answers = iter([Http(429), {"ok": 1}])

    def page(*_):
        a = next(answers)
        if isinstance(a, Exception):
            raise a
        return a

    p._get_json = page
    assert p.get_page("/x", {}) == {"ok": 1} and held == [12.0] and p.limited == 1
    answers = iter([Http(422)])
    with pytest.raises(Http):
        p.get_page("/x", {})
    assert p.requests == 3


def test_limiter_spaces_requests():
    t = [0.0]
    lim = al.RateLimiter(60, burst=2, clock=lambda: t[0],
                         sleep=lambda s: t.__setitem__(0, t[0] + s))
    for _ in range(12):
        lim.take()
    assert t[0] == pytest.approx(10.0)               # 2 at once, then one a second
    lim.hold(30)
    lim.take()
    assert t[0] >= 40.0


# -------------------------------------------------------------------------------- events
def test_vendor_spin_off_filed_as_split_is_not_a_split():
    s = ma.Series("HON", "stock", "", [("HON", START, ma.FAR)])
    a = pd.DataFrame([
        {"type": "forward_splits", "symbol": "HON", "ex_date": "2018-10-01", "new_rate": 1011.0,
         "old_rate": 1000.0},
        {"type": "reverse_splits", "symbol": "HON", "ex_date": "2026-06-29", "new_rate": 1.0,
         "old_rate": 2.0},
        {"type": "forward_splits", "symbol": "XYZ", "ex_date": "2020-01-02", "new_rate": 2.0,
         "old_rate": 1.0}])
    v = cli.vendor_splits(a, s)
    assert v["kind"].tolist() == ["distribution", "split"]
    # the second one fell on the night of a spin-off: the store's step is both together
    ratio = pd.Series({T("2026-06-29"): 0.9535})
    m = cli.merge_steps(cli.dp.find_steps(pd.Series(dtype=float), pd.Series(dtype=float)), v, ratio)
    assert m["kind"].tolist() == ["split", "distribution"] and m["factor"][0] == 0.5
    assert m["factor"][1] == pytest.approx(1.907) and (m["expected"] == 0.9535).all()


def test_same_split_from_both_sources_counts_once():
    st = pd.DataFrame({"date": [T("2020-08-31")], "factor": [4.0], "kind": ["split"]})
    m = cli.merge_steps(st, st[["date", "factor", "kind"]], pd.Series({T("2020-08-31"): 4.0}))
    assert len(m) == 1


# ------------------------------------------------------------------------- loader source=alpaca
@pytest.fixture
def archive(tmp_path):
    b = ms.base_dir(tmp_path, "alpaca")
    ts = pd.to_datetime(["2023-12-29 15:59", "2024-07-03 09:29", "2024-07-03 12:59",
                         "2024-07-03 13:00", "2024-07-04 10:00", "2024-07-05 09:30"])
    px = np.array([398.0, 400.0, 404.0, 404.0, 1.0, 102.0])
    df = pd.DataFrame({"ts": ts, "open": px, "high": px + 1, "low": px - 1, "close": px,
                       "volume": [1, 5, 10, 900, 7, 40], "trades": 1, "vwap": px})
    for y, g in df.groupby(df["ts"].dt.year):
        ma.write_bars(ma.label_dir("AAA", tmp_path) / f"{y}.parquet", g)
    cli.dp.make_sessions(pd.DatetimeIndex(["2023-12-29", "2024-07-03", "2024-07-05"])).to_parquet(
        b / "sessions.parquet", index=False)
    pd.DataFrame([["AAA", T("2024-07-05"), "split", 4.0, "x"],
                  ["AAA", T("2024-07-05"), "new_company", np.nan, "x"],
                  ["BBB", T("2024-07-05"), "split", 9.0, "x"]], columns=cli.EVENT_COLS).to_parquet(
        b / "events.parquet", index=False)
    return tmp_path


def test_loader_alpaca(archive):
    adj = ms.read_bars("AAA", store=archive, source="alpaca")
    raw = ms.read_bars("AAA", store=archive, source="alpaca", adjusted=False)
    # early close: 13:00 is after the session; 4 July is no session at all
    assert raw["close"].tolist() == [398, 404, 102] and adj["close"].tolist() == [99.5, 101, 102]
    assert adj["volume"].tolist() == [4, 40, 40] and adj["segment"].tolist() == [0, 0, 1]
    assert list(adj) == [*ms.PRICES, "volume", "split_factor", "segment"]
    assert len(ms.read_bars("AAA", session="all", store=archive, source="alpaca")) == 5
    one_day = ms.read_bars("AAA", "2024-07-05", "2024-07-05", store=archive, source="alpaca")
    assert len(one_day) == 1
    assert ms.read_bars("AAA", "2030-01-01", store=archive, source="alpaca").empty
    assert ms.tickers(archive, "alpaca") == ["AAA"] and ms.available(archive, "alpaca")


def test_default_source_is_untouched(archive):
    assert not ms.available(archive)
    with pytest.raises(ms.MinuteDataMissing):
        ms.read_bars("AAA", store=archive)
    with pytest.raises(ValueError, match="source"):
        ms.read_bars("AAA", store=archive, source="other")


def test_fund_reference_undoes_the_split_adjustment(tmp_path):
    d = tmp_path / "ext" / "etf_daily" / "clean"
    d.mkdir(parents=True)
    days = pd.DatetimeIndex(["2021-03-01", "2021-03-02", "2021-03-03"], name="date")
    pd.DataFrame({"close": [40.0, 41.0, 42.0], "volume": 1.0, "split": [0.0, 15.0, 0.0],
                  "ticker": "SOXL"}, index=days).to_parquet(d / "daily.parquet")
    s = ma.Series("SOXL", "etf", "equity/leveraged_inverse", [("SOXL", START, ma.FAR)])
    src, r = cli.Reference([s], tmp_path).get(s, days)
    assert src == "fund set" and r["close_raw"].tolist() == [600.0, 41.0, 42.0]


# -------------------------------------------------------------------------------- group smid
def smid_store(root, monkeypatch):
    """A made-up panel: a symbol used twice (ZZ@2018 then ZZ), a company renamed from OLD to NEW
    (two labels), one series of the stock group (BIG) and one that was never on the lists."""
    days = pd.bdate_range("2016-01-04", "2020-03-31")
    price = pd.DataFrame(np.nan, index=days.rename("date"),
                         columns=["ZZ@2018", "ZZ", "OLD", "NEW", "BIG", "OTHER"])
    price.loc[:"2018-06-29", "ZZ@2018"] = 10.0
    price.loc["2019-03-01":, "ZZ"] = 20.0
    price.loc[:, ["OLD", "NEW", "BIG", "OTHER"]] = 30.0
    (root / "ext" / "us_panel").mkdir(parents=True)
    price.to_parquet(root / "ext" / "us_panel" / "price.parquet")
    u = root / ma.alpaca_daily.load_config()["universe"]
    u.mkdir(parents=True)
    rows = []
    for q in pd.date_range("2015-12-31", "2019-12-31", freq="QE"):
        for lab, a, b in [("ZZ@2018", "2015", "2018-06-01"), ("ZZ", "2019-03-01", "2021"),
                          ("OLD", "2015", "2019-01-01"), ("NEW", "2019-01-01", "2021"),
                          ("BIG", "2015", "2021")]:
            if T(a) <= q < T(b):
                rows.append(("S&P SmallCap 600", q, lab, q + pd.Timedelta(days=30)))
    pd.DataFrame(rows, columns=["index", "date", "label", "known_from"]).to_parquet(
        u / "membership.parquet")
    for lab, sym, asof in [("ZZ@2018", "ZZ", "2018-03-31"), ("ZZ", "ZZ", None),
                           ("OLD", "OLD", "2018-12-31"), ("NEW", "NEW", None)]:
        p = ma.alpaca_daily.state_path(lab, root)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"symbol": sym, "asof": asof}))
    other = [ma.Series("BIG", "stock", "", [("BIG", START, ma.FAR)])]
    monkeypatch.setattr(ma, "plan_funds", lambda *a: [])
    monkeypatch.setattr(ma, "plan_stocks", lambda *a: other)
    return days


def test_smid_series_follow_the_panel(tmp_path, monkeypatch):
    smid_store(tmp_path, monkeypatch)
    cfg = ma.load_config()
    s = {x.label: x for x in ma.plan(cfg, "smid", tmp_path)}
    assert sorted(s) == ["NEW", "OLD", "ZZ", "ZZ@2018"]
    # the earlier user of the symbol ends with its last trade, and is asked for as of its own time
    assert s["ZZ@2018"].parts == [("ZZ", T("2016-01-04"), T("2018-06-30"))]
    assert s["ZZ@2018"].asof == "2018-03-31"
    assert s["ZZ"].parts == [("ZZ", T("2019-03-01"), ma.FAR)] and s["ZZ"].asof is None
    assert s["OLD"].parts[0][0] == "OLD" and s["OLD"].asof == "2018-12-31"
    assert s["NEW"].parts[0][0] == "NEW" and s["NEW"].parts[0][2] == ma.FAR
    assert [x.label for x in ma.plan(cfg, "all", tmp_path)] == ["BIG"]
    assert [x.label for x in ma.plan(cfg, "smid", tmp_path, ["ZZ@2018"])] == ["ZZ@2018"]


def test_smid_pull_asof_actions_and_prepare(tmp_path, monkeypatch):
    days = smid_store(tmp_path, monkeypatch)
    cfg = ma.load_config()
    series = ma.plan(cfg, "smid", tmp_path, ["ZZ@2018"])
    p = FakeProvider()
    p.price = {"ZZ": 10.0}
    assert run(p, series[0], tmp_path)["why"] == "finished"
    assert {c[3] for c in p.calls} == {"2018-03-31"} and p.calls[-1][2] == "2018-06-30"
    asked = []
    p.corporate_actions = lambda syms, a, b: asked.extend(syms) or []
    ma.pull_actions(p, series, tmp_path, now=TODAY)
    assert asked == ["ZZ"]
    for kind in ("raw", "adj"):
        path = ma.alpaca_daily.bars_path("ZZ@2018", kind, tmp_path)
        ma.write_bars(path, pd.DataFrame({"ts": days, "open": 10.0, "high": 10.0, "low": 10.0,
                                          "close": 10.0, "volume": 100, "trades": 1,
                                          "vwap": 10.0}))
    pd.DataFrame([["ZZ@2018", T("2016-01-04"), T("2018-06-29")]],
                 columns=["label", "keep_from", "keep_to"]).to_parquet(
        ma.alpaca_daily.base(tmp_path) / "segments.parquet")
    monkeypatch.setattr(cli.store_mod, "trading_days", lambda *a, **k: days)
    for folder, name, frame in [
            ("us_stocks_delisted", "prices", {"date": days, "symbol": "Q", "close": 1.0,
                                              "volume": 1.0}),
            ("etf_daily", "daily", {"close": 1.0, "volume": 1.0, "split": 0.0, "ticker": "Q"})]:
        d = tmp_path / "ext" / folder / "clean"
        d.mkdir(parents=True)
        pd.DataFrame(frame, index=days).to_parquet(d / f"{name}.parquet")
    out = cli.prepare(ma.plan(cfg, "smid", tmp_path), cfg, tmp_path)    # the others: no bars yet
    assert "| smid | 1 |" in out
    cov = ms.coverage(tmp_path, "alpaca")
    assert cov.loc["ZZ@2018", "reference"] == "alpaca daily"
    assert cov.loc["ZZ@2018", "bar_gap_median"] == 0
    assert len(ms.read_bars("ZZ@2018", store=tmp_path, source="alpaca"))
