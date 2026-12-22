"""Step (a) of the ladder against a literal translation of the thesis's functions with
statsmodels (their names, their pandas steps, their date logic; written from their method, not
copied), and the later steps on hand-made cases.

The check on two real development windows (pair selection only) runs with
``QUANTDESK_PAIRS_REAL=1`` and writes ``checks/ladder_proof_real.json``.
"""

import json
import os
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
import pytest
import statsmodels.tsa.stattools as sts
from statsmodels.tsa.api import VAR
from statsmodels.tsa.vector_ar.vecm import VECM, coint_johansen
from tests_mom_div import nyse_calendar
from tests_pairs_vecm import ROOT, ladder

THRESHOLDS = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]


# ------------------------------------------------------------------ the literal translation
def test_trade_intervals_printed(data, first, trade_months):
    dates = pd.DataFrame()
    df = data[data["Date"] >= first]
    dates["Start_test"] = [pd.offsets.BMonthBegin().rollback(x) for x in df["Date"]]
    dates = dates.drop_duplicates()
    dates["End_test"] = dates["Start_test"] + pd.DateOffset(months=12)
    dates["Start_trade"] = dates["End_test"]
    dates["End_test"] = dates["End_test"] - pd.Timedelta(days=1)
    dates["End_trade"] = dates["Start_trade"] + pd.DateOffset(months=trade_months)
    return dates[dates["End_trade"] <= df["Date"].max() + pd.DateOffset(months=1)]


test_trade_intervals_printed.__test__ = False


def adf_test(series):
    return round(sts.adfuller(series, autolag="BIC", result_object=True).pvalue, 3)


def johansen(df):
    best_lag = VAR(df).select_order(maxlags=10).bic
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", np.exceptions.ComplexWarning)
        result = coint_johansen(df, det_order=0, k_ar_diff=best_lag)
    return best_lag, sum(result.lr1 > result.cvt[:, 1])


def vecm_model(df, lag, rank):
    result = VECM(df, k_ar_diff=lag, coint_rank=rank).fit()
    beta = -result.beta[1, :] / result.beta[0, :]
    return result.alpha[:, 0], result.pvalues_alpha[:, 0], beta[0]


def same_sector_pairs(names, sectors):
    return [(x, y) for x, y in combinations(names, 2) if sectors[x] == sectors[y]]


def criteria(dates, data, pairs):
    trades = []
    for periode, (start_test, end_test, start_trade, end_trade) in enumerate(zip(
            dates["Start_test"], dates["End_test"], dates["Start_trade"], dates["End_trade"],
            strict=True)):
        df = data[(data["Date"] >= start_test) & (data["Date"] <= end_test)]
        p_values_adf = {col: adf_test(df[col]) if not df[col].isna().any() else 0
                        for col in df.columns.drop("Date")}
        for x, y in pairs:
            if not (p_values_adf[x] > 0.05 and p_values_adf[y] > 0.05):
                continue
            df_pair = df[[x, y]].copy().reset_index(drop=True)
            best_lag, rank = johansen(df_pair)
            if rank != 1:
                continue
            alpha, p_values, beta = vecm_model(df_pair, best_lag, rank)
            if (p_values[0] < 0.05 and alpha[0] < -0.01) or (
                    p_values[1] < 0.05 and alpha[1] < -0.01):
                spread = df_pair[x] - beta * df_pair[y]
                trades.append({"Stock_one": x, "Stock_two": y, "Start_trade": start_trade,
                               "End_trade": end_trade, "Periode": periode,
                               "Baseline": spread.mean(), "Std": spread.std(), "Beta": beta,
                               "p_value_alpha_one": p_values[0],
                               "p_value_alpha_two": p_values[1]})
    return pd.DataFrame(trades)


def profit_cal(data, p_alpha_one, p_alpha_two):
    data = data.copy()
    data["Prev_Spread"] = np.sign(data["Spread"].shift(1))
    data["Profit_one"] = data["Price_one"].diff() * np.where(data["Prev_Spread"] == 1, -1, 1)
    data["Profit_two"] = data["Price_two"].diff() * np.where(data["Prev_Spread"] == 1, 1, -1)
    if p_alpha_one > 0.05:
        data["Profit"] = data["Profit_two"]
    elif p_alpha_two > 0.05:
        data["Profit"] = data["Profit_one"]
    else:
        data["Profit"] = data["Profit_one"] + data["Profit_two"]
    data = data[(data["Diff"] == -1) & ~pd.isna(data["Profit"]) & (data["Profit"] != 0)]
    return data[["Date", "Profit", "Force_exit"]]


