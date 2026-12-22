"""The frozen rule on hand-computable cases: calendar, fill days, universe, score, tranches."""

import mom_signal
import numpy as np
import nyse_calendar as cal
import pandas as pd
import pytest
from conftest import toy_data, toy_panel

#: NYSE holidays 2022 to 2026 as the exchange published them
HOLIDAYS = {
    2022: "01-17 02-21 04-15 05-30 06-20 07-04 09-05 11-24 12-26",
    2023: "01-02 01-16 02-20 04-07 05-29 06-19 07-04 09-04 11-23 12-25",
    2024: "01-01 01-15 02-19 03-29 05-27 06-19 07-04 09-02 11-28 12-25",
    2025: "01-01 01-09 01-20 02-17 04-18 05-26 06-19 07-04 09-01 11-27 12-25",
    2026: "01-01 01-19 02-16 04-03 05-25 06-19 07-03 09-07 11-26 12-25",
}


def day(text: str) -> pd.Timestamp:
    return pd.Timestamp(text)


@pytest.mark.parametrize("year", sorted(HOLIDAYS))
def test_planned_calendar_matches_the_exchange(year):
    weekdays = pd.bdate_range(f"{year}-01-01", f"{year}-12-31")
    closed = {f"{d:%m-%d}" for d in weekdays if not cal.is_planned_session(d)}
    assert closed == set(HOLIDAYS[year].split())


def test_unforeseeable_closures_stay_in_the_planned_calendar():
    assert cal.is_planned_session("2012-10-29") and cal.is_planned_session("2001-09-11")
    assert not cal.is_planned_session("2018-12-05")  # announced days before
    assert cal.next_session("2021-12-31") == day("2022-01-03")
    assert cal.last_session_of_month("2024-03-01") == day("2024-03-28")  # Good Friday on 29th
    assert list(cal.rest_of_month("2024-03-26").strftime("%d")) == ["27", "28"]


def test_fill_days_are_sessions_1_6_11_16_and_rows_are_the_day_before():
    days = cal.planned_sessions("2003-12-01", "2004-02-27")
    rows = [(f"{days[i]:%Y-%m-%d}", which) for i, which in mom_signal.fill_schedule(days)]
    # January 2004 sessions 1, 6, 11, 16 are the 2nd, 9th, 16th and 26th
    assert rows[:4] == [("2003-12-31", 0), ("2004-01-08", 1), ("2004-01-15", 2),
                        ("2004-01-23", 3)]
    # February: sessions 1, 6, 11, 16 are the 2nd, 9th, 17th (16th a holiday) and 24th;
    # that 1 March opens a month is known from the calendar
    assert rows[4:8] == [("2004-01-30", 0), ("2004-02-06", 1), ("2004-02-13", 2),
                         ("2004-02-23", 3)]
    assert rows[8] == ("2004-02-27", 0) and len(rows) == 9


def test_fill_days_do_not_depend_on_rows_that_follow():
    days = cal.planned_sessions("2003-12-01", "2004-06-30")
    full = mom_signal.fill_schedule(days)
    for end in (21, 22, 40, 61, 100):
        assert mom_signal.fill_schedule(days[:end]) == [x for x in full if x[0] < end]


def market_from(close: np.ndarray, names: list[str], *, raw=None, dollar=None, member=None):
    """A Market with hand-set prices (day x stock)."""
    days = cal.planned_sessions("2000-01-03", "2006-12-29")[: len(close)]
    close = np.asarray(close, dtype=float)
    dollar = np.full(close.shape, 5e7) if dollar is None else dollar
    return mom_signal.Market(
        days=days, names=np.array(names), close=close,
        raw=close.copy() if raw is None else raw,
        dollar={"traded": dollar, "adjusted": dollar},
        member=np.ones(close.shape, bool) if member is None else member,
        count=np.cumsum(np.isfinite(close), axis=0),
        factors=np.ones((len(close), 4)), bills=np.ones(len(close)))


def momentum_market(end_values: dict) -> mom_signal.Market:
    """253 days; ``end_values[name] = (P(F-1-252), P(F-1-126), P(F-1-63), P(F-1-21), P(F-1))``."""
    close = np.full((253, len(end_values)), 10.0)
    for j, values in enumerate(end_values.values()):
        for back, value in zip((252, 126, 63, 21, 0), values, strict=True):
            close[252 - back, j] = value
    return market_from(close, list(end_values))


