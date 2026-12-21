"""Follow-up 14 Dec 2026 on the index-ETF reversal: fresh ETFs, optimisation, risk-sized book.

    python scripts/research_meanrev_ext.py fresh   # A1: unchanged rule on ETFs never used before
    python scripts/research_meanrev_ext.py opt     # A2: walk-forward over threshold, exit, regime
    python scripts/research_meanrev_ext.py book    # A3: one risk-sized book over many ETFs
    python scripts/research_meanrev_ext.py dax     # B: DAX opening range at futures costs
    python scripts/research_meanrev_ext.py all

Criteria, universes, grid and sizing are fixed in ``config/research/meanrev_ext.yaml`` (written
before any result was computed). Reuses the statistics of ``scripts/research_meanrev.py``.
Writes records (``quantdesk.report.write_record``) to
``history/snapshots/local-2026-12-14/{meanrev_etf_fresh,meanrev_etf_opt,meanrev_etf_book}/``.
Nothing is written to the data store.
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import research_meanrev as rm  # noqa: E402

from quantdesk import store as st  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.report import write_record  # noqa: E402
from quantdesk.strategies import meanrev_index as mi  # noqa: E402

log = logging.getLogger("research_meanrev_ext")
CFG = yaml.safe_load((ROOT / "config" / "research" / "meanrev_ext.yaml").read_text())
RUN = CFG["run"]
RUN_DATE = RUN.removeprefix("local-")
OUT = ROOT / "history" / "snapshots" / RUN
ORIG = ["SPY", "QQQ", "IWM", "DIA"]
ORIG_COSTS = CFG["optimisation"]["cost_bps_per_side"]
TD = rm.TD
LAG = 0  # execution lag (--lag): 1 = decided on the bar of t-1, filled at the close of t
sl, sharpe, cagr, max_dd = rm.sl, rm.sharpe, rm.cagr, rm.max_dd
PRIOR_TRIALS = 12
YESTERDAY = ROOT / "history" / "snapshots" / "local-2026-12" / "meanrev_index_etf"
BIASES = [
    "Signal and fill at the same close (IBS uses the close it trades at); the 15:50 check covers "
    "SPY and QQQ only.",
    "Yahoo adjusted daily OHLC; high/low of the less liquid ETFs are less reliable than SPY's.",
    "Flat cost per side, no market impact; costs are 2 bp per side for liquid ETFs and 4 bp "
    "where the median daily dollar volume 2008-2012 was below USD 100m (and IWM, as yesterday).",
    "ETF universe is the survivors list of config/data.yaml (ETFs that still trade).",
    "Fresh ETFs are untouched by the rule's design in the cross-section only: the rule was "
    "chosen on SPY/QQQ/IWM/DIA over 2008-2026, the same calendar period.",
    "ret is the net return without interest on idle cash; T-bill interest and the excess "
    "return over the T-bill are in meta.json.",
]


# ------------------------------------------------------------------------------ data
def fresh_universe() -> tuple[dict, list[str], pd.Series]:
    f = CFG["fresh_oos"]
    groups = f["groups"]
    uni = [t for g in groups.values() for t in g]
    four = set(f["cost_bps_per_side"]["four_bp"])
    c = pd.Series({t: (4.0 if t in four else float(f["cost_bps_per_side"]["default"]))
                   for t in uni})
    return groups, uni, c


def load(tickers: list[str]) -> dict:
    t = sorted(set(tickers) | set(ORIG))
    pan = st.read_daily([*t, "^VIX"], start="2000-01-01",
                        fields=("open", "high", "low", "close"))
    close = pan["close"][t].ffill(limit=5)
    return {"close": close, "high": pan["high"][t], "low": pan["low"][t],
            "vix": pan["close"]["^VIX"].reindex(close.index).ffill(limit=5),
            "rets": close.pct_change(fill_method=None), "rf": rm.rf_daily(close.index)}


def gates(d: dict) -> dict:
    ix = d["close"].index
    return {r: mi.regime_gate(r, ix, d["close"]["SPY"], d["vix"]) for r in mi.REGIMES}


def positions(d, cols, ibs_entry=0.2, exit_rule="next_close", gate=None) -> pd.DataFrame:
    c, h, lo = d["close"][cols], d["high"][cols], d["low"][cols]
    pos = mi.ibs_positions(c, h, lo, h.shift(1), ibs_entry, exit_rule, gate)
    return pos.shift(LAG).fillna(0.0) if LAG else pos


def slot_weights(pos: pd.DataFrame) -> pd.DataFrame:
    return mi.size(pos, {"universe": list(pos.columns), "max_gross": 1.0})


# ---------------------------------------------------------------------------- evaluation
def evaluate(w, rets, costs, rf, spy, spy_x, w0, w1) -> dict:
    """1x and 2x cost: series and statistics in the window (alpha vs SPY, cash at T-bill)."""
    out = {}
    for mult in (1, 2):
        b = rm.backtest(w, rets, costs * mult)
        net = b["net"]
        tot = net + (1 - b["exposure"]).clip(lower=0) * rf
        ex = tot - rf
        win = sl(ex, w0, w1)
        reg = {**rm.nw_alpha(win, sl(spy_x, w0, w1)), **rm.boot_alpha(win, sl(spy_x, w0, w1))}
        sub = {f"{a[:4]}-{c[:4]}": rm.nw_alpha(sl(ex, a, c), sl(spy_x, a, c))
               for a, c in [("2008-01-01", "2016-12-31"), ("2017-01-01", "2026-12-31")]}
        g_m, t_m = sl(b["gross"], w0, w1).mean(), sl(b["turnover"], w0, w1).mean()
        out[mult] = {
            "b": b, "net": net, "ex": ex, "tot": tot,
            "sharpe_no_cash": sharpe(sl(net, w0, w1)), "ci": rm.ci(sl(net, w0, w1)),
            "sharpe_excess_with_cash": sharpe(win), "ci_excess": rm.ci(win),
            "cagr_no_cash": cagr(sl(net, w0, w1)), "cagr_with_cash": cagr(sl(tot, w0, w1)),
            "max_dd_with_cash": max_dd(sl(tot, w0, w1)),
            "exposure": float(sl(b["exposure"], w0, w1).mean()),
            "turnover_per_year": float(t_m * TD),
            "alpha_vs_spy": reg, "alpha_subperiods": sub,
            "break_even_bps_per_side": float(g_m / t_m * 1e4) if t_m > 0 else None,
        }
    return out


def clean(res: dict) -> dict:
    return {k: ({kk: vv for kk, vv in v.items() if kk not in ("b", "net", "ex", "tot")}
                if isinstance(v, dict) and "net" in v else v) for k, v in res.items()}


def bh_baseline(ev1, ew, rf, spy_x, w0, w1) -> dict:
    g = ev1["exposure"]
    bh_tot = g * ew + (1 - g) * rf
    bh_ex = bh_tot - rf
    d = sl(ev1["ex"] - bh_ex, w0, w1)
    return {"exposure": g, "sharpe_excess": sharpe(sl(bh_ex, w0, w1)),
            "alpha": rm.nw_alpha(sl(bh_ex, w0, w1), sl(spy_x, w0, w1)),
            "strategy_minus_bh_ann": float(d.mean() * TD),
            "strategy_minus_bh_t_nw": rm.nw_mean_t(d),
            "beats": bool((sharpe(sl(ev1["ex"], w0, w1)) or -9)
                          > (sharpe(sl(bh_ex, w0, w1)) or 9))}


def random_baseline(w, rets, costs, ev1, w0, w1) -> dict:
    rnd = rm.random_entry(sl(w, w0, w1), sl(rets, w0, w1), costs)
    net = sl(ev1["net"], w0, w1)
    s_, m_ = sharpe(net), float(net.mean() * TD)
    return {"n": len(rnd["sharpe"]), "strategy_sharpe": s_, "strategy_mean_ann": m_,
            "p95_sharpe": float(np.quantile(rnd["sharpe"], 0.95)),
            "p95_mean_ann": float(np.quantile(rnd["mean"], 0.95)),
            "median_sharpe": float(np.median(rnd["sharpe"])),
            "pct_rank_sharpe": float((rnd["sharpe"] < s_).mean()),
            "pct_rank_mean": float((rnd["mean"] < m_).mean()),
            "beats": bool(s_ > np.quantile(rnd["sharpe"], 0.95)
                          and m_ > np.quantile(rnd["mean"], 0.95))}


def trade_table(w, rets, costs, setup, reason, w0=None, w1=None) -> pd.DataFrame:
    rows = []
    for r in mi.trade_list(w, rets):
        if r["open"] or (w0 and r["entry"] < pd.Timestamp(w0)):
            continue
        if w1 and r["entry"] > pd.Timestamp(w1):
            continue
        rows.append({"symbol": r["ticker"], "side": "long", "entry_date": r["entry"],
                     "exit_date": r["exit"], "days": r["days"],
                     "ret": r["ret"] - 2 * costs[r["ticker"]] / 1e4, "r_multiple": np.nan,
                     "exit_reason": reason if not callable(reason) else reason(r["entry"]),
                     "setup": setup if not callable(setup) else setup(r["entry"])})
    return pd.DataFrame(rows, columns=["symbol", "side", "entry_date", "exit_date", "days", "ret",
                                       "r_multiple", "exit_reason", "setup"])


def yesterday_trial_var() -> float:
    t = pd.read_csv(YESTERDAY / "trials.csv")
    return float(t.loc[t["cost_mult"] == 1, "sharpe_excess_2008_2026"].var(ddof=0))


def cost_sweep(w, rets, rf, w0, w1, levels=(0, 2, 4, 8, 13)) -> list[dict]:
    out = []
    for lv in levels:
        b = rm.backtest(w, rets, pd.Series(float(lv), index=w.columns))
        net = sl(b["net"], w0, w1)
        out.append({"bps_per_side": float(lv), "sharpe": sharpe(net), "cagr": cagr(net),
                    "note": "uniform cost on every ETF"})
    return out


def returns_frame(ev, w, rets, w0, w1, oos=0, holdout_from=None, ew=None,
                  gross=True) -> pd.DataFrame:
    b = ev[1]["b"]
    idx = sl(ev[1]["net"], w0, w1).index
    df = pd.DataFrame({"ret": ev[1]["net"].loc[idx], "oos": oos, "holdout": 0,
                       "exposure": b["exposure"].loc[idx],
                       "ret_2x": ev[2]["net"].loc[idx]})
    if gross:
        df["ret_gross"] = b["gross"].loc[idx]
    df["n_pos"] = (w.shift(1).fillna(0.0) != 0).sum(axis=1).loc[idx]
    if holdout_from is not None:
        df["holdout"] = (df.index >= pd.Timestamp(holdout_from)).astype(int)
    if ew is not None:
        df["bench_ew"] = ew.loc[idx].fillna(0.0)
    df["oos"] = df["oos"].astype(int)
    return df


def alpha_fields(ev) -> dict:
    a = ev[1]["alpha_vs_spy"]
    return {"alpha_vs_spy_ann": a.get("alpha_ann"), "alpha_t": a.get("alpha_t_nw"),
            "alpha_lo": a.get("alpha_lo"), "alpha_hi": a.get("alpha_hi"),
            "beta_vs_spy": a.get("beta"),
            "alpha_t_double_cost": ev[2]["alpha_vs_spy"].get("alpha_t_nw")}


# ============================================================================= A1 fresh ETFs
def run_fresh() -> dict:
    t0 = time.time()
    f = CFG["fresh_oos"]
    groups, uni, costs = fresh_universe()
    thr = f["ibs_entry"]
    w0, w1 = f["window"]
    d = load(uni)
    rets, rf = d["rets"][uni], d["rf"]
    spy = d["rets"]["SPY"]
    spy_x = spy - rf
    pos = positions(d, uni, thr)
    w = slot_weights(pos)
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    ev = evaluate(w, rets, costs, rf, spy, spy_x, w0, w1)
    log.info("fresh evaluated (%.0fs)", time.time() - t0)
    e1 = ev[1]
    bh = bh_baseline(e1, ew, rf, spy_x, w0, w1)
    rnd = random_baseline(w, rets, costs, e1, w0, w1)
    log.info("random entry done (%.0fs)", time.time() - t0)
    n_trials = PRIOR_TRIALS + 1
    tv = yesterday_trial_var()
    win_ex = sl(e1["ex"], w0, w1)
    dsr = va.deflated_sharpe(win_ex, n_trials=n_trials, trial_sharpe_var=tv)

    # trades, groups, per-ETF
    tt = trade_table(w, rets, costs, f"IBS<{thr:g}", "next_close", w0, w1)
    gmap = {t: g for g, ts in groups.items() for t in ts}
    tt["group"] = tt["symbol"].map(gmap)
    grp = {}
    for g, ts in groups.items():
        x = tt[tt["group"] == g]
        wg = slot_weights(positions(d, ts, thr))
        evg = evaluate(wg, rets[ts], costs[ts], rf, spy, spy_x, w0, w1)
        grp[g] = {"etfs": ts, "trades": int(len(x)), "mean_net_per_trade": float(x["ret"].mean()),
                  "win_rate": float((x["ret"] > 0).mean()), "avg_days": float(x["days"].mean()),
                  "book_sharpe_no_cash": evg[1]["sharpe_no_cash"],
                  "book_alpha_vs_spy_ann": evg[1]["alpha_vs_spy"].get("alpha_ann"),
                  "book_alpha_t": evg[1]["alpha_vs_spy"].get("alpha_t_nw"),
                  "positive": bool(x["ret"].mean() > 0)}
    etf = {}
    for t in uni:
        x = tt[tt["symbol"] == t]
        b1 = rm.backtest(pos[[t]], rets[[t]], costs[[t]])
        etf[t] = {"group": gmap[t], "cost_bps": float(costs[t]), "trades": int(len(x)),
                  "mean_net_per_trade": float(x["ret"].mean()) if len(x) else None,
                  "win_rate": float((x["ret"] > 0).mean()) if len(x) else None,
                  "standalone_sharpe_net": sharpe(sl(b1["net"], w0, w1)),
                  "exposure": float(sl(b1["exposure"], w0, w1).mean()),
                  "buy_hold_sharpe": sharpe(sl(rets[t], w0, w1))}
    n_pos_groups = sum(g["positive"] for g in grp.values())

    a = e1["alpha_vs_spy"]
    crit = {
        "alpha_t_gt_2": {"value": a.get("alpha_t_nw"), "pass": (a.get("alpha_t_nw") or 0) > 2},
        "alpha_boot_ci_above_0": {"value": [a.get("alpha_lo"), a.get("alpha_hi")],
                                  "pass": (a.get("alpha_lo") or -1) > 0},
        "deflated_sharpe_ge_0.95": {"value": dsr, "n_trials": n_trials,
                                    "pass": (dsr or 0) >= f["criteria"]["dsr_min"]},
        "alpha_positive_2008_2016_and_2017_2026": {
            "value": [v.get("alpha_ann") for v in e1["alpha_subperiods"].values()],
            "pass": all((v.get("alpha_ann") or -1) > 0 for v in e1["alpha_subperiods"].values())},
        "beats_random_entry_p95": {"value": [rnd["pct_rank_sharpe"], rnd["pct_rank_mean"]],
                                   "pass": rnd["beats"]},
        "alpha_t_gt_2_at_double_cost": {"value": ev[2]["alpha_vs_spy"].get("alpha_t_nw"),
                                        "pass": (ev[2]["alpha_vs_spy"].get("alpha_t_nw") or 0) > 2},
        "beats_exposure_matched_buy_and_hold": {"value": [sharpe(win_ex), bh["sharpe_excess"]],
                                                "pass": bh["beats"]},
        "mean_net_per_trade_positive_in_2_of_3_groups": {
            "value": {g: v["mean_net_per_trade"] for g, v in grp.items()},
            "pass": n_pos_groups >= 2},
    }
    passed = all(c["pass"] for c in crit.values())
    log.info("fresh criteria: %s", {k: c["pass"] for k, c in crit.items()})

    pts = e1["sharpe_no_cash"]
    verdict = ("pass" if passed else
               "inconclusive" if (a.get("alpha_ann") or 0) > 0 and (a.get("alpha_t_nw") or 0) >= 1.0
               else "no_edge")
    text = (f"The unchanged rule on {len(uni)} ETFs it was never fitted to "
            f"{'meets' if passed else 'does not meet'} every test fixed in advance: "
            f"{sum(c['pass'] for c in crit.values())} of {len(crit)} pass; alpha vs SPY "
            f"{a.get('alpha_ann', 0):+.1%} a year (t {a.get('alpha_t_nw', 0):.2f}), "
            f"{n_pos_groups} of 3 groups have a positive mean return per trade.")
    summary = {
        "id": "meanrev_etf_fresh", "name": "Index ETF reversal, unchanged rule on new ETFs",
        "family": "mean_reversion", "parent": "meanrev_index_etf", "stage": "research",
        "verdict": verdict, "verdict_text": text, "metric": "sharpe", "benchmark": "SPY",
        "universe": f"{len(uni)} ETFs not used before: SPDR sectors, country/region ETFs, "
                    "bond and commodity ETFs; equal capital slot per ETF",
        "point": pts, "lo": e1["ci"]["lo"], "hi": e1["ci"]["hi"],
        "double_cost": ev[2]["sharpe_no_cash"], "deflated_sharpe": dsr, "n_trials": n_trials,
        "period": [str(sl(e1["net"], w0, w1).index[0].date()),
                   str(sl(e1["net"], w0, w1).index[-1].date())],
        "run_date": RUN_DATE, **alpha_fields(ev),
        "criteria_passed": {k: c["pass"] for k, c in crit.items()},
        "source": "Local store, Yahoo daily bars",
        "caveats": [
            "Rule fixed before the run (A1: IBS < 0.2, sell at the next close); the 15:50 check "
            "is not possible without 1-minute bars",
            "Out of sample across ETFs only: same calendar period (2008-2026) as the rule's own "
            "development",
            "Costs 2 bp per side, 4 bp for the five least liquid ETFs"],
    }
    meta = {
        "source": "local store: Yahoo daily OHLC (adjusted), ^VIX unused here, FRED DTB3",
        "dates": [str(d["close"].index[0].date()), str(d["close"].index[-1].date())],
        "evaluation_window": [w0, w1], "universe": groups,
        "costs_bps_per_side": costs.to_dict(), "cost_levels": [1, 2],
        "cash": "ret has no interest on idle cash; T-bill-inclusive and excess returns are in "
                "results below",
        "sizing": "equal capital slot 1/N per ETF, gross <= 1",
        "preregistration": {"file": "config/research/meanrev_ext.yaml",
                            "at": CFG["preregistered_at"], "criteria": f["criteria"]},
        "criteria_outcome": crit, "outcome": "PASS" if passed else "FAIL",
        "results": {"1x": clean(ev)[1], "2x": clean(ev)[2], "exposure_matched_bh": bh,
                    "random_entry": rnd, "groups": grp, "per_etf": etf,
                    "trial_variance_used": tv},
        "run_at": datetime.now(UTC).isoformat(),
        "command": "python scripts/research_meanrev_ext.py fresh",
        "known_biases": BIASES,
    }
    ret = returns_frame(ev, w, rets, w0, w1, oos=1, ew=ew)
    write_record(OUT / "meanrev_etf_fresh", summary, ret, va.json_safe(meta),
                 trades=tt.drop(columns="group"),
                 costs=cost_sweep(w, rets, rf, w0, w1))
    log.info("fresh written (%.0fs); verdict %s", time.time() - t0, verdict)
    return {"crit": crit, "groups": grp}


# ============================================================================= A2 optimisation
def combos_of(grid: dict) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*grid.values())]


def combo_positions(d, cols, c, G) -> pd.DataFrame:
    return positions(d, cols, c["ibs_entry"], c["exit"], G[c["regime"]])


def late_frames(close_index: pd.DatetimeIndex) -> dict:
    """15:50 price, high, low up to 15:50 and the 15:59 bar's close for SPY and QQQ (as in
    research_meanrev.late_test), dividend-adjusted, reindexed to ``close_index`` (from 2015)."""
    raw = st.read_daily(["SPY", "QQQ"], start="2015-01-01", fields=("close", "close_raw"))
    dpx, dhi, dlo, fill = {}, {}, {}, {}
    for t in ("SPY", "QQQ"):
        b = st.read_intraday_1min(t, start="2016-01-01")
        day = b.index.normalize()
        last = b.index.to_series().groupby(day).transform("max")
        pre = b[b.index <= last - pd.Timedelta(minutes=10)]
        g = pre.groupby(pre.index.normalize())
        f = raw["close"][t] / raw["close_raw"][t]
        dpx[t] = g["close"].last() * f.reindex(g["close"].last().index)
        dhi[t] = g["high"].max() * f.reindex(g["high"].max().index)
        dlo[t] = g["low"].min() * f.reindex(g["low"].min().index)
        fl = b.groupby(day)["close"].last()
        fill[t] = fl * f.reindex(fl.index)
    return {k: pd.DataFrame(v).reindex(close_index)
            for k, v in (("px", dpx), ("hi", dhi), ("lo", dlo), ("fill", fill))}


def late_check(d, variants: dict, G) -> dict:
    """SPY + QQQ from 2016: decision at 15:50, fill at the 15:59 bar's close, per variant."""
    cols = ["SPY", "QQQ"]
    idx = d["close"].loc["2015-01-01":].index
    D = late_frames(idx)
    costs = pd.Series({c: ORIG_COSTS[c] for c in cols}, dtype=float)
    cr = d["close"][cols].reindex(idx).pct_change(fill_method=None)
    fr = D["fill"].pct_change(fill_method=None)
    spy_close = d["close"]["SPY"]
    s = slice(pd.Timestamp("2016-01-04"), None)
    ph = d["high"][cols].shift(1).reindex(idx)
    out = {}
    for name, c in variants.items():
        reg = c["regime"]
        if reg == "spy_above_200d":
            sm = (spy_close.shift(1).rolling(199).sum().reindex(idx) + D["px"]["SPY"]) / 200
            gl = D["px"]["SPY"] > sm
        elif reg == "vix_above_1y_median":
            gl = mi.regime_gate(reg, d["close"].index, vix=d["vix"].shift(1)).reindex(idx)
        else:
            gl = pd.Series(True, index=idx)
        po = (combo_positions(d, cols, c, G).reindex(idx)) * 0.25
        valid = D["px"].notna() & D["hi"].notna() & D["lo"].notna()
        pl = mi.ibs_positions(D["px"], D["hi"], D["lo"], ph, c["ibs_entry"], c["exit"], gl,
                              valid) * 0.25
        ra = rm.backtest(po.loc[s], cr.loc[s], costs)["net"]
        rb = rm.backtest(po.loc[s], fr.loc[s], costs)["net"]
        rc = rm.backtest(pl.loc[s], fr.loc[s], costs)["net"]
        sa, sc = sharpe(ra), sharpe(rc)
        out[name] = {"params": c, "close_signal_close_fill": {"sharpe": sa, "ci": rm.ci(ra)},
                     "close_signal_1559_fill": {"sharpe": sharpe(rb)},
                     "signal_1550_fill_1559": {"sharpe": sc, "ci": rm.ci(rc)},
                     "position_agreement": float(((po.loc[s] > 0) == (pl.loc[s] > 0)).to_numpy()
                                                 .mean()),
                     "survival_ratio": (sc / sa) if sa and sa > 0 and sc is not None else None,
                     "passes": bool(sa is not None and sc is not None and sa > 0 and sc > 0
                                    and sc >= 0.7 * sa)}
    return out


