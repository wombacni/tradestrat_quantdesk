"""Tests of learned_weights on made-up prices (no real data, no registry row).

    <python> -m pytest -q scripts/nl/tests_learned_weights
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import nnls

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg  # noqa: E402

from quantdesk import risk_metrics as rm  # noqa: E402
from tests_learned_weights import data, report, rule  # noqa: E402

PRIORS = (60, 240, 960)
BENCH = report.MADE_UP_BENCH
PRE = prereg.load(report.CANDIDATE)      # read before the tests point the bench elsewhere


@pytest.fixture(autouse=True)
def _no_registry(tmp_path, monkeypatch):
    """Nothing may reach the real registry or results from a test."""
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))


@pytest.fixture(scope="module")
def panel():
    return report.made_up_us(low_vol_premium=0.0015)


@pytest.fixture(scope="module")
def built(panel):
    return rule.us_books(panel, PRIORS, BENCH)


# --------------------------------------------------------------------------------- ranks
def test_unit_rank_values_and_ties():
    z = rule.unit_rank(np.array([[10.0], [30.0], [20.0], [30.0]]))[:, 0]
    expect = math.sqrt(12) * ((np.array([1.0, 3.5, 2.0, 3.5]) - 0.5) / 4 - 0.5)
    assert np.allclose(z, expect)
    many = rule.unit_rank(np.arange(1000.0)[:, None])[:, 0]
    assert abs(many.mean()) < 1e-12 and abs(many.var() - 1.0) < 1e-5


def test_month_end_rows_follow_the_planned_calendar():
    days = pd.bdate_range("2005-11-01", "2006-04-28")
    ends = [d.strftime("%Y-%m-%d") for d in days[rule.month_end_rows(days)]]
    assert ends == ["2005-11-30", "2005-12-30", "2006-01-31", "2006-02-28", "2006-03-31",
                    "2006-04-28"]
    cut = days[days <= "2006-01-31"]     # the data ends on a month end: it is still one
    assert cut[rule.month_end_rows(cut)][-1] == pd.Timestamp("2006-01-31")
    good_friday = pd.bdate_range("2018-03-01", "2018-03-29")   # 30 March 2018 was closed
    assert good_friday[rule.month_end_rows(good_friday)][-1] == pd.Timestamp("2018-03-29")


# ------------------------------------------------------------------------------ features
def test_features_are_the_dashboard_functions(panel):
    market = rule.us_market(panel, BENCH)
    values = rule.feature_values(market)
    d = len(market.decisions) - 3
    i = market.decisions[d]
    j = 20
    p = pd.Series(market.close[:, j])
    r = np.log(p / p.shift(1))
    assert np.isclose(values[d, j, 0], p[i - 21] / p[i - 252] - 1)
    assert np.isclose(values[d, j, 1], p[i] / p[i - 251 : i + 1].max() - 1)
    assert np.isclose(values[d, j, 2], p[i] / p[i - 199 : i + 1].mean() - 1)
    assert np.isclose(values[d, j, 4], -r[i - 251 : i + 1].std(ddof=1))
    x = np.log(pd.Series(market.bench) / pd.Series(market.bench).shift(1))
    z = rm.excess_z(r, x, 126, 252)
    assert np.isclose(values[d, j, 3], z[i])
    past = slice(i - 126 - 251, i - 126 + 1)              # the 252 sessions before the horizon
    beta = np.cov(x[past], r[past])[0, 1] / np.var(x[past], ddof=1)
    resid = r[past] - r[past].mean() - beta * (x[past] - x[past].mean())
    s = math.sqrt((resid ** 2).sum() / 250)
    gap = r[i - 125 : i + 1].sum() - beta * x[i - 125 : i + 1].sum()
    assert np.isclose(values[d, j, 3], gap / (s * math.sqrt(126)))


def test_a_missing_close_inside_a_window_makes_the_stock_ineligible(panel):
    market = rule.us_market(panel, BENCH)
    d = len(market.decisions) - 2
    i = market.decisions[d]
    j = 30
    before = rule.cross_sections(market)[d]
    assert j in before.cols
    market.close = market.close.copy()
    market.close[i - 300, j] = np.nan
    after = rule.cross_sections(market)[d]
    assert j not in after.cols and len(after.cols) == len(before.cols) - 1


def test_eligibility_filters(panel, built):
    market = built[1]["market"]
    names = list(market.names)
    late = market.decisions[-1]
    cols = set(built[1]["crosses"][-1].cols.tolist())
    assert names.index("SYN010") not in cols            # 10M USD a day
    assert names.index("SYN006") not in cols            # the series has ended
    assert names.index("SYN008") not in cols            # left the index
    assert names.index("SYN020") in cols
    first = built[1]["crosses"][0]
    assert market.days[first.row] < pd.Timestamp("2001-08-01") or not len(first.cols)
    assert market.member[late, names.index("SYN007")]


# ----------------------------------------------------------------------------------- fit
def _moments(seed=0, k=5, n=4000):
    rng = np.random.default_rng(seed)
    common = rng.normal(size=(n, 1))
    z = 0.7 * common + rng.normal(size=(n, k))
    y = z @ np.array([0.10, 0.02, -0.05, 0.03, 0.08]) + rng.normal(size=n)
    return z.T @ z / n, z.T @ y / n


def test_solve_tends_to_equal_weights_and_to_least_squares():
    s, g = _moments()
    heavy = rule.solve(s, g, 1e9)["w"]
    assert np.allclose(heavy, heavy.mean(), rtol=1e-6) and heavy.mean() > 0
    assert np.isclose(heavy.mean(), g.sum() / s.sum())
    light = rule.solve(s, g, 0.0)["w"]
    reference, _ = nnls(np.linalg.cholesky(s).T, np.linalg.solve(np.linalg.cholesky(s), g))
    assert np.allclose(light, reference, atol=1e-8)
    assert light[2] == 0.0 and (light >= 0).all()


def test_solve_equals_nnls_on_the_augmented_system():
    s, g = _moments(seed=3)
    for lam in (0.05, 0.5, 4.0):
        w0 = np.full(5, g.sum() / s.sum())
        chol = np.linalg.cholesky(s)
        a = np.vstack([chol.T, math.sqrt(lam) * np.eye(5)])
        b = np.r_[np.linalg.solve(chol, g), math.sqrt(lam) * w0]
        reference, _ = nnls(a, b)
        got = rule.solve(s, g, lam)
        assert np.allclose(got["w"], reference, atol=1e-8) and not got["fallback"]


def test_solve_falls_back_to_the_composite_when_the_sum_does_not_predict():
    s, g = _moments()
    got = rule.solve(s, -g, 0.5)
    assert got["fallback"] and np.array_equal(got["w"], np.ones(5))


def test_fit_uses_only_targets_complete_by_its_date(panel):
    market = rule.us_market(panel, BENCH)
    crosses = rule.cross_sections(market)
    fitted = rule.fits(market, crosses, PRIORS)
    first = fitted[0]
    assert first["date"] == pd.Timestamp("2005-12-30")
    months = [c for c in crosses if market.days[c.row] >= rule.FIRST_TRAINING
              and c.row + rule.HORIZON + 1 <= first["row"]]
    assert first["months"] == len(months) == 50
    assert market.days[months[0].row] == pd.Timestamp("2001-07-31")
    assert months[-1].row + 64 <= first["row"] < crosses[crosses.index(months[-1]) + 1].row + 64
    changed = rule.us_market(panel, BENCH)
    changed.close = changed.close.copy()
    changed.close[first["row"] + 1 :] *= np.linspace(1.0, 3.0, len(market.days) - first["row"] - 1
                                                    )[:, None]
    again = rule.fits(changed, rule.cross_sections(changed), PRIORS)[0]
    for m in PRIORS:
        assert np.array_equal(first["weights"][m], again["weights"][m])


def test_the_learner_finds_a_planted_premium_and_shrinks_with_the_prior(built):
    fitted = built[1]["fits"]
    last = fitted[-1]["weights"]
    share = {m: last[m] / last[m].sum() for m in PRIORS}
    vol = rule.NAMES.index("VOL")
    assert share[60][vol] > share[240][vol] > share[960][vol] > 0.2
    assert max(abs(share[960] - 0.2)) < max(abs(share[60] - 0.2))
    assert all((f["weights"][m] >= 0).all() for f in fitted for m in PRIORS)


def test_target_of_a_series_that_ends_is_its_last_close():
    close = np.array([[10.0, 10.0], [11.0, 20.0], [12.0, np.nan], [13.0, np.nan]])
    last = rule.filled(close)
    got = rule.forward_return(close, last, 0, 3, np.array([0, 1]))
    assert np.allclose(got, [0.3, 1.0])
    assert np.isnan(rule.forward_return(close, last, 2, 3, np.array([1]))[0])


# --------------------------------------------------------------------------------- books
def test_renew_keeps_inside_the_band_and_fills_up():
    ranked = np.arange(100, 200)
    held = rule.renew([], ranked, 30, 90)
    assert held == list(range(100, 130))
    ranked2 = np.r_[np.arange(150, 200), np.arange(100, 150)]   # the old holdings rank 51 to 80
    assert rule.renew(held, ranked2, 30, 90) == held
    ranked3 = np.r_[np.arange(130, 200), np.arange(100, 130)]   # ... now 71 to 100
    kept = rule.renew(held, ranked3, 30, 90)
    assert kept[:20] == list(range(100, 120)) and kept[20:] == list(range(130, 140))
    assert rule.renew([1, 2], np.array([2, 3]), 2, 2) == [2, 3]   # 1 is no longer eligible


def test_books_are_fully_invested_in_thirty_names(panel, built):
    books, model = built
    for name in ("prior_60", "prior_240", "prior_960", rule.COMPOSITE, rule.MOM_ONLY):
        frame = books[name]
        assert frame.index[0] == pd.Timestamp("2005-12-30")
        assert ((frame > 0).sum(axis=1) == 30).all()
        assert np.allclose(frame.sum(axis=1), 1.0) and frame[BENCH].eq(0).all()
    assert np.allclose(books[rule.EQUAL].sum(axis=1), 1.0)
    assert books[rule.INDEX].shape[0] == 1 and books[rule.INDEX][BENCH].iloc[0] == 1.0
    eligible = {market_day: set(model["market"].names[c.cols])
                for c, _ in model["scored"] for market_day in [model["market"].days[c.row]]}
    for day, row in books["prior_60"].iterrows():
        assert set(row.index[row > 0]) <= eligible[day]


def test_composite_and_momentum_forecasts(built):
    cross, scores = built[1]["scored"][10]
    assert np.allclose(scores[rule.COMPOSITE], cross.z.sum(axis=1))
    assert np.allclose(scores[rule.MOM_ONLY], cross.z[:, 0])
    table = built[1]["table"]
    day = built[1]["market"].days[cross.row]
    w = rule.latest_weights(table, day)[60].reindex(rule.NAMES).to_numpy()
    assert np.allclose(scores["prior_60"], cross.z @ w)
    assert rule.latest_weights(table, "2005-12-29") is None
    assert rule.latest_weights(table, "2006-12-28").name == pd.Timestamp("2005-12-30")
    assert rule.latest_weights(table, "2006-12-29").name == pd.Timestamp("2006-12-29")


# ------------------------------------------------------------------------------- readings
def test_look_ahead_probe_passes_and_reacts(panel):
    got = report.probe(panel, PRIORS, BENCH, cuts=3)
    assert got["ok"], got["message"]
    assert all(got["reacts_to"].values())


def test_probe_catches_a_fit_that_peeks(panel, monkeypatch):
    original = rule.moments

    def peeking(market, crosses):
        return [(row - 200, s, g) for row, s, g in original(market, crosses)]

    monkeypatch.setattr(rule, "moments", peeking)
    got = report.probe(panel, PRIORS, BENCH, cuts=3)
    assert not got["passed"]


def test_stop_reading_uses_the_least_shrunk_cell(panel, built):
    got = report.stop_reading(panel, built[1], PRIORS)
    means = got["mean_rank_correlation_with_composite"]
    assert means["prior_60"] < means["prior_240"] < means["prior_960"] <= 1.0
    assert got["deciding_cell"] == "prior_60" and got["stop"] == (means["prior_60"] > 0.9)
    flat = report.made_up_us(seed=5)            # nothing to learn: the forecasts stay close
    again = report.stop_reading(flat, rule.us_books(flat, PRIORS, BENCH)[1], PRIORS)
    assert again["mean_rank_correlation_with_composite"]["prior_960"] > 0.98


def test_months_belong_to_the_period_in_which_the_return_ends(panel, built):
    model = built[1]
    table = report.rank_table(panel, model, PRIORS)
    market = model["market"]
    assert table.index[0] == market.days[model["scored"][1][0].row + 1]
    assert len(table) == len(model["scored"]) - 2      # the last two month ends have no next fill
    later = report.later_period(panel, "2009-01-02")
    second = report.rank_table(later, model, PRIORS)
    assert second.index[0] == pd.Timestamp("2009-01-02") and len(second) < len(table)
    keep = report.months_of(later, market, model["scored"])
    assert keep.sum() == len(second)


def test_rank_correlation_and_residual():
    rng = np.random.default_rng(1)
    a = rng.normal(size=200)
    assert np.isclose(rule.spearman(a, 2 * a + 1), 1.0)
    assert np.isclose(rule.spearman(a, -a ** 3), -1.0)
    b = np.r_[a[:150], np.full(50, np.nan)]
    assert np.isclose(rule.spearman(a, b), 1.0)
    other = rng.normal(size=200)
    rest = rule.without(3 * other + a, other)
    assert abs(np.corrcoef(rest, other)[0, 1]) < 1e-10


def test_planted_premium_shows_in_the_readings(panel, built):
    block = report.rank_block(report.rank_table(panel, built[1], PRIORS), PRIORS)
    assert block["learned"]["mean"] > block[rule.COMPOSITE]["mean"] > 0
    assert block["learned_minus_composite"]["t"] > 2
    assert block["after_momentum"]["learned"]["mean"] > 0
    weights = report.weights_block(built[1], PRIORS)
    assert len(weights["fits"]) == 7 and set(weights["by_prior"]) == {"60", "240", "960"}
    share = weights["by_prior"]["60"]["share_by_fit"]["2011-12-30"]
    assert np.isclose(sum(share.values()), 1.0)


def test_books_run_through_the_engine(panel, built):
    pre = PRE
    ran = report.run_books(panel, built[0], pre, team="test", purpose="dev",
                           other_purpose="robustness")
    assert set(ran) == {"prior_60", "prior_240", "prior_960", "grid", *report.COMPARISONS}
    head = ran["grid"].average.daily
    assert head.index[0] == pd.Timestamp("2006-01-03")
    assert np.isclose(ran["prior_60"].daily["n_pos"].iloc[5], 30)
    assert np.isclose(ran["prior_60"].daily["turnover"].iloc[0], 1.0)   # the first fill day
    block = report.book_block(ran, panel.ppy)
    assert not block["errors"], block["errors"]
    assert block["books"][rule.INDEX]["turnover_one_way_a_year"] < 0.1     # bought once
    assert 0.0 < block["headline_grid_average"]["turnover_one_way_per_fill"] < 1.0
    beside = report.run_beside(panel, built[0], pre, team="test", purpose="robustness")
    assert isinstance(beside, engine.Result)
    assert "learned_weights" in report.summary_lines("made-up", {"books": block})


def test_lag_one_the_row_of_the_month_end_is_filled_the_next_session(panel, built):
    pre = PRE
    assert pre.lag == 1 and priors_equal(pre)
    book = built[0]["prior_60"]
    got = engine.run_weights(panel, book, engine.Costs(**pre.costs), cash=pre.cash, info=None,
                             lag=1, missing="hold", delisting={"*": -0.3}, register=False)
    day = pd.Timestamp("2006-01-31")
    after = got.daily.index[got.daily.index.get_loc(day) + 1]
    assert got.daily.loc[day, "turnover"] == 0.0 and got.daily.loc[after, "turnover"] > 0.0


def priors_equal(pre) -> bool:
    return tuple(pre.grid["prior_months"]) == PRIORS


# ---------------------------------------------------------------------------- foreign, OSAP
def _made_up_foreign(seed=0, end="2012-12-31"):
    rng = np.random.default_rng(seed)
    full = pd.bdate_range("2006-01-02", "2013-06-28")
    parts = {}
    for k, code in enumerate(rule.FOREIGN["countries"]):
        closed = set(full[rng.random(len(full)) < 0.02])
        closed.add(pd.Timestamp("2009-01-02") + pd.Timedelta(days=k))
        own_full = pd.DatetimeIndex([d for d in full if d not in closed])
        own = own_full[own_full <= end]
        n = 25 + 5 * k
        names = [f"T{j:02d}.{code}" for j in range(n)]
        returns = rng.normal(0.0003, 0.015, (len(own), n))
        close = pd.DataFrame(50.0 * np.cumprod(1.0 + returns, axis=0), index=own, columns=names)
        close.iloc[700:740, 0] = np.nan                       # a hole of 40 sessions
        close.iloc[1500:, 1] = np.nan                         # a series that ends
        volume = pd.DataFrame(1e6, index=own, columns=names)
        volume.iloc[:, 2] = np.nan                            # never a volume: not eligible
        spells = pd.DataFrame({"ticker": names, "start": pd.Timestamp("2008-01-02"),
                               "end": pd.NaT})
        spells.loc[3, "end"] = pd.Timestamp("2010-06-01")
        parts[code] = {"close": close, "volume": volume, "spells": spells, "calendar": own,
                       "full_calendar": own_full, "cash": pd.Series(0.0001, index=own)}
    holes = pd.DataFrame({"ticker": ["T01.GB"], "country": ["GB"],
                          "last_bar": [parts["GB"]["close"].index[1499]],
                          "first_bar": [pd.NaT], "class": ["failure"]})
    return data.assemble_intl(parts, holes, end)


def _synthetic_foreign(raw: dict):
    from bench.panel import synthetic_panel
    rename = {c: "SYN" + c for c in raw["prices"].columns}
    extra = dict(raw["extra"])
    for key in ("volume", "member"):
        extra[key] = extra[key].rename(columns=rename)
    extra["country"] = extra["country"].rename(index=rename)
    return synthetic_panel(raw["prices"].rename(columns=rename), raw["rf"], extra=extra,
                           eval_start="2009-01-05")


def test_foreign_panel_splits_at_holes_and_marks_month_ends():
    raw = _made_up_foreign()
    columns = list(raw["prices"].columns)
    assert "GB:T00.GB" in columns and "GB:T00.GB#2" in columns
    first, second = raw["prices"]["GB:T00.GB"].dropna(), raw["prices"]["GB:T00.GB#2"].dropna()
    assert first.index[-1] < second.index[0]
    assert raw["extra"]["country"]["GB:T00.GB#2"] == "GB"
    ends = raw["extra"]["month_end"]
    gb = ends.index[ends["GB"]]
    assert all(raw["extra"]["open"]["GB"].loc[gb])
    assert gb[-1] == raw["extra"]["open"].index[raw["extra"]["open"]["GB"]][-1]  # 31 Dec 2012
    assert len(gb) == 12 * 7


def test_foreign_books_use_the_us_weights_and_a_common_fill_day(built):
    panel = _synthetic_foreign(_made_up_foreign())
    table = built[1]["table"]
    books, parts = rule.foreign_books(panel, table, PRIORS)
    markets, months = parts["markets"], parts["months"]
    assert set(markets) == set(rule.FOREIGN["countries"])
    opened = panel.extra["open"]
    for rows, fill in months:
        day = panel.prices.index[fill]
        assert opened.loc[day].all()
        for code, i in rows.items():
            assert markets[code].days[i] < day
    frame = books["prior_60"]
    assert len(frame) == len(months) and np.allclose(frame.sum(axis=1), 1.0)
    assert (frame.index < panel.prices.index[[f for _, f in months]]).all()
    country = panel.extra["country"]
    for code in markets:
        cols = [c for c in frame.columns if country[c] == code]
        assert np.allclose(frame[cols].sum(axis=1), 0.2)
    gb = parts["scored"]["GB"][5]
    n = len(gb[0].cols)
    held = (frame.loc[frame.index[5], [c for c in frame.columns if country[c] == "GB"]] > 0).sum()
    assert held == math.ceil(n / 10)
    day = markets["GB"].days[gb[0].row]
    w = rule.latest_weights(table, day)[60].reindex(rule.NAMES).to_numpy()
    assert np.allclose(gb[1]["prior_60"], gb[0].z @ w)
    names = markets["GB"].names
    assert "SYNGB:T02.GB" not in set(names[gb[0].cols])      # no volume
    assert rule.share_of(0.1)(30) == 3 and rule.share_of(0.1)(31) == 4
    assert rule.share_of(0.3)(40) == 12 and rule.share_of(0.1)(4) == 1


def test_basket_level_is_the_mean_return_of_the_members():
    close = np.array([[10.0, 20.0, 5.0], [11.0, 20.0, 5.0], [11.0, 22.0, 50.0]])
    member = np.array([[True, True, False]] * 3)
    level = rule.basket_level(close, member)
    assert np.allclose(level, [100.0, 105.0, 105.0 * 1.05])


def test_osap_long_side_minus_the_mean_of_the_deciles():
    index = pd.date_range("2000-01-31", periods=24, freq="ME")
    ports = [f"{i:02d}" for i in range(1, 11)]
    rng = np.random.default_rng(2)
    tables = {s: pd.DataFrame(rng.normal(0.01, 0.03, (24, 10)), index=index, columns=ports)
              for s in data.OSAP["signals"]}
    out = data.osap_returns(tables)
    assert np.allclose(out["RealizedVol"], tables["RealizedVol"]["01"])
    assert np.allclose(out["Mom12m"], tables["Mom12m"]["10"])
    assert np.allclose(out["High52_mean"], tables["High52"][ports].mean(axis=1))
    assert np.allclose(out["long"], out[list(data.OSAP["signals"])].mean(axis=1))
    levels = data.osap_levels(out)
    assert len(levels) == 25 and np.allclose(levels.iloc[0], 100.0)
    assert np.allclose(levels["long"].pct_change().dropna(), out["long"])


# ------------------------------------------------------------------------------ the runners
def test_locked_runner_on_made_up_data():
    from tests_learned_weights import run_locked
    run_locked.smoke_test(PRE)
    panel = report.made_up_us(low_vol_premium=0.001)
    first = run_locked.run_period(panel, PRE, team="t", purpose="locked", bench=BENCH)
    second = run_locked.run_period(report.later_period(panel, "2009-01-02"), PRE, team="t",
                                   purpose="locked", bench=BENCH)
    verdict = run_locked.judge(first, second)
    assert verdict["outcome"].split()[0] in ("pass", "tie", "learning")
    assert second["rank_correlations"]["months"] < first["rank_correlations"]["months"]
    assert len(second["weights"]["fits"]) == 7


def test_replication_runner_on_made_up_data(built):
    from tests_learned_weights import run_replication
    run_replication.smoke_test(PRE, "osap")
    panel = run_replication.made_up_foreign()
    out = run_replication.run_foreign(panel, PRE, built[1]["table"], team="t")
    assert not out["errors"] and not out["books"]["errors"], (out["errors"], out["books"])
    assert set(out["by_country"]) == set(rule.FOREIGN["countries"])
    assert set(out["feature_signs"]["pooled"]) == set(rule.NAMES)
    assert out["rank_correlations"]["months"] >= 40
    assert "falsified_learned_not_positive_abroad" in out["verdict"]
    dropped = report.foreign_delisting(panel)
    assert dropped["*"] == -0.30 and dropped["SYNGB:T01.GB"] == -1.0
    table = report.table_from_json(report.weights_block(built[1], PRIORS), PRIORS)
    assert np.allclose(table.to_numpy(), built[1]["table"][table.columns].to_numpy())
    osap = run_replication.run_osap(run_replication.made_up_osap(), team="t", prefix="SYN")
    assert set(osap["signals"]) == {*data.OSAP["signals"], "mean_of_the_four"}
    assert osap["signals"]["RealizedVol"]["paper_sample_ends"] == 2000
