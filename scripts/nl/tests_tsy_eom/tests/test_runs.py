"""The data fetch, the analysis numbers and the three entry points, end to end on made-up prices
under a temporary root. On the real files only dates, column names and shapes are looked at."""

import json
import os

import loaders_xasset
import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, prereg, registry
from bench.engine import Costs, RunInfo

from tests_tsy_eom import analysis, data, rule, run_dev, run_locked, run_probe

from .conftest import REAL_LOADERS, sessions, toy_panel

D = pd.Timestamp
needs_store = pytest.mark.skipif(not os.environ.get("QUANTDESK_STORE"), reason="no data store")


# ------------------------------------------------------------------------------- data fetch
def fake_loader(splits=False):
    days = pd.DatetimeIndex(["2010-12-30", "2010-12-31", "2011-01-03", "2011-01-04"])

    def load(field, names, start, end):
        value = {"split": 0.0, "dividend": 0.1, "close": 90.0, "adj_close": 100.0}[field]
        table = pd.DataFrame(value, index=days, columns=pd.Index(names, name="ticker"))
        if splits and field == "split":
            table.iloc[2, 0] = 2.0
        table.index.name = "date"
        return table.loc[:end]

    return load


def rates(tmp_path):
    path = tmp_path / "rates.csv"
    path.write_text("date,dtb3\n2010-12-29,3.6\n2010-12-30,7.2\n2010-12-31,1.8\n"
                    "2011-01-03,9.0\n2011-01-04,9.0\n")
    return path


def test_fetch_takes_the_rate_known_at_the_previous_session(tmp_path):
    fetch = data.etf_fetch(fake_loader(), rates(tmp_path))
    out = fetch(None, D("2011-01-04"))
    assert list(out["prices"].columns) == ["IEF", "TLT"]
    assert out["rf"].iloc[0] == 0
    assert out["rf"].iloc[1] == pytest.approx(0.072 * 1 / 360)  # rate of the 30th, 1 day
    assert out["rf"].iloc[2] == pytest.approx(0.018 * 3 / 360)  # rate of the 31st, 3 days
    assert set(out["extra"]) == {"spy", "close", "dividend", "split"}
    cut = fetch(None, D("2010-12-31"))
    assert cut["prices"].index[-1] == D("2010-12-31") and len(cut["rf"]) == 2


def test_fetch_refuses_a_split(tmp_path):
    with pytest.raises(ValueError, match="split"):
        data.etf_fetch(fake_loader(splits=True), rates(tmp_path))(None, D("2011-01-04"))


# -------------------------------------------------------------------------------- analysis
def test_etf_window_test_by_hand():
    """December 2010 sessions; IEF returns are day-of-month basis points."""
    days = sessions("2010-12-01", "2010-12-31")
    prices = pd.DataFrame({"IEF": 100 * np.cumprod(np.r_[1.0, 1 + days.day[1:] / 10_000])},
                          index=days)
    out = analysis.etf_window_test(prices, days[1], days[-1], [2, 3])["IEF"]
    k2 = out["per_k"]["2"]
    assert k2["mean_inside"] == pytest.approx((30 + 31) / 2 / 10_000)
    others = [d for d in days.day[1:] if d not in (30, 31)]
    assert k2["mean_outside"] == pytest.approx(np.mean(others) / 10_000)
    assert k2["days_inside"] == 2
    assert out["mean_inside_avg_k"] == pytest.approx((30.5 + 30.0) / 2 / 10_000)  # 29,30,31
    assert out["falsified"] is False


def test_windows_and_month_table_by_hand():
    days = sessions("2010-10-01", "2010-12-31")
    excess = pd.Series(0.001, index=days)
    stats = analysis.window_stats(excess, days, 2)
    assert stats["n_windows"] == 3
    assert stats["mean"] == pytest.approx(1.001**3 - 1)  # tau-2, tau-1, tau
    frame = analysis.window_frame(excess.to_frame("x"), days, 5)
    assert list(frame.index) == ["2010-10", "2010-11", "2010-12"]
    assert frame["x"].iloc[0] == pytest.approx(1.001**6 - 1)


