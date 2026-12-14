"""Point-in-time universes, Nasdaq-100 membership builder and cross-sectional signals.

No network, no dependence on data/store: a tiny temporary store and constructed series.
"""

import numpy as np
import pandas as pd
import pytest

from quantdesk import refdata, signals, store, universes

IDX = pd.bdate_range("2020-01-01", periods=80)


def _px(idx, start=100.0, step=1.0, first=None):
    c = pd.Series(start + step * np.arange(len(idx)), index=idx)
    if first is not None:
        c[c.index < first] = np.nan
    df = pd.DataFrame({"open": c, "high": c, "low": c, "close": c, "volume": 1e6,
                       "close_raw": c}, index=idx)
    return df.dropna(subset=["close"])


@pytest.fixture()
def tmp_store(tmp_path):
    for t in ["AAA", "BBB", "CCC", "SPY", "XLK", "XLF"]:
        store.write_daily(t, _px(IDX), tmp_path)
    store.write_daily("LATE", _px(IDX, first=IDX[30]), tmp_path)
    meta = store.meta_dir(tmp_path)
    meta.mkdir(parents=True, exist_ok=True)
    d = lambda i: IDX[i].strftime("%Y-%m-%d")  # noqa: E731
    text = ("ticker,start,end\n"
            f"AAA,{d(0)},\nBBB,{d(10)},{d(50)}\nCCC,{d(60)},\nGONE,{d(0)},\nLATE,{d(0)},\n")
    (meta / "ndx100_membership.csv").write_text(text)
    (meta / "sp500_membership.csv").write_text(text)
    return tmp_path


def test_membership_window_and_price_condition(tmp_store):
    m = universes.membership("ndx100", IDX, tmp_store)
    assert "GONE" not in m.columns                       # no price file: never a member here
    assert not m["BBB"].iloc[:10].any() and m["BBB"].iloc[10:50].all()
    assert not m["BBB"].iloc[50:].any()                  # end is exclusive
    assert not m["CCC"].iloc[:60].any() and m["CCC"].iloc[60:].all()
    assert not m["LATE"].iloc[:30].any() and m["LATE"].iloc[30:].all()   # needs a price too


def test_membership_sp500_uses_same_rules(tmp_store):
    m = universes.membership("sp500", IDX, tmp_store)
    assert m["AAA"].all() and not m["BBB"].iloc[50:].any()


def test_fixed_universes_member_once_priced(tmp_store):
    m = universes.membership("sector_etfs", IDX, tmp_store)
    assert set(m.columns) == {"XLK", "XLF"} and m.all().all()
    assert universes.membership("multi_asset", IDX, tmp_store).columns.tolist() == ["SPY"]


def test_membership_never_before_join_or_after_exit(tmp_store):
    m = universes.membership("ndx100", IDX, tmp_store)
    ivs = universes.intervals("ndx100", tmp_store)
    for t, s, e in ivs[["ticker", "start", "end"]].itertuples(index=False):
        if t not in m.columns:
            continue
        before = m.index < s
        after = m.index >= e if pd.notna(e) else np.zeros(len(m), bool)
        assert not m.loc[before | after, t].any()


def test_membership_unchanged_by_later_prices(tmp_path, tmp_store):
    """Changing prices after t does not change membership at or before t (sp500, ndx100)."""
    cut = IDX[40]
    before = {n: universes.membership(n, IDX, tmp_store) for n in ("ndx100", "sp500")}
    df = store.read_daily_one("AAA", tmp_store)
    df.loc[df.index > cut, ["open", "high", "low", "close", "close_raw"]] *= 3
    df.to_parquet(store.daily_path("AAA", tmp_store))
    for n in ("ndx100", "sp500"):
        after = universes.membership(n, IDX, tmp_store)
        pd.testing.assert_frame_equal(before[n].loc[:cut], after.loc[:cut])


def test_coverage_and_current_members(tmp_store):
    cov = universes.coverage("ndx100", tmp_store)
    assert list(cov.columns) == ["year", "asof", "members", "with_data", "share"]
    row = cov.iloc[0]
    assert row["members"] == 4 and row["with_data"] == 3       # GONE has no prices
    assert universes.current_members("ndx100", tmp_store) == ["AAA", "CCC", "GONE", "LATE"]


