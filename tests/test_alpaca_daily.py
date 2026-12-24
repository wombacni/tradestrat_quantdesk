"""Alpaca daily bars: batches, resumable pull, spans by membership; made-up data, no network."""

from __future__ import annotations

import pandas as pd
import pytest

from quantdesk import alpaca_daily as ad
from quantdesk import store
from quantdesk.providers import alpaca as al

T = pd.Timestamp
DAYS = pd.bdate_range("2016-01-04", "2017-12-29")
CFG = {"start": "2016-01-01", "feed": "sip", "workers": 2, "batch": 2, "universe": "ext/u",
       "extra": []}
NOW = lambda: T("2018-01-02", tz=al.NY)  # noqa: E731


def bars(days, price=10.0):
    return pd.DataFrame({"ts": days, "open": price, "high": price, "low": price, "close": price,
                         "volume": 100, "trades": 1, "vwap": price})


class Http(Exception):
    def __init__(self, status):
        super().__init__("x")
        self.status_code = status


class Fake:
    requests = limited = 0

    def __init__(self, data, bad=()):
        self.data, self.bad, self.calls = data, set(bad), []

    def check_ready(self):
        pass

    def raw_daily_bars(self, symbols, start, end, adjustment, asof=None):
        self.calls.append((tuple(symbols), adjustment, asof))
        if self.bad & set(symbols):
            raise Http(400)
        return {s: self.data[s] for s in symbols if s in self.data}

    def corporate_actions(self, symbols, start, end):
        assert symbols is None
        return [{"type": "cash_mergers", "rate": "1.5", "ex_date": start}]


def test_batches_share_asof_and_never_hold_a_symbol_twice():
    names = [ad.Name("AAA", "AAA"), ad.Name("BBB", "BBB"), ad.Name("CCC", "CCC"),
             ad.Name("DDD@2016", "DDD", "2016-03-31"), ad.Name("DDD", "DDD", "2016-03-31")]
    out = ad.batches(names, 2)
    assert [len({n.asof for n in b}) for b in out] == [1] * len(out)
    assert all(len({n.symbol for n in b}) == len(b) <= 2 for b in out)
    assert sorted(n.label for b in out for n in b) == sorted(n.label for n in names)


def test_pull_resumes_and_isolates_a_refused_symbol(tmp_path):
    names = [ad.Name("AAA", "AAA"), ad.Name("BAD", "BAD"), ad.Name("CCC", "CCC")]
    prov = Fake({"AAA": bars(DAYS), "CCC": bars(DAYS[:5])}, bad=["BAD"])
    r = ad.pull(prov, names, CFG, tmp_path, now=NOW)
    assert r["why"] == "finished" and r["failed"] == 0 and r["labels"] == 3
    assert ad.read_state(names[1], tmp_path)["rows_raw"] == 0
    assert len(ad.read_one("AAA", "adj", tmp_path)) == len(DAYS)
    assert {c[1] for c in prov.calls} == {"raw", "all"}
    again = Fake({})
    ad.pull(again, names, CFG, tmp_path, now=NOW)
    assert again.calls == []
    moved = [ad.Name("AAA", "AAA", "2016-06-30")]          # another asof: asked again
    ad.pull(again, moved, CFG, tmp_path, now=NOW)
    assert again.calls and not ad.bars_path("AAA", "raw", tmp_path).exists()


def test_refused_keys_stop_the_run(tmp_path):
    prov = Fake({})
    prov.raw_daily_bars = lambda *a, **k: (_ for _ in ()).throw(Http(403))
    r = ad.pull(prov, [ad.Name("AAA", "AAA")], CFG, tmp_path, now=NOW, workers=1)
    assert r["why"] == "refused" and ad.read_state(ad.Name("AAA", "AAA"), tmp_path) is None


