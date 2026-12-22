"""Mean-reversion research on the local store: pre-registered rules, fixed pass/fail criteria.

    python scripts/research_meanrev.py index     # strategy A: next-day reversal in index ETFs
    python scripts/research_meanrev.py stocks    # strategy B: weekly residual reversal, S&P 500

No parameter search: the rules and the criteria are fixed in ``CRITERIA_*`` below and in
``config/strategies.yaml`` before any result was seen; "out of sample" means the pre-specified
rule run forward. Every variant computed is counted in the deflated Sharpe. Writes to
``history/snapshots/local-2026-12/<strategy_id>/``: ``validation.json`` (all statistics and
the pass/fail outcome per criterion), ``trials.csv`` (one row per variant and cost level),
``series.csv`` (daily net returns and gross exposure only), ``meta.json`` (source, dates,
universe, costs, store state, criteria, outcome, biases). Nothing is written to
``history/metrics.csv``, ``history/research/`` or the data store.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import store as st  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.strategies import meanrev_index as mi  # noqa: E402
from quantdesk.strategies import residual_reversal as rr  # noqa: E402

log = logging.getLogger("research_meanrev")
OUT = ROOT / "history" / "snapshots" / "local-2026-12"
TD = 252
SEED = 0
PERIODS = [("2000-2007", "2000-01-01", "2007-12-31"), ("2008-2009", "2008-01-01", "2009-12-31"),
           ("2010-2019", "2010-01-01", "2019-12-31"), ("2020-2026", "2020-01-01", "2026-12-31")]

# ----------------------------------------------------------------- pre-registered criteria
CRITERIA_A = {
    "window": ["2008-01-01", "2026-12-31"],
    "returns": "net of costs, idle cash at the T-bill rate, in excess of the T-bill rate; "
               "regressed on SPY's excess return",
    "alpha_t_min": 2.0,
    "alpha_boot_lo_gt": 0.0,
    "dsr_min": 0.95,
    "subperiod_alpha_positive": [["2008-01-01", "2016-12-31"], ["2017-01-01", "2026-12-31"]],
    "random_entry": "net Sharpe and net mean return above the 95th percentile of 1,000 random "
                    "schedules (same trades per ETF, same holding lengths, signs and sizes), "
                    "2008-2026",
    "late_signal": "15:50-signal Sharpe (SPY+QQQ, 2016-2026, fill at the 15:59 bar close) >= 70% "
                   "of the close-signal Sharpe on the same sample, and > 0",
    "double_cost": "alpha t > 2 at double cost (2008-2026)",
    "fail_if": "alpha disappears against the exposure-matched and random-entry baselines",
    "pass_rule": "A passes if at least one of the four variants meets every criterion; the "
                 "deflated Sharpe counts all trials",
    "fixed_on": "2026-12-13, before any result was computed",
}
CRITERIA_B = {
    "window": ["2012-01-01", "2026-12-31"],
    "returns": "net of 5 bp per side and 50 bp a year borrow on shorts, no cash yield "
               "(dollar-neutral book)",
    "sharpe_5bp_min": 0.5,
    "sharpe_10bp_gt": 0.0,
    "boot_lo_gt": 0.0,
    "dsr_min": 0.95,
    "sharpe_ex2020_min": 0.3,
    "b1_minus_b4": "paired block-bootstrap 95% interval of Sharpe(B1) - Sharpe(B4) above zero",
    "skip_ratio_min": 0.7,
    "pass_rule": "B passes if B1 meets every criterion (B2/B3 reported; B4 is the baseline)",
    "fixed_on": "2026-12-13, before any result was computed",
}


# ------------------------------------------------------------------------------ helpers
def _git(*args) -> str | None:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def load_cfg(sid: str) -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    return next(s for s in cfg["strategies"] if s["id"] == sid)


def rf_daily(index: pd.DatetimeIndex) -> pd.Series:
    r = st.read_rates()
    return (r.reindex(index.union(r.index)).ffill().reindex(index).fillna(0.0) / 100 / TD)


def sl(x, a, b):
    return x.loc[pd.Timestamp(a):pd.Timestamp(b)]


def sharpe(r) -> float | None:
    r = pd.Series(r).dropna()
    return va.annual_sharpe(r) if len(r) > 20 else None


def cagr(r) -> float | None:
    r = pd.Series(r).dropna()
    if len(r) < 20:
        return None
    tot = float((1 + r).prod())
    return tot ** (TD / len(r)) - 1 if tot > 0 else -1.0


def max_dd(r) -> float | None:
    r = pd.Series(r).dropna()
    if len(r) < 2:
        return None
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())


def nw_alpha(y: pd.Series, x: pd.Series) -> dict:
    """OLS y = a + b x with Newey-West (Bartlett) standard errors; alpha annualised."""
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 60:
        return {}
    Y, X = d.iloc[:, 0].to_numpy(), np.column_stack([np.ones(len(d)), d.iloc[:, 1].to_numpy()])
    T = len(Y)
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ Y
    e = Y - X @ b
    L = int(np.floor(4 * (T / 100) ** (2 / 9)))
    u = X * e[:, None]
    S = u.T @ u
    for lag in range(1, L + 1):
        w = 1 - lag / (L + 1)
        G = u[lag:].T @ u[:-lag]
        S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.diag(V))
    return {"alpha_ann": float(b[0] * TD), "alpha_t_nw": float(b[0] / se[0]), "beta": float(b[1]),
            "beta_t_nw": float(b[1] / se[1]), "nw_lags": L, "n_obs": T}


def nw_mean_t(y: pd.Series) -> float | None:
    """Newey-West t-statistic of a series' mean (Bartlett kernel, same lag rule)."""
    e = pd.Series(y).dropna().to_numpy()
    T = len(e)
    if T < 60:
        return None
    u = e - e.mean()
    L = int(np.floor(4 * (T / 100) ** (2 / 9)))
    s = u @ u + sum(2 * (1 - k / (L + 1)) * (u[k:] @ u[:-k]) for k in range(1, L + 1))
    return float(e.mean() / np.sqrt(s / T / T))


