"""The research results writer/reader (docs/RESULTS.md): validation and round trip. No network."""

import json

import numpy as np
import pandas as pd
import pytest

from quantdesk import report
from quantdesk.report import RecordError, read_record, write_record


def _summary(sid="demo", **kw):
    base = {
        "id": sid,
        "name": "Demo",
        "family": "test",
        "verdict": "no_edge",
        "verdict_text": "No edge.",
        "metric": "sharpe",
        "benchmark": None,
        "point": 0.1,
        "lo": -0.3,
        "hi": 0.5,
        "double_cost": 0.0,
        "deflated_sharpe": 0.2,
        "n_trials": 5,
        "period": ["2020-01-01", "2020-12-31"],
        "source": "test",
        "run_date": "2026-12-14",
        "caveats": [],
    }
    base.update(kw)
    return base


def _returns(n=30, **cols):
    idx = pd.bdate_range("2020-01-01", periods=n)
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"ret": rng.normal(0, 0.01, n)}, index=idx)
    for k, v in cols.items():
        df[k] = v
    return df


def test_round_trip_all_files(tmp_path):
    folder = tmp_path / "run" / "demo"
    trades = pd.DataFrame(
        {
            "symbol": ["A", "B"],
            "entry_date": ["2020-01-02", "2020-01-03"],
            "exit_date": ["2020-01-06", "2020-01-10"],
            "ret": [0.02, -0.01],
            "r_multiple": [1.5, -1.0],
        }
    )
    sens = {
        "metric": "sharpe",
        "axes": {"n": [1, 2]},
        "rows": [{"params": {"n": 1}, "is": 0.5, "oos": None}],
        "chosen": {"n": 1},
    }
    folds = [
        {
            "train": ["2019-01-01", "2019-12-31"],
            "test": ["2020-01-01", "2020-06-30"],
            "params": {"n": 1},
            "train_metric": 0.9,
            "test_metric": 0.4,
        }
    ]
    costs = [{"bps_per_side": 5, "sharpe": 0.3, "cagr": 0.05}, {"cost_mult": 2, "sharpe": 0.1}]
    r = _returns(oos=1, holdout=0, exposure=0.5, ret_2x=0.0)
    write_record(folder, _summary(), r, {"source": "t"}, trades, sens, folds, costs)
    rec = read_record(folder)
    assert set(rec) >= {"summary", "returns", "meta", "trades", "sensitivity", "folds", "costs"}
    assert list(rec["returns"].columns) == ["ret", "oos", "holdout", "exposure", "ret_2x"]
    assert len(rec["returns"]) == 30 and rec["returns"].index.is_monotonic_increasing
    assert np.allclose(rec["returns"]["ret"], r["ret"], atol=1e-8)
    assert list(rec["trades"]["id"]) == [1, 2]
    assert rec["sensitivity"]["chosen"] == {"n": 1}


def test_read_record_with_missing_and_broken_files(tmp_path):
    (tmp_path / "summary.json").write_text("{nope")
    rec = read_record(tmp_path)
    assert "summary" not in rec and "summary.json" in rec["errors"]
    assert read_record(tmp_path / "missing") == {"folder": str(tmp_path / "missing")}


def test_existing_equal_summary_is_left_untouched(tmp_path):
    folder = tmp_path / "demo"
    folder.mkdir()
    text = json.dumps(_summary(), indent=4)
    (folder / "summary.json").write_text(text)
    write_record(folder, _summary(), _returns(), {"source": "t"})
    assert (folder / "summary.json").read_text() == text
    write_record(folder, _summary(point=0.2), _returns(), {"source": "t"})
    assert json.loads((folder / "summary.json").read_text())["point"] == 0.2


@pytest.mark.parametrize("col", ["close", "adj_close", "price", "open", "volume", "equity", "nav"])
def test_rejects_price_like_columns(tmp_path, col):
    with pytest.raises(RecordError, match="price-like|not in the contract"):
        write_record(tmp_path / "demo", _summary(), _returns(**{col: 100.0}), {"source": "t"})
    assert not (tmp_path / "demo").exists()  # nothing written


