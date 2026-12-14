"""Tearsheet numbers against hand calculations on small constructed series. No network, no store."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from quantdesk import tearsheet as ts


def _series(values, start="2020-01-01"):
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), dtype=float)


def test_cagr_total_return_and_vol():
    r = _series([0.001] * 504)
    st = ts.perf_stats(r)
    assert st["n_days"] == 504 and st["years"] == pytest.approx(2.0)
    assert st["cagr"] == pytest.approx(1.001**252 - 1)
    assert st["total_return"] == pytest.approx(1.001**504 - 1)
    assert st["vol_ann"] == pytest.approx(0.0, abs=1e-12)
    assert st["max_drawdown"] == 0 and st["max_drawdown_start"] is None
    assert st["sortino"] is None and st["calmar"] is None  # nothing below zero
    r2 = _series([0.01, -0.02] * 126)
    st2 = ts.perf_stats(r2)
    mu, sd = r2.mean(), r2.std(ddof=1)
    assert st2["sharpe"] == pytest.approx(mu / sd * math.sqrt(252))
    assert st2["vol_ann"] == pytest.approx(sd * math.sqrt(252))
    # Sortino: mean over the root mean square of the below-zero returns (target 0)
    down = math.sqrt(np.mean(np.minimum(r2.to_numpy(), 0) ** 2)) * math.sqrt(252)
    assert st2["sortino"] == pytest.approx(mu * 252 / down)
    assert st2["best_day"] == 0.01 and st2["worst_day"] == -0.02
    q = np.quantile(r2.to_numpy(), 0.05)
    assert st2["var95_daily"] == pytest.approx(q)
    assert st2["cvar95_daily"] == pytest.approx(r2[r2 <= q].mean())


def test_max_drawdown_dates_and_episode_table():
    # equity 1.1, 0.88, 0.792, 1.188 (new high), 1.0692
    r = _series([0.10, -0.20, -0.10, 0.50, -0.10])
    d = r.index
    st = ts.perf_stats(r)
    assert st["max_drawdown"] == pytest.approx(0.792 / 1.1 - 1)
    assert st["max_drawdown_start"] == d[0].strftime("%Y-%m-%d")  # the peak day
    assert st["max_drawdown_trough"] == d[2].strftime("%Y-%m-%d")
    eps = ts.drawdown_episodes(r)
    assert len(eps) == 2
    first, second = eps
    assert first["depth"] == pytest.approx(-0.28) and first["recovered"]
    assert first["start"] == d[0].strftime("%Y-%m-%d")
    assert first["trough"] == d[2].strftime("%Y-%m-%d")
    assert first["recovery"] == d[3].strftime("%Y-%m-%d")
    assert first["days_to_trough"] == (d[2] - d[0]).days
    assert first["days_to_recover"] == (d[3] - d[2]).days
    assert first["length_days"] == (d[3] - d[0]).days
    assert second["depth"] == pytest.approx(-0.10) and not second["recovered"]
    assert second["recovery"] is None and second["days_to_recover"] is None
    assert second["start"] == d[3].strftime("%Y-%m-%d")
    assert second["length_days"] == (d[4] - d[3]).days
    assert len(ts.drawdown_episodes(_series([-0.01, 0.02] * 40), top=3)) <= 3


def test_drawdown_from_the_first_day():
    r = _series([-0.1, 0.05, 0.10])  # never above the initial 1.0 until day 3
    st = ts.perf_stats(r)
    assert st["max_drawdown"] == pytest.approx(-0.1)
    assert st["max_drawdown_start"] == r.index[0].strftime("%Y-%m-%d")
    assert ts.drawdown_episodes(r)[0]["recovered"] is True


def test_beta_alpha_on_constructed_linear_relation():
    rng = np.random.default_rng(1)
    b = _series(rng.normal(0.0004, 0.01, 500))
    r = 0.0002 + 1.5 * b
    rel = ts.relative_stats(r, b)
    assert rel["beta"] == pytest.approx(1.5)
    assert rel["alpha_ann"] == pytest.approx(0.0002 * 252)
    assert rel["alpha_t"] is None  # perfect fit: no standard error
    assert rel["correlation"] == pytest.approx(1.0)
    noisy = r + _series(rng.normal(0, 0.002, 500))
    rn = ts.relative_stats(noisy, b)
    assert rn["beta"] == pytest.approx(1.5, abs=0.05)
    assert rn["alpha_ann"] == pytest.approx(0.0002 * 252, abs=0.05)
    assert rn["alpha_t"] is not None and math.isfinite(rn["alpha_t"])
    # t statistic of the intercept from the textbook formula
    x, y = b.to_numpy(), noisy.to_numpy()
    X = np.c_[np.ones(len(x)), x]
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ coef
    cov = (res @ res / (len(x) - 2)) * np.linalg.inv(X.T @ X)
    assert rn["alpha_t"] == pytest.approx(coef[0] / math.sqrt(cov[0, 0]), rel=1e-6)
    act = noisy - b
    assert rn["tracking_error_ann"] == pytest.approx(act.std(ddof=1) * math.sqrt(252))
    assert rn["information_ratio"] == pytest.approx(act.mean() / act.std(ddof=1) * math.sqrt(252))
    assert rn["information_ratio_lo95"] < rn["information_ratio"] < rn["information_ratio_hi95"]


def test_up_and_down_capture():
    b = _series([0.01, 0.02, -0.01, -0.02] * 6)
    r = _series([0.005, 0.01, -0.02, -0.04] * 6)
    rel = ts.relative_stats(r, b)
    assert rel["up_capture"] == pytest.approx(0.5)  # mean 0.0075 over mean 0.015
    assert rel["down_capture"] == pytest.approx(2.0)  # mean -0.03 over mean -0.015
    assert ts.relative_stats(r.iloc[:5], b.iloc[:5]) is None  # too few days


def test_calendar_year_table_and_monthly_grid():
    idx = pd.to_datetime(["2020-12-30", "2020-12-31", "2021-01-04", "2021-01-29", "2021-02-01"])
    r = pd.Series([0.01, 0.02, -0.05, 0.10, 0.03], index=idx)
    b = pd.Series([0.00, 0.01, 0.01, 0.01, 0.01], index=idx)
    rows = ts.calendar_year_table(r, b, None)
    assert [x["year"] for x in rows] == [2020, 2021]
    assert rows[0]["strategy"] == pytest.approx(1.01 * 1.02 - 1)
    assert rows[1]["strategy"] == pytest.approx(0.95 * 1.10 * 1.03 - 1)
    assert rows[1]["benchmark"] == pytest.approx(1.01**3 - 1)
    assert rows[1]["excess_vs_benchmark"] == pytest.approx(
        rows[1]["strategy"] - rows[1]["benchmark"]
    )
    assert rows[1]["bench_ew"] is None and rows[0]["partial"] and rows[1]["partial"]
    g = ts.monthly_grid(r)
    assert g["years"] == [2020, 2021] and g["months"][0] == "Jan"
    assert g["returns"][0][11] == pytest.approx(1.01 * 1.02 - 1)  # Dec 2020
    assert g["returns"][1][0] == pytest.approx(0.95 * 1.10 - 1)  # Jan 2021
    assert g["returns"][1][1] == pytest.approx(0.03)  # Feb 2021
    assert g["returns"][0][0] is None and g["returns"][1][5] is None
    assert g["year_total"][1] == pytest.approx(rows[1]["strategy"])


def test_monthly_histogram_counts():
    idx = pd.date_range("2020-01-31", periods=6, freq="ME")
    daily = pd.Series([0.015, -0.005, 0.015, 0.025, -0.012, 0.0], index=idx)
    h = ts.monthly_histogram(daily, None)
    assert h["bin_width"] == 0.01
    assert sum(b["strategy_count"] for b in h["bins"]) == 6
    assert all(b["benchmark_count"] is None for b in h["bins"])


def test_align_benchmark_compounds_missing_days():
    b = pd.Series(
        [0.01, 0.02, 0.03, -0.01],
        index=pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"]),
    )
    idx = pd.to_datetime(["2020-01-02", "2020-01-06", "2020-01-07"])  # skips Jan 3
    a = ts.align_benchmark(b, idx)
    assert a.iloc[0] == pytest.approx(0.01)
    assert a.iloc[1] == pytest.approx(1.02 * 1.03 - 1)
    assert a.iloc[2] == pytest.approx(-0.01)
    assert ts.align_benchmark(pd.Series(dtype=float), idx).eq(0).all()


def test_downsample_keeps_the_last_value():
    r = _series(np.random.default_rng(2).normal(0.0003, 0.01, 777))
    pos = ts.downsample_positions(r.index)
    assert pos[-1] == len(r) - 1 and (np.diff(pos) >= 1).all()
    assert len(pos) < 0.25 * len(r)
    c = ts.curves(r, None, None, None, r.index[0], None)
    assert c["dates"][-1] == r.index[-1].strftime("%Y-%m-%d")
    assert c["growth"]["strategy"][-1] == pytest.approx(round(float((1 + r).prod()), 4))
    assert c["growth"]["benchmark"] is None and c["drawdown"]["benchmark"] is None
    assert (
        len(c["growth"]["strategy"]) == len(c["dates"]) == len(c["rolling_sharpe_12m"]["strategy"])
    )
    assert c["rolling_return_12m"]["strategy"][0] is None  # window not yet full
    assert c["drawdown"]["strategy"][-1] == pytest.approx(
        round(float(ts.drawdown_series(r).iloc[-1]), 4)
    )


def _record(n=800, with_bench=True, **extra):
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2019-01-01", periods=n)
    b = pd.Series(rng.normal(0.0004, 0.01, n), index=idx)
    df = pd.DataFrame({"ret": 0.3 * b + rng.normal(0.0002, 0.004, n)}, index=idx)
    df["oos"] = (df.index >= "2019-07-01").astype(int)
    df["holdout"] = (df.index >= "2021-06-01").astype(int)
    df["exposure"] = 0.5
    df["ret_2x"] = df["ret"] - 0.0001
    for k, v in extra.items():
        df[k] = v
    summary = {
        "id": "demo",
        "name": "Demo",
        "family": "t",
        "verdict": "no_edge",
        "metric": "sharpe",
        "point": 0.5,
        "lo": -0.5,
        "hi": 1.0,
        "period": ["2019-07-01", "2021-05-31"],
        "benchmark": None,
        "run_date": "2026-12-14",
        "caveats": [],
    }
    return {"summary": summary, "returns": df, "meta": {"command": "x", "known_biases": ["b"]}}, (
        b if with_bench else None
    )


def test_tearsheet_blocks_json_safety_and_consistency():
    rec, b = _record(bench_ew=lambda: None) if False else _record()
    rec["returns"]["bench_ew"] = b.reindex(rec["returns"].index) * 0.9
    rec["returns"].iloc[5, rec["returns"].columns.get_loc("bench_ew")] = np.nan
    rec["trades"] = pd.DataFrame(
        {
            "symbol": list("ABCD"),
            "entry_date": ["2020-01-02", "2020-02-03", "2020-03-02", "2020-04-01"],
            "exit_date": ["2020-01-06", "2020-02-10", "2020-03-04", "2020-04-30"],
            "days": [4, 7, 2, 29],
            "ret": [0.05, -0.02, 0.03, -0.04],
            "r_multiple": [2.0, -1.0, 1.0, -1.5],
            "exit_reason": ["target", "stop", "target", "stop"],
        }
    )
    rec["sensitivity"] = {
        "metric": "sharpe",
        "axes": {"a": [1, 2], "b": ["x", "y", "z"]},
        "rows": [
            {"params": {"a": a, "b": c}, "is": 0.1 * a + 0.01 * i, "oos": None}
            for a in (1, 2)
            for i, c in enumerate("xyz")
        ],
        "chosen": {"a": 2, "b": "y"},
        "n_trials_total": 6,
    }
    rec["folds"] = [
        {
            "train": ["2019-01-01", "2019-12-31"],
            "test": ["2020-01-01", "2020-12-31"],
            "params": {"a": 1},
            "train_metric": 1.0,
            "test_metric": 0.2,
        }
    ]
    rec["costs"] = [
        {"bps_per_side": 5, "sharpe": 1.0, "cagr": 0.1},
        {"bps_per_side": 10, "sharpe": 0.5, "cagr": 0.05},
    ]
    t = ts.build_tearsheet(rec, b, {"id": "SPY", "is_default": True, "source": "test"})
    json.dumps(t, allow_nan=False)  # JSON safe, no NaN/inf
    df = rec["returns"]
    p = t["periods"]
    assert t["headline_block"] == "oos" and set(p) == {"full", "oos", "holdout", "since_2010"}
    assert p["full"]["n_days"] == len(df)
    assert p["oos"]["start"] == "2019-07-01" and p["oos"]["end"] == "2021-05-31"
    assert p["holdout"]["start"] == "2021-06-01"
    assert p["since_2010"]["start"] == df.index[0].strftime("%Y-%m-%d")
    oos = df.loc["2019-07-01":"2021-05-31", "ret"]
    assert p["oos"]["strategy"]["sharpe"] == pytest.approx(
        oos.mean() / oos.std() * math.sqrt(252), abs=1e-5
    )
    assert (
        p["oos"]["strategy"]["avg_exposure"] == 0.5
        and p["oos"]["strategy"]["time_in_market"] == 1.0
    )
    assert p["oos"]["strategy"]["time_in_market_basis"] == "exposure"
    assert (
        p["oos"]["strategy"]["sharpe_lo95"]
        < p["oos"]["strategy"]["sharpe"]
        < p["oos"]["strategy"]["sharpe_hi95"]
    )
    assert p["oos"]["benchmark"]["n_days"] == len(oos) and p["oos"]["bench_ew"] is not None
    assert p["oos"]["relative"]["beta"] == pytest.approx(0.3, abs=0.1)
    assert t["benchmark"]["available"] and t["benchmark"]["is_default"]
    assert (
        t["windows"]["oos_start"] == "2019-07-01" and t["windows"]["holdout_start"] == "2021-06-01"
    )
    assert (
        t["curves"]["oos_start"] == "2019-07-01" and t["curves"]["growth"]["bench_ew"] is not None
    )
    assert t["curves"]["growth"]["strategy_2x_cost"][-1] < t["curves"]["growth"]["strategy"][-1]
    assert len(t["tables"]["drawdowns"]) <= 5 and t["tables"]["monthly_grid"]["years"][0] == 2019
    assert t["regimes"]["direction"][0]["n_months"] + t["regimes"]["direction"][1]["n_months"] == 23
    assert any(not s["covered"] for s in t["regimes"]["stress"])
    assert (
        any("overlaps the holdout" in n for n in t["data_notes"]) is False
    )  # period ends before it
    # trades
    tr = t["trades"]
    assert tr["n_trades"] == 4 and tr["basis"] == "ret" and tr["win_rate"] == 0.5
    assert tr["avg_win"] == pytest.approx(0.04) and tr["avg_loss"] == pytest.approx(-0.03)
    assert tr["payoff_ratio"] == pytest.approx(0.04 / 0.03) and tr["expectancy"] == pytest.approx(
        0.005
    )
    assert tr["avg_holding_days_winners"] == 3.0 and tr["avg_holding_days_losers"] == 18.0
    assert tr["recent"][0]["symbol"] == "D" and len(tr["recent"]) == 4
    assert {e["exit_reason"]: e["count"] for e in tr["exit_reasons"]} == {"stop": 2, "target": 2}
    assert sum(x["count"] for x in tr["r_multiple"]["bins"]) == 4
    # sensitivity grids: other axes averaged
    g = t["sensitivity"]["grids"][0]
    assert (
        (g["x_axis"], g["y_axis"]) == ("a", "b")
        and g["chosen_x_index"] == 1
        and g["chosen_y_index"] == 1
    )
    assert g["is_mean"][0][0] == pytest.approx(0.1) and g["is_mean"][2][1] == pytest.approx(0.22)
    assert t["sensitivity"]["is_vs_oos_points"] is None
    assert t["folds"]["n_folds"] == 1 and t["folds"]["points"][0]["test_metric"] == 0.2
    # break-even cost extrapolated from the last two levels: sharpe 1.0 -> 0.5 over 5 bp
    c = t["costs"]
    assert c["x_key"] == "bps_per_side"
    assert (
        c["breakeven_sharpe"]["breakeven"] == pytest.approx(15.0)
        and c["breakeven_sharpe"]["extrapolated"]
    )


def test_without_benchmark_or_optional_columns():
    rec, _ = _record()
    rec["returns"] = rec["returns"][["ret"]]
    t = ts.build_tearsheet(rec, None, {"id": "SPY", "reason": "no prices"})
    json.dumps(t, allow_nan=False)
    assert t["periods"]["full"]["relative"] is None and t["periods"]["full"]["benchmark"] is None
    assert t["regimes"] is None and t["curves"]["growth"]["benchmark"] is None
    assert t["benchmark"]["available"] is False and t["benchmark"]["reason"] == "no prices"
    assert t["periods"]["holdout"]["available"] is False
    assert t["periods"]["full"]["strategy"]["time_in_market_basis"] == "nonzero_return"
    assert any("no oos column" in n for n in t["data_notes"])
    assert t["trades"] is None and t["sensitivity"] is None and t["costs"] is None


def test_costs_breakeven_interpolation_and_negative_start():
    c = ts.costs_view([{"bps_per_side": 0, "sharpe": 1.0}, {"bps_per_side": 10, "sharpe": -1.0}])
    assert c["breakeven_sharpe"]["breakeven"] == pytest.approx(5.0)
    assert c["breakeven_sharpe"]["extrapolated"] is False
    neg = ts.costs_view([{"cost_mult": 1, "sharpe": -0.2}, {"cost_mult": 2, "sharpe": -0.4}])
    assert neg["x_key"] == "cost_mult" and neg["breakeven_sharpe"]["breakeven"] is None
    assert ts.costs_view(None) is None


def test_json_safe_converts_nan_inf_and_numpy():
    out = ts.json_safe(
        {
            "a": float("nan"),
            "b": np.float64("inf"),
            "c": np.int64(3),
            "d": pd.Timestamp("2020-01-02"),
            "e": (1.23456789, np.array([1.0, np.nan])),
        }
    )
    assert out == {"a": None, "b": None, "c": 3, "d": "2020-01-02", "e": [1.234568, [1.0, None]]}
    json.dumps(out, allow_nan=False)


def test_cross_strategy_correlation_and_scatter():
    rng = np.random.default_rng(4)
    a = _series(rng.normal(0, 0.01, 300))
    b = a + _series(rng.normal(0, 0.005, 300))
    c = _series(rng.normal(0, 0.01, 40), start="2020-10-01")  # overlaps a for 40 days only
    out = ts.cross_strategy({"a": a, "b": b, "c": c}, {"a": "A"}, {"SPY": a * 0.5, "QQQ": b})
    m, ov = out["correlation"]["matrix"], out["correlation"]["overlap_days"]
    assert out["correlation"]["ids"] == ["a", "b", "c"] and out["correlation"]["names"][0] == "A"
    assert m[0][0] == 1.0 and m[0][1] == pytest.approx(a.corr(b)) and m[0][1] == m[1][0]
    assert ov[0][1] == 300 and ov[0][2] == ov[2][0] == len(a.index.intersection(c.index))
    assert m[0][2] is None if ov[0][2] < 60 else True
    pts = {p["id"]: p for p in out["risk_return"]["points"]}
    assert (
        pts["a"]["oos_cagr"] == pytest.approx(ts.cagr(a), abs=1e-5)
        and pts["a"]["kind"] == "strategy"
    )
    assert pts["a"]["oos_vol_ann"] == pytest.approx(a.std() * math.sqrt(252), abs=1e-5)
    assert pts["SPY"]["kind"] == "reference" and "QQQ" in pts


def test_sparkline_has_exact_last_point():
    r = _series(np.random.default_rng(5).normal(0.0005, 0.01, 1000))
    s = ts.sparkline(r)
    assert len(s) == 52 and s[-1] == pytest.approx(round(float((1 + r).prod()), 4))
    assert ts.sparkline(None) is None and ts.sparkline(r.iloc[:1]) is None