def boot_alpha(y: pd.Series, x: pd.Series, n_boot: int = 2000, seed: int = SEED) -> dict:
    """Stationary block bootstrap (joint resampling of y and x) 95% interval of the alpha."""
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 60:
        return {}
    Y, X = d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy()
    n = len(Y)
    blk = va.auto_block_length(Y)
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for s in range(0, n_boot, 250):
        c = min(250, n_boot - s)
        ix = va.stationary_bootstrap_indices(n, c, blk, rng)
        yb, xb = Y[ix], X[ix]
        xm, ym = xb.mean(1, keepdims=True), yb.mean(1, keepdims=True)
        b = ((xb - xm) * (yb - ym)).sum(1) / ((xb - xm) ** 2).sum(1)
        out[s:s + c] = (ym[:, 0] - b * xm[:, 0]) * TD
    return {"alpha_lo": float(np.quantile(out, 0.025)), "alpha_hi": float(np.quantile(out, 0.975)),
            "alpha_p_le_zero": float((out <= 0).mean()), "block_length": float(blk)}


def paired_sharpe_diff(a: pd.Series, b: pd.Series, n_boot: int = 2000, seed: int = SEED) -> dict:
    d = pd.concat([a, b], axis=1).dropna()
    A, B = d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy()
    n = len(A)
    blk = max(va.auto_block_length(A), va.auto_block_length(B))
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for s in range(0, n_boot, 250):
        c = min(250, n_boot - s)
        ix = va.stationary_bootstrap_indices(n, c, blk, rng)
        sa = A[ix].mean(1) / A[ix].std(1, ddof=1)
        sb = B[ix].mean(1) / B[ix].std(1, ddof=1)
        out[s:s + c] = (sa - sb) * np.sqrt(TD)
    return {"diff": float(va.annual_sharpe(A) - va.annual_sharpe(B)),
            "lo": float(np.quantile(out, 0.025)), "hi": float(np.quantile(out, 0.975)),
            "p_le_zero": float((out <= 0).mean()), "block_length": float(blk)}


def ci(r) -> dict:
    return va.sharpe_ci(pd.Series(r).dropna(), n_boot=2000, seed=SEED)


def backtest(w: pd.DataFrame, rets: pd.DataFrame, cost: pd.Series | float,
             borrow_bps_year: float = 0.0) -> dict:
    """Engine convention (weights at close t earn t+1) with a cost per unit turnover per asset
    and an optional borrow charge on short weights. Returns daily gross, cost, net, gross
    exposure held, long exposure held and turnover."""
    w = w.fillna(0.0)
    held = w.shift(1).fillna(0.0)
    r = rets.reindex_like(w).fillna(0.0)
    gross = (held * r).sum(axis=1)
    dw = w.diff().abs()
    dw.iloc[0] = w.iloc[0].abs()
    c = cost if isinstance(cost, pd.Series) else pd.Series(float(cost), index=w.columns)
    costs = (dw * c.reindex(w.columns).fillna(c.mean()) / 1e4).sum(axis=1)
    borrow = held.clip(upper=0).abs().sum(axis=1) * borrow_bps_year / 1e4 / TD
    net = gross - costs - borrow
    return {"gross": gross, "costs": costs, "borrow": borrow, "net": net,
            "exposure": held.abs().sum(axis=1), "long": held.clip(lower=0).sum(axis=1),
            "turnover": dw.sum(axis=1)}


def trade_summary(rows: list[dict], cost_side_bps: float, years: float) -> dict:
    if not rows:
        return {"trades": 0}
    g = np.array([r["ret"] for r in rows])
    d = np.array([r["days"] for r in rows])
    return {"trades": len(rows), "trades_per_year": len(rows) / years,
            "avg_gross_per_trade": float(g.mean()),
            "avg_net_per_trade": float(g.mean() - 2 * cost_side_bps / 1e4),
            "win_rate": float((g > 0).mean()), "avg_days": float(d.mean()),
            "median_days": float(np.median(d))}


def period_sharpes(r: pd.Series) -> dict:
    return {k: sharpe(sl(r, a, b)) for k, a, b in PERIODS}


def write(sid: str, validation: dict, trials: pd.DataFrame, series: pd.DataFrame, meta: dict):
    d = OUT / sid
    d.mkdir(parents=True, exist_ok=True)
    (d / "validation.json").write_text(json.dumps(va.json_safe(validation), indent=1))
    trials.to_csv(d / "trials.csv", index=False, float_format="%.6g")
    series.to_csv(d / "series.csv", float_format="%.6g", index_label="date")
    (d / "meta.json").write_text(json.dumps(va.json_safe(meta), indent=1))
    log.info("wrote %s", d)


def store_state() -> dict:
    mpath = st.meta_dir() / "sp500_membership.csv"
    tc = ROOT / "config" / "ticker_changes.yaml"
    return {"n_daily_files": len(st.list_daily()),
            "membership_sha256": hashlib.sha256(mpath.read_bytes()).hexdigest()[:16]
            if mpath.exists() else None,
            "ticker_changes_sha256": hashlib.sha256(tc.read_bytes()).hexdigest()[:16]
            if tc.exists() else None,
            "manifest_updated_at": st.read_manifest().get("updated_at")}


# ==================================================================== strategy A: index ETFs
A_SID = "meanrev_index_etf"
A_VARIANTS = {"A1": "ibs", "A2": "rsi2", "A3": "ret5_ls", "A4": "ibs_vix"}


def a_weights(close, high, low, vix, params, variant) -> pd.DataFrame:
    p = {**params, "variant": variant}
    return mi.size(mi.signals(close, p, high, low, vix), p)