def test_ief_sensitivity_only_changes_the_ief_cells():
    panel = toy_panel("2010-10-01", "2011-01-31")
    costs = Costs(bps={"IEF": 5, "TLT": 2})
    info = RunInfo(team="T1", candidate="tsy_eom", hypothesis_id="H1", purpose="dev", params={})
    grid = engine.run_grid(panel, rule.signal, {"k": [2, 3], "etf": ["IEF", "TLT"]}, costs,
                           cash="tbill", info=info)
    cheap = engine.run_grid(panel, rule.signal, {"k": [2, 3], "etf": ["IEF", "TLT"]},
                            Costs(bps={"IEF": 2, "TLT": 2}), cash="tbill", info=info)
    pd.testing.assert_series_equal(analysis.at_ief_bps(grid, 2.0, 5.0),
                                   cheap.average.daily["net"], check_names=False, rtol=1e-9)


def test_netted_book_is_the_average_of_the_cells_targets():
    panel = toy_panel("2010-10-01", "2010-12-31")
    cells = [{"k": 2, "etf": "IEF"}, {"k": 3, "etf": "TLT"}]
    book = run_dev.netted_book(panel, cells)
    assert book.loc["2010-12-27", "TLT"] == 0.25 and book.loc["2010-12-27", "IEF"] == 0
    assert book.loc["2010-12-28", "IEF"] == 0.5 and book.loc["2010-12-28", "TLT"] == 0.25
    assert (book.loc["2010-12-30"] == 0).all()


# --------------------------------------------------------------------------- entry points
def made_up_fetch(first: str, last: str):
    """Random-walk IEF, TLT and SPY on the sessions of the planned calendar; nothing real."""
    days = rule.planned_sessions(D(first) - pd.Timedelta(days=1), D(last))
    rng = np.random.default_rng(7)
    moves = rng.normal(0.0001, [0.004, 0.008, 0.01], (len(days), 3))
    levels = pd.DataFrame(100 * np.cumprod(1 + moves, axis=0), index=days,
                          columns=["IEF", "TLT", "SPY"])

    def fetch(start, end):
        cut = levels.loc[:end]
        zero = pd.DataFrame(0.0, index=cut.index, columns=["IEF", "TLT"])
        dividend = zero.copy()
        dividend.iloc[::21] = 0.2
        return {"prices": cut[["IEF", "TLT"]], "rf": pd.Series(0.00005, index=cut.index),
                "extra": {"spy": cut["SPY"], "close": cut[["IEF", "TLT"]] * 0.9,
                          "dividend": dividend, "split": zero}}

    return fetch


def book_record(folder):
    days = pd.bdate_range("2007-03-01", "2019-06-28")
    rng = np.random.default_rng(11)
    path = folder / "mom_rot_sectors"
    path.mkdir(parents=True)
    pd.DataFrame({"date": days, "ret": rng.normal(0.0003, 0.01, len(days))}).to_csv(
        path / "returns.csv", index=False)


def registry_rows():
    return pd.read_csv(registry.research_dir() / "registry.csv")


def test_probe_run(tmp_path):
    days = rule.planned_sessions(D("2002-07-29"), D("2019-03-29"))
    result = run_probe.run_probe(made_up_fetch("2002-07-30", "2019-03-29"), tmp_path / "out",
                                 all_dates=days)
    assert len(result["cells"]) == 8
    assert all(c["passed"] and not c["reacts"] for c in result["cells"].values())
    differ = result["dates_where_data_ending_there_change_rows"]
    assert set(differ) == {"2", "3", "4", "5"}  # made-up days: no unplanned closure
    assert all(v == {"filled_by_t": [], "order_dated_t": []} for v in differ.values())
    check = result["calendar_check_dates_only"]
    assert check["closed_month_ends"] == [] == check["months_with_other_fill_days"]
    assert not (registry.research_dir() / "registry.csv").exists()  # no performance, no row


def test_development_run_on_made_up_data(tmp_path):
    book_record(tmp_path / "books")
    out = tmp_path / "out"
    result = run_dev.run_dev(made_up_fetch("2002-07-30", "2019-03-29"), tmp_path / "books", out)
    assert result["headline"]["first"] == "2002-08-01"
    assert result["headline"]["last"] == "2018-12-31"
    assert len(result["grid"]) == 8 and result["windows"]["n_windows"] == 197
    assert result["mix_paper_books_reported_only"]["mom_rot_sectors"]["days"] > 2000
    assert result["mix_paper_books_reported_only"]["portfolio_core"] == {
        "reason": "no record found"}
    assert result["deflated_sharpe"]["n_own"] == 10  # 8 cells, whole shares, IEF 2 bp
    assert result["whole_shares"]["capital"] == 100_000.0
    assert set(result["etf_window_test"]) == {"IEF", "TLT"}
    saved = json.loads((out / "dev.json").read_text())
    assert saved["headline"]["sharpe"] == pytest.approx(result["headline"]["sharpe"])
    for name in ("daily", "monthly", "windows", "grid", "years"):
        assert (out / f"dev_{name}.csv").stat().st_size > 0
    rows = registry_rows()
    assert sorted(rows["purpose"].value_counts().items()) == [("dev", 9), ("robustness", 1)]
    assert set(rows["team"]) == {"T1"} and set(rows["candidate"]) == {"tsy_eom"}