def test_eligibility_filters():
    close = np.full((260, 6), 10.0)
    raw = close.copy()
    dollar = np.full(close.shape, 5e7)
    member = np.ones(close.shape, bool)
    member[-1, 1] = False                    # left the index at F-1
    raw[-1, 2] = 5.0                         # not above 5 USD
    dollar[-60:, 3] = 2e7                    # median not above 20M
    close[-1 - 126, 4] = np.nan              # a point the score reads
    close[:10, 5] = np.nan                   # 250 closes only
    m = market_from(close, list("ABCDEF"), raw=raw, dollar=dollar, member=member)
    assert mom_signal.eligible(m, 259).tolist() == [0]
    dollar[-60:-30, 3] = 2.2e7               # 30 days above, 30 at 2e7: median 2.1e7
    assert mom_signal.eligible(m, 259).tolist() == [0, 3]
    dollar[-5, 3] = np.nan                   # 59 values only
    assert mom_signal.eligible(m, 259).tolist() == [0]
    assert len(mom_signal.eligible(m, 251)) == 0  # fewer than 253 rows


def residual_case(monkeypatch, residual):
    """Names A, B, ... whose raw rank is their position (A worst), with the given residuals."""
    names = "ABCDE"[: len(residual)]
    m = momentum_market({name: (10, 10, 10, 11 + k, 11 + k) for k, name in enumerate(names)})
    monkeypatch.setattr(mom_signal, "residual_momentum",
                        lambda m, i, cols: np.array(residual, dtype=float)[cols])
    cols = np.arange(len(names))
    return lambda rank: mom_signal.scores(m, 252, cols, "raw_plus_residual", rank)


def test_a_missing_residual_gets_the_median_rank_even_number_of_names(monkeypatch):
    # 4 names, C has none. There are 1.0, -2.0, 3.0 (odd): their median is 1.0, C ties with A.
    # ranks of (1.0, -2.0, 1.0, 3.0) = 2.5, 1, 2.5, 4, over 4 names.
    score = residual_case(monkeypatch, [1.0, -2.0, np.nan, 3.0])
    raw = np.array([1, 2, 3, 4]) / 4
    np.testing.assert_allclose(score("all_eligible"),
                               (raw + np.array([2.5, 1, 2.5, 4]) / 4) / 2)
    np.testing.assert_allclose(score(None), score("all_eligible"))       # the rule of the yaml
    # the other reading: A, B, D ranked among themselves (2, 1, 3 of 3), C at one half
    np.testing.assert_allclose(score("valid_only"),
                               (raw + np.array([2 / 3, 1 / 3, 0.5, 1.0])) / 2)


def test_a_missing_residual_gets_the_median_rank_odd_number_of_names(monkeypatch):
    # 5 names, C has none. There are 1.0, -2.0, 0.5, 3.0 (even): their median is 0.75, and
    # ranks of (1.0, -2.0, 0.75, 0.5, 3.0) = 4, 1, 3, 2, 5, over 5 names.
    score = residual_case(monkeypatch, [1.0, -2.0, np.nan, 0.5, 3.0])
    raw = np.array([1, 2, 3, 4, 5]) / 5
    np.testing.assert_allclose(score("all_eligible"),
                               (raw + np.array([4, 1, 3, 2, 5]) / 5) / 2)
    np.testing.assert_allclose(score("valid_only"),
                               (raw + np.array([3 / 4, 1 / 4, 0.5, 2 / 4, 4 / 4])) / 2)


def test_no_residual_at_all_and_an_unknown_reading():
    np.testing.assert_allclose(mom_signal.residual_percentiles(np.full(4, np.nan),
                                                               "all_eligible"), 2.5 / 4)
    with pytest.raises(ValueError, match="residual_rank"):
        mom_signal.residual_percentiles(np.zeros(3), "other")
    assert mom_signal.RULE["residual_rank"] == "all_eligible"


