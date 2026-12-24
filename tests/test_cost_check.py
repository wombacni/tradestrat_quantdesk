"""Half-spread measurement (scripts/research/cost_check.py) on made-up quotes, no network."""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

from quantdesk.providers import alpaca as al

_P = Path(__file__).resolve().parent.parent / "scripts" / "research" / "cost_check.py"
_spec = importlib.util.spec_from_file_location("cost_check", _P)
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)

CFG = {"window_seconds": 30, "fallback_seconds": 300, "max_spread": 0.05, "quote_limit": 1000}


def q(sec, bid, ask):
    return {"t": f"2024-03-01T14:59:{sec:02d}.5Z", "bp": bid, "ap": ask}


def test_half_spread_in_basis_points():
    assert cc.half_spread_bp(99.99, 100.01) == pytest.approx(1.0)
    assert cc.half_spread_bp(19.9, 20.1) == pytest.approx(50.0)


def test_last_valid_quote_skips_broken_ones():
    rows = [q(10, 10.0, 10.02), q(20, 10.0, 10.01), q(30, 0.0, 10.0), q(40, 10.0, 10.0),
            q(50, 10.1, 10.0), q(55, 9.0, 11.0)]
    assert cc.last_valid_quote(rows, 0.05)["ap"] == 10.01
    assert cc.last_valid_quote(rows[2:], 0.05) is None
    assert cc.last_valid_quote([], 0.05) is None


def test_measure_widens_the_window_once():
    class Fake:
        def __init__(self):
            self.windows = []

        def quotes(self, symbol, start, end, asof=None, limit=0):
            self.windows.append((end - start).total_seconds())
            return [] if len(self.windows) == 1 else [q(1, 99.99, 100.01)]

    fake = Fake()
    r = cc.measure(fake, "AAA", "2024-03-01", "10:00", CFG)
    assert fake.windows == [30, 300] and r["window"] == 300
    assert r["half_bp"] == pytest.approx(1.0)


def test_provider_asks_for_the_newest_quotes_before_t(monkeypatch):
    p = al.AlpacaProvider("k", "s", limiter=al.RateLimiter(1e9))
    seen = {}

    def fake(path, params, version="v2"):
        seen.update(path=path, **params)
        return {"quotes": {"BRK.B": [q(1, 1, 2)]}}

    monkeypatch.setattr(p, "_get_json", fake)
    rows = p.quotes("BRK-B", pd.Timestamp("2024-03-01 09:59:30"),
                    pd.Timestamp("2024-03-01 10:00"), asof="2024-03-01")
    assert rows == [q(1, 1, 2)]
    assert seen["path"] == "/stocks/quotes" and seen["sort"] == "desc"
    assert (seen["start"], seen["end"]) == ("2024-03-01T14:59:30Z", "2024-03-01T15:00:00Z")


def test_governor_is_slow_while_the_download_runs_and_rechecks():
    now, waits, busy = [0.0], [], [True]

    def sleep(s):
        waits.append(s)
        now[0] += s

    g = cc.Governor(12, 170, 60, lambda: busy[0], clock=lambda: now[0], sleep=sleep)
    for _ in range(13):
        g.take()
    assert now[0] == pytest.approx(60.0)          # 12 a minute, no burst beyond the first
    busy[0] = False
    g.take()                                      # a minute has passed: asks again
    waits.clear()
    for _ in range(5):
        g.take()
    assert max(waits) == pytest.approx(60 / 170)


def test_run_resumes_and_does_not_store_failures(tmp_path):
    class Fake:
        requests = limited = 0

        def quotes(self, symbol, start, end, asof=None, limit=0):
            self.requests += 1
            if symbol == "BAD":
                raise ConnectionError("made up")
            return [q(1, 99.99, 100.01)]

    plan = [{"symbol": s, "day": "2024-03-01", "time": "10:00"} for s in ("AAA", "BAD")]
    path = tmp_path / "s.jsonl"
    path.write_text(json.dumps({**plan[0], "half_bp": 2.0}) + '\n{"symbol": "cut')
    fake = Fake()
    assert cc.run(fake, plan, CFG, path, 2) == 1
    assert fake.requests == 1                     # AAA was there already
    assert list(cc.read_samples(path)) == [("AAA", "2024-03-01", "10:00")]


def test_verdict_and_stratified_draw():
    assert [cc.verdict(5, m) for m in (6, 5, 1.5, 1.4, None)] == [
        "too low", "about right", "about right", "too high", "no data"]
    size = pd.Series(range(100), index=[f"T{i:03d}" for i in range(100)], dtype=float)
    cfg = {"large_rank": 20, "stocks_per_year": {"large": 5, "middle": 5, "small_quintile": 5}}
    d = cc.draw_stratified(size, cfg, cc.np.random.default_rng(1))
    assert min(d["large"]) >= "T080" and max(d["small_quintile"]) < "T020"
    assert all("T020" <= t < "T080" for t in d["middle"])
