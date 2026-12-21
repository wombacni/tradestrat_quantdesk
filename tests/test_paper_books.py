"""New paper books (quantdesk/paper_books.py): parity with the research functions, no look-ahead,
the composed research parameters, the change gate, and (local data only) a replay of the holdout.

No network. The parity tests run the paper decision at every month end of a synthetic history and
compare it with ``rotation_weights`` / ``portfolio.target_weights`` on the same history.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import paper as P
from quantdesk import paper_books as PB
from quantdesk import portfolio as pf
from quantdesk import signals as sg
from quantdesk.strategies import momentum_rotation as mr

ROOT = Path(__file__).resolve().parent.parent
CFG = P.load_config()
RCFG = yaml.safe_load((ROOT / "config/research/momentum_rotation.yaml").read_text())
SNAP = ROOT / "history/snapshots" / RCFG["run"]
sys.path.insert(0, str(ROOT / "scripts"))


def synth(cols, n=900, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-01-04", periods=n)
    drift = np.linspace(-0.0004, 0.0012, len(cols))
    r = rng.normal(0, 0.01, (n, len(cols))) + drift
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=cols)


RATES = pd.Series(1.5, index=pd.bdate_range("2020-06-01", periods=1100))


def research_score(sd, close):
    if sd["kind"] == "total_return":
        return sg.total_return(close, sd["lookback"], sd["skip"])
    return sg.vol_adjusted(close, sd["lookback"], sd["skip"], sd["vol_window"])


CASES = {
    "mom_rot_sp500": [f"S{i:02d}" for i in range(20)],
    "mom_rot_sectors": [f"E{i:02d}" for i in range(14)],
    "dual_momentum_etf": ["SPY", "EFA", "AGG", "QQQ"],
}


def book_for(book, cols):
    """The real book config; only the ticker names are synthetic."""
    b = json.loads(json.dumps(CFG["books"][book]))
    return b, cols


@pytest.mark.parametrize("book", list(CASES))
def test_rotation_parity_with_research_every_month_end(book):
    bcfg, cols = book_for(book, CASES[book])
    close = synth(cols)
    q = PB.compose_research_params(book, RCFG, root=SNAP.parent)
    member = pd.DataFrame(True, index=close.index, columns=close.columns)
    rot = mr.rotation_weights(close, member, research_score(bcfg["signal_def"], close), q,
                              rf=mr.tbill_daily(RATES, close.index))
    cfg = {**CFG, "books": {**CFG["books"], book: bcfg}}
    held: dict = {}
    n = 0
    for d in rot.rebalances:
        w = P.rule_target(cfg, book, close.loc[:d], cols, held, RATES)
        exp = rot.targets.loc[d]
        exp = {s: float(v) for s, v in exp.items() if v > 1e-12}
        assert set(w) == set(exp), (book, d)
        for s in w:
            assert w[s] == pytest.approx(exp[s], abs=1e-12)
        held = w
        n += bool(w)
    assert n >= 10


@pytest.mark.parametrize("book", list(CASES))
def test_rotation_no_lookahead(book):
    bcfg, cols = book_for(book, CASES[book])
    close = synth(cols)
    cfg = {**CFG, "books": {**CFG["books"], book: bcfg}}
    d = close.index[600]
    base = P.rule_target(cfg, book, close.loc[:d], cols, {}, RATES)
    changed = close.copy()
    rng = np.random.default_rng(9)
    changed.loc[changed.index > d] *= rng.uniform(0.2, 5, changed.loc[changed.index > d].shape)
    again = P.rule_target(cfg, book, changed.loc[:d], cols, {}, RATES)
    assert base == again
    # and the full-history research weights at d do not depend on later data either
    q = PB.compose_research_params(book, RCFG, root=SNAP.parent)
    mem = pd.DataFrame(True, index=close.index, columns=close.columns)

    def tgt(c):
        return mr.rotation_weights(c, mem, research_score(bcfg["signal_def"], c), q,
                                   rf=mr.tbill_daily(RATES, c.index)).base.loc[d]

    pd.testing.assert_series_equal(tgt(close), tgt(changed))


def test_rotation_membership_restricts_the_ranking():
    bcfg, cols = book_for("mom_rot_sp500", CASES["mom_rot_sp500"])
    close = synth(cols)
    cfg = {**CFG, "books": {**CFG["books"], "mom_rot_sp500": bcfg}}
    d = close.index[500]
    top = P.rule_target(cfg, "mom_rot_sp500", close.loc[:d], cols, {}, None)
    only = [c for c in cols if c not in top]
    w = P.rule_target(cfg, "mom_rot_sp500", close.loc[:d], only, {}, None)
    assert set(w) <= set(only) and len(w) == 5


def test_rotation_first_decision_has_no_rates_error_for_books_without_abs():
    bcfg, cols = book_for("mom_rot_sectors", CASES["mom_rot_sectors"])
    close = synth(cols)
    cfg = {**CFG, "books": {**CFG["books"], "mom_rot_sectors": bcfg}}
    assert P.rule_target(cfg, "mom_rot_sectors", close, cols, {}, None, first=True)
    bd, cd = book_for("dual_momentum_etf", CASES["dual_momentum_etf"])
    cfg2 = {**CFG, "books": {**CFG["books"], "dual_momentum_etf": bd}}
    with pytest.raises(ValueError):
        P.rule_target(cfg2, "dual_momentum_etf", synth(cd), cd, {}, None)


def test_dual_momentum_switches_to_bonds_when_assets_fail_the_tbill_test():
    bd, cd = book_for("dual_momentum_etf", CASES["dual_momentum_etf"])
    cfg = {**CFG, "books": {**CFG["books"], "dual_momentum_etf": bd}}
    close = synth(cd)
    close["SPY"] = np.linspace(200, 100, len(close))          # falling
    close["EFA"] = np.linspace(200, 120, len(close))
    w = P.rule_target(cfg, "dual_momentum_etf", close, cd, {}, RATES)
    assert w == {"AGG": 1.0}


# ----------------------------------------------------------------------------- core portfolio
def core_inputs():
    c = CFG["books"]["portfolio_core"]
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("2019-01-02", periods=700)
    R = pd.DataFrame({k: rng.normal(0.0005, s, len(idx))
                      for k, s in zip(c["components"], (0.012, 0.009, 0.004), strict=True)},
                     index=idx)
    R.iloc[:150, 1] = np.nan                                      # a component enters later
    return c, R


def test_core_weights_parity_with_portfolio_target_weights():
    c, R = core_inputs()
    full = pf.target_weights(R, "inverse_vol", c["components"], 252, 126)
    n = 0
    for d in full.index[8:]:
        w = PB.core_weights(R.loc[:d], c)
        exp = {k: float(v) for k, v in full.loc[d].items() if v > 0}
        assert set(w) == set(exp)
        for k in w:
            assert w[k] == pytest.approx(exp[k], abs=1e-12)
        assert sum(w.values()) == pytest.approx(1.0) if w else True
        n += 1
    assert n > 20


def test_core_weights_no_lookahead_and_no_leverage():
    c, R = core_inputs()
    d = R.index[500]
    w = PB.core_weights(R.loc[:d], c)
    R2 = R.copy()
    R2.loc[R2.index > d] = 5.0
    assert PB.core_weights(R2.loc[:d], c) == w
    assert sum(w.values()) == pytest.approx(1.0) and all(0 < v < 1 for v in w.values())
    low_vol = max(w, key=w.get)
    assert low_vol == CFG["books"]["portfolio_core"]["components"][2]   # inverse volatility


def test_core_needs_min_observations():
    c, R = core_inputs()
    assert PB.core_weights(R.iloc[:100], c) == {}
    w = PB.core_weights(R.iloc[:200], c)
    assert set(w) == {c["components"][0], c["components"][2]}


def test_core_matrix_uses_research_oos_rows_then_model_rows():
    c = CFG["books"]["portfolio_core"]
    live = {k: pd.Series([0.001, -0.002], index=pd.to_datetime(["2027-01-04", "2027-01-05"]))
            for k in c["components"]}
    R = PB.core_matrix(c, "2027-01-04", live)
    assert R.index[-1] == pd.Timestamp("2027-01-05") and len(R) > 1000
    assert (R.index[:-2] < pd.Timestamp("2027-01-04")).all()
    assert R.iloc[-1].tolist() == [-0.002] * 3
    d = PB.core_weights(R, c)
    assert sum(d.values()) == pytest.approx(1.0)


# ------------------------------------------------------------ research parameters and the gate
def stub_runner(book):
    spec = RCFG["strategies"][book]
    return SimpleNamespace(d=SimpleNamespace(spec=spec), cfg=RCFG)


@pytest.mark.parametrize("book", ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors",
                                  "dual_momentum_etf"])
def test_composed_params_reproduce_the_records_final_params(book):
    """What the research ran for the frozen choice, as ``final_stage`` and ``Runner.full_params``
    compose it, equals ``compose_research_params`` and the book block of paper.yaml."""
    spec = importlib.util.spec_from_file_location(
        "rmr", ROOT / "scripts" / "research_momentum_rotation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    meta = json.loads((SNAP / book / "meta.json").read_text())
    axes = meta["final_grid_axes"]
    fixed = {k: v for k, v in meta["design_answers"].items() if k not in axes}
    final = mod.Runner.full_params(stub_runner(book), {**fixed, **meta["frozen_params"]})
    assert PB.compose_research_params(book, RCFG, root=SNAP.parent) == final
    b = CFG["books"][book]
    for k, v in PB.paper_params(final).items():
        assert b[k] == v, (book, k)
    assert b["signal_def"] == RCFG["signals"][final["signal"]]
    assert final["overlay"] == "none"


def test_sp500_trades_inverse_volatility_and_ndx_buffer_one():
    # design answers carry weighting; frozen_params leave it out (audit finding)
    assert CFG["books"]["mom_rot_sp500"]["weighting"] == "inv_vol"
    assert CFG["books"]["mom_rot_ndx100"]["buffer"] == 1.0
    assert CFG["books"]["dual_momentum_etf"]["candidates"] == ["SPY", "EFA"]
    assert CFG["books"]["dual_momentum_etf"]["defensive"] == "AGG"


def test_overlay_is_refused():
    with pytest.raises(ValueError):
        PB.paper_params({"overlay": "trend_200"})


def test_check_paper_change_gate(tmp_path):
    import check_paper_change as C

    head = json.loads(json.dumps(CFG))
    assert C.check(head, head, []) == []                           # nothing changed
    for book in head["books"]:                                     # live config is consistent
        assert C.check_book(book, head, None) == [], book
    # a change without a bump, a changelog line or a matching record fails
    h2 = json.loads(json.dumps(head))
    h2["books"]["mom_rot_sp500"]["top_n"] = 10
    errs = C.check(h2, head, [])
    text = "\n".join(errs)
    assert "version is still 1" in text and "top_n is 10" in text and "CHANGELOG.md" in text
    # a component change makes the core book count as changed
    assert "portfolio_core" in text
    # a bump alone is not enough: the frozen params must still equal the record's
    h2["books"]["mom_rot_sp500"]["version"] = 2
    h2["books"]["portfolio_core"]["version"] = 2
    errs = C.check(h2, head, ["CHANGELOG.md"])
    assert errs and all("top_n" in e for e in errs)
    # a new record (here: params equal to the record) with bump and changelog passes
    h3 = json.loads(json.dumps(head))
    h3["books"]["mom_rot_sp500"]["version"] = 2
    h3["books"]["portfolio_core"]["version"] = 2
    h3["books"]["mom_rot_sp500"]["trade_tolerance"] = 0.1      # not a research parameter
    assert C.check(h3, head, ["CHANGELOG.md"]) == []
    # a missing record
    h4 = json.loads(json.dumps(head))
    h4["books"]["mom_rot_sp500"].update(version=2, record="does_not_exist")
    assert any("not found" in e for e in C.check(h4, head, ["CHANGELOG.md"]))
    # approved.json may be edited, but only to this config's version and hash, and logged
    book = next(iter(head["books"]))
    good = {book: {"version": head["books"][book]["version"], "hash": P.book_hash(head, book),
                   "approved_by": "owner (chat)"}}
    files = [C.APPROVED, C.VERSIONS]
    assert C.check(head, head, files, approved=good) == []
    assert any("versions.csv" in e for e in C.check(head, head, [C.APPROVED], approved=good))
    for bad in ({"hash": "0" * 64}, {"version": 99}, {"approved_by": ""}):
        assert C.check(head, head, files, approved={book: {**good[book], **bad}})
    # reversal book: universe must match its record
    h5 = json.loads(json.dumps(head))
    h5["books"][P.ETF].update(version=2, universe=["SPY", "QQQ"])
    assert any("universe" in e for e in C.check(h5, head, ["CHANGELOG.md"]))
    # new book on a branch without a base file
    assert C.check(head, None, ["CHANGELOG.md"]) == []
    # a base config from before the gate (no version keys) counts as version 0
    old = json.loads(json.dumps(head))
    for blk in old["books"].values():
        blk.pop("version", None)
        blk["top_n"] = blk.get("top_n", 0) + 1                      # every block differs
    assert C.check(head, old, ["CHANGELOG.md"]) == []
    unbumped = json.loads(json.dumps(head))
    unbumped["books"]["mom_rot_sp500"]["version"] = 0
    assert any("version is still 0" in e for e in C.check(unbumped, old, ["CHANGELOG.md"]))


# ---------------------------------------- local replay of the holdout (skipped in CI)
STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
needs_store = pytest.mark.skipif(not (STORE / "daily").exists(),
                                 reason="local data store not available")


def replay_returns(book, start="2021-01-01"):
    from quantdesk import store, universes

    bc = CFG["books"][book]
    spy = store.read_daily(["SPY"], fields=("close",))["close"]["SPY"].dropna()
    idx = spy.index[spy.index >= pd.Timestamp(start)]
    full_idx = spy.index
    if bc["type"] == "ndx_momentum" or bc["universe"]["kind"] == "sp500":
        name = "ndx100" if bc["type"] == "ndx_momentum" else "sp500"
        member = universes.membership(name, full_idx)
        cols = list(member.columns)
    else:
        cols = list(bc["universe"]["symbols"])
        member = pd.DataFrame(True, index=full_idx, columns=cols)
    close = store.read_daily(cols, fields=("close",))["close"].reindex(full_idx)
    rates = store.read_rates()
    rets = close.pct_change(fill_method=None)
    ends = set(mr.rebalance_dates(idx, "monthly"))
    held, out = {}, {}
    for d in idx:
        i = close.index.get_loc(d)
        r = {s: float(rets.iloc[i][s]) for s in held if np.isfinite(rets.iloc[i][s])}
        target = None
        if d in ends:
            mem = [c for c in cols if bool(member.at[d, c]) and pd.notna(close.at[d, c])] \
                if bc["type"] == "ndx_momentum" or bc["universe"]["kind"] == "sp500" else cols
            hist = close.iloc[max(0, i - 420):i + 1]
            target = P.rule_target(CFG, book, hist, mem, held, rates)
        st = P.model_step(held, r, target, float(bc["cost_bps"]))
        held = st["new"]
        out[d] = st["ret"]
    return pd.Series(out)


@needs_store
@pytest.mark.parametrize("book", ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors",
                                  "dual_momentum_etf"])
def test_local_replay_of_the_holdout_matches_the_record(book):
    """The paper decision function, run month by month over the 2022+ holdout on the local store
    and earned with the paper model book's own step, reproduces the record's holdout returns."""
    rec = pd.read_csv(SNAP / book / "returns.csv", parse_dates=["date"]).set_index("date")
    ho = rec[rec["holdout"] == 1]["ret"]
    mine = replay_returns(book)
    j = ho.index.intersection(mine.index)
    diff = (mine.reindex(j) - ho.reindex(j)).abs()
    cum = ((1 + mine.reindex(j)).prod() - 1, (1 + ho.reindex(j)).prod() - 1)
    assert len(j) > 1200
    assert diff.max() < 1e-7, (book, diff.idxmax(), diff.max(), cum)
    assert cum[0] == pytest.approx(cum[1], abs=1e-6), (book, cum)