def test_actions_are_stored_once_a_quarter(tmp_path):
    cfg = {**CFG, "start": "2017-07-01"}
    df = ad.pull_actions(Fake({}), cfg, tmp_path, now=NOW)
    assert len(df) == 3 and df["rate"].iloc[0] == 1.5            # 2017Q3, Q4, 2018Q1
    again = Fake({})
    again.corporate_actions = lambda s, a, b: [] if a >= "2017-10-01" else pytest.fail(a)
    assert len(ad.pull_actions(again, cfg, tmp_path, now=NOW)) == 1


def test_span_keeps_a_name_listed_only_before_the_first_bar():
    w = {"first": T("2015-12-31"), "last": T("2015-12-31"), "after": T("1900-01-01"),
         "before": ad.FAR}
    assert ad.keep_span(DAYS[:30], w, DAYS) == (DAYS[0], DAYS[29])


def test_span_keeps_the_company_that_was_a_member():
    q = [T("2016-03-31"), T("2016-06-30")]
    w = {"first": q[0], "last": q[1], "after": T("1900-01-01"), "before": ad.FAR}
    old = DAYS[DAYS <= "2016-08-15"]
    later = DAYS[DAYS >= "2017-03-01"]                      # the symbol used again
    assert ad.keep_span(old.append(later), w, DAYS) == (old[0], old[-1])
    assert ad.keep_span(later, w, DAYS) is None
    x = ad.windows(pd.DataFrame({"label": ["X@2016", "X"], "ticker": ["X", "X"],
                                 "date": [q[0], q[1]]}))
    assert x["X@2016"]["before"] == q[1] and x["X"]["after"] == q[0]


def test_prepare_reports_dead_name_coverage_and_reads_inside_the_span(tmp_path):
    store.daily_path("SPY", tmp_path).parent.mkdir(parents=True)
    for t in ("SPY", "AAA"):
        pd.DataFrame({"open": 10.0, "high": 10.0, "low": 10.0, "close": 10.0, "volume": 1.0,
                      "close_raw": 10.0}, index=DAYS).to_parquet(store.daily_path(t, tmp_path))
    u = tmp_path / "ext" / "u"
    u.mkdir(parents=True)
    snaps = [T("2016-03-31"), T("2016-06-30"), T("2017-12-29")]
    pd.DataFrame({"label": ["AAA", "AAA", "AAA", "DEAD", "GONE"],
                  "ticker": ["AAA", "AAA", "AAA", "DEAD", "GONE"],
                  "date": [*snaps, snaps[0], snaps[0]]}).to_parquet(u / "membership.parquet")
    dead = DAYS[DAYS <= "2016-05-31"]
    data = {"AAA": bars(DAYS), "DEAD": pd.concat([bars(dead), bars(DAYS[-20:])])}
    names = [ad.Name(n, n) for n in ("AAA", "DEAD", "GONE")]
    ad.pull(Fake(data), names, CFG, tmp_path, now=NOW)
    ad.prepare(CFG, names, tmp_path)
    cov = pd.read_parquet(ad.base(tmp_path) / "coverage.parquet").set_index("label")
    assert cov.at["DEAD", "cut"] == 20 and cov.at["GONE", "served"] == 0
    assert cov.at["AAA", "close_over50"] == 0
    assert ad.read_bars("DEAD", store_root=tmp_path).index[-1] == dead[-1]
    text = (ad.base(tmp_path) / "QUALITY.md").read_text()
    assert "Asked, nothing served (1)" in text and "| gone |" in text


