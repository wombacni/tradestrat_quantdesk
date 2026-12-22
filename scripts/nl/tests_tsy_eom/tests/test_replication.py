"""The replication code on synthetic markets (SYN...). The expected numbers are worked out by
hand. No real market is read, except CORN (unrelated) for shapes and columns."""

import json
import os
import subprocess

import loaders_xasset
import numpy as np
import pandas as pd
import pytest
from bench import guard, prereg, registry

from tests_tsy_eom import replication

from .conftest import PREREG, REAL_LOADERS

D = pd.Timestamp
EARLY = D("1990-01-01")
COSTS = pd.DataFrame({"spread": [0.005, 0.005], "per_block": [4.0, 0.0],
                      "pointsize": [1000.0, 1000.0]}, index=["SYNA", "SYNB"])


def frame(dates: pd.DatetimeIndex, returns=None, price=100.0) -> pd.DataFrame:
    """A market file; by default returns alternate +1% / -1% from the second row on."""
    n = len(dates)
    if returns is None:
        returns = np.where(np.arange(n) % 2 == 1, 0.01, -0.01)
    returns = np.array(returns, dtype=float)
    returns[0] = np.nan
    out = pd.DataFrame({"price": price, "return": returns, "roll": 0.0}, index=dates)
    out.index.name = "date"
    return out


def last_of_month(dates: pd.DatetimeIndex, month: str) -> int:
    return int(np.flatnonzero(dates.strftime("%Y-%m") == month)[-1])


DAYS = pd.bdate_range("1999-01-04", "2002-12-31")
W = np.sqrt(251) / 25.2  # 0.10 / (0.01 * sqrt(252/251) * sqrt(252)) for +-1% returns


def hand_market():
    """June 2001: the sale day returns +2%, the days before alternate, ending on +1%."""
    tau = last_of_month(DAYS, "2001-06")
    returns = np.zeros(len(DAYS))
    for i in range(len(DAYS)):
        returns[i] = 0.01 if (tau - i) % 2 == 1 else -0.01
    returns[tau] = 0.02
    price = pd.Series(100.0, index=DAYS)
    price.iloc[[tau - 5, tau - 4, tau - 3, tau - 2, tau]] = [200.0, 125.0, 100.0, 80.0, 160.0]
    return frame(DAYS, returns, price)


def check_hand_month():
    table, skipped = replication.market_months(hand_market(), 0.009, EARLY, "SYNA")
    row = table.loc["2001-06"]
    windows = [1.01 * 1.02 - 1,                              # k=2
               0.99 * 1.01 * 1.02 - 1,                       # k=3
               1.01 * 0.99 * 1.01 * 1.02 - 1,                # k=4
               0.99 * 1.01 * 0.99 * 1.01 * 1.02 - 1]         # k=5
    assert row["weight"] == pytest.approx(W, rel=1e-12)
    assert row["gross"] == pytest.approx(W * sum(windows) / 4, rel=1e-12)
    assert row["gross"] == pytest.approx(W * 0.02499774755, rel=1e-9)
    costs = [W * 0.009 * (1 / p + 1 / 160) for p in (80, 100, 125, 200)]  # bought tau-2 .. -5
    nets = [(1 + W * r) * (1 - c) - 1 for r, c in zip(windows, costs, strict=True)]
    assert row["net"] == pytest.approx(sum(nets) / 4, rel=1e-12)
    assert not skipped


def test_sizing_window_and_cost_by_hand():
    check_hand_month()


@pytest.mark.parametrize("shift", [-1, 1])
def test_mutation_a_replication_window_shifted_by_one_row_fails(monkeypatch, shift):
    original = replication.window_positions
    monkeypatch.setattr(replication, "window_positions",
                        lambda tau, k: tuple(p + shift for p in original(tau, k)))
    with pytest.raises((AssertionError, ValueError, IndexError)):
        check_hand_month()


def skip_reasons(dates, month):
    table, skipped = replication.market_months(frame(dates), 0.01, EARLY, "SYNA")
    return (month in table.index), [s["reason"] for s in skipped if s["month"] == month]


