"""scripts/corrections/reversal.py: no decision uses later data; the 15:40 rule reads nothing
from 15:40 on; holidays are no trading days. Synthetic data only, no store."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import evidence as ev
from quantdesk import store

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("corrections_reversal",
                                               ROOT / "scripts" / "corrections" / "reversal.py")
rev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rev)


def panel(tickers, index, seed=1) -> dict:
    """The dict ``research_meanrev_ext.load`` returns, on random bars."""
    rng = np.random.default_rng(seed)
    n, k = len(index), len(tickers)
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(2e-4, 0.012, (n, k)), axis=0)),
                         index=index, columns=list(tickers))
    high = close * (1 + np.abs(rng.normal(0, 0.008, (n, k))))
    low = close * (1 - np.abs(rng.normal(0, 0.008, (n, k))))
    vix = pd.Series(18 * np.exp(rng.normal(0, 0.15, n)), index=index)
    return {"close": close, "high": high, "low": low, "vix": vix,
            "rets": close.pct_change(fill_method=None)}


def changed_from(d: dict, t) -> dict:
    """The same panel with every price from day ``t`` on replaced."""
    rng = np.random.default_rng(99)
    late = d["close"].index >= t
    out = {k: d[k].copy() for k in ("close", "high", "low", "vix")}
    shock = np.exp(rng.normal(0, 0.05, (late.sum(), d["close"].shape[1])))
    out["close"].loc[late] *= shock
    out["high"].loc[late] = out["close"].loc[late] * 1.001
    out["low"].loc[late] = out["close"].loc[late] * 0.97
    out["vix"].loc[late] *= 1.7
    out["rets"] = out["close"].pct_change(fill_method=None)
    return out


@pytest.fixture(scope="module")
def four():
    return panel(rev.ext.ORIG, pd.bdate_range("2007-01-01", "2012-12-31"))


@pytest.fixture(scope="module")
def walked(four):
    return rev.walk(four, 1)


@pytest.mark.parametrize("cut", ["2011-08-16", "2012-03-07"])
def test_walk_forward_targets_up_to_t_ignore_data_from_t_on(four, walked, cut):
    t = pd.Timestamp(cut)
    other = rev.walk(changed_from(four, t), 1)
    pd.testing.assert_frame_equal(walked["stitched"].loc[:t], other["stitched"].loc[:t])
    for k in walked["keys"]:
        pd.testing.assert_frame_equal(walked["w"][k].loc[:t], other["w"][k].loc[:t])
    # not vacuous: the same-close version does react on day t itself
    a, b = rev.walk(four, 0), rev.walk(changed_from(four, t), 0)
    assert any(not a["w"][k].loc[t].equals(b["w"][k].loc[t]) for k in a["keys"])


def test_target_of_day_t_earns_from_the_next_day():
    ix = pd.bdate_range("2020-01-06", periods=5)
    w = pd.DataFrame({"SPY": [0.0, 0.25, 0.0, 0.0, 0.0]}, index=ix)
    r = pd.DataFrame({"SPY": [0.01, 0.02, 0.03, 0.04, 0.05]}, index=ix)
    path = rev.book(w, r, pd.Series({"SPY": 2.0}))
    assert path.gross.tolist() == pytest.approx([0, 0, 0.25 * 0.03, 0, 0])
    assert path.cost.tolist() == pytest.approx([0, 5e-5, 5e-5, 0, 0])
    assert rev.book(rev.delayed(w, 1), r, pd.Series({"SPY": 2.0})).gross.iloc[3] == 0.25 * 0.04


@pytest.mark.parametrize("cut", ["2011-05-10", "2012-06-20"])
def test_fund_rules_and_volatility_sizing_end_the_day_before_the_fill(monkeypatch, cut):
    uni, _ = rev.book_universe()
    _, fresh, _ = rev.ext.fresh_universe()
    d = panel(sorted(set(uni) | set(fresh)), pd.bdate_range("2010-01-01", "2012-12-31"), seed=5)
    t = pd.Timestamp(cut)
    out = []
    for data in (d, changed_from(d, t)):
        monkeypatch.setattr(rev, "load", lambda tickers, old=False, data=data: data)
        iw, _ = rev.index_weights(data)
        out.append([rev.book_weights(False, 1)[0], rev.fresh_weights(fresh, False, 1)[0],
                    *[rev.delayed(w, 1) for w in iw.values()]])
    for a, b in zip(*out, strict=True):
        pd.testing.assert_frame_equal(a.loc[:t], b.loc[:t])
    assert not out[0][0].loc[t:].equals(out[1][0].loc[t:])


def minute_bars(days, seed) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = []
    for d in days:
        idx = pd.date_range(f"{d.date()} 09:30", periods=390, freq="1min")
        c = 100 * np.exp(np.cumsum(rng.normal(0, 7e-4, 390)))
        out.append(pd.DataFrame({"open": c, "high": c * 1.0002, "low": c * 0.9998, "close": c,
                                 "volume": 1000.0}, index=idx))
    return pd.concat(out)


def decide_1540(monkeypatch, d, bars):
    days = d["close"].index

    def daily(tickers=None, start=None, fields=("close",), *a, **k):
        return {f: d["close"][list(tickers)] for f in fields}

    monkeypatch.setattr(store, "read_daily", daily)
    monkeypatch.setattr(store, "read_intraday_1min", lambda s, start=None, end=None: bars[s])
    monkeypatch.setattr(ev, "nyse_days", lambda start=None, end=None: days)
    return rev.decided_1540(d)


def test_1540_rule_uses_nothing_from_1540_on(monkeypatch):
    days = pd.bdate_range("2016-01-04", periods=60)
    d = panel(rev.ext.ORIG, days, seed=2)
    bars = {s: minute_bars(days, i) for i, s in enumerate(rev.PAIR)}
    w, valid = decide_1540(monkeypatch, d, bars)
    assert valid.all().all() and (w > 0).any().any()
    # a day after which at least one fund can still be bought
    i = next(i for i in range(30, 59) if (w.iloc[i - 1] == 0).any())
    t = days[i]
    later = {}
    for s, b in bars.items():
        b = b.copy()
        late = (b.index >= t + pd.Timedelta("15:40:00")) | (b.index.normalize() > t)
        b.loc[late, ["open", "high", "low", "close"]] *= 0.9
        later[s] = b
    other, _ = decide_1540(monkeypatch, {**changed_from(d, t + pd.Timedelta(days=1))}, later)
    pd.testing.assert_frame_equal(w.loc[:t], other.loc[:t])
    # not vacuous: a much lower price at 15:39 on day t does change that day's decision
    low = {s: b.copy() for s, b in bars.items()}
    for b in low.values():
        b.loc[t + pd.Timedelta("15:39:00"), ["low", "close"]] *= 0.9
    flat = w.iloc[i - 1] == 0
    third, _ = decide_1540(monkeypatch, d, low)
    assert flat.any() and (third.loc[t][flat] > 0).all()


def test_stored_prices_are_reindexed_to_nyse_days(monkeypatch):
    days = pd.DatetimeIndex(["2026-01-16", "2026-01-20"])
    union = pd.DatetimeIndex(["2026-01-16", "2026-01-19", "2026-01-20"])   # 19 Jan: holiday

    def daily(tickers=None, start=None, fields=("close",), *a, **k):
        return {f: pd.DataFrame({"SPY": [1.0, 2.0, 3.0]}, index=union) for f in fields}

    monkeypatch.setattr(store, "read_daily", daily)
    monkeypatch.setattr(ev, "nyse_days", lambda start=None, end=None: days)
    with rev.stored():
        assert store.read_daily(["SPY"])["close"].index.equals(days)
    assert store.read_daily is daily


def test_stock_rule_targets_up_to_t_ignore_data_from_t_on(monkeypatch):
    params, _, _ = rev.stock_setup()
    idx = pd.bdate_range("2014-01-01", periods=420)
    cols = [f"S{i:02d}" for i in range(30)]
    etfs = [params["market"], *params["sector_etfs"]]
    d = panel([*cols, *etfs], idx, seed=8)
    t = idx[380]

    def fake(data):
        close = data["close"].copy()
        close[params["vix"]] = data["vix"]
        elig = np.ones((len(idx), len(cols)), dtype=bool)
        return lambda p, start="2000-01-01": (close, close.shift(1).bfill(), cols, elig,
                                              {"coverage_by_year": []})

    monkeypatch.setattr(ev, "nyse_days", lambda start=None, end=None: idx)
    out = []
    for data in (d, changed_from(d, t)):
        monkeypatch.setattr(rev.rm, "b_data", fake(data))
        w, _, _ = rev.stock_weights(params, False, {"B1": rev.rm.B_RUNS["B1"]})
        out.append(rev.delayed(w["B1"], 1))
    assert (out[0].loc[:t].abs().sum(axis=1) > 0.5).any()
    pd.testing.assert_frame_equal(out[0].loc[:t], out[1].loc[:t])
    assert not out[0].loc[t:].equals(out[1].loc[t:])


def test_a_dividend_paid_later_does_not_change_the_stock_eligibility(monkeypatch):
    """21 million dollars a day, just above the floor of the weekly stock rule; a 10% dividend
    paid later lowers every earlier adjusted close."""
    params, _, _ = rev.stock_setup()
    idx = pd.bdate_range("2014-01-01", periods=300)
    names = [f"S{i}" for i in range(5)]
    tickers = [*names, params["market"], *params["sector_etfs"], params["vix"]]
    rng = np.random.default_rng(6)
    traded = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.01, (len(idx), len(tickers))),
                                                axis=0)), idx, tickers)
    later = traded.copy()
    later.iloc[:200] *= 0.9
    members = pd.DataFrame({"ticker": names, "start": idx[0], "end": pd.NaT})
    monkeypatch.setattr(store, "read_membership", lambda *a, **k: members)
    monkeypatch.setattr(store, "members_on", lambda *a, **k: names)
    monkeypatch.setattr(store, "list_daily", lambda *a, **k: tickers)
    out = []
    for adjusted in (traded, later):
        every = {"open": adjusted, "close": adjusted, "close_raw": traded,
                 "volume": 21e6 / traded}
        monkeypatch.setattr(store, "read_daily",
                            lambda cols=None, start=None, fields=("close",), _e=every, **k:
                            {f: _e[f][list(cols)] for f in fields})
        out.append(rev.rm.b_data(params)[3])
    assert out[0][60:200].all()
    np.testing.assert_array_equal(out[0], out[1])
    with rev.adjusted_dollar_volume():                  # the earlier measure sees the dividend
        assert not rev.rm.b_data(params)[3][60:140].any()
    assert rev.rm.b_data(params)[3][60:140].all()       # and is gone again afterwards
