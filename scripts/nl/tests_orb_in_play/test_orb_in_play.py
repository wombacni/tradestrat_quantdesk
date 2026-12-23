"""Tests of orb_in_play on made-up minute bars only (no file of the real store is read).

    <python> -m pytest -q scripts/nl/tests_orb_in_play
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_orb_in_play import data, probe, report, rule  # noqa: E402

DAYS = pd.bdate_range("2020-01-06", periods=16)
T = DAYS[14]                # the first day with 14 earlier sessions
EARLY = DAYS[15]


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))


def calendar(days=DAYS, early=()) -> pd.DataFrame:
    return pd.DataFrame({"close": [d + pd.Timedelta(hours=13 if d in early else 16)
                                   for d in days]}, index=days)


def flat(days=DAYS, early=()) -> pd.DataFrame:
    """Every minute 100, high 101 and low 99 in the 12:00 bar: true range 2. Volume 10 a bar."""
    parts = []
    for d in days:
        n = 210 if d in early else 390
        x = pd.DataFrame(100.0, index=d + pd.to_timedelta(570 + np.arange(n), unit="min"),
                         columns=["open", "high", "low", "close"])
        x.loc[d + pd.Timedelta(hours=12), ["high", "low"]] = [101.0, 99.0]
        parts.append(x)
    out = pd.concat(parts)
    return out.assign(volume=10.0, split_factor=1.0, segment=0)


def put(bars, day, clock, **values):
    h, m = clock.split(":")
    at = day + pd.Timedelta(hours=int(h), minutes=int(m))
    for k, v in values.items():
        bars.loc[at, k] = v


def scene(day=T, early=()) -> pd.DataFrame:
    """An up opening range 100 to 100.5, broken in the 9:40 bar, filled at 101 (9:41)."""
    b = flat(early=early)
    b.loc[day + pd.Timedelta("12h"), ["high", "low"]] = [101.5, 101.0]
    put(b, day, "9:32", high=100.5)
    put(b, day, "9:34", close=100.2)
    b.loc[day + pd.Timedelta("9h30min"):day + pd.Timedelta("9h34min"), "volume"] = 30.0
    put(b, day, "9:40", high=100.6, close=100.6)
    after = (b.index > day + pd.Timedelta("9h40min")) & (b.index.normalize() == day)
    b.loc[after, ["open", "high", "low", "close"]] = 101.0
    return b


def one(bars, day=T, early=(), cross=None, **kw):
    crosses = pd.Series(103.0 if cross is None else cross, index=DAYS)
    out = rule.name_days(bars, calendar(early=early), crosses, **kw)
    return out.set_index("date").loc[day]


def test_what_is_known_at_935():
    out = rule.name_days(scene(), calendar(), pd.Series(103.0, index=DAYS)).set_index("date")
    assert list(out["ready"]) == [False] * 14 + [True, True]
    r = out.loc[T]
    assert (r["rel_volume"], r["atr"], r["side"]) == (3.0, 2.0, 1)
    assert (r["range_high"], r["range_low"]) == (100.5, 100.0)


def test_headline_trade_by_hand():
    r = one(scene())
    assert (r["next_entry_time"], r["next_entry"]) == (581, 101.0)      # close of the 9:41 bar
    assert r["next_stop"] == pytest.approx(100.8)                       # 101 - 0.1 x 2
    assert (r["next_exit_time"], r["next_exit"], r["next_stopped"]) == (960, 103.0, False)
    b = scene()
    put(b, T, "9:41", low=100.0)        # the fill bar itself cannot stop the trade
    put(b, T, "10:00", low=100.7)
    put(b, T, "10:01", close=100.4)
    r = one(b)
    assert (r["next_exit_time"], r["next_exit"], r["next_stopped"]) == (601, 100.4, True)
    assert r["wide_exit"] == 103.0      # 0.25 x 2 = 0.5 away: not hit


def test_resting_orders():
    r = one(scene())
    assert (r["rest_entry_time"], r["rest_entry"]) == (580, 100.5)      # at the level, 9:40
    b = scene()
    put(b, T, "9:35", high=100.9)       # before the resting orders work
    put(b, T, "9:36", open=100.8, high=100.8)
    put(b, T, "9:50", open=100.3, low=100.2)
    r = one(b)
    assert (r["rest_entry_time"], r["rest_entry"]) == (576, 100.8)      # open beyond the level
    assert r["rest_exit"] == pytest.approx(min(r["rest_stop"], 100.0))  # 9:37 opens at 100
    assert r["next_entry_time"] == 576      # triggered at 9:35, filled at the 9:36 close


def test_last_times_missing_bars_and_missing_cross():
    b = scene()
    put(b, T, "15:50", low=50.0)            # after the last stop minute: the order is at work
    assert one(b)["next_exit"] == 103.0
    assert one(scene(), cross=np.nan)["next_exit"] == 101.0
    assert one(b.drop(T + pd.Timedelta("9h41min")))["next_entry_time"] == 582
    assert not one(b.drop(T + pd.Timedelta("9h30min")))["ready"]
    late = flat()
    put(late, T, "9:34", close=100.2, high=100.2)
    put(late, T, "12:00", high=100.1)
    put(late, T, "15:49", high=102.0)
    assert np.isnan(one(late)["next_entry"])
    put(late, T, "15:48", high=102.0)
    assert one(late)["next_entry_time"] == 949


def test_early_close():
    b = scene(EARLY, early=(EARLY,))
    put(b, EARLY, "12:50", low=50.0)
    r = one(b, EARLY, early=(EARLY,))
    assert (r["next_exit_time"], r["session_minutes"], r["next_stopped"]) == (780, 210, False)
    put(b, EARLY, "12:49", low=50.0)
    assert one(b, EARLY, early=(EARLY,))["next_exit_time"] == 770


def test_short_mirrors_long():
    b = scene()
    m = b.copy()
    for a, z in (("open", "open"), ("close", "close"), ("high", "low"), ("low", "high")):
        m[a] = 200.0 - b[z]
    x, y = one(b), one(m, cross=97.0)
    assert y["side"] == -1
    for mode in rule.MODES:
        assert y[f"{mode}_entry"] == pytest.approx(200 - x[f"{mode}_entry"])
        assert y[f"{mode}_exit"] == pytest.approx(200 - x[f"{mode}_exit"])


def test_lookback_stops_at_a_new_company_and_spinoff_is_no_range():
    b = scene()
    b.loc[b.index.normalize() >= DAYS[10], "segment"] = 1
    assert not one(b)["ready"]
    b = scene()
    old = b.index.normalize() < DAYS[5]
    b.loc[old, ["open", "high", "low", "close"]] *= 2.0
    plain, told = one(b), one(b, distributions={DAYS[5]: 2.0})
    assert plain["atr"] > told["atr"] == pytest.approx((5 * 4 + 9 * 2) / 14)


def table(rows) -> pd.DataFrame:
    base = {"date": T, "member": True, "ready": True, "prev_close_raw": 50.0, "atr_raw": 1.0}
    return pd.DataFrame([{**base, **r} for r in rows])


def test_selection():
    x = table([{"ticker": "A", "rel_volume": 3.0}, {"ticker": "B", "rel_volume": 5.0},
               {"ticker": "C", "rel_volume": 3.0}, {"ticker": "D", "rel_volume": 0.5},
               {"ticker": "E", "rel_volume": 9.0, "member": False},
               {"ticker": "F", "rel_volume": 9.0, "prev_close_raw": 5.0},
               {"ticker": "G", "rel_volume": 9.0, "atr_raw": 0.5}])
    assert list(rule.select(x, 2, 1.0)["ticker"]) == ["B", "A"]
    assert list(rule.select(x, 9, 1.0)["ticker"]) == ["B", "A", "C"]
    assert list(rule.select(x, 9, 4.0)["ticker"]) == ["B"]
    assert list(rule.select(x, 2, 4.0, least=True)["ticker"]) == ["D", "A"]


def walk(seed, days, early=()) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    b = flat(days, early)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 6e-4, len(b))))
    o = np.r_[100.0, c[:-1]]
    b["open"], b["close"] = o, c
    b["high"] = np.maximum(o, c) * (1 + rng.uniform(0, 4e-4, len(b)))
    b["low"] = np.minimum(o, c) * (1 - rng.uniform(0, 4e-4, len(b)))
    b["volume"] = rng.lognormal(3, 0.6, len(b))
    return b


LONG = pd.bdate_range("2020-01-06", periods=40)
SHUT = (LONG[20], LONG[30])


def raw(n=5) -> dict:
    out = {}
    for i in range(n):
        b = walk(i, LONG, SHUT)
        out[f"SYN{i}"] = (b, b["close"].groupby(b.index.normalize()).last() * 1.0001)
    return out


def test_probe_passes_and_catches_a_cheat():
    sessions = calendar(LONG, SHUT)
    good = probe.probe(raw(), sessions, LONG[0], days=5)
    assert good["ok"] and good["early_closes_probed"] == 2

    def cheat(bars, sess, crosses, dist=None):      # ranks on the whole day's volume
        out = rule.name_days(bars, sess, crosses, dist)
        whole = bars["volume"].groupby(bars.index.normalize()).sum()
        out["rel_volume"] = out["rel_volume"] * whole.reindex(out["date"]).to_numpy()
        return out
    assert not probe.probe(raw(), sessions, LONG[0], days=5, run=cheat)["passed"]


def made_panel():
    names = probe.tables(raw(), calendar(LONG, SHUT))
    names = pd.concat([names.assign(ticker=names["ticker"] + f"_{k}") for k in range(5)],
                      ignore_index=True)
    rng = np.random.default_rng(9)
    prices = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (len(LONG), 2)), axis=0)),
                          index=LONG, columns=["SYN_A", "SYN_B"])
    made = synthetic_panel(prices, pd.Series(1e-4, index=LONG), {"names": names})
    object.__setattr__(made, "prices", prices.set_axis(["SPY", "MEMBERS"], axis=1))
    return made


def test_books_add_up():
    out, frames = report.evaluate(made_panel(), report.STOCKS, "dev", register=False)
    d, t = frames["daily"], frames["trades"]
    cells = [c for c in d if c.startswith("cell_") and not c.endswith("__2x")]
    assert len(cells) == 4 and np.allclose(d["headline"], d[cells].mean(axis=1))
    assert np.allclose(d["gross"] - d["headline"], d["headline"] - d["headline__2x"])
    x = t.loc["cell0"]
    x = x[x["date"] == x["date"].iloc[0]]
    hand = ((x["gross"] - 2e-4 * x["traded"]) / 10).sum()
    assert d[cells[0]].loc[x["date"].iloc[0]] == pytest.approx(hand)
    assert (t.groupby(["cell", "date"]).size() <= 20).all() and (t["side"] == 1).all()
    assert d["whole_shares"].lt(d["headline"] + 1e-3).all()
    zero = d["headline"].mean() + (d["gross"] - d["headline"]).mean()
    be = out["diagnostics"]["break_even"]["zero"]["bp_per_side"]
    assert be == pytest.approx(zero / ((d["gross"] - d["headline"]).mean() / 2))


@pytest.mark.parametrize("market,kind", [(report.STOCKS, "locked"), (report.STOCKS, "dev"),
                                         (report.FUNDS, "replication")])
def test_the_engine_takes_every_registry_row(market, kind):
    grid = None if kind == "dev" else market.grid
    rows = report.infos(report.expected_rows(market), kind, "x")
    report.refuse_bad_rows(rows, kind, grid)
    if grid:
        with pytest.raises(ValueError):
            report.refuse_bad_rows(report.infos([{"hypothesis": "h", "params": {"form": "x"}}],
                                                kind, "x"), kind, grid)
        with pytest.raises(ValueError):
            report.refuse_bad_rows(report.infos(report.expected_rows(market), "robustness",
                                                "x"), kind, grid)


def test_expected_rows_are_the_rows():
    built = report.build(made_panel(), report.STOCKS)["rows"]

    def keys(rows):
        return sorted(str(sorted(r["params"].items(), key=str)) for r in rows)
    assert keys(built) == keys(report.expected_rows(report.STOCKS))


def test_config_is_the_frozen_text(monkeypatch):
    monkeypatch.delenv("QUANTDESK_NL_ROOT")
    pre = prereg.load(data.ID)
    assert pre.grid == report.STOCKS.grid and pre.costs["bps"] == report.STOCKS.bps
    assert pre.replication[0].grid == report.FUNDS.grid
    assert pre.replication[0].name == data.SET_FUNDS