def run_opt() -> dict:
    t0 = time.time()
    o = CFG["optimisation"]
    grid = o["grid"]
    combos = combos_of(grid)
    keys = [va.combo_key(c) for c in combos]
    dev0, dev1 = o["development"]
    ho0, ho1 = o["holdout"]
    wf_cfg = o["walk_forward"]
    d = load(ORIG)
    G = gates(d)
    rets, rf = d["rets"][ORIG], d["rf"]
    spy = d["rets"]["SPY"]
    spy_x = spy - rf
    costs = pd.Series(ORIG_COSTS, dtype=float)[ORIG]
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    start = "2008-01-01"

    W, NET, NET2, EXPO = {}, {}, {}, {}
    for c, k in zip(combos, keys, strict=True):
        w = slot_weights(combo_positions(d, ORIG, c, G))
        W[k] = w
        b1, b2 = rm.backtest(w, rets, costs), rm.backtest(w, rets, costs * 2)
        NET[k], NET2[k], EXPO[k] = b1["net"], b2["net"], b1["exposure"]
    M1 = pd.DataFrame(NET).loc[start:]
    X = pd.DataFrame(EXPO).loc[start:]
    log.info("grid simulated: %d variants (%.0fs)", len(combos), time.time() - t0)

    # sanity: the A1 corner equals yesterday's published rule
    a1 = {"ibs_entry": 0.2, "exit": "next_close", "regime": "none"}
    k_a1 = va.combo_key(a1)
    log.info("A1 reproduction: Sharpe 2008-2026 %.4f (yesterday 0.7802)",
             sharpe(sl(NET[k_a1], "2008-01-01", "2026-12-31")))

    wf = va.walk_forward(
        M1, combos, grid=grid, train_years=wf_cfg["train_years"], test_years=wf_cfg["test_years"],
        expanding=wf_cfg["expanding"], embargo_days=wf_cfg["embargo_days"],
        selection=wf_cfg["selection"], plateau_stat=wf_cfg["plateau_stat"],
        switch_cost_bps=wf_cfg["switch_cost_bps"], gross=X)
    fo = wf.folds
    log.info("walk-forward: %d folds, %d distinct param sets", len(fo),
             wf.summary["n_distinct_params"])

    # stitched weights of the walk-forward path (a real book: boundary turnover pays costs)
    parts = [W[va.combo_key(f["params"])].loc[f["test_start"]:f["test_end"]]
             for _, f in fo.iterrows()]
    Wp = pd.concat(parts)
    p0, p1 = str(Wp.index[0].date()), str(Wp.index[-1].date())
    evp = evaluate(Wp, rets.reindex(Wp.index), costs, rf.reindex(Wp.index), spy.reindex(Wp.index),
                   spy_x.reindex(Wp.index), p0, p1)
    ev_a1 = evaluate(W[k_a1].loc[p0:p1], rets.loc[p0:p1], costs, rf.loc[p0:p1], spy.loc[p0:p1],
                     spy_x.loc[p0:p1], p0, p1)
    e1 = evp[1]
    bh = bh_baseline(e1, ew.loc[p0:p1], rf.loc[p0:p1], spy_x.loc[p0:p1], p0, p1)
    # headline = days with oos == 1 and holdout == 0 (docs/RESULTS.md): the walk-forward
    # development path up to dev1; the holdout days are reported separately
    evd = evaluate(Wp[:dev1], rets.reindex(Wp[:dev1].index), costs, rf.reindex(Wp[:dev1].index),
                   spy.reindex(Wp[:dev1].index), spy_x.reindex(Wp[:dev1].index), p0, dev1)
    dsr_trials = [sharpe(sl(M1[k], p0, dev1)) for k in keys]
    dsr = va.deflated_sharpe(sl(evd[1]["ex"], p0, dev1), dsr_trials,
                             n_trials=len(combos) + PRIOR_TRIALS)
    # windows
    dev_end = pd.Timestamp(dev1)
    ho_start = pd.Timestamp(ho0)
    wf_dev = e1["net"].loc[p0:dev_end]
    wf_ho = e1["net"].loc[ho_start:]
    a1_dev, a1_ho = ev_a1[1]["net"].loc[p0:dev_end], ev_a1[1]["net"].loc[ho_start:]

    # in-sample optimum and plateau choice on the development period
    dev_sh = np.array([sharpe(sl(M1[k], dev0, dev1)) for k in keys])
    ho_sh = np.array([sharpe(sl(M1[k], ho0, ho1)) for k in keys])
    i_plateau, _ = va.select(dev_sh, combos, "plateau", grid)
    i_best = int(np.nanargmax(dev_sh))
    i_a1 = keys.index(k_a1)
    fixed = {"A1": i_a1, "plateau_choice": i_plateau, "in_sample_best": i_best}
    fixed_res = {}
    for nm, i in fixed.items():
        k = keys[i]
        fixed_res[nm] = {"params": combos[i], "dev_sharpe": float(dev_sh[i]),
                         "holdout_sharpe": float(ho_sh[i]),
                         "holdout_ci": rm.ci(sl(M1[k], ho0, ho1)),
                         "holdout_sharpe_2x": sharpe(sl(pd.Series(NET2[k]), ho0, ho1)),
                         "full_sharpe_2008_2026": sharpe(sl(NET[k], "2008-01-01", "2026-12-31"))}
    log.info("in-sample best %s dev %.3f holdout %.3f; plateau %s dev %.3f holdout %.3f",
             combos[i_best], dev_sh[i_best], ho_sh[i_best], combos[i_plateau],
             dev_sh[i_plateau], ho_sh[i_plateau])

    # sensitivity table
    rows = []
    for c, k, ds, hs in zip(combos, keys, dev_sh, ho_sh, strict=True):
        x = sl(NET[k], dev0, dev1)
        tr = [r for r in mi.trade_list(W[k], rets) if not r["open"]
              and pd.Timestamp(dev0) <= r["entry"] <= pd.Timestamp(dev1)]
        rows.append({"params": c, "is": float(ds), "oos": float(hs), "cagr": cagr(x),
                     "max_dd": max_dd(x), "trades": len(tr)})
    sens = {"metric": "sharpe", "period": [dev0, dev1], "axes": grid, "rows": rows,
            "chosen": combos[i_plateau], "n_trials_total": len(combos) + PRIOR_TRIALS,
            "in_sample_best": combos[i_best],
            "note": "is = net Sharpe (no cash) 2008-2021 of that variant fixed; oos = the same "
                    "variant's net Sharpe in the holdout 2022-2026, for information only: the "
                    "walk-forward and the plateau choice never used it"}
    folds = [{"train": [str(f["train_start"].date()), str(f["train_end"].date())],
              "test": [str(f["test_start"].date()), str(f["test_end"].date())],
              "params": f["params"], "train_metric": f["train_sharpe"],
              "test_metric": f["test_sharpe"], "holdout": bool(f["test_start"] >= ho_start)}
             for _, f in fo.iterrows()]
    fp = {va.combo_key(f["params"]): f["params"] for _, f in fo.iterrows()}
    fo_dev = fo[fo["test_end"] <= dev_end]
    gap = {
        "mean_train_sharpe_per_fold": float(fo["train_sharpe"].mean()),
        "mean_test_sharpe_per_fold": float(fo["test_sharpe"].mean()),
        "in_sample_optimum_dev": float(dev_sh[i_best]),
        "in_sample_optimum_holdout": float(ho_sh[i_best]),
        "plateau_choice_dev": float(dev_sh[i_plateau]),
        "plateau_choice_holdout": float(ho_sh[i_plateau]),
        "a1_dev": float(dev_sh[i_a1]), "a1_holdout": float(ho_sh[i_a1]),
        "best_in_hindsight_oos_window": float(np.nanmax(dsr_trials)),
        "wf_oos_window": sharpe(sl(e1["net"], p0, p1)),
        "a1_oos_window": sharpe(sl(ev_a1[1]["net"], p0, p1)),
        "mean_dev_sharpe_all_60": float(np.nanmean(dev_sh)),
        "mean_holdout_sharpe_all_60": float(np.nanmean(ho_sh)),
        "n_distinct_params_in_walk_forward": len(fp),
        "n_folds": len(fo), "n_folds_dev": len(fo_dev),
    }

    # 15:50 check on the final variants
    late = late_check(d, {"A1": combos[i_a1], "plateau_choice": combos[i_plateau],
                          "in_sample_best": combos[i_best]}, G)
    log.info("15:50 check: %s", {k: (v["survival_ratio"], v["passes"]) for k, v in late.items()})

    # records
    a = evd[1]["alpha_vs_spy"]
    lo_ok = (a.get("alpha_lo") or -1) > 0
    dc_ok = (evd[2]["alpha_vs_spy"].get("alpha_t_nw") or 0) > 2
    dsr_ok = (dsr or 0) >= 0.95
    verdict = ("pass" if lo_ok and dc_ok and dsr_ok else
               "inconclusive" if (a.get("alpha_ann") or 0) > 0 and (a.get("alpha_t_nw") or 0) >= 1.0
               else "no_edge")
    ci_p = rm.ci(sl(evd[1]["net"], p0, dev1))
    ho_ci = rm.ci(wf_ho)
    ho_a = rm.nw_alpha(sl(e1["ex"], ho0, ho1), sl(spy_x, ho0, ho1))
    text = (f"Walk-forward selection over threshold, exit and regime filter gives a net Sharpe of "
            f"{ci_p['sharpe']:.2f} out of sample ({p0[:4]}-{dev1[:4]}) against "
            f"{sharpe(a1_dev):.2f} for the unchanged rule over the same days; alpha vs SPY "
            f"{a.get('alpha_ann', 0):+.1%} a year (t {a.get('alpha_t_nw', 0):.2f}). The "
            f"in-sample optimum reached {dev_sh[i_best]:.2f} in 2008-2021 and "
            f"{ho_sh[i_best]:.2f} after; the walk-forward path in the holdout 2022-2026 "
            f"gives {sharpe(wf_ho):.2f}.")
    summary = {
        "id": "meanrev_etf_opt", "name": "Index ETF reversal, walk-forward optimised",
        "family": "mean_reversion", "parent": "meanrev_index_etf", "stage": "research",
        "verdict": verdict, "verdict_text": text, "metric": "sharpe", "benchmark": "SPY",
        "universe": "SPY, QQQ, IWM, DIA, equal slot 1/4", "point": ci_p["sharpe"],
        "lo": ci_p["lo"], "hi": ci_p["hi"], "double_cost": evd[2]["sharpe_no_cash"],
        "deflated_sharpe": dsr, "n_trials": len(combos) + PRIOR_TRIALS, "period": [p0, dev1],
        "run_date": RUN_DATE, **alpha_fields(evd),
        "holdout": {"period": [ho0, str(wf_ho.index[-1].date())],
                    "point": sharpe(wf_ho), "lo": rm.ci(wf_ho)["lo"], "hi": ho_ci["hi"],
                    "read_count": 1, "fixed_plateau_choice_sharpe": float(ho_sh[i_plateau]),
                    "alpha_ann": ho_a.get("alpha_ann"), "alpha_t": ho_a.get("alpha_t_nw")},
        "overfit_gap": gap, "source": "Local store, Yahoo daily bars; 1-minute SPY/QQQ for 15:50",
        "caveats": [
            "60 variants plus yesterday's 12 counted as trials",
            "Walk-forward folds are 1 year, expanding from a 3-year start: the first test year "
            "is 2011",
            "Switching between variants costs 4 bp per unit of gross exchanged",
            "Costs 2 bp per side (IWM 4 bp)"],
    }
    meta = {
        "source": "local store: Yahoo daily OHLC (adjusted), ^VIX, FRED DTB3; Alpaca SIP "
                  "1-minute SPY/QQQ from 2016 for the 15:50 check",
        "dates": [str(d["close"].index[0].date()), str(d["close"].index[-1].date())],
        "evaluation_window": [p0, p1], "development": [dev0, dev1], "holdout": [ho0, ho1],
        "universe": ORIG, "costs_bps_per_side": costs.to_dict(), "cost_levels": [1, 2],
        "cash": "ret has no interest on idle cash; excess-over-T-bill results below",
        "grid": grid, "n_trials_counted": len(combos) + PRIOR_TRIALS,
        "walk_forward": wf.summary, "preregistration": {"file": "config/research/meanrev_ext.yaml",
                                                         "at": CFG["preregistered_at"]},
        "results": {"walk_forward_path_1x": clean(evp)[1], "walk_forward_path_2x": clean(evp)[2],
                    "a1_same_window_1x": clean(ev_a1)[1], "a1_same_window_2x": clean(ev_a1)[2],
                    "exposure_matched_bh": bh, "deflated_sharpe_trial_sharpes": dsr_trials,
                    "windows": {"wf_dev": {"sharpe": sharpe(wf_dev), "ci": rm.ci(wf_dev),
                                           "n_days": len(wf_dev)},
                                "wf_holdout": {"sharpe": sharpe(wf_ho), "ci": ho_ci,
                                               "n_days": len(wf_ho)},
                                "a1_dev": sharpe(a1_dev), "a1_holdout": sharpe(a1_ho)},
                    "fixed_variants": fixed_res, "overfit_gap": gap, "late_signal_1550": late},
        "run_at": datetime.now(UTC).isoformat(),
        "command": "python scripts/research_meanrev_ext.py opt", "known_biases": BIASES,
    }

    def lookup(col):
        def f(dt):
            r = fo[(fo["test_start"] <= dt) & (fo["test_end"] >= dt)]
            return col(r.iloc[0]["params"]) if len(r) else ""
        return f
    tt = trade_table(Wp, rets.reindex(Wp.index), costs,
                     lookup(lambda p: f"IBS<{p['ibs_entry']:g}, regime {p['regime']}"),
                     lookup(lambda p: p["exit"]))
    ret = returns_frame(evp, Wp, rets, p0, p1, oos=1, holdout_from=ho0, ew=ew)
    write_record(OUT / "meanrev_etf_opt", summary, ret, va.json_safe(meta), trades=tt,
                 sensitivity=va.json_safe(sens), folds=va.json_safe(folds),
                 costs=cost_sweep(Wp, rets.reindex(Wp.index), rf, p0, p1))
    log.info("opt written (%.0fs); verdict %s", time.time() - t0, verdict)
    return {"gap": gap, "late": late, "fixed": fixed_res}