def test_gap_of_five_days_is_kept_and_of_six_skipped():
    # June 2001 ends 22 (Fri), 25, 26, 27, 28, 29
    five = DAYS[~DAYS.isin([D("2001-06-25"), D("2001-06-26")])]        # 22 -> 27
    six = DAYS[~DAYS.isin([D("2001-06-25"), D("2001-06-26"), D("2001-06-27")])]  # 22 -> 28
    assert skip_reasons(five, "2001-06") == (True, [])
    counted, reasons = skip_reasons(six, "2001-06")
    assert not counted and reasons == ["gap above 5 calendar days in the window"]


def test_gap_before_tau_minus_5_does_not_skip():
    hole = DAYS[~DAYS.isin(pd.bdate_range("2001-06-11", "2001-06-15"))]  # 8 -> 18 June
    assert skip_reasons(hole, "2001-06") == (True, [])


def test_file_ending_more_than_five_days_before_the_month_end_is_skipped():
    # April 2001 ends on Monday the 30th
    five = DAYS[~DAYS.isin(pd.bdate_range("2001-04-26", "2001-04-30"))]  # last row the 25th
    six = DAYS[~DAYS.isin(pd.bdate_range("2001-04-25", "2001-04-30"))]   # last row the 24th
    assert skip_reasons(five, "2001-04") == (True, [])
    counted, reasons = skip_reasons(six, "2001-04")
    assert not counted
    assert reasons == ["last row more than 5 calendar days before the month end"]


def test_a_market_enters_after_252_returns_and_not_before_the_start_date():
    tau = last_of_month(DAYS, "2001-06")
    # position 0 has no return: rows tau-5-252 .. leave exactly 252 returns through tau-6
    exact = frame(DAYS[tau - 6 - 252 : tau + 1])
    short = frame(DAYS[tau - 6 - 251 : tau + 1])
    assert list(replication.market_months(exact, 0.01, EARLY, "SYNA")[0].index) == ["2001-06"]
    assert replication.market_months(short, 0.01, EARLY, "SYNA")[0].empty
    first_buy = DAYS[tau - 5]
    on_it = replication.market_months(frame(DAYS), 0.01, first_buy, "SYNA")[0]
    after = replication.market_months(frame(DAYS), 0.01, first_buy + pd.Timedelta(days=1),
                                      "SYNA")[0]
    assert on_it.index[0] == "2001-06" and after.index[0] == "2001-07"


def test_missing_return_in_a_window_raises_and_outside_is_left_out_of_the_volatility():
    tau = last_of_month(DAYS, "2001-06")
    broken = frame(DAYS)
    broken.iloc[tau - 3, broken.columns.get_loc("return")] = np.nan
    with pytest.raises(ValueError, match="no same-contract return"):
        replication.market_months(broken, 0.01, EARLY, "SYNA")
    before = frame(DAYS)
    before.iloc[tau - 40, before.columns.get_loc("return")] = np.nan  # not inside any window
    table = replication.market_months(before, 0.01, EARLY, "SYNA")[0]
    # 252 valid returns: one +-1% is replaced by the one before them, so 127 / 125
    assert table.loc["2001-06", "weight"] == pytest.approx(W, rel=1e-4)


def test_pooled_is_the_equal_average_of_the_markets_that_have_the_month():
    late = DAYS[DAYS >= D("1999-07-01")]
    a, b = frame(DAYS), frame(late, returns=np.where(np.arange(len(late)) % 2 == 1, 0.02, -0.02))
    table, skipped = replication.pooled({"SYNA": a, "SYNB": b}, COSTS, EARLY)
    only_a = table.loc["2000-03"]
    assert only_a["n_markets"] == 1 and only_a["gross"] == only_a["gross_SYNA"]
    assert np.isnan(only_a["gross_SYNB"])
    both = table.loc["2001-06"]
    assert both["n_markets"] == 2
    assert both["gross"] == pytest.approx((both["gross_SYNA"] + both["gross_SYNB"]) / 2)
    assert both["weight"] == pytest.approx((W + W / 2) / 2, rel=1e-12)
    a_alone = replication.market_months(a, 0.009, EARLY, "SYNA")[0].loc["2001-06"]
    b_alone = replication.market_months(b, 0.005, EARLY, "SYNB")[0].loc["2001-06"]
    assert both["net"] == pytest.approx((a_alone["net"] + b_alone["net"]) / 2)
    assert both["gross"] == pytest.approx((a_alone["gross"] + b_alone["gross"]) / 2)
    assert (1 + both["gross"]) * (1 - both["cost"]) - 1 == pytest.approx(both["net"])
    assert both["date"] == D("2001-06-29") and not skipped