def test_returns_must_be_clean():
    good = _returns()
    bad_nan = good.copy()
    bad_nan.iloc[3, 0] = np.nan
    with pytest.raises(RecordError, match="NaN"):
        report.validate_returns(bad_nan)
    with pytest.raises(RecordError, match="sorted"):
        report.validate_returns(good.iloc[::-1])
    dup = pd.concat([good.iloc[:3], good.iloc[:3]])
    with pytest.raises(RecordError, match="unique"):
        report.validate_returns(dup.sort_index())
    pct = good * 100
    pct.iloc[0, 0] = 150.0
    with pytest.raises(RecordError, match="decimal"):
        report.validate_returns(pct)
    level = pd.DataFrame({"ret": np.linspace(100, 110, 30)}, index=good.index)
    with pytest.raises(RecordError, match="decimal"):
        report.validate_returns(level)
    with pytest.raises(RecordError, match="'ret' is required"):
        report.validate_returns(pd.DataFrame({"oos": 1}, index=good.index))
    with pytest.raises(RecordError, match="0 or 1"):
        report.validate_returns(_returns(oos=2))
    with pytest.raises(RecordError, match="holdout days must also"):
        report.validate_returns(_returns(oos=0, holdout=1))
    with pytest.raises(RecordError, match="time of day"):
        i = good.index + pd.Timedelta(hours=3)
        report.validate_returns(good.set_index(i))


def test_accepts_date_column_and_series():
    df = _returns().reset_index(names="date")
    out = report.validate_returns(df)
    assert out.index.name == "date" and list(out.columns) == ["ret"]
    assert report.validate_returns(_returns()["ret"]).shape == (30, 1)


def test_summary_validation(tmp_path):
    with pytest.raises(RecordError, match="verdict"):
        write_record(tmp_path / "demo", _summary(verdict="great"), _returns(), {"a": 1})
    with pytest.raises(RecordError, match="metric"):
        write_record(tmp_path / "demo", _summary(metric="sortino"), _returns(), {"a": 1})
    with pytest.raises(RecordError, match="must equal summary.id"):
        write_record(tmp_path / "other", _summary(), _returns(), {"a": 1})
    with pytest.raises(RecordError, match="snake_case"):
        report.validate_summary(_summary(sid="Bad-Id"))
    with pytest.raises(RecordError, match="finite"):
        report.validate_summary(_summary(point=float("nan")))
    with pytest.raises(RecordError, match="period"):
        report.validate_summary(_summary(period=["2021-01-01", "2020-01-01"]))
    with pytest.raises(RecordError, match="run_date"):
        report.validate_summary(_summary(run_date="yesterday"))
    with pytest.raises(RecordError, match="stage"):
        report.validate_summary(_summary(stage="gold"))
    report.validate_summary(_summary(run_date="2026-12-13T18:18:34Z", stage="paper"))


def test_trades_sensitivity_folds_costs_validation(tmp_path):
    t = pd.DataFrame(
        {"symbol": ["A"], "entry_date": ["2020-01-02"], "exit_date": ["2020-01-06"], "ret": [0.01]}
    )
    with pytest.raises(RecordError, match="entry_price|contract"):
        report.validate_trades(t.assign(entry_price=10.0))
    with pytest.raises(RecordError, match="exit_date before"):
        report.validate_trades(t.assign(exit_date="2019-12-31"))
    with pytest.raises(RecordError, match="ret"):
        report.validate_trades(t.drop(columns="ret"))
    with pytest.raises(RecordError, match="axes"):
        report.validate_sensitivity({"metric": "sharpe", "rows": []})
    with pytest.raises(RecordError, match="params"):
        report.validate_sensitivity({"metric": "sharpe", "axes": {}, "rows": [{"is": 1}]})
    with pytest.raises(RecordError, match="train"):
        report.validate_folds([{"test": ["2020-01-01", "2020-02-01"]}])
    with pytest.raises(RecordError, match="bps_per_side"):
        report.validate_costs([{"sharpe": 0.1}])
    with pytest.raises(RecordError, match="JSON"):
        write_record(tmp_path / "demo", _summary(), _returns(), {"x": float("nan")})
