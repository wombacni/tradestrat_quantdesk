"""Tests for the factor replication datasets. Offline parser tests always run; tests on the
real store skip when it is absent. The only performance statistics they compute are the four
published numbers, over the published sample windows."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_factors as B  # noqa: E402
import loaders_factors as L  # noqa: E402
from common import dataset_dir  # noqa: E402

FRENCH = """This file was created using the 202610 CRSP database.
Missing data are indicated by -99.99 or -999.

  Average Value Weighted Returns -- Monthly
,<= 0,Lo 10,2-Dec
192601,  -99.99,   1.50,  -2.00
192602,    -999,   0.00,   3.25

  Value Weighted Returns -- Annual from January to December
,<= 0,Lo 10,2-Dec

  1927,  -99.99,  10.00,  20.00

  Number of Firms in Portfolios
,<= 0,Lo 10,2-Dec
192601,  0,  33,  41

  For portfolios formed in June of year t
  Value Weight Average of BE/ME Calculated for June of t to June of t+1 as:
,<= 0,Lo 10,2-Dec
192601,  -99.99,  0.50,  0.75

Copyright 2026 Someone
"""

FRENCH_FACTORS = """Some preamble.

,Mkt-RF,SMB,HML,RF
19260701,    0.10,   -0.25,   -0.27,    0.01