def test_a_month_without_any_row_is_listed():
    holed = DAYS[DAYS.strftime("%Y-%m") != "2001-06"]
    table, skipped = replication.pooled({"SYNA": frame(holed)}, COSTS.loc[["SYNA"]], EARLY)
    assert "2001-06" not in table.index
    assert {"market": "SYNA", "month": "2001-06", "reason": "no row in the file"} in skipped


def test_cost_is_one_spread_plus_the_block_fee_in_price_points(monkeypatch, tmp_path):
    spreads = tmp_path / "spreadcosts.csv"
    spreads.write_text("Instrument,SpreadCost\nSYNA,0.005\nSYNB,0.25\n")
    info = pd.DataFrame({"Instrument": ["SYNA", "SYNB"], "Pointsize": ["1000000", "1000"],
                         "PerBlock": ["500", "4"], "Percentage": ["0", "0"],
                         "PerTrade": ["0", "0"]})
    monkeypatch.setattr(replication, "spread_file", lambda: spreads)
    monkeypatch.setattr(loaders_xasset.common, "read_clean", lambda *a: info.copy())
    points = replication.cost_points(replication.load_cost_table(["SYNA", "SYNB"]))
    assert points["SYNA"] == pytest.approx(0.005 + 0.0005)
    assert points["SYNB"] == pytest.approx(0.25 + 0.004)
    info.loc[0, "Percentage"] = "0.0001"
    with pytest.raises(ValueError, match="Percentage"):
        replication.load_cost_table(["SYNA", "SYNB"])


def test_markets_of_the_frozen_text():
    pre = prereg.load("tsy_eom")
    assert [replication.markets_of(r.dataset) for r in pre.replication] == [
        ["GILT", "CAD10", "JGB", "CH10"], ["US10", "US20"]]
    assert [(r.ppy, r.lag) for r in pre.replication] == [(12, 1), (12, 1)]


# ------------------------------------------------- C8: weekend rows and the end of a set
def test_weekend_moves_are_booked_on_the_next_session():
    dates = pd.DatetimeIndex(["2001-03-29", "2001-03-30", "2001-03-31", "2001-04-01",
                              "2001-04-02", "2001-04-03", "2001-04-07"])
    raw = frame(dates, [0.0, 0.01, 0.02, -0.01, 0.03, 0.005, 0.5])
    raw["roll"] = [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0]
    raw["price"] = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
    out = replication.without_weekends(raw)
    assert [str(x.date()) for x in out.index] == ["2001-03-29", "2001-03-30", "2001-04-02",
                                                  "2001-04-03"]
    assert np.isnan(out["return"].iloc[0]) and out["return"].iloc[1] == 0.01
    assert out["return"].iloc[2] == pytest.approx(1.02 * 0.99 * 1.03 - 1, rel=1e-14)
    assert out["return"].iloc[3] == 0.005           # the last Saturday has no next session
    assert list(out["roll"]) == [0.0, 0.0, 1.0, 0.0] and list(out["price"]) == [1, 2, 5, 6]
    # a file that begins on a Saturday has no return on its first session
    first = replication.without_weekends(frame(dates[2:6], [0.0, 0.01, 0.02, 0.03]))
    assert np.isnan(first["return"].iloc[0]) and first["return"].iloc[1] == 0.03
    assert replication.without_weekends(frame(DAYS)).equals(frame(DAYS))


def test_a_weekend_row_is_no_session_for_tau():
    saturday = DAYS.union([D("2001-03-31")])      # March 2001 ends on a Saturday
    raw = frame(saturday)
    literal = replication.month_calendar(raw.index)
    decided = replication.month_calendar(replication.without_weekends(raw).index)
    march = {m["month"]: m for m in literal}["2001-03"]
    assert raw.index[march["tau"]] == D("2001-03-31")
    march = {m["month"]: m for m in decided}["2001-03"]
    assert replication.without_weekends(raw).index[march["tau"]] == D("2001-03-30")