def trading_spread(pairs, data):
    data = data.set_index("Date")
    profit = []
    pairs = pairs.reset_index(drop=True)
    for x in range(len(pairs)):
        one, two = pairs["Stock_one"][x], pairs["Stock_two"][x]
        df = data.loc[pairs["Start_trade"][x]:pairs["End_trade"][x], [one, two]].copy()
        df = df.reset_index().rename(columns={one: "Price_one", two: "Price_two"})
        df["Spread"] = (df["Price_one"] - pairs["Beta"][x] * df["Price_two"]) - pairs[
            "Baseline"][x]
        for std_interval in THRESHOLDS:
            df["entry_exit"] = ((df["Spread"]).abs() > pairs["Std"][x] * std_interval).astype(int)
            df["Diff"] = df["entry_exit"].diff().fillna(0)
            if len(df[df["Diff"] == 1]) > 0:
                df_entries = df[df["Diff"] != 0].reset_index(drop=True)
                df_entries["Force_exit"] = 0
                if df_entries["Diff"].iloc[-1] != -1:
                    last_df = df.tail(1).copy()
                    last_df["Diff"] = -1
                    last_df["Force_exit"] = 1
                    df_entries = pd.concat([df_entries, last_df])
                tmp = profit_cal(df_entries, pairs["p_value_alpha_one"][x],
                                 pairs["p_value_alpha_two"][x])
                tmp = tmp.assign(std_interval=std_interval, Stock_one=one, Stock_two=two,
                                 Periode=pairs["Periode"][x])
                profit.append(tmp)
    return pd.concat(profit, ignore_index=True)


# ------------------------------------------------------------------ made-up prices
def made_up(start="2015-01-02", end="2016-12-30", seed=7):
    """Log prices of 24 names in two sectors: a sector factor, stationary and random-walk own
    parts, and some that drift apart from the rest."""
    rng = np.random.default_rng(seed)
    days = nyse_calendar.planned_sessions(start, end)
    n = len(days)
    names = [f"SYN{k:02d}" for k in range(24)]
    sectors = pd.Series(["a"] * 12 + ["b"] * 12, index=names)
    factor = {s: np.cumsum(rng.normal(0, 0.012, n)) for s in "ab"}
    logs = {}
    for k, name in enumerate(names):
        own = np.zeros(n)
        phi = [0.9, 0.95, 0.97, 1.0, 0.92, 1.01, 0.96][k % 7]
        for t in range(1, n):
            own[t] = phi * own[t - 1] + rng.normal(0, 0.006)
        logs[name] = 4.0 + 0.05 * k + rng.uniform(0.5, 1.5) * factor[sectors[name]] + own
    return pd.DataFrame(logs, index=days), sectors


def literal_run(logs, sectors, first, trade_months):
    data = logs.rename_axis("Date").reset_index()
    dates = test_trade_intervals_printed(data, pd.Timestamp(first), trade_months)
    pairs = criteria(dates, data, same_sector_pairs(list(logs.columns), sectors))
    return dates, pairs, trading_spread(pairs, data)


def fast_pairs(logs, sectors, spans):
    out = []
    for periode, (start, end, *_) in enumerate(spans):
        found = ladder.find_pairs(logs.loc[start:end], sectors)
        out.append(found[found["printed"]].assign(Periode=periode))
    return pd.concat(out, ignore_index=True)


def compare_selection(literal, fast):
    want = literal.set_index(["Periode", "Stock_one", "Stock_two"]).sort_index()
    got = fast.set_index(["Periode", "x", "y"]).sort_index()
    assert list(want.index) == list(got.index)
    for theirs, ours in (("Beta", "beta"), ("Baseline", "mean"), ("Std", "sd"),
                         ("p_value_alpha_one", "p_x"), ("p_value_alpha_two", "p_y")):
        np.testing.assert_allclose(got[ours].to_numpy(float), want[theirs].to_numpy(float),
                                   rtol=1e-7, atol=1e-9, err_msg=theirs)
    return len(want)