def test_locked_run_on_made_up_data(tmp_path):
    pre = prereg.load("tsy_eom")
    fetch = made_up_fetch("2002-07-30", "2026-12-18")
    out = tmp_path / "out"
    with pytest.raises(guard.GuardError, match="did not develop"):
        run_locked.run_locked(pre.sha256, "1C proposal", fetch=fetch, out_dir=out)
    summary = run_locked.run_locked(pre.sha256, "T9 reader", fetch=fetch, out_dir=out)
    assert summary["headline"]["first"] == "2019-01-02"
    assert summary["headline"]["last"] == "2026-12-18"
    # 2019-01 to 2026-11: December 2026 has no sale yet, so it is not a finished window
    assert summary["falsifier_2"]["n_windows"] == 95
    daily = pd.read_csv(out / "locked_daily.csv", index_col=0, parse_dates=True)
    assert daily["exposure"]["2026-12-01":"2026-12-18"].max() == 0
    windows = pd.read_csv(out / "locked_windows.csv", index_col=0)
    assert summary["falsifier_2"]["mean_window_return"] == pytest.approx(
        windows["grid_average"].mean(), rel=1e-6)
    assert summary["falsifier_2"]["falsified"] == (not windows["grid_average"].mean() > 0)
    rows = registry_rows()
    assert list(rows["purpose"]) == ["locked"] * 8 and set(rows["team"]) == {"T9 reader"}
    with pytest.raises(guard.GuardError, match="already read"):
        run_locked.run_locked(pre.sha256, "T9 reader", fetch=fetch, out_dir=out)


def test_locked_run_reads_nothing_when_the_rehearsal_fails(tmp_path):
    def broken(start, end):
        raise OSError("store not there")

    with pytest.raises(OSError):
        run_locked.run_locked(prereg.load("tsy_eom").sha256, "T9", fetch=broken,
                              out_dir=tmp_path)
    assert not prereg.locked_reads_path().exists()


# ------------------------------------------------------- real files: dates and shapes only
@needs_store
def test_real_development_panel_dates_columns_shapes(monkeypatch):
    for name, function in REAL_LOADERS.items():
        monkeypatch.setattr(loaders_xasset, name, function)
    panel = guard.dev_panel("tsy_eom", data.etf_fetch())
    assert list(panel.prices.columns) == ["IEF", "TLT"]
    assert panel.prices.index[0] == D("2002-07-30") and panel.prices.index[-1] == D("2018-12-31")
    assert panel.eval_start == D("2002-08-01") and panel.eval_end == D("2018-12-31")
    assert panel.rf.index.equals(panel.prices.index)
    assert set(panel.extra) == {"spy", "close", "dividend", "split"}
    assert panel.extra["close"].shape == panel.prices.shape
    assert panel.extra["spy"].index.max() == D("2018-12-31")
    rule.check_calendar(panel)
    for k in (2, 3, 4, 5):
        book = rule.signal(panel, k, "IEF")
        # August 2002 to December 2018, one buy and one sale a month; July 2002 is not traded;
        # k=2 does not trade in October 2012 (planned buy on a closed day, C8)
        months = 196 if k == 2 else 197
        assert len(book) == 2 * months and book.index[0].strftime("%Y-%m") == "2002-08"


@needs_store
def test_real_calendar_dates_only(monkeypatch):
    for name, function in REAL_LOADERS.items():
        monkeypatch.setattr(loaders_xasset, name, function)
    days = run_probe.real_spy_dates()
    assert days[0] == D("2002-07-30") and days[-1] >= D("2026-12-18")
    assert run_probe.closed_month_ends(days) == []
    different = run_probe.calendar_differences(days, [2, 3, 4, 5], "2002-08", "2026-12")
    assert [(d["month"], d["k"]) for d in different] == [("2012-10", k) for k in (2, 3, 4, 5)]
    development = days[days <= D("2018-12-31")]
    for out in run_probe.truncation_check(development, [2, 3, 4, 5]).values():
        assert out == {"filled_by_t": [], "order_dated_t": ["2012-10-26"]}