def test_a_month_whose_true_end_is_after_the_set_is_skipped():
    full = pd.bdate_range("2022-01-03", "2024-03-29")
    late = replication.months_ending_after(full, D("2024-03-28"))
    assert late == {"2024-03"}
    cut = frame(full[full <= D("2024-03-28")])
    table, skipped = replication.market_months(cut, 0.01, EARLY, "SYNB", late)
    assert "2024-03" not in table.index and "2024-02" in table.index
    assert skipped[-1] == {"market": "SYNB", "month": "2024-03",
                           "reason": "true month end after the end of the set"}
    # a file that has no later row (Good Friday) keeps the month
    holiday = replication.months_ending_after(full[:-1], D("2024-03-28"))
    assert holiday == set()
    assert "2024-03" in replication.market_months(cut, 0.01, EARLY, "SYNA", holiday)[0].index


# ------------------------------------------------------------------------- the one read
def git(root, *args):
    cmd = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args]
    subprocess.run(cmd, check=True, capture_output=True)


@pytest.fixture
def synthetic_prereg(nl_root):
    """The frozen file with SYN markets in place of the real ones, frozen in a throw-away git
    repository. Returns its hash."""
    path = prereg.path_of("tsy_eom")
    text = (PREREG / "tsy_eom.md").read_text()
    text = text.replace("GILT, CAD10, JGB, CH10\"", "SYNA, SYNB, SYNC\"")
    text = text.replace("US10, US20\"", "SYNA, SYNB\"")
    path.write_text(text)
    (path.parent / "frozen.csv").unlink()
    git(nl_root, "init", "-q")
    git(nl_root, "add", "-A")
    git(nl_root, "commit", "-q", "-m", "synthetic prereg")
    prereg.freeze("tsy_eom", "HEAD")
    return prereg.load("tsy_eom").sha256


def synthetic_loader(market):
    rng = np.random.default_rng({"SYNA": 1, "SYNB": 2, "SYNC": 3}[market])
    dates = pd.bdate_range({"SYNA": "1983-01-03", "SYNB": "1993-05-21",
                            "SYNC": "2001-12-04"}[market], "2024-03-29")
    return frame(dates, rng.normal(0.0002, 0.004, len(dates)))


def messy_loader(market):
    """As the real files: one market (SYNB) has Saturday rows and a row on 29 March 2024, the
    others end on the 28th (Good Friday)."""
    dates = synthetic_loader(market).index
    if market == "SYNB":
        dates = dates.union(pd.date_range("2010-01-01", "2012-12-31", freq="W-SAT"))
    else:
        dates = dates[dates <= D("2024-03-28")]
    rng = np.random.default_rng({"SYNA": 1, "SYNB": 2, "SYNC": 3}[market])
    return frame(dates, rng.normal(0.0002, 0.004, len(dates)))


SYN_COSTS = pd.DataFrame({"spread": [0.005] * 3, "per_block": [0.0, 2.0, 4.0],
                          "pointsize": [1000.0] * 3}, index=["SYNA", "SYNB", "SYNC"])
SYN_LISTED = lambda: {"SYNA", "SYNB", "SYNC"}  # noqa: E731


def run(name, frozen_hash, reader, out, loader=messy_loader, listed=SYN_LISTED):
    costs = SYN_COSTS if name == "non_us_bond_futures" else SYN_COSTS.loc[["SYNA", "SYNB"]]
    return replication.run_replication(name, frozen_hash, reader, loader=loader, costs=costs,
                                       listed=listed, out_dir=out)