def test_liquid_us_uses_trailing_data_only(tmp_path):
    idx = pd.bdate_range("2020-01-01", periods=200)
    store.write_universe(pd.DataFrame({
        "ticker": ["HI", "LO", "PENNY"], "name": "", "sector": "", "industry": "",
        "type": "stock", "source": ""}), tmp_path)
    store.write_daily("HI", _px(idx).assign(volume=5e6), tmp_path)
    store.write_daily("LO", _px(idx).assign(volume=1e5), tmp_path)
    store.write_daily("PENNY", _px(idx, start=1.0, step=0.0).assign(volume=9e9), tmp_path)
    universes.LIQUID_N = 1
    try:
        m = universes.membership("liquid_us", idx, tmp_path)
        assert not m["PENNY"].any()                          # raw close <= $5
        assert m["HI"].iloc[100:].all() and not m["LO"].any()
        assert not m.iloc[:49].any().any()                   # needs 50 observed days
        px = store.read_daily_one("HI", tmp_path)
        px.loc[px.index > idx[120], "volume"] = 1.0          # later data must not matter
        px.to_parquet(store.daily_path("HI", tmp_path))
        m2 = universes.membership("liquid_us", idx, tmp_path)
        pd.testing.assert_frame_equal(m.loc[:idx[120]], m2.loc[:idx[120]])
    finally:
        universes.LIQUID_N = 1000


# --------------------------------------------------------------- Nasdaq-100 builder
CHANGES = pd.DataFrame({
    "date": pd.to_datetime(["2020-03-01", "2020-06-01", "2020-06-01"]),
    "added": ["NEW", "BKNG", ""], "removed": ["OLD", "", "GONE2"]})


def test_ndx_walk_back_reconstructs_intervals():
    m = refdata.build_ndx_membership(CHANGES, ["KEEP", "NEW", "BKNG"], patches=[])
    got = {r.ticker: (r.start, r.end) for r in m.itertuples()}
    t = pd.Timestamp
    assert got["KEEP"][0] == t("2020-03-01") and pd.isna(got["KEEP"][1])
    assert got["NEW"][0] == t("2020-03-01") and pd.isna(got["NEW"][1])
    assert "OLD" not in got                                  # removed on the first logged date
    assert got["GONE2"] == (t("2020-03-01"), t("2020-06-01"))
    assert got["BKNG"][0] == t("2020-06-01") and pd.isna(got["BKNG"][1])
    assert m.attrs["inconsistencies"] == []


def test_ndx_membership_on_date_from_intervals():
    m = refdata.build_ndx_membership(CHANGES, ["KEEP", "NEW", "BKNG"], patches=[])
    on = lambda d: set(m[(m.start <= d) & (m.end.isna() | (m.end > d))].ticker)  # noqa: E731
    assert on("2020-04-01") == {"KEEP", "NEW", "GONE2"}
    assert on("2020-06-01") == {"KEEP", "NEW", "BKNG"}
    assert on("2020-02-01") == set()                         # before the first logged change


def test_ndx_log_inconsistency_is_reported_not_hidden():
    bad = pd.DataFrame({"date": pd.to_datetime(["2020-03-01"]), "added": ["ZZZ"],
                        "removed": [""]})
    m = refdata.build_ndx_membership(bad, ["AAA"], patches=[])
    assert m.attrs["inconsistencies"][0][2] == "ZZZ"


def test_ndx_table_parser_and_aliases():
    wt = """{| class="wikitable"
! rowspan="2" |Date
|-
!Ticker
!Security
|-
|December 22, 2025
|ALNY
|[[Alnylam]]
|BIIB
|[[Biogen]]
|Annual index reconstitution.
|-
|October 29, 2009
|PCLN
|[[Priceline.com]]
|JNPR
|[[Juniper]]
|reason
|}
"""
    ch = refdata.parse_ndx_changes(wt)
    assert ch["date"].tolist() == [pd.Timestamp("2009-10-29"), pd.Timestamp("2025-12-22")]
    assert ch["added"].tolist() == ["BKNG", "ALNY"]         # PCLN is the same entity as BKNG
    cur = "|-\n| ADBE || [[Adobe]] || x\n|-\n| AMD || [[AMD]] || y\n"
    assert refdata.parse_ndx_current(cur) == ["ADBE", "AMD"]


# ------------------------------------------------------------------------- signals
def _frame(n=400, cols=("A", "B", "C"), seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n)
    r = rng.normal(0.0004, 0.01, size=(n, len(cols)))
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=list(cols))


