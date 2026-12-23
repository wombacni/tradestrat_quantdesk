"""Tests of earn_reaction on made-up prices. Nothing here reads the store.

    <python> -m pytest -q scripts/nl/tests_earn_reaction/test_earn_reaction.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg, probes  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_earn_reaction import data, report, rule  # noqa: E402


@pytest.fixture(autouse=True)
def _own_registry(tmp_path, monkeypatch):
    """Nothing may reach the real registry."""
    monkeypatch.setenv("QUANTDESK_NL_ROOT", os.environ.get("QUANTDESK_NL_ROOT", str(tmp_path)))


@pytest.fixture(scope="module")
def panel():
    return report.made_up_panel(drift=0.002)


@pytest.fixture(scope="module")
def pre():
    return prereg.load(report.CANDIDATE)


# ------------------------------------------------------------------------------ the signal
def test_market_model_matches_a_plain_regression():
    rng = np.random.default_rng(1)
    m = rng.normal(0, 0.01, 400)
    r = 0.0003 + 1.3 * m + rng.normal(0, 0.02, 400)
    r[[150, 151, 200]] = np.nan
    at = np.array([300, 399, 100])
    got = rule.market_model(r, m, at, 127, 2)
    for k, i in enumerate(at):
        rows = np.arange(i - 127, i - 1)
        ok = np.isfinite(r[rows])
        slope, intercept = np.polyfit(m[rows][ok], r[rows][ok], 1)
        resid = r[rows][ok] - intercept - slope * m[rows][ok]
        if i - 127 < 0:
            assert got["n"][k] == 0
            continue
        assert got["n"][k] == ok.sum()
        assert got["beta"][k] == pytest.approx(slope, rel=1e-9)
        assert got["s"][k] == pytest.approx(np.sqrt((resid ** 2).sum() / (ok.sum() - 2)), rel=1e-9)


def test_window_median_takes_the_named_sessions():
    v = np.arange(100, dtype=float)
    v[[40, 41]] = np.nan
    median, count = rule.window_median(v, np.array([60, 10]), 54, 5)
    rows = v[6:56]
    assert count[0] == 48 and median[0] == pytest.approx(np.nanmedian(rows))
    assert count[1] == 0 and np.isnan(median[1])


def test_features_use_nothing_after_day_0(panel):
    feat = rule.features(panel)
    row = feat[feat["z"].notna()].iloc[len(feat) // 3]
    pos, col = int(row["pos"]), row["col"]
    prices = panel.prices.copy()
    prices.iloc[pos + 1:] *= 3.0
    extra = {k: v.copy() for k, v in panel.extra.items()}
    for key in ("raw", "volume", "dollar"):
        extra[key].iloc[pos + 1:] *= 7.0
    again = rule.features(synthetic_panel(prices, panel.rf, extra))
    same = again[(again["col"] == col) & (again["pos"] == pos)].iloc[0]
    for key in ("z", "v", "dollar", "raw_prev", "beta", "s"):
        assert same[key] == pytest.approx(row[key], rel=1e-12)
    # and z is the day-0 move in units of the residual standard deviation
    p, spy = panel.prices[col].to_numpy(), panel.prices["SYNSPY"].to_numpy()
    r0, m0 = p[pos] / p[pos - 1] - 1, spy[pos] / spy[pos - 1] - 1
    assert row["z"] == pytest.approx((r0 - row["beta"] * m0) / row["s"], rel=1e-9)
    volume = panel.extra["volume"][col].to_numpy()
    assert row["v"] == pytest.approx(volume[pos] / np.median(volume[pos - 54:pos - 4]), rel=1e-9)
    dollar = panel.extra["dollar"][col].to_numpy()
    assert row["dollar"] == pytest.approx(np.median(dollar[pos - 60:pos]), rel=1e-9)


def test_in_session_releases_and_amendments_are_left_out(panel):
    table = panel.extra["events"].copy()
    table.loc[table.index[5], "form"] = "8-K/A"
    rows = rule.event_rows(table, panel.prices.index)
    assert set(rows["session"]) <= {"after_close", "pre_market", "non_session"}
    assert (rows["form"] == "8-K").all()
    assert not rows.duplicated(["cik", "available"]).any()


def test_cut_offs_come_from_the_252_sessions_before(panel):
    feat = rule.features(panel)
    q = rule.qualify(feat)
    row = q[q["z_cut"].notna()].iloc[-1]
    e = feat[rule.eligible(feat)]
    before = e[(e["pos"] < row["pos"]) & (e["pos"] >= row["pos"] - 252)]
    assert row["reference"] == len(before) >= 300
    assert row["z_cut"] == pytest.approx(np.percentile(before["z"], 90))
    assert row["v_cut"] == pytest.approx(np.percentile(before["v"].dropna(), 50))
    assert bool(row["qualifies"]) == bool(row["z"] >= row["z_cut"] and row["v"] >= row["v_cut"])
    assert not q[q["reference"] < 300]["qualifies"].any()
    loose = rule.qualify(feat, volume=False)
    assert loose["qualifies"].sum() > q["qualifies"].sum()


def test_look_ahead_probe_passes_and_catches_a_leak(panel):
    params = {"what": "qualified", "volume": True, "band": "mid"}
    assert probes.lookahead(rule.signal, panel, params, cuts=3, seed=0).ok

    def leaking(p, **kw):
        out = rule.signal(p, **kw)
        ahead = p.prices.pct_change(fill_method=None).shift(-1).reindex(
            index=out.index, columns=out.columns)
        return out * (1.0 + ahead.fillna(0.0))
    wide = {"what": "z", "volume": True, "band": "mid"}
    assert probes.lookahead(rule.signal, panel, wide, cuts=3, seed=0).ok
    assert not probes.lookahead(leaking, panel, wide, cuts=3, seed=0).passed


# ------------------------------------------------------------------------------ the series
def _raw(index, **columns):
    return pd.DataFrame(columns, index=index, dtype=float)


def test_resolve_store_first_then_set_and_the_identity_check():
    index = pd.bdate_range("2020-01-01", periods=6)
    nan = np.nan
    raw = _raw(index, AAA=[10, 10, 10, 10, 10, 10], BBB=[nan, nan, nan, 5, 5, 5],
               **{"S:BBB": [7, 7, 7, nan, nan, nan], "S:CCC": [3, nan, 3, 3, nan, 3]})
    mismatch = pd.DataFrame({"date": [index[2]], "symbol": ["AAA"]})
    tickers = np.array(["AAA", "AAA", "BBB", "BBB", "CCC", "CCC", "DDD", None], dtype=object)
    pos = np.array([2, 3, 2, 4, 3, 5, 3, 3])
    col, reason = rule.resolve(tickers, pos, raw, mismatch)
    assert list(col) == ["AAA", None, "S:BBB", "BBB", "S:CCC", None, None, None]
    assert list(reason) == ["", "identity", "", "", "", "no price", "no price", "no price"]
    # the baseline checks the identity on the day itself
    col, reason = rule.resolve(tickers[:2], np.array([2, 3]), raw, mismatch, identity_offset=0)
    assert list(reason) == ["identity", ""]


def test_set_series_splits_dividends_and_a_missed_reverse_split():
    dates = pd.bdate_range("2021-03-01", periods=6)
    close = np.array([10.0, 10.0, 5.0, 5.5, 55.0, 55.0])
    volume = np.array([100.0, 100.0, 200.0, 200.0, 20.0, 20.0])
    splits = pd.Series([2.0], index=[dates[2]])                 # 2 for 1, in the table
    dividends = pd.Series([0.5], index=[dates[3]])
    got = data.set_series(dates, close, volume, splits, dividends)
    ret = got["level"].pct_change().to_numpy()
    assert ret[1] == pytest.approx(0.0) and ret[2] == pytest.approx(0.0)   # the split
    assert ret[3] == pytest.approx((5.5 + 0.5) / 5.0 - 1)                  # the dividend
    assert ret[4] == pytest.approx(0.0)        # ten-fold rise without a split row: counted as 0
    assert list(got["volume"]) == [200.0, 200.0, 200.0, 200.0, 20.0, 20.0]
    assert list(got["dollar"]) == list(close * volume)
    fall = data.set_series(dates[:2], np.array([10.0, 4.0]), np.array([1.0, 1.0]), None, None)
    assert fall["level"].iloc[1] == pytest.approx(40.0)                    # falls are kept


def test_a_stopped_series_continues_on_another_ticker_of_the_company():
    n = 30
    nan = np.nan
    old = np.r_[np.linspace(10, 12, 10), np.full(n - 10, nan)]
    new = np.r_[np.full(11, nan), np.linspace(24, 30, n - 11)]        # starts 2 sessions later
    other = np.r_[np.linspace(5, 6, 8), np.full(n - 8, nan)]          # stops, nothing follows
    level = np.column_stack([old * 3.0, other])
    raw = np.column_stack([old, other])
    names = ["S:OLD", "S:GONE"]
    company = {"S:OLD": "c1", "S:GONE": "c2"}
    tickers_of = {"c1": {"OLD", "NEW"}, "c2": {"GONE", "XXX"}}
    series = {"NEW": [("store", new, new * 100.0)]}
    made = data.continue_stopped(level, raw, names, company, tickers_of,
                                 lambda t: series.get(t, []))
    assert [(m["symbol"], m["to"], m["position"]) for m in made] == [("S:OLD", "NEW", 11)]
    assert level[11, 0] / level[9, 0] == pytest.approx(new[11] / old[9])   # bridged at raw closes
    assert level[20, 0] / level[11, 0] == pytest.approx(new[20] / new[11])
    assert np.isnan(level[10, 0]) and np.isnan(level[8:, 1]).all()
    index = pd.bdate_range("2022-01-03", periods=n)
    deals = {"c2": [index[7] + pd.Timedelta(days=12)]}
    gone = data.delisting_table(level, names, index, company, deals)
    assert gone.to_dict("records") == [{"date": index[7], "symbol": "S:GONE", "ret": 0.0,
                                        "reason": "deal"}]
    gone = data.delisting_table(level, names, index, company, {})
    assert gone["ret"].tolist() == [-0.55] and gone["reason"].tolist() == ["other"]


def test_differing_closes_are_listed():
    sessions = pd.bdate_range("2020-01-01", periods=3)
    rows = pd.DataFrame({"date": list(sessions) * 2, "symbol": ["AAA"] * 3 + ["ZZZ"] * 3,
                         "close": [10.0, 10.1, 13.0, 1.0, 1.0, 1.0]})
    table, counts = data.differing_closes(rows, sessions, ["AAA"], np.full((3, 1), 10.0))
    assert table.to_dict("records") == [{"date": sessions[2], "symbol": "AAA"}]
    assert counts["symbol_days_compared"] == 3


# ----------------------------------------------------------------------- orders and slots
def _book_panel(n_names: int = 40, days: int = 60):
    index = pd.bdate_range("2019-01-01", periods=days)
    names = [f"SYN{k:03d}" for k in range(n_names)]
    rng = np.random.default_rng(3)
    level = 50.0 * np.cumprod(1 + rng.normal(0, 0.01, (days, n_names)), axis=0)
    prices = pd.DataFrame(level, index=index, columns=names)
    extra = {"raw": prices.copy()}
    return synthetic_panel(prices, pd.Series(0.0, index=index), extra), names


def _qualified(panel, rows):
    """rows: (position of day 0, name, company, z)"""
    index = panel.prices.index
    return pd.DataFrame({"available": [index[r[0]] for r in rows], "pos": [r[0] for r in rows],
                         "cik": [r[2] for r in rows], "ticker": [r[1] for r in rows],
                         "col": [r[1] for r in rows], "z": [r[3] for r in rows], "v": 3.0,
                         "qualifies": True})


def test_orders_enter_one_session_after_day_0(panel):
    index = panel.prices.index
    q = rule.qualify(rule.features(panel))
    trades = rule.orders(q, index, 20)
    at = index.get_indexer(pd.DatetimeIndex(trades["signal_date"]))
    assert (index.get_indexer(pd.DatetimeIndex(trades["entry_date"])) == at + 1).all()
    assert (trades["weight"] == 1 / 30).all() and (trades["hold_days"] == 20).all()
    bound = rule.orders(q, index, 20, entry_day=0)
    day0 = q[q["qualifies"]].set_index(
        q[q["qualifies"]]["cik"] + ":" + pd.DatetimeIndex(q[q["qualifies"]]["available"])
        .strftime("%Y%m%d"))["pos"]
    assert (index.get_indexer(pd.DatetimeIndex(bound["entry_date"]))
            == day0.reindex(bound["id"]).to_numpy()).all()


def test_slots_priority_company_rule_and_refill():
    p, names = _book_panel()
    costs = engine.Costs(bps=15)
    rows = [(5, names[k], f"c{k}", 3.0 + 0.1 * k) for k in range(35)]     # 35 compete for 30
    rows += [(7, names[36], "c34", 9.0)]            # c34 holds a slot already: not bought again
    rows += [(8, names[37], "c0", 9.0)]             # c0 was refused on day 6: may be bought now
    rows += [(15, names[38], "c99", 1.0)]           # enters at the close the first 30 are sold
    q = _qualified(p, rows)
    trades = rule.orders(q, p.prices.index, 10)
    taken, refused = rule.take(p, trades, costs, cash="tbill", delisting=None)
    first = taken[taken["entry_date"] == p.prices.index[6]]
    assert len(first) == 30 and set(first["setup"]) == {f"c{k}" for k in range(5, 35)}
    reasons = refused.set_index("id")["reason"].to_dict()
    assert sorted(reasons.values()).count("max_positions") == 6     # five on day 6, c0 on day 9
    assert reasons[f"c34:{p.prices.index[7]:%Y%m%d}"] == "company held"
    assert f"c99:{p.prices.index[15]:%Y%m%d}" in set(taken["id"])   # exit at close 16 = entry
    from bench import events
    ohlc = {k: p.prices for k in ("open", "high", "low", "close")}
    got = events.run_events(p, taken, costs, cash="tbill", info=None, ohlc=ohlc,
                            max_positions=30, missing="hold")
    assert len(got.rejected) == 0 and got.daily["n_pos"].max() == 30
    assert got.diagnostics["settings"]["lag"] == 1


def test_whole_shares_cut_the_weight():
    p, names = _book_panel()
    q = _qualified(p, [(5, names[0], "c0", 3.0)])
    trades = rule.orders(q, p.prices.index, 10)
    taken, _ = rule.take(p, trades, engine.Costs(bps=15), cash="tbill", delisting=None,
                         capital=100_000.0)
    price = p.prices[names[0]].iloc[6]
    assert taken["weight"].iloc[0] == pytest.approx(np.floor(100_000 / 30 / price) * price / 1e5)
    assert taken["weight"].iloc[0] <= 1 / 30


# ---------------------------------------------------------------- baseline and readings
def test_universe_is_an_equal_weight_reset_each_month_with_the_delisting_rule(panel):
    gone = rule.delisting_map(panel.extra["delisting"])
    base = rule.universe(panel, "mid", gone)
    index = panel.prices.index
    ends = rule.month_ends(index)
    at, last = int(ends[10]), int(ends[11])
    held = rule.members(panel, at)
    assert len(held) > 100 and base["n"].iloc[at + 1] == len(held)
    value = panel.prices[held].ffill().iloc[at:last + 1]
    value = (value / value.iloc[0]).mean(axis=1)
    assert base["ret"].iloc[at + 1:last + 1].to_numpy() == pytest.approx(
        value.pct_change().iloc[1:].to_numpy(), rel=1e-9)
    # the month in which the last stock stops: it is worth 45% of its last close afterwards
    stopped = panel.extra["delisting"]["symbol"].iloc[0]
    stop = index.get_loc(panel.extra["delisting"]["date"].iloc[0])
    at = int(ends[ends < stop][-1])
    last = int(ends[ends > stop][0])
    held = rule.members(panel, at)
    assert stopped in held
    value = panel.prices[held].ffill().iloc[at:last + 1].copy()
    value.loc[index[stop + 1]:, stopped] = panel.prices[stopped].iloc[stop] * 0.45
    value = (value / value.iloc[0]).mean(axis=1)
    assert base["ret"].iloc[at + 1:last + 1].to_numpy() == pytest.approx(
        value.pct_change().iloc[1:].to_numpy(), rel=1e-9)
    zero = rule.universe(panel, "mid", rule.delisting_map(panel.extra["delisting"], "all_zero"))
    assert zero["ret"].iloc[stop + 1] > base["ret"].iloc[stop + 1]


def test_members_use_nothing_after_the_month_end(panel):
    at = int(rule.month_ends(panel.prices.index)[12])
    prices = panel.prices.copy()
    prices.iloc[at + 1:] *= 2.0
    extra = {k: v.copy() for k, v in panel.extra.items()}
    for key in ("raw", "volume", "dollar"):
        extra[key].iloc[at + 1:] = np.nan
    extra["events"] = extra["events"][extra["events"]["available"] <= panel.prices.index[at]]
    assert rule.members(synthetic_panel(prices, panel.rf, extra), at) == rule.members(panel, at)


def test_event_returns_and_the_delisting_inside_a_horizon():
    p, names = _book_panel(days=80)
    prices = p.prices.copy()
    prices.iloc[30:, 1] = np.nan                                # stops after position 29
    q = _qualified(p, [(10, names[0], "c0", 3.0), (20, names[1], "c1", 3.0),
                       (76, names[2], "c2", 3.0)])
    panel = synthetic_panel(prices, p.rf, {"raw": prices.copy()})
    base = pd.Series(0.001, index=prices.index)
    got = rule.event_returns(panel, q, base, (5, 20, 60), {names[1]: -0.55})
    a = prices[names[0]]
    assert got["r5"].iloc[0] == pytest.approx(a.iloc[16] / a.iloc[11] - 1)
    assert got["b5"].iloc[0] == pytest.approx(1.001 ** 5 - 1)
    assert got["x60"].iloc[0] == pytest.approx(a.iloc[71] / a.iloc[11] - 1 - (1.001 ** 60 - 1))
    b = prices[names[1]]
    assert got["r5"].iloc[1] == pytest.approx(b.iloc[26] / b.iloc[21] - 1)
    assert got["r20"].iloc[1] == pytest.approx(b.iloc[29] * 0.45 / b.iloc[21] - 1)
    assert np.isnan(got["r5"].iloc[2])                          # the horizon ends after the data
    bound = rule.event_returns(panel, q, base, (5,), None, entry_day=0)
    assert bound["r5"].iloc[0] == pytest.approx(a.iloc[15] / a.iloc[10] - 1)


def test_cluster_mean_by_hand():
    x = [1.0, 3.0, 2.0, 6.0, np.nan]
    g = ["a", "a", "b", "c", "c"]
    got = rule.cluster_mean(x, g)
    sums = np.array([(1 - 3) + (3 - 3), 2 - 3, 6 - 3], dtype=float)
    assert got["n"] == 4 and got["clusters"] == 3 and got["mean"] == pytest.approx(3.0)
    assert got["se"] == pytest.approx(np.sqrt(3 / 2 * (sums ** 2).sum()) / 4)
    assert np.isnan(rule.cluster_mean([1.0, 2.0], ["a", "a"])["t"])


def test_at_exposure_blends_with_the_t_bill():
    index = pd.bdate_range("2020-01-01", periods=3)
    got = rule.at_exposure(pd.Series([0.01, 0.02, -0.01], index=index),
                           pd.Series([0.0, 0.5, 1.2], index=index),
                           pd.Series(0.001, index=index))
    assert got.tolist() == pytest.approx([0.001, 0.0105, -0.01])
    with pytest.raises(ValueError):
        rule.at_exposure(pd.Series([np.nan, 0.0, 0.0], index=index),
                         pd.Series(1.0, index=index), pd.Series(0.0, index=index))


# ---------------------------------------------------------------------------- replication
def test_published_series_skips_three_sessions_a_month():
    index = pd.bdate_range("2000-01-03", "2000-03-31")
    rng = np.random.default_rng(0)
    deciles = pd.DataFrame(rng.normal(0, 0.01, (len(index), 10)), index=index,
                           columns=[f"{k:02d}" for k in range(1, 11)])
    got = rule.published_series(deciles)
    spread = deciles["10"] - deciles.mean(axis=1)
    first = pd.Series(index, index=index).groupby(index.to_period("M")).head(3)
    assert (got.loc[first.index, "before_cost"] == 0).all()
    assert not got.loc[first.index, "evaluated"].any()
    rest = index.difference(first.index)
    assert got.loc[rest, "before_cost"].to_numpy() == pytest.approx(spread[rest].to_numpy())
    assert got.loc[rest, "cost"].to_numpy() == pytest.approx(0.012 / 252)
    with pytest.raises(ValueError):
        rule.published_series(deciles.drop(columns="05"))


# ------------------------------------------------------------------------- the whole path
def test_the_whole_path_on_made_up_data(panel, pre, tmp_path):
    saved = []
    books = report.run_books(panel, pre, team="test", purpose="dev", other_purpose="robustness",
                             on_result=lambda name, got: (report.save_paths(
                                 tmp_path, "t", name, got), saved.append(name)))
    report.save_lists(tmp_path, "t", books)
    out = report.statistics(books, panel)
    assert out["errors"] == []
    assert {"cells", "baseline", "spy", "iwm", "no_volume", "upper_bound", "all_zero",
            "all_haircut", "whole_shares"} <= set(saved)
    for cell in out["cells"]:
        assert cell["engine_refused"] == 0
        assert cell["mean_slots_filled"] <= 30
    # the planted drift after strong reactions is found, per event and by the book
    assert out["events"]["rule"]["sessions_20"]["mean_over_universe"] > 0.02
    assert out["average_against_baseline"]["mean_return_difference_a_year"] > 0
    assert out["falsifier_1_fewer_than_two_horizons_positive"] is False
    # the baseline holds the book's exposure
    grid, base = books["cells"], books["baseline"]
    assert base.results[0].daily["exposure"].to_numpy() == pytest.approx(
        grid.results[0].daily["exposure"].to_numpy())
    # the upper bound is labelled and enters a session earlier
    ub = books["upper_bound"].results[0].trades
    rl = grid.results[0].trades
    both = ub.merge(rl, on="id", suffixes=("_ub", "_rule"))
    assert (pd.to_datetime(both["entry_date_ub"]) < pd.to_datetime(both["entry_date_rule"])).all()
    report.write_json(tmp_path / "result.json", out)
    assert report.summary_lines("made-up", out)


def test_the_replication_reading_on_made_up_data():
    from tests_earn_reaction import run_replication as rep
    panel = rep.made_up_panel(premium=0.0004)
    out = rep.reading(panel, team="test", prefix="SYN")
    grid = out.pop("grid")
    assert out["errors"] == [] and out["weighting_check"]["as_registered"]
    assert grid.average.diagnostics["settings"]["lag"] == 1 and len(grid.cells) == 2
    assert out["criterion_6"]["first"] == pd.Timestamp("1993-01-04")
    head = out["headline_average"]
    assert set(head) == {"paper_sample_shown", "criterion_6_window", "after_sample_to_2010"}
    assert head["criterion_6_window"]["mean_before_cost_a_year"] == pytest.approx(
        head["criterion_6_window"]["mean_after_cost_a_year"]
        + 0.012 * (1 - out["sessions_set_to_zero"] / (len(panel.prices) - 1)), abs=2e-3)
    assert out["falsifier_3_not_positive_from_2011_before_cost"] is True   # no such years here
    # the engine path of a cell equals the series of the rule
    cell = grid.results[0].daily
    path = rule.published_series(rep.deciles(panel, "equal", "SYN")).loc[cell.index]
    assert cell["excess"].to_numpy() == pytest.approx(
        ((1 + path["before_cost"]) * (1 - path["cost"]) - 1).to_numpy(), abs=1e-12)
    rep.smoke_test()


def test_the_locked_verdict_and_smoke(pre):
    from tests_earn_reaction import run_locked
    run_locked.smoke_test(pre)
    dev = {"headline_grid_average": {"sharpe": 0.8}}
    locked = {"headline_grid_average": {"sharpe": 0.3},
              "costs": {"30bp": {"mean_return_over_baseline_a_year": -0.01}},
              "events": {"rule": {"horizons_with_a_positive_mean": 2, **{
                  f"sessions_{h}": {"mean_over_universe": m}
                  for h, m in zip(report.HORIZONS, (0.01, -0.01, 0.02), strict=True)}}}}
    got = run_locked.judge(dev, locked)
    assert got["falsified_1_fewer_than_two_horizons_positive"] is False
    assert got["falsified_2_not_above_baseline_at_double_cost"] is True
    assert got["criterion_5_same_sign_and_half"] is False