def test_the_dollar_volume_argument_picks_the_series():
    close = np.full((260, 3), 10.0)
    m = market_from(close, list("ABC"))
    low = np.full(close.shape, 5e7)
    low[:, 1] = 1.9e7                          # B traded more than 20M, its adjusted volume not
    m.dollar = {"traded": np.full(close.shape, 5e7), "adjusted": low}
    assert m.names[mom_signal.eligible(m, 259)].tolist() == ["A", "B", "C"]
    assert m.names[mom_signal.eligible(m, 259, "traded")].tolist() == ["A", "B", "C"]
    assert m.names[mom_signal.eligible(m, 259, "adjusted")].tolist() == ["A", "C"]
    with pytest.raises(KeyError):
        mom_signal.eligible(m, 259, "other")
    assert mom_signal.RULE["dollar_volume_series"] == {"traded": "dollar_volume_traded",
                                                       "adjusted": "dollar_volume"}


def test_raw_score_is_the_mean_percentile_of_the_three_returns():
    # returns to F-1-21 over (63, 126, 252): P21/P63, P21/P126, P21/P252
    m = momentum_market({
        "AAA": (10, 10, 10, 20, 10),     # +100%, +100%, +100%  ranks 4, 4, 4
        "BBB": (10, 12, 12, 15, 10),     # +25%,  +25%,  +50%   ranks 3, 3, 3
        "CCC": (10, 20, 10, 11, 10),     # +10%,  -45%,  +10%   ranks 2, 1, 2
        "DDD": (10, 10, 20, 10, 10),     # -50%,   0%,    0%    ranks 1, 2, 1
    })
    cols = mom_signal.eligible(m, 252)
    assert cols.tolist() == [0, 1, 2, 3]
    score = mom_signal.scores(m, 252, cols, "raw")
    assert score.tolist() == pytest.approx([12 / 12, 9 / 12, 5 / 12, 4 / 12])
    assert m.names[mom_signal.ranking(m, 252, cols, "raw")].tolist() == ["AAA", "BBB", "CCC",
                                                                        "DDD"]


def test_ties_get_the_average_rank_and_order_by_ticker():
    m = momentum_market({"ZZZ": (10, 10, 10, 20, 10), "MMM": (10, 10, 10, 11, 10),
                         "AAA": (10, 10, 10, 20, 10)})
    cols = mom_signal.eligible(m, 252)
    score = mom_signal.scores(m, 252, cols, "raw")
    assert score.tolist() == pytest.approx([2.5 / 3, 1 / 3, 2.5 / 3])
    assert m.names[mom_signal.ranking(m, 252, cols, "raw")].tolist() == ["AAA", "ZZZ", "MMM"]


def test_residual_momentum_against_a_regression_by_hand():
    days = cal.planned_sessions("2000-01-03", "2004-12-31")[:800]
    data = toy_data(days, n_stocks=5, seed=3)
    data["prices"].iloc[799 - 21 * 30, 4] = np.nan    # one block end missing for the last stock
    m = mom_signal.market_of(toy_panel(data))
    i = 799
    got = mom_signal.residual_momentum(m, i, np.arange(5))
    assert np.isnan(got[4]) and np.isfinite(got[:4]).all()

    close, etf = data["prices"], data["extra"]["factors"]
    rf = data["rf"].to_numpy()
    rows = []
    for k in range(1, 37):  # block 1 is the latest
        end, start = i - 21 * (k - 1), i - 21 * k
        bills = np.prod(1 + rf[start + 1 : end + 1]) - 1
        ret = etf.iloc[end] / etf.iloc[start] - 1
        rows.append((bills, ret["SPY"] - bills, ret["IWM"] - ret["SPY"],
                     ret["IWD"] - ret["IWF"], end, start))
    x = np.array([[1.0, r[1], r[2], r[3]] for r in rows])
    for j in range(4):
        y = np.array([close.iloc[r[4], j] / close.iloc[r[5], j] - 1 - r[0] for r in rows])
        beta = np.linalg.solve(x.T @ x, x.T @ y)
        used = (y - x @ beta)[1:12]  # blocks 2 to 12
        assert len(used) == 11
        assert got[j] == pytest.approx(used.sum() / used.std(ddof=1), rel=1e-9)

    # the combined score: raw re-ranked to percentiles; residual percentile over all five names,
    # the one without 36 blocks at the median of the other four
    cols = np.arange(5)
    total = mom_signal.raw_rank_sum(m, i, cols)
    raw_pct = pd.Series(total).rank() / 5
    res_pct = pd.Series(got).fillna(pd.Series(got).median()).rank() / 5
    want = (raw_pct + res_pct) / 2
    assert mom_signal.scores(m, i, cols, "raw_plus_residual").tolist() == pytest.approx(
        want.tolist())