def test_total_return_on_constructed_series():
    c = pd.DataFrame({"A": [100.0, 110.0, 121.0, 133.1, 146.41]},
                     index=pd.bdate_range("2020-01-01", periods=5))
    assert signals.total_return(c, 2).iloc[2, 0] == pytest.approx(0.21)
    assert signals.total_return(c, 3, 1).iloc[3, 0] == pytest.approx(121 / 100 - 1)
    assert np.isnan(signals.total_return(c, 3, 1).iloc[2, 0])


def test_high_proximity_and_vol_adjusted():
    idx = pd.bdate_range("2020-01-01", periods=6)
    c = pd.DataFrame({"A": [1, 2, 4, 2, 3, 4.0]}, index=idx)
    hp = signals.high_proximity(c, 3)
    assert hp.iloc[2, 0] == 1.0 and hp.iloc[3, 0] == 0.5 and hp.iloc[5, 0] == 1.0
    assert hp.iloc[:2, 0].isna().all()
    f = _frame()
    va = signals.vol_adjusted(f, 126, 0, 63)
    manual = signals.total_return(f, 126) / (f.pct_change().rolling(63).std() * np.sqrt(252))
    pd.testing.assert_frame_equal(va.dropna(), manual.dropna(), check_exact=False)


def test_residual_momentum_removes_the_market():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2018-01-01", periods=700)
    m = rng.normal(0.0003, 0.01, 700)
    cols = {"MKT": m, "UP": m + 0.0015, "DOWN": m - 0.0015, "HIGHBETA": 2.0 * m}
    c = pd.DataFrame({k: 100 * np.cumprod(1 + v) for k, v in cols.items()}, index=idx)
    res = signals.residual_momentum(c, c["MKT"], 252, 21, 252).iloc[-1]
    assert res["UP"] > 0 > res["DOWN"]
    assert abs(res["HIGHBETA"]) < abs(res["UP"])          # pure beta is not residual momentum


def test_fip_prefers_smooth_winner():
    idx = pd.bdate_range("2020-01-01", periods=300)
    smooth = pd.Series(100 * 1.002 ** np.arange(300), index=idx)           # +0.2% every day
    r = np.where(np.arange(300) % 25 == 0, 0.3, -0.0005)                  # same-ish: few jumps
    lumpy = pd.Series(100 * np.cumprod(1 + r), index=idx)
    c = pd.DataFrame({"smooth": smooth, "lumpy": lumpy})
    s = signals.fip(c, 252, 21).iloc[-1]
    assert lumpy.iloc[-22] > lumpy.iloc[-253] and s["smooth"] > s["lumpy"]


def test_rank_pct_within_mask_and_composite():
    idx = pd.bdate_range("2020-01-01", periods=2)
    s = pd.DataFrame({"A": [1.0, 4.0], "B": [2.0, 3.0], "C": [3.0, 2.0], "D": [4.0, 1.0]},
                     index=idx)
    mask = pd.DataFrame({"A": [True, True], "B": [True, True], "C": [True, True],
                         "D": [False, True]}, index=idx)
    r = signals.rank_pct(s, mask)
    assert np.isnan(r.loc[idx[0], "D"]) and r.loc[idx[0], "C"] == 1.0
    assert r.loc[idx[1], "A"] == 1.0 and r.loc[idx[1], "D"] == 0.25
    z = signals.composite({"x": s, "y": s}, {"x": 1.0, "y": 3.0}, mask)
    assert np.isnan(z.loc[idx[0], "D"])
    assert z.loc[idx[0]].idxmax() == "C"
    only_x = signals.composite({"x": s}, mask=mask)
    pd.testing.assert_frame_equal(only_x, z)             # same signal twice: weights cancel


@pytest.mark.parametrize("fn", [
    lambda c: signals.total_return(c, 126, 21),
    lambda c: signals.high_proximity(c, 126),
    lambda c: signals.residual_momentum(c, c["A"], 126, 21, 126),
    lambda c: signals.fip(c, 126, 21),
    lambda c: signals.vol_adjusted(c, 126, 21, 42),
])
def test_signals_do_not_look_ahead(fn):
    f = _frame(500)
    base = fn(f)
    t = f.index[300]
    g = f.copy()
    g.loc[g.index > t] *= np.random.default_rng(9).uniform(0.5, 2.0, size=(len(g[g.index > t]), 3))
    alt = fn(g)
    pd.testing.assert_frame_equal(base.loc[:t], alt.loc[:t])