def a_late_signals(close, dpx, dhi, dlo, vix_prev, params, variant) -> pd.DataFrame:
    """Signals when the decision is taken at 15:50: today's close is replaced by the 15:50
    price ``dpx`` (and the day's high/low by those up to 15:50); every earlier day uses its
    official close. VIX: previous close."""
    p = {**mi.DEFAULTS, **params, "variant": variant}
    prev = close.shift(1)
    if variant in ("ibs", "ibs_vix"):
        x = mi.ibs(dpx, dhi, dlo)
        pos = (x < p["ibs_entry"]).astype(float).where(x.notna(), 0.0)
        if variant == "ibs_vix":
            s = mi.vix_scale(vix_prev, p["vix_window"], p["vix_cap"]).reindex(close.index)
            pos = pos.mul(s.fillna(1.0), axis=0)
    elif variant == "rsi2":
        n = p["rsi_len"]
        d = close.diff()
        up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().shift(1)
        dn = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().shift(1)
        dd = dpx - prev
        up2 = (1 - 1 / n) * up + (1 / n) * dd.clip(lower=0)
        dn2 = (1 - 1 / n) * dn + (1 / n) * (-dd).clip(lower=0)
        with np.errstate(divide="ignore", invalid="ignore"):
            rsi2 = (100 - 100 / (1 + up2 / dn2)).where(dn2 > 0, 100.0)
        tl, em = p["trend_len"], p["exit_ma"]
        trend = (close.shift(1).rolling(tl - 1).sum() + dpx) / tl
        exm = (close.shift(1).rolling(em - 1).sum() + dpx) / em
        with np.errstate(invalid="ignore"):
            pos = pd.DataFrame(mi.state_machine(((rsi2 < p["rsi_entry"]) & (dpx > trend))
                                                .to_numpy(), (dpx > exm).to_numpy(),
                                                dpx.notna().to_numpy() & prev.notna().to_numpy()),
                               index=close.index, columns=close.columns)
    else:
        r = close.pct_change(fill_method=None)
        r5 = r.shift(1).rolling(p["ret_window"] - 1).sum() + (dpx / prev - 1)
        pos = -np.sign(r5).fillna(0.0)
    pos = pos.where(dpx.notna(), 0.0).fillna(0.0)
    return mi.size(pos, p)


def next_open_returns(w: pd.DataFrame, close: pd.DataFrame, open_: pd.DataFrame,
                      cost: pd.Series) -> pd.Series:
    """Orders decided at close t fill at the open of t+1: the overnight move is earned by the
    old position, the session by the new one; costs at the open."""
    o = open_.where(open_.notna(), close.shift(1))
    ov = (o / close.shift(1) - 1).fillna(0.0)
    sess = (close / o - 1).fillna(0.0)
    w1, w2 = w.shift(1).fillna(0.0), w.shift(2).fillna(0.0)
    gross = (w2 * ov).sum(axis=1) + (w1 * sess).sum(axis=1)
    dw = (w1 - w2).abs()
    return gross - (dw * cost / 1e4).sum(axis=1)


def random_entry(w: pd.DataFrame, rets: pd.DataFrame, cost: pd.Series, n: int = 1000,
                 seed: int = SEED) -> dict:
    """1,000 schedules per the pre-registration: per ETF the strategy's runs (length, sign,
    mean size) are shuffled and placed at random non-overlapping dates inside the ETF's
    tradable span. Returns the net Sharpe and net mean return (annualised) of each schedule."""
    rng = np.random.default_rng(seed)
    T = len(w)
    R = rets.reindex_like(w).fillna(0.0).to_numpy()
    tot = np.zeros((n, T))
    for j, c in enumerate(w.columns):
        runs = [r for r in mi.trade_list(w[[c]], rets[[c]])]
        if not runs:
            continue
        valid = np.nonzero(rets[c].reindex(w.index).notna().to_numpy())[0]
        lo, hi = int(valid[0]), int(valid[-1]) + 1  # span where the ETF trades
        span = hi - lo
        L = np.array([r["days"] for r in runs])
        S = np.array([r["side"] * r["size"] for r in runs])
        free = span - L.sum()
        k = len(L)
        pos = np.zeros((n, T))
        for s in range(n):
            perm = rng.permutation(k)
            cuts = np.sort(rng.choice(free + k, size=k, replace=False))
            gaps = np.diff(np.r_[-1, cuts]) - 1          # k gaps before each run, sum <= free
            starts = lo + np.cumsum(gaps + np.r_[0, L[perm][:-1]])
            ends = starts + L[perm]
            d = np.zeros(T + 1)
            np.add.at(d, starts, S[perm])
            np.add.at(d, ends, -S[perm])
            pos[s] = np.cumsum(d)[:T]
        held = np.concatenate([np.zeros((n, 1)), pos[:, :-1]], axis=1)
        turn = np.abs(np.diff(np.concatenate([np.zeros((n, 1)), pos], axis=1), axis=1))
        tot += held * R[:, j] - turn * cost[c] / 1e4
    mu, sd = tot.mean(1), tot.std(1, ddof=1)
    return {"sharpe": mu / sd * np.sqrt(TD), "mean": mu * TD}