# ============================================================================= A3 book
def run_book() -> dict:
    t0 = time.time()
    f = CFG["fresh_oos"]
    groups, _, fcosts = fresh_universe()
    fm = json.loads((OUT / "meanrev_etf_fresh" / "meta.json").read_text())
    gres = fm["results"]["groups"]
    added = [t for g, v in gres.items() if v["positive"] for t in groups[g]]
    uni = [*ORIG, *added]
    costs = pd.concat([pd.Series(ORIG_COSTS, dtype=float)[ORIG], fcosts[added]])
    w0, w1 = f["window"]
    d = load(uni)
    G = gates(d)
    rets, rf = d["rets"][uni], d["rf"]
    spy = d["rets"]["SPY"]
    spy_x = spy - rf
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    pos = positions(d, uni, f["ibs_entry"])
    w = mi.risk_weights(pos, rets)
    ev = evaluate(w, rets, costs, rf, spy, spy_x, w0, w1)
    e1 = ev[1]
    log.info("book evaluated: %d ETFs, exposure %.2f (%.0fs)", len(uni), e1["exposure"],
             time.time() - t0)
    bh = bh_baseline(e1, ew, rf, spy_x, w0, w1)
    rnd = random_baseline(w, rets, costs, e1, w0, w1)
    # same book, 4-ETF slot rule of yesterday for comparison (original four only)
    w4 = slot_weights(positions(d, ORIG, f["ibs_entry"]))
    ev4 = evaluate(w4, d["rets"][ORIG], costs[ORIG], rf, spy, spy_x, w0, w1)
    # secondary: the A2 final variant on the same book
    sens = json.loads((OUT / "meanrev_etf_opt" / "sensitivity.json").read_text())
    ch = sens["chosen"]
    pos2 = positions(d, uni, ch["ibs_entry"], ch["exit"], G[ch["regime"]])
    w2 = mi.risk_weights(pos2, rets)
    ev_s = evaluate(w2, rets, costs, rf, spy, spy_x, w0, w1)
    n_trials = PRIOR_TRIALS + 1 + 2
    tv = yesterday_trial_var()
    dsr = va.deflated_sharpe(sl(e1["ex"], w0, w1), n_trials=n_trials, trial_sharpe_var=tv)
    a = e1["alpha_vs_spy"]
    verdict = ("pass" if (a.get("alpha_lo") or -1) > 0
               and (ev[2]["alpha_vs_spy"].get("alpha_t_nw") or 0) > 2 and (dsr or 0) >= 0.95
               else "inconclusive" if (a.get("alpha_ann") or 0) > 0
               and (a.get("alpha_t_nw") or 0) >= 1.0 else "no_edge")
    by_year = {str(y): {"net_return": float((1 + x).prod() - 1)}
               for y, x in sl(e1["net"], w0, w1).groupby(sl(e1["net"], w0, w1).index.year)}
    tt = trade_table(w, rets, costs, f"IBS<{f['ibs_entry']:g}", "next_close", w0, w1)
    gross = sl(w.abs().sum(axis=1), w0, w1)
    text = (f"One risk-sized book over {len(uni)} ETFs ({len(added)} added from the groups with a "
            f"positive mean return per trade): net Sharpe {e1['sharpe_no_cash']:.2f}, alpha vs SPY "
            f"{a.get('alpha_ann', 0):+.1%} a year (t {a.get('alpha_t_nw', 0):.2f}), "
            f"{ev[2]['alpha_vs_spy'].get('alpha_t_nw', 0):.2f} at double cost.")
    summary = {
        "id": "meanrev_etf_book", "name": "Index ETF reversal, one risk-sized book",
        "family": "mean_reversion", "parent": "meanrev_index_etf", "stage": "research",
        "verdict": verdict, "verdict_text": text, "metric": "sharpe", "benchmark": "SPY",
        "universe": f"{len(uni)} ETFs: SPY, QQQ, IWM, DIA plus {', '.join(added)}",
        "point": e1["sharpe_no_cash"], "lo": e1["ci"]["lo"], "hi": e1["ci"]["hi"],
        "double_cost": ev[2]["sharpe_no_cash"], "deflated_sharpe": dsr, "n_trials": n_trials,
        "period": [str(sl(e1["net"], w0, w1).index[0].date()),
                   str(sl(e1["net"], w0, w1).index[-1].date())],
        "run_date": RUN_DATE, **alpha_fields(ev),
        "caveats": [
            "No clean out-of-sample: the groups were chosen with 2008-2026 results of the same "
            "ETFs; the original four ETFs are the rule's development sample",
            "Equal risk per signal: 0.25% of NAV daily volatility each, 60-day volatility, "
            "weight cap 0.5, gross at most 1",
            "Costs 2 bp per side (4 bp for less liquid ETFs and IWM)"],
    }
    meta = {
        "source": "local store: Yahoo daily OHLC (adjusted), FRED DTB3",
        "dates": [str(d["close"].index[0].date()), str(d["close"].index[-1].date())],
        "evaluation_window": [w0, w1], "universe": uni, "added_from_groups": added,
        "costs_bps_per_side": costs.to_dict(), "cost_levels": [1, 2],
        "cash": "ret has no interest on idle cash; T-bill-inclusive and excess results below",
        "sizing": CFG["book"]["sizing"], "oos_note": "oos = 0 on every day (see caveats)",
        "preregistration": {"file": "config/research/meanrev_ext.yaml",
                            "at": CFG["preregistered_at"]},
        "results": {"1x": clean(ev)[1], "2x": clean(ev)[2], "exposure_matched_bh": bh,
                    "random_entry": rnd, "mean_gross": float(gross.mean()),
                    "share_of_days_gross_at_cap": float((gross > 0.999).mean()),
                    "max_gross": float(gross.max()),
                    "original_four_slot_rule_1x": clean(ev4)[1],
                    "secondary_a2_variant": {"params": ch, "1x": clean(ev_s)[1],
                                             "2x": clean(ev_s)[2]},
                    "net_return_by_year": by_year},
        "run_at": datetime.now(UTC).isoformat(),
        "command": "python scripts/research_meanrev_ext.py book", "known_biases": BIASES,
    }
    ret = returns_frame(ev, w, rets, w0, w1, oos=0, ew=ew)
    write_record(OUT / "meanrev_etf_book", summary, ret, va.json_safe(meta), trades=tt,
                 costs=cost_sweep(w, rets, rf, w0, w1))
    log.info("book written (%.0fs); verdict %s", time.time() - t0, verdict)
    return {"added": added}