def test_step_a_gives_the_pairs_trades_and_profits_of_the_printed_code():
    logs, sectors = made_up()
    logs.iloc[30:33, 3] = np.nan                      # a gap: out of the first periods
    dates, literal, profits = literal_run(logs, sectors, "2015-01-01", 6)
    spans = ladder.periods(logs.index, "2015-01-01", 6)
    assert [s[0] for s in spans] == list(dates["Start_test"])
    assert [s[2] for s in spans] == list(dates["Start_trade"])
    assert [s[3] for s in spans] == list(dates["End_trade"])
    fast = fast_pairs(logs, sectors, spans)
    assert compare_selection(literal, fast) > 40

    step = ladder.step_of("a")
    rows, forced = [], 0
    for pair in fast.itertuples():
        _, _, start_trade, end_trade = spans[pair.Periode]
        window = logs.loc[start_trade:end_trade]
        x, y = window[pair.x].to_numpy(), window[pair.y].to_numpy()
        for k in THRESHOLDS:
            for one in ladder.trade_pair(x, y, pair, k, step):
                rows.append((pair.Periode, pair.x, pair.y, k, window.index[one["exit"]],
                             one["unit"]))
                forced += one["forced"]
    want = profits[["Periode", "Stock_one", "Stock_two", "std_interval", "Date", "Profit"]]
    want = sorted(want.itertuples(index=False, name=None))
    assert len(rows) == len(want) > 500
    for got, ref in zip(sorted(rows), want, strict=True):
        assert got[:5] == ref[:5]
        assert got[5] == pytest.approx(ref[5], abs=1e-12)
    assert forced == int(profits["Force_exit"].sum()) > 0
    # the pieces of one period put together
    table = ladder.ladder(np.exp(logs), sectors, list(logs.columns),
                          pd.DataFrame(True, index=logs.index, columns=logs.columns),
                          pd.Series(0.0001, index=logs.index), first="2015-01-01",
                          trade_months=6, steps="a")["periods"]
    k1 = table[(table["threshold"] == 1.0)].set_index("period")
    ref = profits[profits["std_interval"] == 1.0].groupby(
        ["Periode", "Stock_one", "Stock_two"])["Profit"].sum().groupby("Periode").mean()
    np.testing.assert_allclose(k1["unit"].to_numpy(),
                               ref.reindex(range(len(spans))).fillna(0.0), rtol=0, atol=1e-12)


# ------------------------------------------------------------------ dates
def test_102_periods_and_the_four_of_2025():
    days = nyse_calendar.planned_sessions("2015-01-01", "2024-12-31")
    main = ladder.periods(days, "2015-01-01", 6, "2024-12-31")
    assert len(main) == 102
    assert (main[0][2].year, main[0][2].month) == (2016, 1)
    assert (main[-1][3].year, main[-1][3].month) == (2024, 12)
    assert len(ladder.periods(days, "2015-01-01", 6)) == 103       # the printed cut
    late = ladder.periods(nyse_calendar.planned_sessions("2024-01-01", "2025-04-30"),
                          "2024-01-01", 1)
    assert [(s[2].year, s[2].month) for s in late] == [(2025, 1), (2025, 2), (2025, 3),
                                                       (2025, 4)]


# ------------------------------------------------------------------ the later steps
def test_a_window_that_starts_outside_gives_no_entry_until_it_has_been_back_in():
    gap = np.array([3.0, 3.0, 0.2, 2.5, 2.5, 0.2, 2.5])
    assert ladder.signals(gap, 1.0, 1.0, False) == [(3, 5, False), (6, 6, True)]
    assert ladder.signals(np.array([3.0, 0.2, 0.3]), 1.0, 1.0, False) == []
    assert ladder.delayed((6, 6, True), 0, 7) is None            # entry and forced exit
    assert ladder.delayed((3, 5, False), 1, 7) == (3, 4, 6, False)
    assert ladder.delayed((3, 6, False), 1, 7) == (3, 4, 6, True)


def test_exit_at_the_mean():
    gap = np.array([0.0, 1.5, 0.5, 1.5, 0.4, -0.1, -1.5, -0.5])
    assert ladder.signals(gap, 1.0, 1.0, False) == [(1, 2, False), (3, 4, False), (6, 7, False)]
    assert ladder.signals(gap, 1.0, 1.0, True) == [(1, 5, False), (6, 7, True)]


class P:
    beta, p_x, p_y, mean, sd = 2.0, 0.01, 0.2, 0.0, 1.0