def late_test(params: dict, close: pd.DataFrame, vix: pd.Series, cost: pd.Series) -> dict:
    """SPY and QQQ from 2016: signal from the 15:50 price, fill at the 15:59 bar's close."""
    raw = st.read_daily(["SPY", "QQQ"], start="2015-01-01", fields=("close", "close_raw"))
    dpx, dhi, dlo, fill = {}, {}, {}, {}
    for t in ("SPY", "QQQ"):
        b = st.read_intraday_1min(t, start="2016-01-01")
        day = b.index.normalize()
        last = b.index.to_series().groupby(day).transform("max")
        pre = b[b.index <= last - pd.Timedelta(minutes=10)]   # bars up to 15:49 (start time)
        g = pre.groupby(pre.index.normalize())
        f = (raw["close"][t] / raw["close_raw"][t])            # dividend adjustment factor
        dpx[t] = g["close"].last() * f.reindex(g["close"].last().index)
        dhi[t] = g["high"].max() * f.reindex(g["high"].max().index)
        dlo[t] = g["low"].min() * f.reindex(g["low"].min().index)
        fl = b.groupby(day)["close"].last()
        fill[t] = fl * f.reindex(fl.index)
    cols = ["SPY", "QQQ"]
    idx = close.loc["2015-01-01":].index
    D = {k: pd.DataFrame(v).reindex(idx) for k, v in (("px", dpx), ("hi", dhi), ("lo", dlo),
                                                     ("fill", fill))}
    c2 = close[cols].reindex(idx)
    fr = D["fill"].pct_change(fill_method=None)
    cr = c2.pct_change(fill_method=None)
    p4 = {**params, "universe": params.get("universe", mi.DEFAULTS["universe"])}
    out = {}
    for name, v in A_VARIANTS.items():
        # same slot size as the 4-ETF book; signals need the full history for warm-up
        w_close = a_weights(close, None if v in ("rsi2", "ret5_ls") else _hl[0],
                            None if v in ("rsi2", "ret5_ls") else _hl[1], vix, p4, v)
        w_close = w_close[cols].reindex(idx)
        w_late = a_late_signals(c2, D["px"], D["hi"], D["lo"], vix.shift(1), p4, v)[cols]
        s = slice(pd.Timestamp("2016-01-04"), None)
        ra = backtest(w_close.loc[s], cr.loc[s], cost)["net"]
        rb = backtest(w_close.loc[s], fr.loc[s], cost)["net"]
        rc = backtest(w_late.loc[s], fr.loc[s], cost)["net"]
        agree = float((np.sign(w_close.loc[s]) == np.sign(w_late.loc[s])).to_numpy().mean())
        sa, sc = sharpe(ra), sharpe(rc)
        out[name] = {"close_signal_close_fill": {"sharpe": sa, "ci": ci(ra), "cagr": cagr(ra)},
                     "close_signal_1559_fill": {"sharpe": sharpe(rb), "cagr": cagr(rb)},
                     "signal_1550_fill_1559": {"sharpe": sc, "ci": ci(rc), "cagr": cagr(rc)},
                     "position_agreement": agree,
                     "survival_ratio": (sc / sa) if sa and sa > 0 and sc is not None else None,
                     "passes": bool(sa is not None and sc is not None and sa > 0 and sc > 0
                                    and sc >= 0.7 * sa)}
    return out


_hl: tuple = (None, None)   # daily high / low, set in run_index (used by late_test)