# ============================================================================= B: DAX futures
DAX_SCENARIOS = ("cfd", "futures", "futures_slip")
DAX_FROZEN = {"or_minutes": 60, "entry": "either", "stop_atr": 0.5, "exit": "trail"}
# Sources checked 14 Dec 2026 (search results pointing at the exchange's own pages): Eurex
# contract specifications and DAX factsheet: FDXM contract value EUR 5 per index point, minimum
# price change 1 point = EUR 5, trading 01:00-22:00 CET (eurex.com/ex-en/markets/idx/dax/
# Mini-DAX-Futures-34666; eurex.com/resource/blob/2826120/.../factsheet-dax-derivatives.pdf);
# Eurex Clearing price list from 1 Jan 2026 (circular 094/25): Mini-DAX order-book fee about EUR
# 0.24-0.30 per contract and side for A accounts, 0.18-0.20 for P/M accounts (the search result
# could not be read unambiguously). The broker's own fee was NOT verified from a broker page.
DAX_COST_SOURCES = [
    "https://www.eurex.com/ex-en/markets/idx/dax/Mini-DAX-Futures-34666",
    "https://www.eurex.com/resource/blob/2826120/1a6f5ea8d1f4c585c8e4c7551e1afbc3/data/"
    "factsheet-dax-derivatives.pdf",
    "https://www.eurexchange.com/resource/blob/4800556/d5e8d771a75421dc4d21c631ff6750f3/data/"
    "ec_094_25_Attach1.pdf",
]