Copyright 2026
"""


def test_french_parser_tables_units_and_missing():
    preamble, tables = B.parse_french_csv(FRENCH)
    assert "202610" in preamble
    by = {t["key"]: t for t in tables}
    assert set(by) == {"vw_returns_monthly", "vw_returns_annual", "n_firms_monthly",
                       "vwavg_be_me_monthly"}
    vw = by["vw_returns_monthly"]["frame"]
    assert list(vw.columns) == ["<= 0", "Lo 10", "Dec 2"]
    assert vw["<= 0"].isna().all()
    assert vw.loc["1926-01-31", "Lo 10"] == pytest.approx(0.015)
    assert vw.loc["1926-02-28", "Dec 2"] == pytest.approx(0.0325)
    assert by["vw_returns_annual"]["frame"].index[0] == pd.Timestamp("1927-12-31")
    assert by["n_firms_monthly"]["frame"].iloc[0, 2] == 41  # counts are not divided
    assert by["vwavg_be_me_monthly"]["frame"].iloc[0, 1] == 0.5  # ratios are not divided


def test_french_parser_factor_file_and_errors():
    _, tables = B.parse_french_csv(FRENCH_FACTORS)
    assert [t["key"] for t in tables] == ["factors_daily"]
    assert tables[0]["frame"].loc["1926-07-01", "SMB"] == pytest.approx(-0.0025)
    with pytest.raises(ValueError):
        B.parse_french_csv("nothing here")
    with pytest.raises(ValueError):
        B.parse_french_csv(",a,b\n192601,1.0\n")


def test_long_wide_round_trip_and_available():
    idx = pd.DatetimeIndex(["2020-01-31", "2020-02-29"], name="date")
    wide = pd.DataFrame({"b": [1.0, np.nan], "a": [3.0, 4.0]}, index=idx)
    back = L.to_wide(B.to_long(wide))
    pd.testing.assert_frame_equal(back, wide, check_freq=False)
    out = L.add_available(wide, 2)
    assert list(out["available"]) == [pd.Timestamp("2020-03-31"), pd.Timestamp("2020-04-30")]


def test_aqr_sheet_parser_groups_labels_and_side_block():
    rows = [
        ("Title", None, None, None, None, None, None),
        (None, "Long Sample", None, "Broad Sample", None, None, None),
        ("DATE", "P1", "State", "P1", None, "Year", "P1"),
        ("07/30/1926", 0.01, "Up", None, None, 1926, 0.5),
        ("08/31/1926", "", "Down", 0.02, None, 1927, 0.6),
        ("09/30/1926", -0.03, "Up", 0.04, None, None, None),
    ]
    res = B.parse_aqr_sheet(rows)
    v = res["values"]
    assert res["freq"] == "monthly"
    assert list(v.columns) == ["Long Sample | P1", "Broad Sample | P1"]
    assert v.index[0] == pd.Timestamp("1926-07-31")
    assert np.isnan(v.iloc[1, 0]) and v.iloc[1, 1] == 0.02
    assert list(res["labels"].iloc[:, 0]) == ["Up", "Down", "Up"]
    assert B.parse_aqr_sheet([("Disclosures", None), ("text", None)]) is None
    daily = B.parse_aqr_sheet([("DATE", "USA"), ("199001", 1), ("1990-02-28", 2)])
    assert list(daily["values"].index) == [pd.Timestamp("1990-01-31"), pd.Timestamp("1990-02-28")]


def test_osap_batch_and_names():
    pa = pytest.importorskip("pyarrow")
    tab = pa.table({"signalname": ["x"], "date": pa.array([pd.Timestamp("1951-09-28").date()]),
                    "ret": [2.5]})
    out = B.osap_batch(tab, monthly=True).to_pandas()
    assert out.ret[0] == pytest.approx(0.025)
    assert out.date[0] == pd.Timestamp("1951-09-30")
    assert B.osap_clean_name("PredictorPortsFull.parquet") == "ports_op"
    assert B.osap_clean_name("PredictorAltPorts_DecilesVW.parquet") == "ports_decilesvw"
    assert B.osap_clean_name("daily_Predictor.parquet") == "daily_predictor"
    assert B.jkp_local_name("portfolios/[usa]_[mkt]") == "portfolios__usa_mkt"


def test_as_of_hides_unpublished_months(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    out = dataset_dir("jkp") / "clean"
    out.mkdir(parents=True, exist_ok=True)
    idx = pd.to_datetime(["2024-12-31", "2025-12-31"])
    pd.DataFrame({"date": idx, "name": "x", "location": "usa", "ret": [0.01, 0.02]}
                 ).to_parquet(out / "t.parquet")
    assert len(L.load_jkp("t")) == 2
    assert list(L.load_jkp("t", as_of="2026-06-30")["ret"]) == [0.01]


def need(dataset: str, name: str):
    return pytest.mark.skipif(not (dataset_dir(dataset) / "clean" / name).exists(),
                              reason=f"{dataset} store absent")


def mean_t(s: pd.Series) -> tuple[float, float, int]:
    s = s.dropna()
    return 100 * s.mean(), s.mean() / s.std() * np.sqrt(len(s)), len(s)


@need("french", "_tables.parquet")
def test_french_published_ff5_means():
    # Fama and French (2015), JFE 116, Table 4 panel A, 1963-07 to 2013-12, percent a month
    f = L.french_us_factors("monthly", "ff5").loc["1963-07-01":"2013-12-31"]
    published = {"mkt_rf": 0.50, "smb": 0.29, "hml": 0.37, "rmw": 0.25, "cma": 0.33}
    for col, value in published.items():
        m, _, n = mean_t(f[col])
        assert n == 606
        assert abs(m - value) < 0.025  # later data vintages revise the history


@need("french", "_tables.parquet")
def test_french_hml_is_its_six_portfolios():
    p = L.load_french("6_portfolios_2x3", "vw_returns_monthly")
    hml = 0.5 * (p.iloc[:, 2] + p.iloc[:, 5]) - 0.5 * (p.iloc[:, 0] + p.iloc[:, 3])
    ref = L.french_us_factors("monthly", "ff3")["hml"]
    assert (hml - ref).abs().max() < 1.5e-4


@need("aqr", "_tables.parquet")
def test_aqr_published_bab():
    # Frazzini and Pedersen (2014), JFE 111, Table 3: 0.70 percent a month, t = 7.12
    w = L.load_aqr("betting_against_beta_original_paper_data", "bab_factors")
    m, t, _ = mean_t(w["U.S. Equities"].loc[:"2012-03-31"])
    assert m == pytest.approx(0.70, abs=0.005)
    assert t == pytest.approx(7.12, abs=0.05)


@need("osap", "ports_op.parquet")
def test_osap_published_gross_profitability():
    # Novy-Marx (2013), Table 2: high minus low 0.31 percent a month, t = 2.49, 1963-07..2010-12
    ls = L.load_osap_ports("GP")["LS"].loc["1963-07-01":"2010-12-31"]
    m, t, n = mean_t(ls)
    assert n == 570
    assert m == pytest.approx(0.31, abs=0.02)
    assert t == pytest.approx(2.49, abs=0.15)


@need("jkp", "_tables.parquet")
def test_jkp_published_us_replication_rate():
    # Jensen, Kelly and Pedersen (2023), JF: 98 of 119 US factors with a CAPM alpha t > 1.96
    det = pd.read_excel(dataset_dir("jkp") / "raw" / "factor_details.xlsx")
    names = det.loc[det["significance"] == 1, "abr_jkp"].dropna().tolist()
    f = L.jkp_wide(L.load_jkp("usa_all_factors_monthly_vw_cap", end="2020-12-31"))
    mkt = L.load_jkp("usa_mkt_monthly_vw_cap", end="2020-12-31")["ret"]
    passed = 0
    for n in names:
        d = pd.concat([f[n], mkt], axis=1, join="inner").dropna().to_numpy()
        x = np.column_stack([np.ones(len(d)), d[:, 1]])
        b = np.linalg.lstsq(x, d[:, 0], rcond=None)[0]
        e = d[:, 0] - x @ b
        se = np.sqrt(e @ e / (len(d) - 2) * np.linalg.inv(x.T @ x)[0, 0])
        passed += int(b[0] / se > 1.96)
    assert len(names) == 119
    assert passed == 98