def run_index(args) -> dict:
    global _hl
    t0 = time.time()
    s = load_cfg(A_SID)
    params = {**mi.DEFAULTS, **s["params"]}
    uni = params["universe"]
    costs = pd.Series(s["research_local"]["cost_bps"])
    pan = st.read_daily([*uni, "^VIX"], start="2000-01-01",
                        fields=("open", "high", "low", "close"))
    close = pan["close"][uni].ffill(limit=5)
    high, low, open_ = pan["high"][uni], pan["low"][uni], pan["open"][uni]
    _hl = (high, low)
    vix = pan["close"]["^VIX"].reindex(close.index).ffill(limit=5)
    spy = close["SPY"].pct_change(fill_method=None)
    rets = close.pct_change(fill_method=None)
    rf = rf_daily(close.index)
    spy_x = spy - rf
    w0, w1 = CRITERIA_A["window"]
    years = len(sl(close, w0, w1)) / TD

    res, trials, series = {}, [], {}
    W = {name: a_weights(close, high, low, vix, params, v) for name, v in A_VARIANTS.items()}
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)   # equal-weight buy-and-hold of the ETFs
    for name, v in A_VARIANTS.items():
        w = W[name]
        rows = mi.trade_list(w, rets)
        out = {"variant": v, "rule": mi.VARIANTS[v].format(**params)}
        for mult in (1, 2):
            b = backtest(w, rets, costs * mult)
            net = b["net"]
            cash = (1 - b["exposure"]).clip(lower=0) * rf
            tot = net + cash
            ex = tot - rf
            win = sl(ex, w0, w1)
            reg = {**nw_alpha(win, sl(spy_x, w0, w1)), **boot_alpha(win, sl(spy_x, w0, w1))}
            sub = {f"{a[:4]}-{b_[:4]}": nw_alpha(sl(ex, a, b_), sl(spy_x, a, b_))
                   for a, b_ in CRITERIA_A["subperiod_alpha_positive"]}
            g_m, t_m = sl(b["gross"], w0, w1).mean(), sl(b["turnover"], w0, w1).mean()
            c_m = sl(b["costs"], w0, w1).mean()
            win_rows = [r for r in rows if pd.Timestamp(w0) <= r["entry"] <= pd.Timestamp(w1)
                        and not r["open"]]
            avg_cost = float((costs * mult).mean())
            key = f"{mult}x"
            out[key] = {
                "sharpe_no_cash": sharpe(sl(net, w0, w1)), "sharpe_no_cash_ci": ci(sl(net, w0, w1)),
                "sharpe_excess_with_cash": sharpe(win), "sharpe_excess_ci": ci(win),
                "cagr_no_cash": cagr(sl(net, w0, w1)), "cagr_with_cash": cagr(sl(tot, w0, w1)),
                "max_dd_with_cash": max_dd(sl(tot, w0, w1)),
                "exposure": float(sl(b["exposure"], w0, w1).mean()),
                "turnover_per_year": float(t_m * TD),
                "alpha_vs_spy": reg, "alpha_subperiods": sub,
                "alpha_no_cash_raw": nw_alpha(sl(net, w0, w1), sl(spy, w0, w1)),
                "trades": trade_summary(win_rows, avg_cost, years),
                "break_even_cost_multiple": float(g_m / c_m * mult) if c_m > 0 else None,
                "break_even_bps_per_side": float(g_m / t_m * 1e4) if t_m > 0 else None,
                "periods_sharpe_no_cash": period_sharpes(net),
                "periods_sharpe_excess": period_sharpes(ex),
                "full_2000_2026": {"sharpe_no_cash": sharpe(net), "cagr_with_cash": cagr(tot),
                                   "sharpe_excess": sharpe(ex)},
            }
            series[f"{name}_net_{key}"] = net
            if mult == 1:
                series[f"{name}_exposure"] = b["exposure"]
                out["_ex"], out["_net"], out["_b"] = ex, net, b
            trials.append({"variant": name, "rule": v, "cost_mult": mult, "execution": "close",
                           "sharpe_excess_2008_2026": out[key]["sharpe_excess_with_cash"],
                           "sharpe_no_cash_2008_2026": out[key]["sharpe_no_cash"],
                           "alpha_ann": reg.get("alpha_ann"), "alpha_t": reg.get("alpha_t_nw"),
                           "cagr_with_cash": out[key]["cagr_with_cash"],
                           "exposure": out[key]["exposure"]})
        # next-open execution
        for mult in (1, 2):
            no = next_open_returns(w, close, open_, costs * mult)
            exp = w.shift(1).abs().sum(axis=1)
            ex_o = no + (1 - exp).clip(lower=0) * rf - rf
            reg = nw_alpha(sl(ex_o, w0, w1), sl(spy_x, w0, w1))
            out[f"next_open_{mult}x"] = {"sharpe_excess": sharpe(sl(ex_o, w0, w1)),
                                         "sharpe_no_cash": sharpe(sl(no, w0, w1)),
                                         "ci": ci(sl(ex_o, w0, w1)), "alpha": reg,
                                         "periods_sharpe_no_cash": period_sharpes(no)}
            if mult == 1:
                out["_ex_open"] = ex_o
                trials.append({"variant": name + "-open", "rule": v, "cost_mult": 1,
                               "execution": "next open",
                               "sharpe_excess_2008_2026": sharpe(sl(ex_o, w0, w1)),
                               "sharpe_no_cash_2008_2026": sharpe(sl(no, w0, w1)),
                               "alpha_ann": reg.get("alpha_ann"), "alpha_t": reg.get("alpha_t_nw"),
                               "cagr_with_cash": None, "exposure": None})
        # baseline (i): buy-and-hold of the same ETFs at the strategy's average exposure
        b = out["_b"]
        g_bar = float(sl(b["exposure"], w0, w1).mean())
        bh_net = g_bar * ew
        bh_tot = bh_net + (1 - g_bar) * rf
        bh_ex = bh_tot - rf
        out["baseline_exposure_matched_bh"] = {
            "exposure": g_bar, "sharpe_excess": sharpe(sl(bh_ex, w0, w1)),
            "cagr_with_cash": cagr(sl(bh_tot, w0, w1)),
            "alpha": nw_alpha(sl(bh_ex, w0, w1), sl(spy_x, w0, w1)),
            "strategy_minus_bh_ann": float((sl(out["_ex"], w0, w1) - sl(bh_ex, w0, w1)).mean()
                                           * TD),
            "strategy_minus_bh_t_nw": nw_mean_t(sl(out["_ex"] - bh_ex, w0, w1)),
        }
        res[name] = out
        log.info("%s done (%.0fs)", name, time.time() - t0)

    # baseline (ii): random entries, 2008-2026
    for name in A_VARIANTS:
        w = sl(W[name], w0, w1)
        rnd = random_entry(w, sl(rets, w0, w1), costs)
        net = sl(res[name]["_net"], w0, w1)
        s_, m_ = sharpe(net), float(net.mean() * TD)
        res[name]["baseline_random_entry"] = {
            "n": len(rnd["sharpe"]), "strategy_sharpe": s_, "strategy_mean_ann": m_,
            "p95_sharpe": float(np.quantile(rnd["sharpe"], 0.95)),
            "p95_mean_ann": float(np.quantile(rnd["mean"], 0.95)),
            "median_sharpe": float(np.median(rnd["sharpe"])),
            "pct_rank_sharpe": float((rnd["sharpe"] < s_).mean()),
            "pct_rank_mean": float((rnd["mean"] < m_).mean()),
            "beats": bool(s_ > np.quantile(rnd["sharpe"], 0.95)
                          and m_ > np.quantile(rnd["mean"], 0.95))}
        log.info("random entry %s done (%.0fs)", name, time.time() - t0)

    late = late_test(params, close, vix, costs)
    log.info("15:50 test done (%.0fs)", time.time() - t0)

    # deflated Sharpe: 4 rules + 4 next-open executions computed here + 4 for the surveyor's
    # earlier unvalidated look at this data (long-only IBS, long-short IBS, RSI, 5-day)
    n_trials = 12
    trial_sr = [t["sharpe_excess_2008_2026"] for t in trials if t["cost_mult"] == 1]
    for name in A_VARIANTS:
        o = res[name]
        win = sl(o["_ex"], w0, w1)
        o["deflated_sharpe"] = va.deflated_sharpe(win, trial_sr, n_trials=n_trials)
        o["n_trials"] = n_trials
        a1, a2 = o["1x"], o["2x"]
        reg = a1["alpha_vs_spy"]
        sub = a1["alpha_subperiods"]
        crit = {
            "alpha_t_gt_2": {"value": reg.get("alpha_t_nw"),
                             "pass": (reg.get("alpha_t_nw") or 0) > 2},
            "alpha_boot_ci_above_0": {"value": [reg.get("alpha_lo"), reg.get("alpha_hi")],
                                      "pass": (reg.get("alpha_lo") or -1) > 0},
            "deflated_sharpe_ge_0.95": {"value": o["deflated_sharpe"],
                                        "pass": (o["deflated_sharpe"] or 0) >= 0.95},
            "alpha_positive_2008_2016_and_2017_2026": {
                "value": [v.get("alpha_ann") for v in sub.values()],
                "pass": all((v.get("alpha_ann") or -1) > 0 for v in sub.values())},
            "beats_random_entry_p95": {"value": [o["baseline_random_entry"]["pct_rank_sharpe"],
                                                 o["baseline_random_entry"]["pct_rank_mean"]],
                                       "pass": o["baseline_random_entry"]["beats"]},
            "survives_1550_signal": {"value": late[name]["survival_ratio"],
                                     "pass": late[name]["passes"]},
            "survives_double_cost": {"value": a2["alpha_vs_spy"].get("alpha_t_nw"),
                                     "pass": (a2["alpha_vs_spy"].get("alpha_t_nw") or 0) > 2},
        }
        o["criteria"] = crit
        o["pass"] = all(c["pass"] for c in crit.values())
        o["late_signal"] = late[name]
        for k in ("_ex", "_net", "_b", "_ex_open"):
            o.pop(k, None)
    passed = [n for n in A_VARIANTS if res[n]["pass"]]
    spy_ex = sl(spy_x, w0, w1)
    validation = {
        "strategy_id": A_SID, "outcome": "PASS" if passed else "FAIL", "passing_variants": passed,
        "criteria": CRITERIA_A, "n_trials": n_trials, "variants": res,
        "spy": {"sharpe_excess_2008_2026": sharpe(spy_ex),
                "cagr_2008_2026": cagr(sl(spy, w0, w1)), "periods_sharpe": period_sharpes(spy)},
        "equal_weight_etfs": {"sharpe_2008_2026": sharpe(sl(ew, w0, w1)),
                              "cagr_2008_2026": cagr(sl(ew, w0, w1))},
        "runtime_s": time.time() - t0,
    }
    ser = pd.DataFrame(series).loc["2000-01-03":]
    meta = {
        "strategy_id": A_SID, "family": "meanrev_index", "run_at": datetime.now(UTC).isoformat(),
        "git_sha": _git("rev-parse", "--short", "HEAD"), "data_source": "local store: Yahoo daily "
        "OHLC (adjusted), ^VIX, FRED DTB3; Alpaca SIP 1-minute SPY/QQQ from 2016",
        "date_range": [close.index[0], close.index[-1]], "evaluation_window": CRITERIA_A["window"],
        "universe": uni, "costs_bps_per_side": costs.to_dict(), "cost_levels": [1, 2],
        "cash": "engine pays nothing on cash; here idle capital (1 - gross held) earns the "
                "T-bill rate (DTB3); both versions reported",
        "params": params, "criteria": CRITERIA_A, "outcome": validation["outcome"],
        "criteria_outcome": {n: {k: c["pass"] for k, c in res[n]["criteria"].items()}
                             for n in A_VARIANTS},
        "store_state": store_state(), "known_biases": mi.KNOWN_BIASES + [
            "IWM starts 2000-05-26; its slot is cash before then.",
            "15:50 test: SIP 1-minute trade prints (not quotes); the 15:59 bar's close stands in "
            "for the closing auction; dividend adjustment from the daily close / close_raw ratio."],
        "series_columns": "daily net returns (no cash) at 1x/2x cost and gross exposure held",
    }
    write(A_SID, validation, pd.DataFrame(trials), ser, meta)
    return validation