def test_tranche_keeps_a_holding_within_twice_n():
    ranked = list("CDAEBF")
    assert mom_signal.renew(["A", "B"], ranked, 2) == ["A", "C"]   # A third, B fifth
    assert mom_signal.renew(["A", "E"], ranked, 2) == ["A", "E"]   # both within 4, not top 2
    assert mom_signal.renew(["A", "X"], ranked, 2) == ["A", "C"]   # X not eligible any more
    assert mom_signal.renew([], ranked, 3) == ["C", "D", "A"]
    assert mom_signal.renew(["B"], ["A"], 2) == ["A"]             # fewer eligible than n


def test_book_is_the_sum_of_four_lists_and_a_leaver_waits_for_its_tranche():
    days = cal.planned_sessions("2002-10-01", "2004-03-31")
    data = toy_data(days, n_stocks=10, seed=1)
    panel = toy_panel(data)
    weights = mom_signal.mom_weights(panel, "raw", 4)
    gross = weights.sum(axis=1)
    assert gross.iloc[:4].tolist() == pytest.approx([0.25, 0.5, 0.75, 1.0])
    assert np.allclose(gross.iloc[3:], 1.0) and weights.to_numpy().max() <= 4 / 16 + 1e-12
    assert np.allclose(weights * 16, np.round(weights * 16))   # multiples of 1/(4n)

    # a name held in several lists leaves the index on 10 February 2004
    before = weights.loc["2004-02-06"]
    name = before.idxmax()
    data["extra"]["member"].loc["2004-02-10":, name] = False
    after = mom_signal.mom_weights(toy_panel(data), "raw", 4)
    held = after[name]
    pd.testing.assert_series_equal(held.loc[:"2004-02-06"], weights[name].loc[:"2004-02-06"])
    renewals = held.loc["2004-02-10":]        # one tranche at each row: 13th, 23rd, 27th, 5 March
    assert (renewals.diff().dropna() <= 1e-12).all()
    assert renewals.iloc[3] == 0 and renewals.iloc[:3].max() <= before[name]


def test_delisted_name_stays_until_renewal_and_loses_the_delisting_return():
    from bench import engine

    days = cal.planned_sessions("2002-10-01", "2004-03-31")
    data = toy_data(days, n_stocks=10, seed=1)
    weights = mom_signal.mom_weights(toy_panel(data), "raw", 4)
    name = weights.loc["2004-02-06"].idxmax()
    gone = pd.Timestamp("2004-02-11")
    for table in (data["prices"], data["extra"]["close_raw"]):
        table.loc[gone:, name] = np.nan
    panel = toy_panel(data, eval_start="2004-01-02")
    after = mom_signal.mom_weights(panel, "raw", 4)
    assert after.loc["2004-02-13", name] > 0    # F-1 of session 11: other lists still hold it
    assert after.loc["2004-03-12", name] == 0   # all four renewed without it
    costs = engine.Costs(bps=0.0)
    lost = engine.run_weights(panel, after, costs, cash="zero", info=None, missing="hold",
                              delisting={"*": -0.30})
    kept = engine.run_weights(panel, after, costs, cash="zero", info=None, missing="hold",
                              delisting={"*": 0.0})
    weight = lost.held.loc[gone, name]
    assert weight > 0
    assert kept.daily.loc[gone, "net"] - lost.daily.loc[gone, "net"] == pytest.approx(
        0.30 * weight)


@pytest.mark.parametrize("signal", mom_signal.SIGNALS)
def test_no_look_ahead(signal):
    from bench import probes

    days = cal.planned_sessions("2001-01-02", "2005-03-31")
    panel = toy_panel(toy_data(days, n_stocks=15, seed=2), eval_start="2004-01-02")
    out = probes.lookahead(mom_signal.mom_weights, panel, {"signal": signal, "n": 4}, cuts=8)
    assert out.ok, out.message()
    assert not [w for w in out.warnings if "ends on" in w], out.warnings
    assert out.reacts_to["prices"] and out.reacts_to["member"]
    assert out.reacts_to["factors"] == (signal == "raw_plus_residual")