def test_provider_pages_many_symbols_and_names_them_as_asked():
    p = al.AlpacaProvider("k", "s", limiter=al.RateLimiter(1e9), sleep=lambda _: None,
                          now=lambda: T("2026-01-01", tz="UTC"))
    seen = []

    def page(path, params, version):
        seen.append(params)
        sym = "AAA" if "page_token" not in params else "BRK.B"
        return {"bars": {sym: [{"t": "2024-06-03T04:00:00Z", "o": 1, "h": 2, "l": 1, "c": 2,
                                "v": 10, "n": 3, "vw": 1.5}]},
                "next_page_token": None if "page_token" in params else "x"}

    p._get_json = page
    got = p.raw_daily_bars(["AAA", "BRK-B"], "2024-06-03", "2024-06-04", "all", "2024-06-28")
    assert sorted(got) == ["AAA", "BRK-B"] and got["BRK-B"]["ts"].iat[0] == T("2024-06-03")
    assert seen[0]["symbols"] == "AAA,BRK.B" and seen[0]["adjustment"] == "all"
    assert seen[0]["timeframe"] == "1Day" and seen[0]["asof"] == "2024-06-28"
    seen.clear()
    p._get_json = lambda path, params, version: seen.append(params) or {"corporate_actions": {}}
    p.corporate_actions(None, "2024-01-01", "2024-03-31")
    assert "symbols" not in seen[0]


def test_daily_close_flagged_only_when_both_minute_prices_disagree(tmp_path):
    day = DAYS[:4]
    m = tmp_path / "ext" / "alpaca_minutes"
    (m / "bars" / "AAA").mkdir(parents=True)
    pd.DataFrame({"date": day, "minutes": 390}).to_parquet(m / "sessions.parquet")
    at = lambda i, t: day[i] + pd.Timedelta(t)  # noqa: E731
    rows = [(at(0, "15:59:00"), 10.0, 100), (at(0, "16:00:00"), 10.0, 900),
            (at(1, "15:59:00"), 10.0, 100), (at(1, "16:01:00"), 11.0, 900),   # auction moved
            (at(2, "15:59:00"), 10.0, 100), (at(2, "16:00:00"), 10.1, 900),   # daily bar alone
            (at(3, "15:59:00"), 10.0, 100)]                                   # no auction bar
    pd.DataFrame([(t, c, v, c) for t, c, v in rows], columns=["ts", "close", "volume", "vwap"]
                 ).to_parquet(m / "bars" / "AAA" / "2016.parquet")
    d = bars(day)
    d["close"] = [10.0, 11.0, 12.0, 12.0]
    ad.write_parquet(ad.bars_path("AAA", "raw", tmp_path), d)
    half = d.assign(close=d["close"] / 2)
    ad.write_parquet(ad.bars_path("AAA", "adj", tmp_path), half)
    cfg = {**CFG, "close_gap_bp": 50, "suspect_dates": [str(day[0].date())]}
    flags = ad.closes(cfg, [ad.Name("AAA", "AAA")], tmp_path, processes=1)
    assert list(flags["date"]) == [day[2], day[3]]
    assert flags["best_close"].tolist() == pytest.approx([10.1, 10.0])
    pd.DataFrame({"label": ["AAA"], "keep_from": [day[0]], "keep_to": [day[-1]]}).to_parquet(
        ad.base(tmp_path) / "segments.parquet")
    got = ad.read_bars("AAA", store_root=tmp_path, cfg=cfg)
    assert got["close_suspect"].tolist() == [False, False, True, True]     # checked: no date list
    assert got["close_best"].tolist() == pytest.approx([5.0, 5.5, 5.05, 5.0])
    ad.write_parquet(ad.base(tmp_path) / "checks" / "checked_labels.parquet",
                     pd.DataFrame({"label": []}, dtype=str))
    other = ad.read_bars("AAA", store_root=tmp_path, cfg=cfg)
    assert other["close_suspect"].tolist()[0] is True                      # listed date


def test_a_second_source_that_backs_the_daily_close_clears_the_flag():
    day = DAYS[:2]
    daily = pd.DataFrame({"label": "A", "date": day, "close": 11.0, "store": [11.0, 10.0]})
    minutes = pd.DataFrame({"label": "A", "date": day, "reg_last": 10.0, "auct": 10.0})
    assert list(ad.flag_closes(daily, minutes, 50)["date"]) == [day[1]]
