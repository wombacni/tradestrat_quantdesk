"""Tests of the re-implementation on made-up numbers only; no file of the data store is read."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

_SPEC = importlib.util.spec_from_file_location(
    "reimpl_index_reversal_live", Path(__file__).with_name("reimpl.py")
)
m = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(m)


def test_ibs_and_flat_bar():
    out = m.ibs([101.0, 100.0, np.nan], [100.0, 100.0, 99.0], [102.0, 100.0, 101.0])
    assert out[0] == 0.5 and out[1] == 0.5 and np.isnan(out[2])


def test_exit_rules_ties_and_gate():
    x = [0.05, 0.05, 0.3, 0.5, 0.6, 0.10, 0.05, np.nan, 0.9]
    ok = [True, False, False, False, False, False, False, True, True]
    one = m.state_path(x, ok, 0.10, "one_day")
    # the gate does not end a position that the entry condition renews; 0.10 is not below 0.10
    assert one.tolist() == [1, 1, 0, 0, 0, 0, 0, 0, 0]
    half = m.state_path(x, ok, 0.10, "ibs_above_half")
    assert half.tolist() == [1, 1, 1, 1, 0, 0, 0, 0, 0]  # 0.5 is not above 0.5
    blocked = m.state_path(x, ok, 0.10, "one_day", can_order=[True, True, False] + [True] * 6)
    assert blocked.tolist()[:4] == [1, 1, 1, 0]


def test_accounting_by_hand():
    pos = np.array([[1, 0], [1, 1], [1, 1], [0, 1]], dtype=float)
    ret = np.array([[0.01, 0.02], [0.03, -0.01], [-0.02, 0.01], [0.04, 0.02]])
    rf = np.full(4, 0.0001)
    sim = m.simulate(pos, ret, rf, 0.5, bps=2.0)
    assert np.isclose(sim["net"][0], (1 + 0.0001) * (1 - 0.5 * 2e-4) - 1)
    pre = 0.5 * 0.03 + 0.5 * 0.0001
    drifted = 0.5 * 1.03 / (1 + pre)
    traded = abs(0.5 - drifted) + 0.5  # the order in the second ETF also resets the first
    assert np.isclose(sim["turnover"][1], traded)
    assert np.isclose(sim["net"][1], (1 + pre) * (1 - traded * 2e-4) - 1)
    assert np.isclose(sim["net2x"][1], (1 + pre) * (1 - traded * 4e-4) - 1)
    assert not sim["order"][2] and np.isclose(sim["net"][2], 0.5 * -0.02 + 0.5 * 0.01)
    assert sim["order"].tolist() == [True, True, False, True]


def test_median_gate_uses_day_before():
    s = pd.Series(np.arange(300.0), index=pd.bdate_range("2014-01-01", periods=300))
    gate = m.median_gate(s)
    assert not gate.iloc[251] and gate.iloc[252]
    spiked = s.copy()
    spiked.iloc[-1] = -1.0  # the value of the fill day itself must not matter
    assert m.median_gate(spiked).equals(gate)


def test_tbill_is_previous_session():
    dtb3 = pd.Series([1.0, 2.0, 3.0],
                     index=pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-07"]))
    sessions = pd.to_datetime(["2020-01-03", "2020-01-06", "2020-01-07", "2020-01-08"])
    out = m.tbill_on_sessions(dtb3, sessions) * 100 * 252
    assert np.allclose(out, [0.0, 2.0, 2.0, 3.0])


def _minute(days, start="09:30", minutes=390, seed=0):
    rng = np.random.default_rng(seed)
    stamps = []
    for day in days:
        stamps.extend(pd.date_range(f"{day.date()} {start}", periods=minutes, freq="min"))
    close = 100 * np.exp(np.cumsum(rng.normal(0, 3e-4, len(stamps))))
    return pd.DataFrame({"high": close * 1.0002, "low": close * 0.9998, "close": close},
                        index=pd.DatetimeIndex(stamps))


def test_1540_cutoff_and_early_close():
    days = pd.to_datetime(["2016-11-23", "2016-11-25"])
    bars = _minute(days)
    base = m.ibs_1540(bars)
    late = bars.copy()
    tod = late.index.hour * 60 + late.index.minute
    cut = np.where(late.index.normalize() == days[1], 12 * 60 + 40, 15 * 60 + 40)
    late.loc[tod >= cut, ["high", "low", "close"]] = [500.0, 1.0, 1.0]
    assert np.allclose(m.ibs_1540(late), base)
    last_used = bars.copy()
    last_used.loc["2016-11-23 15:39", "close"] = bars.loc["2016-11-23 15:39", "high"] * 2
    assert m.ibs_1540(last_used).iloc[0] != base.iloc[0]


def test_no_look_ahead_in_positions():
    rng = np.random.default_rng(1)
    x, ok = rng.random(400), rng.random(400) > 0.5
    for _, exit_rule, _ in m.CELLS:
        full = m.state_path(x, ok, 0.2, exit_rule)
        assert np.array_equal(full[:250], m.state_path(x[:250], ok[:250], 0.2, exit_rule))


def test_dax_calendar():
    assert m.easter_sunday(2014) == pd.Timestamp("2014-04-20")
    assert m.easter_sunday(2021) == pd.Timestamp("2021-04-04")
    for day in ("2014-04-18", "2014-04-21", "2015-05-25", "2019-10-03", "2017-10-31",
                "2021-05-24", "2013-12-24", "2020-05-01"):
        assert m.is_xetra_holiday(pd.Timestamp(day)), day
    for day in ("2014-06-09", "2022-06-06", "2022-10-03", "2018-10-31", "2014-05-29"):
        assert not m.is_xetra_holiday(pd.Timestamp(day)), day
    ends = [m.year_end_session(y).strftime("%m-%d") for y in (2013, 2017, 2018, 2023)]
    assert ends == ["12-30", "12-29", "12-28", "12-29"]


def test_dax_cutoffs_fill_and_defective_days():
    days = pd.to_datetime(["2014-07-30", "2014-07-31", "2014-08-01", "2014-08-02",
                           "2014-12-30"])
    bars = _minute(days, start="08:00", minutes=14 * 60)  # 08:00 .. 21:59
    table = m.dax_day_table(bars)
    assert [d.strftime("%m-%d") for d in table.index] == ["07-30", "07-31", "12-30"]
    assert table["first_bar"].tolist() == [540] * 3
    assert table["last_bar"].tolist() == [17 * 60 + 29, 17 * 60 + 29, 13 * 60 + 59]
    assert table.loc["2014-07-30", "fill"] == bars.loc["2014-07-30 17:29", "close"]
    assert table.loc["2014-12-30", "fill"] == bars.loc["2014-12-30 13:59", "close"]
    assert np.isnan(table.loc["2014-07-31", ["ibs_cut", "ibs_full"]].astype(float)).all()
    for day, cut in (("2014-07-30", "17:09"), ("2014-12-30", "13:39")):
        window = bars.loc[f"{day} 09:00":f"{day} {cut}"]
        want = m.ibs(window.close.iloc[-1], window.low.min(), window.high.max())
        assert np.isclose(table.loc[day, "ibs_cut"], want)


def test_dax_gate_strictly_before():
    days = pd.bdate_range("2012-01-02", periods=400)
    days = days[[m.is_dax_day(d) for d in days]]
    rng = np.random.default_rng(2)
    official = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(days)))), index=days)
    sessions = days[-30:]
    gate = m.dax_vol_gate(official, sessions)
    bumped = official.copy()
    bumped.iloc[-1] *= 3
    assert np.array_equal(gate, m.dax_vol_gate(bumped, sessions))


def test_call_money_previous_month():
    monthly = pd.Series([1.0, 2.0, 3.0],
                        index=pd.to_datetime(["2013-09-01", "2013-10-01", "2013-11-01"]))
    sessions = pd.to_datetime(["2013-10-31", "2013-11-01", "2013-12-02", "2014-02-03"])
    assert np.allclose(m.call_money_on_sessions(monthly, sessions) * 25200, [1, 2, 3, 3])


def test_newey_west_by_hand():
    x = np.random.default_rng(3).normal(0.001, 0.01, 100)  # n = 100 gives 4 lags
    u = x - x.mean()
    s = u @ u / 100
    for lag, weight in ((1, 0.8), (2, 0.6), (3, 0.4), (4, 0.2)):
        s += 2 * weight * (u[lag:] @ u[:-lag]) / 100
    assert np.isclose(m.newey_west_t(x), x.mean() / np.sqrt(s / 100))


def test_dax_end_to_end_on_made_up_bars():
    official_days = pd.bdate_range("2012-01-02", "2015-03-31")
    official_days = official_days[[m.is_dax_day(d) for d in official_days]]
    rng = np.random.default_rng(4)
    official = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(official_days)))),
                         index=official_days)
    bars = _minute(pd.bdate_range("2013-10-01", "2015-03-31"), start="09:00", minutes=510, seed=5)
    call = pd.Series(0.2, index=pd.date_range("2013-01-01", "2015-03-01", freq="MS"))
    out, daily, table = m.run_dax(bars, official, call, end=pd.Timestamp("2015-03-31"))
    for form in ("f1710", "lag1"):
        mean = out[form]["mean"]
        assert mean["t_stricter"] == min(mean["t_vs_index"], mean["t_plain"])
        assert 0 < mean["avg_exposure"] < 1 and len(out[form]["cells"]) == 8
    assert len(daily) == len(table) and daily.index[0] == pd.Timestamp("2013-10-01")
    cut = pd.Timestamp("2014-10-01")
    short, early, _ = m.run_dax(bars[bars.index < cut], official, call,
                                end=cut - pd.Timedelta(days=1))
    cols = [c for c in early.columns if c.endswith("__net")]
    pd.testing.assert_frame_equal(early[cols], daily.loc[early.index, cols])


def _write_real_schema(root, minute_by_year, official, fred):
    """Made-up content in the layout of the real files: `date` and `dt` are the parquet INDEX."""
    import pyarrow.parquet as pq

    for folder in ("intraday/_iGDAXI", "ext/index_daily/clean", "ext/fx_rates/clean"):
        (root / folder).mkdir(parents=True)
    empty = pd.DataFrame(columns=["open", "high", "low", "close", "volume"],
                         index=pd.DatetimeIndex([]))
    for year in range(m.DAX_START.year, m.DAX_END.year + 1):
        frame = minute_by_year.get(year, empty).astype("float32")
        frame.index = pd.DatetimeIndex(frame.index, name="dt").as_unit("ns")
        frame.to_parquet(root / f"intraday/_iGDAXI/{year}.parquet")

    values = ["open", "high", "low", "close", "adj_close", "volume"]
    table = official[values].astype("float64")
    table["symbol"] = pd.Categorical(official["symbol"])
    table.index = pd.DatetimeIndex(official.index, name="date").as_unit("us")
    table.to_parquet(root / "ext/index_daily/clean/daily.parquet")

    rates = pd.DataFrame({"series": fred["series"].to_numpy(),
                          "value": fred["value"].to_numpy("float64"),
                          "available": (fred.index + pd.Timedelta(days=40)).as_unit("us")},
                         index=pd.DatetimeIndex(fred.index, name="date").as_unit("us"))
    rates.to_parquet(root / "ext/fx_rates/clean/fred.parquet")

    def types(path):
        return {f.name: str(f.type) for f in pq.read_schema(root / path)}

    daily = types("ext/index_daily/clean/daily.parquet")
    assert daily == {**dict.fromkeys(values, "double"), "date": "timestamp[us]",
                     "symbol": "dictionary<values=string, indices=int8, ordered=0>"}
    assert types("ext/fx_rates/clean/fred.parquet") == {
        "series": "large_string", "value": "double",
        "available": "timestamp[us]", "date": "timestamp[us]"}
    assert types("intraday/_iGDAXI/2013.parquet") == {
        **dict.fromkeys(("open", "high", "low", "close", "volume"), "float"),
        "dt": "timestamp[ns]"}


def _official_rows(dates, closes, symbols):
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame({"open": closes + 100, "high": closes + 200, "low": closes + 300,
                         "close": closes, "adj_close": closes + 400, "volume": closes + 500,
                         "symbol": symbols}, index=pd.to_datetime(dates))


def test_dax_loader_returns_the_made_up_input(tmp_path, monkeypatch):
    minute_by_year = {}
    for year in range(2013, 2027):
        bars = _minute(pd.to_datetime([f"{year}-10-07"]), start="09:00", minutes=5, seed=year)
        bars["open"], bars["volume"] = bars["close"], 7.0
        minute_by_year[year] = bars[["open", "high", "low", "close", "volume"]]
    official = _official_rows(
        ["2026-12-14", "2012-06-01", "2026-12-11", "2013-10-07", "2012-06-01", "2013-10-07"],
        [4.0, 1.0, 3.0, 2.0, 91.0, 92.0],
        ["^GDAXI"] * 4 + ["^OTHER"] * 2,
    )
    fred = pd.DataFrame(
        {"series": ["IRSTCI01DEM156N"] * 4 + ["OTHER"], "value": [4.0, 1.0, 3.0, 2.0, 99.0]},
        index=pd.to_datetime(
            ["2027-01-01", "2013-09-01", "2026-12-01", "2013-10-01", "2013-09-01"]),
    )
    _write_real_schema(tmp_path, minute_by_year, official, fred)
    monkeypatch.setattr(m, "STORE", tmp_path)
    minute, closes, call = m.load_dax_real()

    wanted = pd.concat(list(minute_by_year.values())).astype("float32")
    assert minute.index.equals(pd.DatetimeIndex(wanted.index))
    assert list(minute.columns) == list(wanted.columns)
    assert np.array_equal(minute.to_numpy(), wanted.to_numpy())
    # symbol filter, `close` (not adj_close), sorted, 11 Dec 2026 kept and 14 Dec cut
    assert closes.index.equals(pd.DatetimeIndex(["2012-06-01", "2013-10-07", "2026-12-11"]))
    assert closes.tolist() == [1.0, 2.0, 3.0]
    # series filter, observation date (not `available`), sorted, January 2027 cut
    assert call.index.equals(pd.DatetimeIndex(["2013-09-01", "2013-10-01", "2026-12-01"]))
    assert call.tolist() == [1.0, 2.0, 3.0]


def test_dax_run_on_loader_output(tmp_path, monkeypatch):
    """Loader output through `run_dax`; made-up bars, and the index time unit must not matter."""
    end = pd.Timestamp("2015-03-31")
    days = pd.bdate_range("2012-01-02", end)
    days = days[[m.is_dax_day(d) for d in days]]
    rng = np.random.default_rng(6)
    official = _official_rows(days, 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(days)))),
                              ["^GDAXI"] * len(days))
    months = pd.date_range("2013-01-01", "2015-03-01", freq="MS")
    fred = pd.DataFrame({"series": "IRSTCI01DEM156N", "value": 0.2}, index=months)
    bars = _minute(pd.bdate_range("2013-10-01", end), start="09:00", minutes=510, seed=7)
    bars["open"], bars["volume"] = bars["close"], 1.0
    by_year = {y: part for y, part in bars.groupby(bars.index.year)}
    _write_real_schema(tmp_path, by_year, official, fred)
    monkeypatch.setattr(m, "STORE", tmp_path)
    minute, closes, call = m.load_dax_real()
    out, daily, table = m.run_dax(minute, closes, call, end=end)
    for form in ("f1710", "lag1"):
        assert np.isfinite(out[form]["mean"]["t_stricter"])
        assert 0 < out[form]["mean"]["avg_exposure"] < 1
    assert len(daily) == len(table) and not daily.isna().any().any()

    in_ns = (s.set_axis(s.index.as_unit("ns")) for s in (closes, call))
    _, again, _ = m.run_dax(minute, *in_ns, end=end)
    assert np.array_equal(again.to_numpy(), daily.to_numpy())

    # the whole `dax` command, so that nothing after the loader stops either; outputs redirected
    monkeypatch.setattr(m, "OUT_JSON", tmp_path / "json")
    monkeypatch.setattr(m, "OUT_DAILY", tmp_path / "daily")
    m.main(["reimpl.py", "dax"])
    written = json.loads((tmp_path / "json/reimpl_dax.json").read_text())
    assert written["meta"]["sessions"] == len(table)
    assert len(pd.read_csv(tmp_path / "daily/reimpl_dax_daily.csv")) == len(table)