def _dax_scenario(orb, sc, st_cfg, s) -> dict:
    loc = st_cfg["research"]["local"]
    grid, hold = loc["grid"], pd.Timestamp(loc["holdout_start"])
    base = orb.apply_cost_scenario(dict(st_cfg["params"]), sc)
    inst = orb.Instrument("^GDAXI", "EU", base, None)
    combos = orb._grid(grid)
    keys = [va.combo_key(c) for c in combos]
    logs = inst.grid_logs(combos)
    out = {"costs": base["costs"], "inst": inst, "logs": logs, "combos": combos, "grid": grid,
           "hold": hold}

    def mats(m):
        return pd.DataFrame({k: orb.returns_from_log(logs[k], "unit", m) for k in keys})
    out["mats"] = mats
    wf = orb.run_wf(mats(1.0), combos, grid, s)
    out["wf"] = wf
    fk = va.combo_key(DAX_FROZEN)
    out["frozen_log"] = logs[fk]
    out["frozen"] = {}
    for nm, m in (("base", 1.0), ("double", 2.0)):
        r = orb.returns_from_log(logs[fk], "unit", m)
        out["frozen"][nm] = {
            "dev": orb.series_stats(r.loc[:hold - pd.Timedelta(days=1)], True, s),
            "holdout": orb.series_stats(r.loc[hold:], True, s),
            "trades_dev": orb.trade_block(logs[fk].loc[:hold - pd.Timedelta(days=1)], m)}
    return out