# ============================================================= strategy B: residual reversal
B_SID = "resid_reversal_sp500"
B_RUNS = {   # name: (variant, gap_screen, skip) -- every run is counted as a trial
    "B1": ("b1", True, 0), "B2": ("b2", True, 0), "B3": ("b3", True, 0), "B4": ("b4", True, 0),
    "B1-nogap": ("b1", False, 0), "B2-nogap": ("b2", False, 0), "B3-nogap": ("b3", False, 0),
    "B4-nogap": ("b4", False, 0), "B1-skip": ("b1", True, 1), "B4-skip": ("b4", True, 1),
}


def b_data(params: dict, start: str = "2000-01-01") -> tuple:
    mem = st.read_membership()
    have = set(st.list_daily())
    members = sorted(set(mem["ticker"]) & have)
    etfs = [params["market"], *params["sector_etfs"], params["vix"]]
    panel = st.read_daily(sorted(set(members) | set(etfs)), start=start,
                          fields=("open", "close", "close_raw", "volume"))
    close = panel["close"].sort_index()
    idx = close.index
    cols = [c for c in members if c in close.columns and close[c].notna().any()]
    mask = np.zeros((len(idx), len(cols)), dtype=bool)
    pos = {c: i for i, c in enumerate(cols)}
    for r in mem.itertuples():
        if r.ticker in pos:
            lo = idx.searchsorted(r.start)
            hi = idx.searchsorted(r.end) if pd.notna(r.end) else len(idx)
            mask[lo:hi, pos[r.ticker]] = True
    raw = panel["close_raw"].reindex(columns=cols).ffill(limit=5)
    dv = st.dollar_volume(close[cols], panel["close_raw"].reindex(columns=cols),
                          panel["volume"].reindex(columns=cols))
    dv = dv.rolling(60, min_periods=40).median()
    elig = mask & (raw > params["min_price"]).to_numpy() & \
        (dv > params["min_dollar_volume"]).to_numpy()
    cover = []
    for y in range(idx[0].year, idx[-1].year + 1):
        d = idx[idx.year == y]
        on = st.members_on(d[len(d) // 2], mem)
        cover.append({"year": y, "members": len(on), "with_price": sum(1 for t in on if t in pos),
                      "eligible_mid_year": int(elig[idx.get_loc(d[len(d) // 2])].sum())})
    info = {"n_member_tickers_in_store": len(cols), "coverage_by_year": cover}
    return close.ffill(limit=5), panel["open"], cols, elig, info


def run_stocks(args) -> dict:
    t0 = time.time()
    s = load_cfg(B_SID)
    params = {**rr.DEFAULTS, **s["params"]}
    loc = s["research_local"]
    params.update(loc.get("params", {}))
    close, open_, cols, elig, info = b_data(params)
    idx = close.index
    log.info("data: %d stocks, %d days (%.0fs)", len(cols), len(idx), time.time() - t0)
    mk = params["market"]
    fac = close[[c for c in [mk, *params["sector_etfs"]] if c in close.columns]]
    prep = rr.prepare(close[cols], fac, params, open_.reindex(columns=cols))
    log.info("prepare done (%.0fs)", time.time() - t0)
    rets = close[[*cols, mk]].pct_change(fill_method=None)
    spy = close[mk].pct_change(fill_method=None)
    vix = close[params["vix"]].to_numpy(dtype=float)
    w0, w1 = CRITERIA_B["window"]
    base, borrow = float(loc["cost_bps"]), float(loc["borrow_bps_year"])
    runs, trials, series = {}, [], {}
    for name, (v, gap, skip) in B_RUNS.items():
        p = {**params, "variant": v, "gap_screen": gap, "skip": skip}
        res = rr.build(prep, p, elig, close[mk].to_numpy(dtype=float), vix, detail=True)
        W = pd.DataFrame(res["W"], index=idx, columns=cols)
        W[mk] = res["Wm"]
        tr = res["trades"]
        o = {"variant": v, "gap_screen": gap, "skip": skip}
        for mult in (1, 2):
            b = backtest(W, rets, base * mult, borrow)
            net = b["net"]
            win = sl(net, w0, w1)
            key = f"{int(base * mult)}bp"
            reg = {**nw_alpha(win, sl(spy, w0, w1)), **boot_alpha(win, sl(spy, w0, w1))}
            g_m = sl(b["gross"] - b["borrow"], w0, w1).mean()
            t_m = sl(b["turnover"], w0, w1).mean()
            ex20 = win[win.index.year != 2020]
            trw = [t for t in tr if pd.Timestamp(w0) <= idx[t[1]] <= pd.Timestamp(w1)
                   and np.isfinite(t[4])]
            g = np.array([t[4] for t in trw]) if trw else np.array([np.nan])
            days = np.array([t[2] - t[1] for t in trw]) if trw else np.array([np.nan])
            shorts = np.array([t[3] < 0 for t in trw]) if trw else np.array([False])
            net_tr = g - 2 * base * mult / 1e4 - shorts * borrow / 1e4 * days / TD
            o[key] = {
                "sharpe": sharpe(win), "sharpe_ci": ci(win), "cagr": cagr(win),
                "max_dd": max_dd(win),
                "sharpe_ex_2020": sharpe(ex20), "alpha_vs_spy": reg,
                "exposure": float(sl(b["exposure"], w0, w1).mean()),
                "net_exposure": float(sl(W.shift(1).sum(axis=1), w0, w1).mean()),
                "turnover_per_year": float(t_m * TD),
                "trades_per_year": len(trw) / (len(win) / TD),
                "avg_gross_per_trade": float(np.nanmean(g)),
                "avg_net_per_trade": float(np.nanmean(net_tr)),
                "avg_days": float(np.nanmean(days)),
                "win_rate_gross": float(np.nanmean(g > 0)),
                "break_even_bps_per_side": float(g_m / t_m * 1e4) if t_m > 0 else None,
                "gross_mean_ann": float(sl(b["gross"], w0, w1).mean() * TD),
                "cost_ann": float(sl(b["costs"], w0, w1).mean() * TD),
                "borrow_ann": float(sl(b["borrow"], w0, w1).mean() * TD),
                "periods_sharpe": period_sharpes(net),
                "pre2010_flagged_survivorship": {"2001-2009": sharpe(sl(net, "2001-01-01",
                                                                        "2009-12-31")),
                                                 "cagr_2001_2009": cagr(sl(net, "2001-01-01",
                                                                           "2009-12-31"))},
            }
            if mult == 1 or "-" not in name:      # compact: 10 bp and exposure for B1-B4
                series[f"{name}_net_{key}"] = net
            if mult == 1:
                if "-" not in name:
                    series[f"{name}_exposure"] = b["exposure"]
                o["_net"], o["_W"] = net, W
            trials.append({"run": name, "variant": v, "gap_screen": gap, "skip": skip,
                           "cost_bps": base * mult, "sharpe_2012_2026": o[key]["sharpe"],
                           "sharpe_lo": o[key]["sharpe_ci"]["lo"],
                           "sharpe_hi": o[key]["sharpe_ci"]["hi"], "cagr": o[key]["cagr"],
                           "max_dd": o[key]["max_dd"], "alpha_ann": reg.get("alpha_ann"),
                           "alpha_t": reg.get("alpha_t_nw"), "beta": reg.get("beta"),
                           "turnover": o[key]["turnover_per_year"],
                           "trades_per_year": o[key]["trades_per_year"]})
        runs[name] = o
        log.info("%s done (%.0fs)", name, time.time() - t0)

    n_trials = len(B_RUNS)
    trial_sr = [t["sharpe_2012_2026"] for t in trials if t["cost_bps"] == base]
    for o in runs.values():
        o["deflated_sharpe"] = va.deflated_sharpe(sl(o["_net"], w0, w1), trial_sr,
                                                  n_trials=n_trials)
    b1, b4 = runs["B1"], runs["B4"]
    k1, k2 = f"{int(base)}bp", f"{int(2 * base)}bp"
    diff = paired_sharpe_diff(sl(b1["_net"], w0, w1), sl(b4["_net"], w0, w1))
    skip_ratio = (runs["B1-skip"][k1]["sharpe"] / b1[k1]["sharpe"]
                  if b1[k1]["sharpe"] and b1[k1]["sharpe"] > 0 else None)
    crit = {
        "sharpe_5bp_ge_0.5": {"value": b1[k1]["sharpe"], "pass": (b1[k1]["sharpe"] or -9) >= 0.5},
        "sharpe_10bp_gt_0": {"value": b1[k2]["sharpe"], "pass": (b1[k2]["sharpe"] or -9) > 0},
        "bootstrap_lo_gt_0": {"value": b1[k1]["sharpe_ci"]["lo"],
                              "pass": (b1[k1]["sharpe_ci"]["lo"] or -9) > 0},
        "deflated_sharpe_ge_0.95": {"value": b1["deflated_sharpe"],
                                    "pass": (b1["deflated_sharpe"] or 0) >= 0.95},
        "sharpe_ex_2020_ge_0.3": {"value": b1[k1]["sharpe_ex_2020"],
                                  "pass": (b1[k1]["sharpe_ex_2020"] or -9) >= 0.3},
        "b1_beats_b4_ci_excludes_0": {"value": [diff["diff"], diff["lo"], diff["hi"]],
                                      "pass": diff["lo"] > 0},
        "skip_ge_70pct": {"value": skip_ratio, "pass": (skip_ratio or 0) >= 0.7},
    }
    # diagnostics on B1
    net1 = b1["_net"]
    W1 = b1["_W"]
    held = W1.shift(1).fillna(0.0)
    ch = pd.DataFrame(prep["choice"], index=idx, columns=cols)
    secs = prep["sectors"]
    tilt = {}
    hw = sl(held[cols], w0, w1)
    chw = sl(ch, w0, w1)
    for k, sname in enumerate(secs):
        m = (chw == k)
        tilt[sname] = {"avg_net": float((hw * m).sum(axis=1).mean()),
                       "avg_gross": float((hw.abs() * m).sum(axis=1).mean())}
    full = sl(net1, "2001-01-01", w1)
    prof = {"total_sum_2001_2026": float(full.sum()),
            "share_2008_2009": float(sl(net1, "2008-01-01", "2009-12-31").sum() / full.sum())
            if full.sum() else None,
            "share_2020_of_2012_2026": float(sl(net1, "2020-01-01", "2020-12-31").sum()
                                             / sl(net1, w0, w1).sum())
            if sl(net1, w0, w1).sum() else None,
            "by_year": {int(y): float(v) for y, v in
                        net1.groupby(net1.index.year).sum().items()}}
    pairs = OUT / "pairs_coint" / "series.csv"
    pairs_cmp = None
    if pairs.exists():
        pc = pd.read_csv(pairs, index_col=0, parse_dates=True)["oos_net_5bp"]
        pairs_cmp = {"pairs_coint_oos_sharpe_2012_2026": sharpe(sl(pc, w0, w1)),
                     "correlation_with_B1": float(pd.concat([sl(pc, w0, w1),
                                                             sl(net1, w0, w1)], axis=1)
                                                  .dropna().corr().iloc[0, 1])}
    validation = {
        "strategy_id": B_SID, "outcome": "PASS" if all(c["pass"] for c in crit.values())
        else "FAIL", "criteria": CRITERIA_B, "criteria_outcome": crit, "n_trials": n_trials,
        "b1_minus_b4": diff, "skip_ratio": skip_ratio,
        "gap_screen_share_of_candidates_excluded": float(
            (prep["gap"] & elig & np.isfinite(prep["signal"])).sum()
            / max(1, (elig & np.isfinite(prep["signal"])).sum())),
        "sector_tilts_B1": tilt, "profit_concentration_B1": prof, "pairs_benchmark": pairs_cmp,
        "spy": {"sharpe_2012_2026": sharpe(sl(spy, w0, w1)), "cagr": cagr(sl(spy, w0, w1)),
                "periods_sharpe": period_sharpes(spy)},
        "runs": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                 for k, v in runs.items()},
        "runtime_s": time.time() - t0,
    }
    ser = pd.DataFrame(series).loc["2001-01-02":]
    meta = {
        "strategy_id": B_SID, "family": "residual_reversal",
        "run_at": datetime.now(UTC).isoformat(), "git_sha": _git("rev-parse", "--short", "HEAD"),
        "data_source": "local store: Yahoo daily (adjusted open/close, close_raw, volume), "
                       "point-in-time S&P 500 membership, ^VIX",
        "date_range": [idx[0], idx[-1]], "evaluation_window": CRITERIA_B["window"],
        "warm_up": ["2010-01-01", "2011-12-31"], "pre_2010": "reported, survivorship-biased",
        "universe": "point-in-time S&P 500 members with prices in the store, raw close > $5, "
                    "60-day median dollars traded (at the prices of the day) > $20M",
        "universe_info": info, "costs_bps_per_side": [base, 2 * base],
        "borrow_bps_year_on_shorts": borrow, "params": params, "runs": B_RUNS,
        "criteria": CRITERIA_B, "outcome": validation["outcome"],
        "criteria_outcome": {k: c["pass"] for k, c in crit.items()},
        "store_state": store_state(), "known_biases": rr.KNOWN_BIASES,
        "series_columns": "daily net returns at 5/10 bp and gross exposure held",
    }
    write(B_SID, validation, pd.DataFrame(trials), ser, meta)
    return validation


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("what", choices=["index", "stocks"])
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    v = run_index(args) if args.what == "index" else run_stocks(args)
    print(json.dumps({"strategy": v["strategy_id"], "outcome": v["outcome"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