def test_one_read_of_a_synthetic_set(synthetic_prereg, tmp_path, monkeypatch):
    monkeypatch.setattr(replication, "INFORMATION_WITHOUT", "SYNC")
    out = tmp_path / "out"
    summary = run("non_us_bond_futures", synthetic_prereg, "T9 reader", out)
    saved = json.loads((out / "replication_non_us_bond_futures.json").read_text())
    months = pd.read_csv(out / "replication_non_us_bond_futures_monthly.csv", index_col=0,
                         parse_dates=True)
    assert saved["net"]["months"] == len(months) == summary["net"]["months"]
    # start rule: first window wholly on or after 1984-04-02; end 2024-03-28
    assert months.index[0] == D("1984-04-30") and months.index[-1] == D("2024-03-28")
    # SYNC starts 2001-12-04: on 2002-11-29 the close of tau-6 is row 252, its 252nd return
    assert saved["entered"] == {"SYNA": "1984-04-30", "SYNB": "1994-05-31",
                                "SYNC": "2002-11-29"}
    # the headline is the equal average of the markets' net months, also through bench.series
    per_market = months[["net_SYNA", "net_SYNB", "net_SYNC"]].mean(axis=1)
    assert saved["net"]["mean_monthly"] == pytest.approx(per_market.mean(), rel=1e-6)
    t = saved["net"]["t_newey_west"]["t"]
    assert saved["falsifier_1"]["falsified"] == (not (months["net"].mean() > 0 and t >= 1.5))
    without = saved["information_only"]["without_market"]
    literal = saved["information_only"]["literal_weekend_rows"]
    assert without["without"] == "SYNC"
    assert literal["mean_monthly"] != pytest.approx(saved["net"]["mean_monthly"], abs=1e-12)
    assert saved["weekend_rows_booked_on_next_session"] == {"SYNA": 0, "SYNB": 157, "SYNC": 0}
    # C8: SYNB's true March 2024 ends on the 29th, after the set, so it is skipped there
    assert {"market": "SYNB", "month": "2024-03",
            "reason": "true month end after the end of the set"} in saved["skipped_market_months"]
    assert np.isnan(months.loc[D("2024-03-28"), "net_SYNB"])
    assert months.loc[D("2024-03-28"), "n_markets"] == 2
    assert saved["mean_cost_monthly"] > 0 and "intraday" in saved["price_note"]
    assert saved["parameters"]["replication"]["falsifier_t"] == 1.5
    rows = pd.read_csv(registry.research_dir() / "registry.csv")
    assert list(rows["purpose"]) == ["replication"] * 3
    assert list(rows["team"]) == ["T9 reader"] * 3
    with pytest.raises(guard.GuardError, match="already read"):
        run("non_us_bond_futures", synthetic_prereg, "T9 reader", out)

    other = run("us_note_futures_before_the_paper", synthetic_prereg, "T9 reader", out)
    assert "falsifier_1" not in other and set(other["information_only"]) == {
        "literal_weekend_rows"}
    assert other["last_month"] == D("1989-12-29")
    # SYNB has no row before 1989-12-29: the set is run on what there is, and says so
    assert other["entered"]["SYNB"] is None and other["entered"]["SYNA"] == "1983-12-30"


def test_nothing_is_read_when_the_preflight_fails(synthetic_prereg, tmp_path):
    def never(market):
        raise AssertionError("loaded")

    log = prereg.locked_reads_path()
    with pytest.raises(ValueError, match="not the hash"):
        run("non_us_bond_futures", "0" * 64, "T9", tmp_path, loader=never)
    with pytest.raises(ValueError, match="not in the file"):
        run("non_us_bond_futures", synthetic_prereg, "T9", tmp_path, loader=never,
            listed=lambda: {"SYNA"})
    with pytest.raises(guard.GuardError, match="did not develop"):
        run("non_us_bond_futures", synthetic_prereg, "1C proposal", tmp_path, loader=never)
    assert not log.exists() or len(pd.read_csv(log)) == 0


# -------------------------------------------------------- the real loader, unrelated market
needs_store = pytest.mark.skipif(not os.environ.get("QUANTDESK_STORE"), reason="no data store")


@needs_store
def test_loader_shapes_on_corn(monkeypatch):
    for name, function in REAL_LOADERS.items():
        monkeypatch.setattr(loaders_xasset, name, function)
    corn = replication.load_market("CORN")
    assert list(corn.columns) == ["price", "return", "roll"]
    assert corn.index.is_monotonic_increasing and corn.index.is_unique
    assert set(corn["roll"].unique()) <= {0.0, 1.0} and corn["roll"].sum() > 10
    months = replication.month_calendar(corn.index)
    assert len(months) == corn.index.to_period("M").nunique()
    costs = replication.load_cost_table(["CORN"])
    assert list(costs.columns) == ["spread", "per_block", "pointsize"] and len(costs) == 1