def test_profit_conventions_and_costs_by_hand():
    x = np.array([0.00, 0.00, -0.04, -0.04])
    y = np.array([0.00, 0.00, 0.01, 0.01])
    gap = np.array([0.0, 1.5, 0.0, 0.0])                        # short x, long y
    trade = (1, 1, 2, False)
    # printed: y is not significant, so only x is traded
    assert ladder.profit(x, y, gap, P, trade, ladder.step_of("a"))[0] == pytest.approx(0.04)
    unit, gross = ladder.profit(x, y, gap, P, trade, ladder.step_of("c"))
    assert unit == pytest.approx(0.04 + 2 * 0.01) and gross == pytest.approx(unit / 3)
    unit, _ = ladder.profit(x, y, gap, P, trade, ladder.step_of("f"))
    assert unit == pytest.approx(0.06 - 2 * 0.0005 * 3 - 1 * 0.005 / 252 * 1)
    # the other side: long x, short 2 y
    unit, _ = ladder.profit(x, y, -gap, P, trade, ladder.step_of("f"))
    assert unit == pytest.approx(-0.06 - 0.003 - 2 * 0.005 / 252)


def test_steps_and_members():
    assert ladder.step_of("a") == ladder.Step(False, False, False, 0, False, False)
    assert ladder.step_of("d") == ladder.Step(True, True, True, 0, False, False)
    assert ladder.step_of("g") == ladder.Step(True, True, True, 1, True, True)
    logs, sectors = made_up(end="2016-08-31")
    member = pd.DataFrame(True, index=logs.index, columns=logs.columns)
    member.iloc[:, :3] = False                     # three names were no members then
    out = ladder.ladder(np.exp(logs), sectors, list(logs.columns)[1:], member,
                        pd.Series(0.0, index=logs.index), first="2015-01-01", trade_months=6,
                        thresholds=(1.0,))
    pairs = out["pairs"]
    assert not pairs[pairs["today"]][["x", "y"]].isin(["SYN00"]).any().any()
    assert not pairs[pairs["as_of"]][["x", "y"]].isin(["SYN00", "SYN01", "SYN02"]).any().any()
    by_step = out["periods"].groupby("step")["trades"].sum()
    assert set(by_step.index) == set("abcdefg") and by_step.min() > 0
    summary = ladder.summary(out["periods"], 6)
    assert set(summary["a"]) == {"unit"} and set(summary["c"]) == {"unit", "gross"}
    mean = summary["f"]["gross"]["mean_over_thresholds"]
    assert mean["accumulated"] < summary["e"]["gross"]["mean_over_thresholds"]["accumulated"]


# ------------------------------------------------------------------ two real windows
@pytest.mark.skipif(os.environ.get("QUANTDESK_PAIRS_REAL") != "1",
                    reason="real development data: QUANTDESK_PAIRS_REAL=1")
def test_pair_selection_on_two_real_development_windows(monkeypatch):
    """Pair selection only: no trade and no profit is computed."""
    from bench import guard
    from tests_pairs_vecm import data

    monkeypatch.delenv("QUANTDESK_STORE")
    monkeypatch.delenv("QUANTDESK_NL_ROOT")
    panel = guard.dev_panel("pairs_vecm", data.fetch_stocks)
    logs = np.log(panel.prices)
    member, sectors = panel.extra["member"], panel.extra["sector"]
    report = []
    for year in (2007, 2014):
        start = pd.offsets.BMonthBegin().rollback(pd.Timestamp(f"{year}-03-05"))
        end = start + pd.DateOffset(months=12) - pd.Timedelta(days=1)
        window = logs.loc[start:end]
        row = member.loc[:end].iloc[-1]
        names = sorted(n for n in row.index[row.to_numpy(bool)] if sectors.get(n, ""))
        window = window[names]
        printed_dates = pd.DataFrame({"Start_test": [start], "End_test": [end],
                                      "Start_trade": [end], "End_trade": [end]})
        literal = criteria(printed_dates, window.rename_axis("Date").reset_index(),
                           same_sector_pairs(names, sectors))
        found = ladder.find_pairs(window, sectors)
        fast = found[found["printed"]].assign(Periode=0)
        count = compare_selection(literal, fast)
        report.append({"formation": [str(start.date()), str(end.date())], "names": len(names),
                       "days": len(window), "same_sector_pairs": len(
                           same_sector_pairs(names, sectors)),
                       "pairs_selected_by_both": count, "difference": 0,
                       "corrected_filter_pairs": int(found["corrected"].sum())})
    path = ROOT / "docs/research/next-level/results/pairs_vecm/checks/ladder_proof_real.json"
    path.write_text(json.dumps(report, indent=1) + "\n")