def run_dax() -> dict:
    import orb_research as orb  # noqa: PLC0415
    t0 = time.time()
    s = orb.wf_settings()
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    st_cfg = next(x for x in cfg["strategies"] if x["id"] == "open_eu_orb")
    sc_res = {sc: _dax_scenario(orb, sc, st_cfg, s) for sc in DAX_SCENARIOS}
    log.info("DAX scenarios simulated (%.0fs)", time.time() - t0)
    R = sc_res["futures"]
    hold = R["hold"]
    wf, logs = R["wf"], R["logs"]
    dev = slice(None, hold - pd.Timedelta(days=1))
    path = wf.returns
    # same path at double cost, and gross
    p2, pg, parts = [], [], []
    for _, f in wf.folds.iterrows():
        k = va.combo_key(f["params"])
        lg = logs[k].loc[f["test_start"]:f["test_end"]]
        p2.append(orb.returns_from_log(lg, "unit", 2.0))
        pg.append(lg["gross_unit"])
        parts.append(lg)
    p2, pg, ol = pd.concat(p2), pd.concat(pg), pd.concat(parts)
    traded = (ol["side"] != 0).astype(float)
    ret = pd.DataFrame({"ret": path, "oos": 1, "holdout": (path.index >= hold).astype(int),
                        "exposure": traded, "ret_2x": p2, "ret_gross": pg, "n_pos": traded})
    st_dev = orb.series_stats(path.loc[dev], True, s)
    st_ho = orb.series_stats(path.loc[hold:], True, s)
    st2_dev = orb.series_stats(p2.loc[dev], True, s)
    st2_ho = orb.series_stats(p2.loc[hold:], True, s)
    n_trials = 184 + len(R["combos"])
    dsr_null = va.deflated_sharpe(path.loc[dev], n_trials=n_trials,
                                  trial_sharpe_var=va.TRADING_DAYS / len(path.loc[dev]))
    # cost sweep: walk-forward and the fixed set at multiples of the futures base cost
    mults = [0.0, 0.5, 1.0, 2.0, 3.0, 4.0]
    rt = float(orb.trade_block(R["frozen_log"], 1.0)["avg_cost_price"])
    sweep = []
    for m in mults:
        w_m = orb.run_wf(R["mats"](m), R["combos"], R["grid"], s)
        fz = orb.returns_from_log(R["frozen_log"], "unit", m).loc[dev]
        sweep.append({"cost_mult": m, "points_round_trip": rt * m,
                      "sharpe": sharpe(w_m.returns.loc[dev]),
                      "fixed_yesterday_set_sharpe_dev": sharpe(fz),
                      "note": "walk-forward re-selects at each cost level; "
                              "base = futures scenario"})
    # trades of the walk-forward path
    t = ol[ol["side"] != 0]
    fp = wf.folds

    def setup_of(dt):
        r = fp[(fp["test_start"] <= dt) & (fp["test_end"] >= dt)]
        p = r.iloc[0]["params"] if len(r) else {}
        return (f"{p.get('or_minutes')}min {p.get('entry')} stop "
                f"{p.get('stop_atr')} {p.get('exit')}")
    trades = pd.DataFrame({
        "symbol": "FDXM-like", "side": np.where(t["side"] > 0, "long", "short"),
        "entry_date": t.index, "exit_date": t.index, "days": 0,
        "ret": (t["gross_unit"] - t["cost_unit"]).to_numpy(),
        "r_multiple": (t["r_gross"] - t["r_cost"]).to_numpy(),
        "exit_reason": t["reason"].to_numpy(),
        "setup": [setup_of(d_) for d_ in t.index]})
    folds = [{"train": [str(f["train_start"].date()), str(f["train_end"].date())],
              "test": [str(f["test_start"].date()), str(f["test_end"].date())],
              "params": f["params"], "train_metric": f["train_sharpe"],
              "test_metric": f["test_sharpe"], "holdout": bool(f["test_start"] >= hold)}
             for _, f in fp.iterrows()]
    sens = {"metric": "sharpe", "period": [str(path.index[0].date()), str(hold.date()
                                                                          - pd.Timedelta(days=1))],
            "axes": R["grid"], "rows": [], "chosen": DAX_FROZEN, "n_trials_total": n_trials,
            "note": "no new parameter search: the grid is yesterday's, re-simulated at futures "
                    "costs; the fixed set is yesterday's plateau choice at CFD costs "
                    "(or_minutes 60, either, 0.5 ATR stop, trailing exit)"}
    for c in R["combos"]:
        k = va.combo_key(c)
        sens["rows"].append({
            "params": c,
            "is": sharpe(orb.returns_from_log(logs[k], "unit", 1.0).loc[dev]),
            "oos": None})
    fz = {sc: {"costs": sc_res[sc]["costs"], "fixed": sc_res[sc]["frozen"],
               "wf_dev": orb.series_stats(sc_res[sc]["wf"].returns.loc[dev], True, s),
               "wf_holdout": orb.series_stats(sc_res[sc]["wf"].returns.loc[hold:], True, s),
               "wf_params_distinct": len({va.combo_key(p) for p in
                                          sc_res[sc]["wf"].folds["params"]}),
               "wf_trades": orb.trade_block(orb.oos_log(sc_res[sc]["wf"], sc_res[sc]["logs"]),
                                            1.0)}
          for sc in DAX_SCENARIOS}
    verdict = ("pass" if (st_dev["ci_lo"] > 0 and st2_dev["sharpe"] > 0 and dsr_null >= 0.95)
               else "inconclusive" if st_dev["sharpe"] > 0 else "no_edge")
    pt, lo_, hi_ = st_dev["sharpe"], st_dev["ci_lo"], st_dev["ci_hi"]
    text = (f"At futures costs (about 1.5 index points a round trip instead of 3) the walk-forward "
            f"Sharpe is {pt:.2f} (range {lo_:.2f} to {hi_:.2f}), {st2_dev['sharpe']:.2f} at "
            f"double cost; the range still includes zero and the deflated Sharpe is "
            f"{dsr_null:.2f}.")
    summary = {
        "id": "orb_dax_futures", "name": "DAX range breakout at futures costs",
        "family": "opening", "parent": "open_eu_orb", "stage": "research", "verdict": verdict,
        "verdict_text": text, "metric": "sharpe", "benchmark": None,
        "universe": "DAX index (Dukascopy CFD bid quote) traded at FDXM-like costs, one "
                    "unlevered position",
        "point": pt, "lo": lo_, "hi": hi_, "double_cost": st2_dev["sharpe"],
        "deflated_sharpe": dsr_null, "n_trials": n_trials,
        "period": [str(path.index[0].date()), str((hold - pd.Timedelta(days=1)).date())],
        "run_date": RUN_DATE, "source": "Local store, Dukascopy DAX CFD 1-minute bid quotes",
        "holdout": {"period": [str(hold.date()), str(path.index[-1].date())],
                    "point": st_ho["sharpe"], "lo": st_ho["ci_lo"], "hi": st_ho["ci_hi"],
                    "read_count": 2, "double_cost": st2_ho["sharpe"],
                    "fixed_yesterday_set": fz["futures"]["fixed"]["base"]["holdout"]["sharpe"]},
        "caveats": [
            "Prices are the broker CFD bid quote, not the future: basis, roll and the future's "
            "01:00-22:00 session are not modelled",
            "Costs are an assumption: 1 tick spread, 0.25 point commission; the broker fee was "
            "not verified",
            "The 2024-2026 holdout was read before (yesterday, at CFD costs): only the cost "
            "model changed, read count 2",
            "Same grid as yesterday re-simulated at futures costs, counted as 180 further trials"],
    }
    meta = {
        "source": "local store: Dukascopy Germany 40 CFD 1-minute bid quotes (^GDAXI)",
        "dates": [str(R["inst"].days[0].date()), str(R["inst"].days[-1].date())],
        "holdout_start": str(hold.date()), "instruments": {"^GDAXI": "DAX CFD bid quote"},
        "cost_model": {"units": "index points per side", "headline": "futures",
                       "scenarios": {sc: sc_res[sc]["costs"] for sc in DAX_SCENARIOS},
                       "levels": {"base": 1.0, "double": 2.0}, "sources": DAX_COST_SOURCES,
                       "fdxm": {"contract_value_eur_per_point": 5, "tick_points": 1,
                                "tick_value_eur": 5, "session_cet": "01:00-22:00"}},
        "results": fz, "walk_forward_settings": wf.summary["settings"],
        "ret_2x": "same walk-forward path (parameters chosen at base cost) at double cost",
        "n_trials_counted": n_trials, "yesterday_trials": 184,
        "deflated_sharpe_null_variance": dsr_null, "cost_sweep": sweep,
        "run_at": datetime.now(UTC).isoformat(),
        "command": "python scripts/research_meanrev_ext.py dax",
        "known_biases": [
            "The data is the Dukascopy CFD bid quote, not FDXM: the future trades at a basis to "
            "the index (financing less dividends, converging at the quarterly expiry), has its "
            "own session from 01:00 CET (the 09:00 Xetra opening range is not the future's "
            "opening) and its own liquidity; futures prices are not in the store",
            "Entries and stops are simulated on bid-only 1-minute bars; a short is filled on "
            "the bid like a long",
            "No market impact, partial fills or queue position; per-side cost is a flat "
            "number of points",
            "Skipped data-hole days are chosen with the whole day's data"],
    }
    write_record(OUT / "orb_dax_futures", summary, ret, va.json_safe(meta), trades=trades,
                 sensitivity=va.json_safe(sens), folds=va.json_safe(folds), costs=sweep)
    log.info("dax written (%.0fs); verdict %s", time.time() - t0, verdict)
    return fz


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("stage", choices=["fresh", "opt", "book", "dax", "all"])
    ap.add_argument("--lag", type=int, default=0,
                    help="execution lag (1 = IBS of the previous day's bar, filled at today's "
                    "close). Re-runs the walk-forward, so it needs --run (never overwrite a run)")
    ap.add_argument("--run", default=None, help="output run folder name under history/snapshots")
    args = ap.parse_args(argv)
    if args.lag:
        global LAG, OUT
        if not args.run:
            ap.error("--lag needs --run so that the existing records are not overwritten")
        LAG = args.lag
    if args.run:
        OUT = ROOT / "history" / "snapshots" / args.run
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    if args.stage in ("fresh", "all"):
        run_fresh()
    if args.stage in ("opt", "all"):
        run_opt()
    if args.stage in ("book", "all"):
        run_book()
    if args.stage in ("dax", "all"):
        run_dax()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
