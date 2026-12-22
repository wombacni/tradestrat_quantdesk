# ruff: noqa: E501
"""Audit task E: independent second check and red team of analyse.py / streams.py.

    export QUANTDESK_STORE=<main checkout>/data/store PYTHONDONTWRITEBYTECODE=1
    python scripts/nl/audit/second_check.py

Part 1 (first_pass) is written from the docstring of analyse.py and the SPEC and PRIOR tables only;
it imports neither file. The same code was run and frozen before any function body was read
(sha256 of that frozen output is in the JSON). Part 2 compares it with analysis.json. Part 3 (red
team) imports the lead's modules, after Part 1 is complete, to trace differences.
Writes docs/research/next-level/audit/second_check.json. Statistics only, no market data.
"""
import inspect
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats as ss
from scipy.integrate import quad
from scipy.optimize import minimize

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ["QUANTDESK_STORE"])
SNAP = ROOT / "history/snapshots"
AUD = ROOT / "docs/research/next-level/audit"
FROZEN_SHA = "4942f341079e457c35aaae9265cb2a0fb7b03f8f63e94a229cfd8da0245cd9dc"
RUN = {"A": "local-2026-12", "B": "local-2026-12-14", "C": "local-2026-12-21", "D": "local-2026-12-21-lag1"}
# sid: (family, dev run, hold run, cash, timing, selection, trials, surv dev, surv hold) as in SPEC
SPEC = {
    "mom_rot_ndx100": ("momentum", "B", "D", "tb", "ok", "wf", 36, 2.5, 0.5),
    "mom_rot_sp500": ("momentum", "B", "D", "tb", "ok", "wf", 38, 2.5, 0.5),
    "mom_rot_sectors": ("momentum", "B", "D", "tb", "ok", "wf", 34, 0.5, 0.0),
    "sector_rel_resid_mom": ("momentum", "C", "C", "none", "ok", "wf", 30, 1.7, 0.8),
    "sector_rel_high_leaders": ("momentum", "C", "C", "none", "ok", "wf", 30, 1.7, 0.8),
    "dual_momentum_etf": ("trend", "B", "D", "tb", "ok", "wf", 36, 0.0, 0.0),
    "meanrev_etf_opt": ("index_reversal", "D", "D", "none", "ok", "is", 72, 0.0, 0.0),
    "meanrev_index_etf": ("index_reversal", None, None, "none", "lag1", "pre", 12, 0.0, 0.0),
    "meanrev_etf_fresh": ("index_reversal", None, None, "none", "lag1", "pre", 13, 0.0, 0.0),
    "meanrev_etf_book": ("index_reversal", None, None, "none", "lag1", "is", 15, 0.0, 0.0),
    "vix_term_regime": ("vix", "C", "C", "tb", "ok", "wf", 106, 0.0, 0.0),
    "vix_spike_spy": ("vix", "C", "C", "tb", "ok", "wf", 106, 0.0, 0.0),
    "vix_vrp_spy": ("vix", "C", "C", "tb", "ok", "wf", 106, 0.0, 0.0),
    "sector_rel_reversal_monthly": ("stock_reversal", "C", "C", "ls", "ok", "wf", 30, 0.5, 0.2),
    "sector_rel_reversal_event": ("stock_reversal", "C", "C", "ls", "ok", "wf", 30, 0.02, 0.01),
    "sector_rel_reversal_conditioned": ("stock_reversal", "C", "C", "ls", "ok", "wf", 30, 0.5, 0.2),
    "resid_reversal_sp500": ("stock_reversal", "A", "A", "ls", "lag0", "pre", 10, 0.5, 0.2),
    "pairs_coint": ("pairs", "A", "A", "ls", "lag0", "wf", 41, 0.02, 0.0),
    "pairs_distance": ("pairs", "A", "A", "ls", "lag0", "wf", 23, 0.1, 0.03),
    "open_us_orb": ("intraday", "A", "A", "ls", "ok", "wf", 185, 0.0, 0.0),
    "open_eu_orb": ("intraday", "A", "A", "ls", "ok", "wf", 184, 0.0, 0.0),
    "orb_dax_futures": ("intraday", "B", "B", "ls", "ok", "wf", 364, 0.0, 0.0),
    "pullback_stocks_st": ("swing", "A", "A", "none", "ok", "wf", 85, 0.3, 0.1),
    "swing_ndx100": ("swing", "B", "B", "tb", "ok", "wf", 101, 0.2, 0.05),
    "swing_sp500": ("swing", "B", "B", "tb", "ok", "wf", 101, 0.2, 0.05),
    "qm_breakout": ("swing", "A", "A", "ls", "ok", "wf", 113, 0.05, 0.02),
    "qm_episodic_pivot": ("swing", "A", "A", "ls", "lag0", "wf", 39, 1.0, 0.5),
    "qm_parabolic_short": ("swing", None, None, "ls", "lag1", "is", 29, 0.0, 0.0),
    "portfolio_core": ("portfolio", None, None, "", "ok", "wf", 554, 0.9, 0.15),
    "portfolio_multi": ("portfolio", None, None, "", "lag0", "wf", 554, 0.05, 0.0),
}
HOLD24 = ("open_us_orb", "open_eu_orb", "orb_dax_futures", "qm_breakout", "qm_episodic_pivot", "qm_parabolic_short")
START = {"meanrev_index_etf": "2008-01-01", "resid_reversal_sp500": "2012-01-01"}
PRIOR = {"momentum": (0.10, 0.25), "trend": (0.05, 0.25), "index_reversal": (0.15, 0.30), "vix": (0.0, 0.25),
         "stock_reversal": (-0.10, 0.30), "pairs": (0.05, 0.30), "intraday": (0.0, 0.30), "swing": (-0.10, 0.30),
         "portfolio": (0.12, 0.25), "overlay": (0.0, 0.20)}
SINGLES = [s for s in SPEC if not s.startswith("portfolio")]
P5 = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt"]
PAPER6 = P5 + ["portfolio_core"]
CORE = ["mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"]
MULTI = CORE + ["orb_dax_futures", "pairs_coint"]
ROT = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf"]

spy_px = pd.read_parquet(STORE / "daily/SPY.parquet")["close"]
CAL = spy_px.index
qqq_px = pd.read_parquet(STORE / "daily/QQQ.parquet")["close"].reindex(CAL)
_r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date")["dtb3"].dropna()
RF = (_r.reindex(CAL.union(_r.index)).ffill().reindex(CAL).shift(1) / 100 / 252).fillna(0.0)
SPYX = (spy_px.pct_change() - RF).iloc[1:]
QQQX = (qqq_px.pct_change(fill_method=None) - RF).iloc[1:]
FF = pd.read_parquet(STORE / "ext/french/daily.parquet")
F6 = FF[["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]]
REG_ROWS = []


def register(candidate, hyp, params, period, x, note, dataset="record return streams"):
    REG_ROWS.append({"candidate": candidate, "hypothesis_id": hyp, "params": params, "dataset": dataset,
                     "period": period, "purpose": "robustness", "result_sharpe": round(float(x), 4),
                     "note": note + "; basis: daily excess of T-bill"})


def rec(run, sid, name="returns.csv"):
    return pd.read_csv(SNAP / RUN[run] / sid / name, parse_dates=["date"], index_col="date")


LAG1R = pd.read_csv(AUD / "lag1_reversal_returns.csv", parse_dates=["date"], index_col="date")
LAG1P = pd.read_csv(AUD / "lag1_parabolic_returns.csv", parse_dates=["date"], index_col="date")


def to_nyse(s):
    pos = CAL.searchsorted(s.index, side="left")
    keep = pos < len(CAL)
    g = np.log1p(s[keep]).groupby(CAL[pos[keep]]).sum()
    out = np.expm1(g)
    full = CAL[(CAL >= out.index.min()) & (CAL <= out.index.max())]
    return out.reindex(full).fillna(0.0)


def excess_of(d, cash):
    ret = to_nyse(d["ret"])
    rf = RF.reindex(ret.index).fillna(0.0)
    if cash == "tb":
        return ret - rf
    if cash == "none":
        return ret - d["exposure"].reindex(ret.index).fillna(0.0) * rf
    return ret


def raw_frames(sid):
    fam, dr, hr, cash, timing = SPEC[sid][:5]
    h0 = pd.Timestamp("2024-01-01" if sid in HOLD24 else "2022-01-01")
    if sid.startswith("meanrev_") and timing == "lag1":
        d = pd.DataFrame({"ret": LAG1R[sid], "exposure": LAG1R[sid + "_exposure"]}).dropna(subset=["ret"])
        dev, hold = d[d.index < h0], d[d.index >= h0]
    elif sid == "qm_parabolic_short":
        d = LAG1P[["ret"]]
        dev, hold = d[d.index < h0], d[d.index >= h0]
    else:
        a, b = rec(dr, sid), rec(hr, sid)
        m = pd.Series(True, index=a.index)
        if "oos" in a and (a["oos"] == 1).any():
            m &= a["oos"] == 1
        dev, hold = a[m & (a.index < h0)], b[b.index >= h0]
    if sid in START:
        dev = dev[dev.index >= START[sid]]
    return dev, hold


def month_end_dates(idx):
    return pd.Series(idx, index=idx).groupby([idx.year, idx.month]).last().tolist()


def inv_vol_weights(X, window=252, min_obs=126, cap=None, erisk=False):
    """Month-end weights from returns strictly before the rebalance day. Flat streams excluded."""
    cols = list(X.columns)
    W = {}
    for m in month_end_dates(X.index):
        past = X.loc[X.index < m]
        vol = {}
        for c in cols:
            s = past[c].dropna().iloc[-window:]
            if len(s) >= min_obs and s.std() > 0:
                vol[c] = s.std() * np.sqrt(252)
        if not vol:
            continue
        v = pd.Series(vol)
        n = len(v)
        if erisk:
            w = np.minimum(2.0, 0.10 / v) / n
        else:
            w = (1 / v) / (1 / v).sum()
            if cap is not None:
                cp = max(cap, 1.0 / n)
                for _ in range(50):
                    over = w > cp + 1e-12
                    if not over.any():
                        break
                    spare = (w[over] - cp).sum()
                    w[over] = cp
                    free = w < cp - 1e-12
                    w[free] += spare * w[free] / w[free].sum()
        W[m] = w.reindex(cols).fillna(0.0)
    return pd.DataFrame(W).T


def run_book(X, W, cost=5e-4, fin=0.0):
    held = W.reindex(X.index).ffill().shift(1)
    live = held.notna().any(axis=1) & (held.fillna(0).abs().sum(axis=1) > 0)
    held = held.fillna(0.0)
    gross = (held * X.fillna(0.0)).sum(axis=1)
    turn = (held - held.shift(1).fillna(0.0)).abs().sum(axis=1)
    g = held.abs().sum(axis=1)
    return (gross - turn * cost - (g - 1).clip(lower=0) * fin / 252)[live]


def sharpe(x):
    return float(x.mean() / x.std() * np.sqrt(252))


def maxdd(x):
    eq = (1 + x).cumprod()
    return float((eq / np.maximum(eq.cummax(), 1.0) - 1).min())


def nw(y, X, lags=10):
    j = pd.concat([y.rename("y"), X], axis=1, join="inner").dropna()
    m = sm.OLS(j["y"], sm.add_constant(j.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    a, se = m.params["const"], m.bse["const"]
    res = m.resid.std(ddof=1)
    return {"alpha": float(a * 252), "t": float(a / se), "r2": float(m.rsquared),
            "beta": {k: float(v) for k, v in m.params.items() if k != "const"},
            "beta_t": {k: float(v) for k, v in m.tvalues.items() if k != "const"},
            "resid_vol": float(res * np.sqrt(252)), "ir": float(a / res * np.sqrt(252)),
            "ir_se": float(se / res * np.sqrt(252)), "n": int(len(j))}


def bench_of(sid):
    return ("QQQ", QQQX) if "ndx100" in sid else ("SPY", SPYX)


def boot_idx(n, B, mean_block, rng):
    jump = rng.random((B, n)) < 1 / mean_block
    jump[:, 0] = True
    starts = rng.integers(0, n, (B, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(jump, pos, 0), axis=1)
    return (np.take_along_axis(starts, last, axis=1) + (pos - last)) % n


def diff_ci(x, y, seed, B=5000):
    j = pd.concat([x, y], axis=1, join="inner").dropna().to_numpy()
    rng = np.random.default_rng(seed)
    out = []
    for c in range(0, B, 250):
        idx = boot_idx(len(j), min(250, B - c), 21, rng)
        a, b = j[:, 0][idx], j[:, 1][idx]
        out.append((a.mean(1) / a.std(1, ddof=1) - b.mean(1) / b.std(1, ddof=1)) * np.sqrt(252))
    d = np.concatenate(out)
    d = d[np.isfinite(d)]
    return [sharpe(pd.Series(j[:, 0])) - sharpe(pd.Series(j[:, 1])), float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]


def emax(n):
    if n <= 1:
        return 0.0
    return float(quad(lambda x: x * n * ss.norm.pdf(x) * ss.norm.cdf(x) ** (n - 1), -10, 10, limit=200)[0])


def posterior(est, m0, s0, mult=1.0, extra=0.15):
    prec, num = 1 / s0 ** 2, m0 / s0 ** 2
    for e in est:
        c = e["corr"] * mult
        var = e["se"] ** 2 + (0.5 * c) ** 2 + extra ** 2
        prec += 1 / var
        num += (e["ir"] - c) / var
    return num / prec, np.sqrt(1 / prec)


def probs(m, s, c=None):
    o = {"mean": float(m), "sd": float(s), "p_ir_gt_0": float(ss.norm.sf(0, m, s)), "p_ir_gt_03": float(ss.norm.sf(0.3, m, s))}
    if c is not None:
        mm = c * 0.35 + np.sqrt(1 - c * c) * m
        sd = np.sqrt((c * 0.15) ** 2 + (1 - c * c) * s * s)
        o.update({"sr_mean": float(mm), "sr_sd": float(sd), "p_sr_gt_0": float(ss.norm.sf(0, mm, sd)),
                  "p_sr_gt_03": float(ss.norm.sf(0.3, mm, sd))})
    return o


def combine(est, extra=0.15):
    p = num = 0.0
    for e in est:
        var = e["se"] ** 2 + (0.5 * e["corr"]) ** 2 + extra ** 2
        p += 1 / var
        num += (e["ir"] - e["corr"]) / var
    return num / p, 1 / p


def eb_fit(xs, vs):
    xs, vs = np.array(xs), np.array(vs)

    def nll(th):
        t2 = np.exp(2 * th[1])
        return 0.5 * np.sum(np.log(vs + t2) + (xs - th[0]) ** 2 / (vs + t2))

    b = minimize(nll, [0.0, np.log(0.2)], method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 4000})
    w = 1 / vs
    mu_fe = (w * xs).sum() / w.sum()
    tau2 = max(0.0, ((w * (xs - mu_fe) ** 2).sum() - (len(xs) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    ws = 1 / (vs + tau2)
    return {"ml": (float(b.x[0]), float(np.exp(b.x[1]))), "dl": (float((ws * xs).sum() / ws.sum()), float(np.sqrt(tau2))),
            "moments": (float(xs.mean()), float(np.sqrt(max(0.0, xs.var(ddof=1) - vs.mean()))))}


def enb(C):
    A = C.fillna(0.0).to_numpy().copy()
    np.fill_diagonal(A, 1.0)
    w = np.clip(np.linalg.eigvalsh((A + A.T) / 2), 0, None)
    p = w / w.sum()
    p = p[p > 0]
    return {"entropy": float(np.exp(-(p * np.log(p)).sum())), "participation": float(w.sum() ** 2 / (w ** 2).sum())}


def positions_1540():
    pos = {}
    for t in ("SPY", "QQQ"):
        bars = pd.concat([pd.read_parquet(f) for f in sorted((STORE / f"intraday/{t}").glob("*.parquet"))]).sort_index()
        day = bars.index.normalize()
        minute = bars.index.hour * 60 + bars.index.minute
        lastm = pd.Series(minute, index=bars.index).groupby(day).transform("max") + 1
        cut = np.minimum(15 * 60 + 40, lastm - 20)
        pre = bars[minute < cut.to_numpy()]
        g = pre.groupby(pre.index.normalize())
        px, hi, lo = g["close"].last(), g["high"].max(), g["low"].min()
        ibs = ((px - lo) / (hi - lo)).reindex(CAL).loc["2016-01-04":]
        state, out = 0, []
        for v in ibs:
            if np.isfinite(v):
                if state == 0 and v < 0.15:
                    state = 1
                elif state == 1 and v > 0.5:
                    state = 0
            out.append(state)
        pos[t] = pd.Series(out, index=ibs.index) * 0.25
    return pd.DataFrame(pos)


# ====================================================================== Part 1: first pass
def first_pass():
    RES = {"strategies": {}}
    STREAM, DEV, HOLDS = {}, {}, {}
    for sid in SINGLES:
        d, h = raw_frames(sid)
        DEV[sid], HOLDS[sid] = excess_of(d, SPEC[sid][3]), excess_of(h, SPEC[sid][3])
        STREAM[sid] = pd.concat([DEV[sid], HOLDS[sid]]).sort_index()
        assert STREAM[sid].index.is_unique, sid
    for sid, parts in (("portfolio_core", CORE), ("portfolio_multi", MULTI)):
        X = pd.concat({p: STREAM[p] for p in parts}, axis=1, sort=True)
        X = X.loc[X.index.isin(CAL)]
        net = run_book(X, inv_vol_weights(X))
        net = net[net.index >= "2010-09-01"]
        STREAM[sid] = net
        DEV[sid], HOLDS[sid] = net[net.index < "2022-01-01"], net[net.index >= "2022-01-01"]

    def block(x, bx):
        return {"sharpe": sharpe(x), "vol": float(x.std() * np.sqrt(252)), "mean": float(x.mean() * 252),
                "max_dd": maxdd(x), "vs_bench": nw(x, bx.rename("b")), "start": str(x.index[0].date()),
                "end": str(x.index[-1].date()), "n": int(len(x))}

    for sid in SPEC:
        bn, bx = bench_of(sid)
        o = {"bench": bn, "all": block(STREAM[sid], bx), "dev": block(DEV[sid], bx), "hold": block(HOLDS[sid], bx)}
        for key, s in (("six", STREAM[sid]), ("six_dev", DEV[sid]), ("six_hold", HOLDS[sid])):
            o[key] = nw(s, F6)
        o["corr_spy"] = float(pd.concat([STREAM[sid], SPYX], axis=1, join="inner").corr().iloc[0, 1])
        o["corr_spy_dev"] = float(pd.concat([DEV[sid], SPYX], axis=1, join="inner").corr().iloc[0, 1])
        RES["strategies"][sid] = o

    r5 = spy_px.pct_change(5)
    z = (r5 - r5.rolling(252, min_periods=126).mean()) / r5.rolling(252, min_periods=126).std()
    IREV = ((-z).clip(-2, 2).shift(1) * SPYX.reindex(CAL)).rename("irev")
    sg = sum(np.sign(spy_px.pct_change(k)) for k in (21, 63, 252)) / 3
    TREND = (sg.shift(2) * SPYX.reindex(CAL)).rename("trend")
    for nm, f in (("irev", IREV), ("trend", TREND)):
        s = f["2005-01-01":"2026-12-31"].dropna()
        RES.setdefault("self_made_factors", {})[nm] = {"sharpe_2005_2026": sharpe(s), "corr_spy": float(pd.concat([s, SPYX], axis=1, join="inner").corr().iloc[0, 1])}
    F8 = pd.concat([F6, IREV, TREND], axis=1, join="inner")
    for sid in ("dual_momentum_etf", "vix_term_regime", "meanrev_etf_opt"):
        RES["strategies"][sid]["eight"] = nw(STREAM[sid], F8)

    ids = list(SPEC)
    M = pd.concat({s: STREAM[s] for s in ids}, axis=1, sort=True)
    m_spy = ((1 + spy_px.pct_change()).resample("ME").prod() - 1).loc["2004-01-01":"2026-12-31"]
    k = int(np.ceil(0.15 * len(m_spy)))
    worst = set(m_spy.nsmallest(k).index.to_period("M"))
    days = M.index[M.index.to_period("M").isin(worst)]
    C_all, C_st = M.corr(min_periods=60), M.loc[days].corr(min_periods=30)
    RES["correlation"] = {"ids": ids, "daily": C_all.values.tolist(), "stress": C_st.values.tolist(), "stress_months": k}
    RES["bets"] = {"singles_28": enb(C_all.loc[SINGLES, SINGLES]), "singles_28_stress": enb(C_st.loc[SINGLES, SINGLES]),
                   "paper_6": enb(C_all.loc[PAPER6, PAPER6]), "paper_6_stress": enb(C_st.loc[PAPER6, PAPER6])}

    def frame(members):
        X = pd.concat({s: STREAM[s] for s in members}, axis=1, sort=True)
        return X.loc[X.index.isin(CAL)]

    def combo(members, kind, family=False):
        X = frame(members)
        erisk = kind == "erisk"
        cap = None if erisk else 0.25
        if not family:
            W = inv_vol_weights(X, cap=cap, erisk=erisk)
        else:
            fams = {}
            for s in members:
                fams.setdefault(SPEC[s][0], []).append(s)
            inner, comp = {}, {}
            for f, ms in fams.items():
                inner[f] = inv_vol_weights(X[ms], cap=None, erisk=erisk)
                comp[f] = run_book(X[ms], inner[f], cost=0.0, fin=0.015 if erisk else 0.0)
            C = pd.concat(comp, axis=1, sort=True).reindex(X.index)
            Wo = inv_vol_weights(C, cap=cap, erisk=erisk)
            rows = {}
            for m in Wo.index:
                w = pd.Series(0.0, index=members)
                for f in fams:
                    if m in inner[f].index:
                        w[fams[f]] += inner[f].loc[m] * Wo.loc[m, f]
                rows[m] = w
            W = pd.DataFrame(rows).T
        return run_book(X, W, fin=0.015 if erisk else 0.0)

    T = [s for s in SINGLES if SPEC[s][4] != "lag0"]
    COMB = {}
    for nm, mem in (("P5", P5), ("P5x", P5 + ["orb_dax_futures", "pairs_coint"]), ("T", T), ("F", T)):
        for kind in ("ivcap", "erisk"):
            COMB[f"{nm}_{kind}"] = (mem, combo(mem, kind, family=(nm == "F")))
    X = frame(PAPER6)
    rows = {}
    for m in month_end_dates(X.index):
        past = X.loc[X.index < m]
        live = [c for c in PAPER6 if past[c].count() >= 1 and pd.notna(past[c].iloc[-1])]
        if live:
            w = pd.Series(0.0, index=PAPER6)
            w[live] = 1 / len(live)
            rows[m] = w
    COMB["PAPER_equal_capital"] = (PAPER6, run_book(X, pd.DataFrame(rows).T))

    core = STREAM["portfolio_core"]
    RES["combinations"] = {}
    for i, (nm, (mem, s)) in enumerate(COMB.items()):
        o = {"members": mem, "n_members": len(mem)}
        for wn, lo, hi in (("dev", "2011-01-01", "2021-12-31"), ("hold", "2022-01-01", "2026-12-31")):
            x = s[lo:hi]
            spyw, corew = SPYX.reindex(x.index), core.reindex(x.index)
            reg = nw(x, SPYX.rename("spy"))
            o[wn] = {"sharpe": sharpe(x), "vol": float(x.std() * np.sqrt(252)), "max_dd": maxdd(x),
                     "alpha_spy": reg["alpha"], "alpha_spy_t": reg["t"], "beta_spy": reg["beta"]["spy"],
                     "sharpe_spy": sharpe(spyw.dropna()), "sharpe_core": sharpe(corew.dropna()),
                     "diff_spy": diff_ci(x, spyw, 7000 + i), "diff_core": diff_ci(x, corew, 9000 + i),
                     "n": len(x), "start": str(x.index[0].date())}
        RES["combinations"][nm] = o

    def estimates(sid):
        fam, dr, hr, cash, timing, sel, trials, sd, sh = SPEC[sid]
        st = RES["strategies"][sid]
        n_eff = 1 + 0.1 * (trials - 1)
        kappa = {"is": 1.0, "wf": 0.5, "pre": 0.0}[sel]
        out = []
        for wn, surv, kap in (("dev", sd, kappa), ("hold", sh, 0.0)):
            reg = st[wn]["vs_bench"]
            c_sel = kap * reg["ir_se"] * emax(n_eff)
            c_surv = (surv / 100) / reg["resid_vol"]
            c_time = 0.10 if timing == "lag0" else 0.0
            out.append({"ir": reg["ir"], "se": reg["ir_se"], "corr": c_sel + c_surv + c_time, "c_sel": c_sel, "c_surv": c_surv, "c_time": c_time})
        return out

    EST = {sid: estimates(sid) for sid in SPEC}
    eb = {}
    for label, idsx in (("all30", list(SPEC)), ("singles28", SINGLES)):
        cm = [combine(EST[s]) for s in idsx]
        eb[label] = eb_fit([a for a, _ in cm], [b for _, b in cm])
    RES["empirical_bayes_variants"] = eb
    mu_eb, tau_eb = eb["all30"]["dl"]

    def prior_table(est, fam, c):
        m0, s0 = PRIOR[fam]
        return {"base": probs(*posterior(est, m0, s0), c), "skeptical": probs(*posterior(est, 0.0, 0.15), c),
                "open": probs(*posterior(est, 0.10, 0.40), c), "empirical": probs(*posterior(est, mu_eb, max(tau_eb, 0.01)), c),
                "no_correction": probs(*posterior(est, m0, s0, mult=0.0), c), "double_correction": probs(*posterior(est, m0, s0, mult=2.0), c)}

    def evidence(est):
        return {"dev_ir": [est[0]["ir"], est[0]["se"]], "hold_ir": [est[1]["ir"], est[1]["se"]],
                "dev_correction": est[0]["corr"], "hold_correction": est[1]["corr"]}

    for sid in SPEC:
        st = RES["strategies"][sid]
        st["probability"] = prior_table(EST[sid], SPEC[sid][0], st["corr_spy"])
        st["probability"]["evidence"] = evidence(EST[sid])

    OV = {}
    m_series = {o: rec("C", f"portfolio_core__ov_o{o}")["exposure"] for o in (1, 2, 3)}
    for p in ("dual_momentum_etf", "meanrev_etf_opt", "mom_rot_ndx100", "mom_rot_sectors", "mom_rot_sp500", "portfolio_core"):
        base = rec("B", p)
        for o in (1, 2, 3):
            v = rec("C", f"{p}__ov_o{o}")
            b = base.reindex(v.index)
            rf = RF.reindex(v.index).fillna(0)
            if p == "meanrev_etf_opt":
                m = m_series[o].reindex(v.index).fillna(1.0)
                vx, bx = v["ret"] - rf * (v["exposure"] + (1 - m)), b["ret"] - rf * b["exposure"]
            else:
                vx, bx = v["ret"] - rf, b["ret"] - rf
            o_ = {}
            for wn, mask in (("dev", v.index < "2022-01-01"), ("hold", v.index >= "2022-01-01")):
                reg = nw(vx[mask], bx[mask].rename("b"))
                reg.update({"sharpe": sharpe(vx[mask]), "sharpe_base": sharpe(bx[mask].dropna()),
                            "max_dd": maxdd(vx[mask]), "max_dd_base": maxdd(bx[mask].dropna())})
                o_[wn] = reg
            est = [{"ir": o_[w]["ir"], "se": o_[w]["ir_se"], "corr": k_ * o_[w]["ir_se"] * emax(1 + 0.1 * 105)} for w, k_ in (("dev", 0.5), ("hold", 0.0))]
            o_["probability"] = prior_table(est, "overlay", None)
            o_["probability"]["evidence"] = evidence(est)
            OV[f"{p}__ov_o{o}"] = o_
    RES["overlays"] = OV

    W1540 = positions_1540()
    close = pd.DataFrame({t: pd.read_parquet(STORE / f"daily/{t}.parquet")["close"] for t in ("SPY", "QQQ")})
    crets = close.pct_change().reindex(W1540.index)
    held = W1540.shift(1).fillna(0)
    dW = W1540.diff().abs().sum(axis=1).fillna(W1540.abs().sum(axis=1))
    r15 = rec("D", "meanrev_etf_opt", "returns_1540.csv")["ret"]
    my_net = (held * crets).sum(axis=1) - dW * 2e-4
    exp1540 = held.sum(axis=1)
    RES["rule_1540_rebuild"] = {"corr_with_record": float(np.corrcoef(my_net.reindex(r15.index).fillna(0), r15)[0, 1]),
                                "max_abs_diff": float((my_net.reindex(r15.index) - r15).abs().max()), "mean_exposure": float(exp1540.mean())}
    x15 = r15 - exp1540.reindex(r15.index).fillna(0) * RF.reindex(r15.index).fillna(0)
    lv = {}
    for wn, s in (("dev", x15[:"2021-12-31"]), ("hold", x15["2022-01-01":]), ("all", x15)):
        lv[wn] = {"sharpe": sharpe(s), "vs_spy": nw(s, SPYX.rename("spy")), "vol": float(s.std() * np.sqrt(252)), "max_dd": maxdd(s)}
    lv["corr_spy"] = float(pd.concat([x15, SPYX], axis=1, join="inner").corr().iloc[0, 1])
    est = [{"ir": lv[w]["vs_spy"]["ir"], "se": lv[w]["vs_spy"]["ir_se"], "corr": k_ * lv[w]["vs_spy"]["ir_se"] * emax(1 + 0.1 * 71)} for w, k_ in (("dev", 1.0), ("hold", 0.0))]
    lv["probability"] = prior_table(est, "index_reversal", lv["corr_spy"])
    lv["probability"]["evidence"] = evidence(est)
    RES["live_reversal_1540"] = lv

    rows = []
    for sid in SPEC:
        e_dev, e_h = EST[sid]
        m, s = posterior([e_dev], *PRIOR[SPEC[sid][0]])
        seen = e_h["ir"] - e_h["corr"]
        sd_pred = np.sqrt(s ** 2 + e_h["se"] ** 2 + (0.5 * e_h["corr"]) ** 2 + 0.15 ** 2)
        pp = float(ss.norm.sf(0, m, sd_pred))
        rows.append(((seen - m) / sd_pred, pp, seen))
        RES["strategies"][sid]["probability"]["holdout_check"] = {"predicted": float(m), "seen": float(seen), "z": float((seen - m) / sd_pred), "p_positive": pp}
    zs, pp, seen = map(np.array, zip(*rows, strict=True))
    RES["calibration"] = {"z_mean": float(zs.mean()), "z_sd": float(zs.std(ddof=1)), "share_abs_z_gt_2": float((abs(zs) > 2).mean()),
                          "expected_positive": float(pp.sum()), "seen_positive": int((seen > 0).sum()), "brier": float(((pp - (seen > 0)) ** 2).mean()), "n": len(rows)}

    bh = {}
    for wn in ("all", "dev", "hold"):
        ts = {sid: RES["strategies"][sid][wn]["vs_bench"]["t"] for sid in SPEC}
        for sided in ("one", "two"):
            p = {s: (ss.norm.sf(t) if sided == "one" else 2 * ss.norm.sf(abs(t))) for s, t in ts.items()}
            order = sorted(p, key=p.get)
            passes = max([i for i, s in enumerate(order, 1) if p[s] <= 0.10 * i / len(p)], default=0)
            bh[f"{wn}_{sided}"] = {"best": order[0], "best_t": float(ts[order[0]]), "best_p": float(p[order[0]]), "bh10_passes": passes}
    RES["alpha_multiple_testing_variants"] = bh
    ctx = {"STREAM": STREAM, "DEV": DEV, "HOLDS": HOLDS, "EST": EST, "exp1540": exp1540, "W1540": W1540, "r15": r15}
    return RES, ctx


# ====================================================================== Part 2: comparison
def compare(A, M):
    out = {}
    worst = {"sharpe": 0.0, "t": 0.0}
    rows = []
    for sid, a in A["strategies"].items():
        m = M["strategies"][sid]
        for w in ("all", "dev", "hold"):
            ds, dt = a[w]["sharpe"] - m[w]["sharpe"], a[w]["vs_bench"]["t"] - m[w]["vs_bench"]["t"]
            worst = {"sharpe": max(worst["sharpe"], abs(ds)), "t": max(worst["t"], abs(dt))}
            if abs(ds) > 0.02 or abs(dt) > 0.1:
                rows.append({"id": sid, "window": w, "sharpe_lead": a[w]["sharpe"], "sharpe_check": m[w]["sharpe"], "t_lead": a[w]["vs_bench"]["t"], "t_check": m[w]["vs_bench"]["t"]})
    out["a_streams"] = {"compared": 90, "max_abs_diff": worst, "above_tolerance": rows}
    six = []
    for key in ("six", "six_hold"):
        for sid, a in A["strategies"].items():
            x, y = a[key], M["strategies"][sid][key]
            if abs(x["t"] - y["t"]) > 0.1 or max(abs(x["beta"][k] - y["beta"][k]) for k in x["beta"]) > 0.03:
                six.append({"id": sid, "block": key, "t_lead": x["t"], "t_check": y["t"]})
    out["b_six_factor_above_tolerance"] = six
    out["b_eight_factor"] = {s: {"t_lead": A["strategies"][s]["eight"]["t"], "t_check": M["strategies"][s]["eight"]["t"]}
                             for s in ("dual_momentum_etf", "vix_term_regime", "meanrev_etf_opt")}
    order = [M["correlation"]["ids"].index(i) for i in A["correlation"]["ids"]]
    cor = {}
    for key in ("daily", "stress"):
        d = np.nan_to_num(np.array(A["correlation"][key], float) - np.array(M["correlation"][key], float)[np.ix_(order, order)])
        np.fill_diagonal(d, 0)
        cor[key] = {"max_abs_diff": float(np.abs(d).max()), "pairs_above_0.02": int((np.abs(d) > 0.02).sum() // 2)}
    out["c_correlation"] = cor
    out["c_bets"] = {k: {"lead": A["bets"][k], "check": M["bets"][k]} for k in M["bets"]}
    comb = {}
    for nm, a in A["combinations"].items():
        m = M["combinations"][nm]
        comb[nm] = {"members_lead": len(a["members"]), "members_check": len(m["members"])}
        for w in ("dev", "hold"):
            comb[nm][w] = {"sharpe": [a[w]["sharpe"], m[w]["sharpe"]], "alpha_t": [a[w]["alpha_spy_t"], m[w]["alpha_spy_t"]], "max_dd": [a[w]["max_dd"], m[w]["max_dd"]],
                           "diff_spy_ci": [a[w]["diff_spy"][:2], m[w]["diff_spy"][1:]], "diff_core_ci": [a[w]["diff_core"][:2], m[w]["diff_core"][1:]]}
    out["d_combinations_[lead,check]"] = comb
    prob = {}
    for group in ("strategies", "overlays"):
        for pr in ("base", "skeptical", "open", "empirical", "no_correction", "double_correction"):
            d = {s: abs(A[group][s]["probability"][pr]["p_ir_gt_0"] - M[group][s]["probability"][pr]["p_ir_gt_0"]) for s in A[group]}
            prob[f"{group}_{pr}"] = {"max_abs_diff_p_ir_gt_0": max(d.values()), "above_0.03": sorted(k for k, v in d.items() if v > 0.03)}
    lv = {pr: [A["live_reversal_1540"]["probability"][pr]["p_ir_gt_0"], M["live_reversal_1540"]["probability"][pr]["p_ir_gt_0"]] for pr in ("base", "skeptical", "open", "empirical")}
    out["e_probabilities"] = prob
    out["e_live_1540_[lead,check]"] = lv
    out["e_empirical_bayes"] = {"lead": A["empirical_bayes"], "check": M["empirical_bayes_variants"]}
    out["e_calibration"] = {"lead": A["calibration"], "check": M["calibration"]}
    out["e_bh"] = {"lead": A["alpha_multiple_testing"], "check": M["alpha_multiple_testing_variants"]}
    return out


# ====================================================================== Part 3: red team
def red_team(A, M, ctx):
    sys.path.insert(0, str(ROOT / "scripts/nl/audit"))
    import analyse as an
    import streams as st

    STREAM, DEV, HOLDS, EST = ctx["STREAM"], ctx["DEV"], ctx["HOLDS"], ctx["EST"]
    S, _ = st.load_all()
    out = {}
    out["stream_diffs_vs_lead"] = {}
    for k, x in S.items():
        j = pd.concat([x.rename("l"), STREAM[k].rename("m")], axis=1, sort=True)
        d = (j.l - j.m).abs()
        if d.max() > 1e-9 or (j.l.isna() ^ j.m.isna()).any():
            out["stream_diffs_vs_lead"][k] = {"days_differ": int((d > 1e-9).sum()), "max_abs": float(d.max()), "days_only_in_check": int((j.l.isna() & j.m.notna()).sum())}

    # ---- inverse-volatility function with flat streams
    X = pd.DataFrame(S).loc["2010-03":]
    T = [k for k in X if st.SPEC[k][5] != "lag0" and not k.startswith("portfolio") and k != "open_eu_orb"]
    _, W = st.inv_vol_book(X[T], cap=0.25)
    s = W.fillna(0).sum(axis=1).loc["2011":]
    flat = (X[T].rolling(252, min_periods=126).apply(lambda a: float(np.nanmax(np.abs(a)) == 0), raw=True).shift(1).loc[W.index] == 1)
    held_flat = (flat & (W.fillna(0) > 0.01)).loc["2011":]
    src = inspect.getsource(st.inv_vol_book)
    fixed = src.replace("W = 1 / vol.loc[month_ends(X.index)]", "W = 1 / vol.where(vol > 1e-6).loc[month_ends(X.index)]")
    assert fixed != src
    ns = dict(st.__dict__)
    exec(fixed, ns)
    book = ns["inv_vol_book"]

    def ivcap(Z, fn):
        n = Z.notna().sum(axis=1).loc[st.month_ends(Z.index)].max()
        return fn(Z, cap=max(.25, 1 / n))[0]

    def two(x):
        r = {}
        for w, a, b in (("dev", "2011", "2021"), ("hold", "2022", "2026")):
            y = x.loc[a:b]
            r[w] = {"sharpe": sharpe(y), "alpha_t": nw(y, SPYX.rename("spy"))["t"], "max_dd": maxdd(y)}
        return r

    def reg_two(cand, hyp, params, x, note):
        for a, b in (("2011", "2021"), ("2022", "2026")):
            register(cand, hyp, params, f"{a}-{b}", sharpe(x.loc[a:b]), note)

    t_fix = ivcap(X[T], book)
    reg_two("combo_T_ivcap", "audit2-flat-stream-guard", "lead T(23), vol<=1e-6 treated as not live", t_fix, "bug fix of the lead's book")
    bug = {"month_ends_2011plus": int(len(s)), "all_cash_month_ends": int((s == 0).sum()), "all_cash_by_year": {int(k): int(v) for k, v in (s == 0).groupby(s.index.year).sum().items() if v},
           "month_ends_with_flat_stream_weighted": {c: int(held_flat[c].sum()) for c in T if held_flat[c].any()},
           "mean_weight_of_that_stream": {c: float(W[c].loc["2011":][held_flat[c]].mean()) for c in T if held_flat[c].any()},
           "T_ivcap_lead": two(ivcap(X[T], st.inv_vol_book)), "T_ivcap_guarded": two(t_fix)}
    out["flat_stream_bug"] = bug

    # ---- family books: free leverage inside a family
    fams = sorted({st.SPEC[k][1] for k in T})

    def er_w(Z):
        vol = (Z.rolling(252, min_periods=126).std() * 252 ** .5).shift(1).loc[st.month_ends(Z.index)]
        W_ = (0.10 / vol).clip(upper=2.0).where(Z.notna().loc[vol.index])
        return W_.div(W_.notna().sum(axis=1), axis=0).fillna(0)

    inner = {f: er_w(X[[k for k in T if st.SPEC[k][1] == f]]) for f in fams}
    fam = pd.DataFrame({f: an.equal_risk(X[list(inner[f].columns)], fin=0) for f in fams})
    _, w_iv = st.inv_vol_book(fam, cap=.25)
    fres = {"mean_within_family_gross_2011plus": {f: float(inner[f].sum(axis=1).loc["2011":].mean()) for f in fams}}
    for lab, Wo in (("F_ivcap", w_iv), ("F_erisk", er_w(fam))):
        Wc = pd.concat([inner[f].mul(Wo[f].reindex(inner[f].index).fillna(0), axis=0) for f in fams], axis=1).fillna(0)
        H = Wc.reindex(X.index).ffill().shift(1)
        r = (H * X[Wc.columns].fillna(0)).sum(axis=1)
        c = Wc.diff().abs().sum(axis=1).reindex(X.index).fillna(0) * 5e-4
        G = H.abs().sum(axis=1)
        y = (r - c - (G - 1).clip(lower=0) * .015 / 252)[G > 0]
        fres[lab] = {"lead": two(an.ivcap(fam) if lab == "F_ivcap" else an.equal_risk(fam)), "account_level_financing": two(y), "mean_account_gross": float(G.loc["2011":].mean())}
        reg_two(f"combo_{lab}", "audit2-account-financing", "lead F, 1.5% on account gross above 1", y, "financing inside families charged")
    out["family_books"] = fres

    # ---- P5x decomposition
    px = {}
    for lab, ids in (("P5", P5), ("P5_plus_dax", P5 + ["orb_dax_futures"]), ("P5_plus_pairs", P5 + ["pairs_coint"]), ("P5x", P5 + ["orb_dax_futures", "pairs_coint"])):
        for kind, x in (("ivcap", ivcap(X[ids], st.inv_vol_book)), ("erisk", an.equal_risk(X[ids]))):
            px[f"{lab}_{kind}"] = two(x)
            if "plus" in lab:
                reg_two(f"combo_{lab}_{kind}", "audit2-p5x-parts", "rule weights", x, "which member drives P5x")
    _, Wp = st.inv_vol_book(X[P5 + ["orb_dax_futures", "pairs_coint"]], cap=.25)
    px["P5x_ivcap_mean_weight_2022plus"] = {k: float(v) for k, v in Wp.loc["2022":].mean().items()}
    out["p5x_parts"] = px
    for nm in ("T_ivcap", "T_erisk", "F_ivcap", "F_erisk"):
        for w in ("dev", "hold"):
            register(f"combo_{nm}", "audit2-first-pass", "second check construction (24 members incl. open_eu_orb; own family rule)", w, M["combinations"][nm][w]["sharpe"], "independent reading of the docstring")

    # ---- look-ahead probes
    cut = pd.Timestamp("2019-06-28")
    rng = np.random.default_rng(1)
    Z, Z2 = X[T].copy(), X[T].copy()
    Z2.loc[Z2.index > cut] = rng.normal(0, .05, Z2.loc[Z2.index > cut].shape)
    out["lookahead_probe_max_diff_up_to_cut"] = {
        "inv_vol_weights": float((st.inv_vol_book(Z, cap=.25)[1].loc[:cut].fillna(0) - st.inv_vol_book(Z2, cap=.25)[1].loc[:cut].fillna(0)).abs().max().max()),
        "equal_risk_returns": float((an.equal_risk(Z).loc[:cut] - an.equal_risk(Z2).loc[:cut]).abs().max())}

    # ---- cash convention hand checks
    hand = []
    for sid, run, cash, day in (("mom_rot_sp500", "D", "tb", "2023-03-15"), ("meanrev_etf_opt", "D", "none", "2023-03-10"),
                                ("meanrev_etf_opt", "D", "none", "2023-03-15"), ("vix_term_regime", "C", "tb", "2023-03-15")):
        a = rec(run, sid)
        d = pd.Timestamp(day)
        e, f = float(a.loc[d, "exposure"]), float(RF.loc[d])
        deduct = f if cash == "tb" else e * f
        hand.append({"id": sid, "day": day, "cash": cash, "exposure": e, "rf_bp": f * 1e4, "deducted_bp": deduct * 1e4,
                     "stream_matches": bool(abs(STREAM[sid].loc[d] - (a.loc[d, "ret"] - deduct)) < 1e-12)})
    out["cash_hand_checks"] = hand
    qm = {}
    for sid, expo in (("qm_breakout", 0.005), ("qm_episodic_pivot", 0.14)):
        for w, x in (("dev", DEV[sid]), ("hold", HOLDS[sid])):
            adj = x - expo * RF.reindex(x.index).fillna(0)
            qm[f"{sid}_{w}"] = {"sharpe_as_ls": sharpe(x), "sharpe_financed": sharpe(adj), "t_as_ls": nw(x, SPYX.rename("b"))["t"], "t_financed": nw(adj, SPYX.rename("b"))["t"]}
            register(sid, "audit2-financing", f"long exposure {expo} (docs/STRATEGIES.md dev average) pays T-bill", w, sharpe(adj), "approximation, no daily exposure column")
    out["qm_long_books_marked_ls"] = qm

    # ---- lag stitching
    stitch = {}
    for sid in ROT:
        a, b = rec("D", sid), rec("B", sid)
        d1 = excess_of(a[(a.oos == 1) & (a.index < "2022-01-01")], "tb")
        d0 = excess_of(b[(b.oos == 1) & (b.index < "2022-01-01")], "tb")
        bx = bench_of(sid)[1].rename("b")
        r1, r0 = nw(d1, bx), nw(d0, bx)
        surv = SPEC[sid][7] / 100 / r1["resid_vol"]
        row = {"stitched_lag0_walkforward_dev": {"sharpe": sharpe(d0), "alpha": r0["alpha"], "t": r0["t"], "p_ir_gt_0": M["strategies"][sid]["probability"]["base"]["p_ir_gt_0"]}}
        for nm, kap in (("frozen_lag1_dev_in_sample_penalty", 1.0), ("frozen_lag1_dev_wf_penalty", 0.5)):
            e0 = {"ir": r1["ir"], "se": r1["ir_se"], "corr": kap * r1["ir_se"] * emax(1 + 0.1 * (SPEC[sid][6] - 1)) + surv}
            row[nm] = {"sharpe": sharpe(d1), "alpha": r1["alpha"], "t": r1["t"], "p_ir_gt_0": float(ss.norm.sf(0, *posterior([e0, EST[sid][1]], *PRIOR[SPEC[sid][0]])))}
        stitch[sid] = row
        register(sid, "audit2-pure-lag1-dev", "frozen parameters, lag 1, development days (record of 21 Dec)", "dev..2021", sharpe(d1), "excess version of an existing path")
    X1 = pd.concat({"mom_rot_ndx100": excess_of(rec("D", "mom_rot_ndx100"), "tb"), "mom_rot_sp500": excess_of(rec("D", "mom_rot_sp500"), "tb"),
                    "meanrev_etf_opt": STREAM["meanrev_etf_opt"]}, axis=1, sort=True)
    core1 = run_book(X1, inv_vol_weights(X1))["2010-09-01":]
    stitch["portfolio_core"] = {}
    for nm, x in (("stitched", STREAM["portfolio_core"]), ("all_lag1_frozen", core1)):
        stitch["portfolio_core"][nm] = {w: {"sharpe": sharpe(y), "t": nw(y, SPYX.rename("b"))["t"]} for w, y in (("dev", x[:"2021-12-31"]), ("hold", x["2022-01-01":]))}
    register("portfolio_core", "audit2-core-all-lag1", "P3 on lag-1 frozen momentum and lag-1 reversal", "2010-09..2021", sharpe(core1[:"2021-12-31"]), "pure lag-1 alternative")
    out["lag_stitching"] = stitch

    # ---- corrections: which probability crosses a threshold
    def p_with(sid, sel=1, surv=1, tim=1):
        est = [{"ir": e["ir"], "se": e["se"], "corr": sel * e["c_sel"] + surv * e["c_surv"] + tim * e["c_time"]} for e in EST[sid]]
        return float(ss.norm.sf(0, *posterior(est, *PRIOR[SPEC[sid][0]])))

    variants = {"full": {}, "no_selection": {"sel": 0}, "no_survivorship": {"surv": 0}, "no_timing": {"tim": 0}, "none": {"sel": 0, "surv": 0, "tim": 0}}
    table = {sid: {"dev_ir": EST[sid][0]["ir"], "c_selection": EST[sid][0]["c_sel"], "c_survivorship": EST[sid][0]["c_surv"], "c_timing": EST[sid][0]["c_time"],
                   "p_ir_gt_0": {k: p_with(sid, **v) for k, v in variants.items()}} for sid in SPEC}
    cross = {str(th): {k: [s for s in SPEC if (table[s]["p_ir_gt_0"]["full"] >= th) != (table[s]["p_ir_gt_0"][k] >= th)] for k in list(variants)[1:]} for th in (0.5, 0.75, 0.9)}
    out["corrections"] = {"per_strategy": table, "crossings_vs_full": cross}

    # ---- priors
    pb = {s: M["strategies"][s]["probability"]["base"]["p_ir_gt_0"] for s in SPEC}
    pc = {s: float(ss.norm.sf(0, *posterior(EST[s], 0.0, 0.25))) for s in SPEC}
    po = {s: float(ss.norm.sf(0, *PRIOR[SPEC[s][0]])) for s in SPEC}
    fam_data = {}
    for s_ in SPEC:
        fam_data.setdefault(SPEC[s_][0], []).append(combine(EST[s_])[0])
    fm = {f: float(np.mean(v)) for f, v in fam_data.items()}
    out["priors"] = {"prior_only_vs_family_posterior_vs_common_prior": {s: [po[s], pb[s], pc[s]] for s in SPEC},
                     "data_raised_probability_above_prior": [s for s in SPEC if pb[s] > po[s] + 0.005],
                     "cross_0.5_family_vs_common": [s for s in SPEC if (pb[s] >= 0.5) != (pc[s] >= 0.5)],
                     "corr_family_prior_mean_vs_family_corrected_data_mean": float(np.corrcoef([PRIOR[f][0] for f in fm], list(fm.values()))[0, 1])}

    # ---- calibration variants
    def calib(prior_fn, use_dev=True, corr=True):
        pp, up, zs = [], [], []
        for s_ in SPEC:
            ed, eh = EST[s_] if corr else [dict(e, corr=0.0) for e in EST[s_]]
            m0, s0 = prior_fn(s_)
            m, sd = posterior([ed], m0, s0) if use_dev else (m0, s0)
            seen = eh["ir"] - eh["corr"]
            sp = np.sqrt(sd ** 2 + eh["se"] ** 2 + (0.5 * eh["corr"]) ** 2 + 0.15 ** 2)
            pp.append(ss.norm.sf(0, m, sp))
            up.append(seen > 0)
            zs.append((seen - m) / sp)
        pp, up, zs = map(np.array, (pp, up, zs))
        return {"brier": float(((pp - up) ** 2).mean()), "expected_positive": float(pp.sum()), "seen_positive": int(up.sum()), "z_sd": float(zs.std(ddof=1))}

    out["calibration_variants"] = {
        "family_prior_plus_dev": calib(lambda s_: PRIOR[SPEC[s_][0]]), "family_prior_only": calib(lambda s_: PRIOR[SPEC[s_][0]], use_dev=False),
        "common_prior_plus_dev": calib(lambda s_: (0.0, 0.25)), "common_prior_only": calib(lambda s_: (0.0, 0.25), use_dev=False),
        "family_prior_plus_dev_no_corrections": calib(lambda s_: PRIOR[SPEC[s_][0]], corr=False),
        "mean_holdout_se_of_ir": float(np.mean([EST[s_][1]["se"] for s_ in SPEC]))}

    # ---- empirical Bayes with correlated estimates
    resid = {}
    for s_ in SPEC:
        j = pd.concat([STREAM[s_].rename("y"), bench_of(s_)[1].rename("b")], axis=1, join="inner").dropna()
        resid[s_] = j.y - np.polyval(np.polyfit(j.b, j.y, 1), j.b)
    R = pd.concat(resid, axis=1, sort=True).corr(min_periods=250).reindex(index=list(SPEC), columns=list(SPEC)).fillna(0).to_numpy().copy()
    np.fill_diagonal(R, 1)
    ev, V = np.linalg.eigh(R)
    R = V @ np.diag(np.clip(ev, 1e-3, None)) @ V.T
    R /= np.sqrt(np.outer(np.diag(R), np.diag(R)))
    comb_ = [combine(EST[s_]) for s_ in SPEC]
    ys, tot = np.array([a for a, _ in comb_]), np.array([b for _, b in comb_])
    samp = np.array([1 / sum(1 / e["se"] ** 2 for e in EST[s_]) for s_ in SPEC])
    Sig = R * np.sqrt(np.outer(samp, samp))
    np.fill_diagonal(Sig, tot)
    ebc = {}
    for nm, S0 in (("independent", np.diag(tot)), ("correlated", Sig)):
        def profile(tau, S0=S0):
            C = S0 + tau ** 2 * np.eye(len(ys))
            Ci, one = np.linalg.inv(C), np.ones(len(ys))
            mu = float(one @ Ci @ ys / (one @ Ci @ one))
            r = ys - mu
            return 0.5 * (np.linalg.slogdet(C)[1] + r @ Ci @ r), mu, float(np.sqrt(1 / (one @ Ci @ one)))
        taus = np.linspace(0, 1.0, 1001)
        vals = [profile(t)[0] for t in taus]
        t = float(taus[int(np.argmin(vals))])
        _, mu, se_mu = profile(t)
        ebc[nm] = {"mu": mu, "tau": t, "se_mu": se_mu, "tau_upper_95": float(max(tt for tt, v in zip(taus, vals, strict=True) if v <= min(vals) + 1.92))}
    off = R[~np.eye(len(R), dtype=bool)]
    mu_l = A["empirical_bayes"]["mean"]
    sens = {}
    for tau in (0.05, 0.15, 0.25):
        p = [float(ss.norm.sf(0, *posterior(EST[s_], mu_l, tau))) for s_ in SPEC]
        sens[str(tau)] = {"max_p_ir_gt_0": max(p), "n_above_0.5": sum(v > 0.5 for v in p)}
    nocorr = [combine([dict(e, corr=0) for e in EST[s_]]) for s_ in SPEC]
    out["empirical_bayes"] = {"fits": ebc, "residual_corr_mean": float(off.mean()), "residual_corr_share_above_0.3": float((off > 0.3).mean()),
                              "sensitivity_to_sd_floor": sens, "mean_without_corrections": eb_fit([a for a, _ in nocorr], [b for _, b in nocorr])["dl"][0]}

    # ---- Newey-West lags
    lags = {}
    for L in (5, 21, 42):
        diffs, cross2 = [], []
        for s_ in SPEC:
            bx = bench_of(s_)[1].rename("b")
            for w, x in (("all", STREAM[s_]), ("dev", DEV[s_]), ("hold", HOLDS[s_])):
                t10, t = nw(x, bx, 10)["t"], nw(x, bx, L)["t"]
                diffs.append((abs(t - t10), s_, w, t10, t))
                if (abs(t10) >= 2) != (abs(t) >= 2):
                    cross2.append({"id": s_, "window": w, "t10": t10, "t": t})
        top = max(diffs)
        lags[str(L)] = {"max_abs_change": top[0], "where": [top[1], top[2], top[3], top[4]], "median_abs_change": float(np.median([d[0] for d in diffs])), "crossing_abs_t_2": cross2}
    out["newey_west_lags"] = lags

    # ---- DAX benchmark
    dax = {}
    for s_ in ("open_eu_orb", "orb_dax_futures"):
        Xl = pd.concat([SPYX.shift(1).rename("lag"), SPYX.rename("same"), SPYX.shift(-1).rename("lead")], axis=1)
        a1, a3 = nw(STREAM[s_], SPYX.rename("same")), nw(STREAM[s_], Xl)
        dax[s_] = {"alpha_t_same_day": [a1["alpha"], a1["t"]], "alpha_t_lead_lag": [a3["alpha"], a3["t"]], "beta_lead_lag": a3["beta"], "r2": a3["r2"]}
    out["dax_benchmark"] = dax

    # ---- stress window
    months = (1 + spy_px.pct_change()).resample("ME").prod() - 1
    Mx = pd.concat({s_: STREAM[s_] for s_ in SPEC}, axis=1, sort=True)
    stress = {}
    for start in ("2002-01-01", "2010-09-01"):
        m = months.loc[start:"2026-12-31"]
        bad = m[m <= m.quantile(.15)].index.to_period("M")
        C = Mx.loc[Mx.index[Mx.index.to_period("M").isin(bad) & (Mx.index >= start)]].corr(min_periods=100)
        stress[start[:4]] = {f"{a}~{b}": float(C.loc[a, b]) for a, b in (("mom_rot_sp500", "mom_rot_sectors"), ("mom_rot_sp500", "dual_momentum_etf"), ("mom_rot_sectors", "dual_momentum_etf"))}
    out["stress_window"] = stress

    # ---- the live 15:40 rule
    r15, expo, W15 = ctx["r15"], ctx["exp1540"], ctx["W1540"].reindex(ctx["r15"].index)
    dW = W15.diff().abs().sum(axis=1)
    dW.iloc[0] = W15.iloc[0].abs().sum()
    rf = RF.reindex(r15.index).fillna(0)

    def at_cost(mult):
        return r15 - (mult - 1) * 2e-4 * dW - expo.reindex(r15.index).fillna(0) * rf

    live = {"turnover_per_year": float(dW.sum() / (len(r15) / 252)), "entries_per_year_both_etfs": float((W15.diff() > 0).sum().sum() / (len(r15) / 252)), "cost": {}}
    for mult in (0, 1, 2, 3, 5):
        x = at_cost(mult)
        live["cost"][f"x{mult}"] = {}
        for w, y in (("dev", x[:"2021-12-31"]), ("hold", x["2022-01-01":]), ("all", x)):
            g = nw(y, SPYX.rename("spy"))
            live["cost"][f"x{mult}"][w] = {"sharpe": sharpe(y), "alpha": g["alpha"], "t": g["t"]}
            if mult != 1:
                register("meanrev_etf_opt_1540", "audit2-cost", f"15:40 rule, cost x{mult} (2 bp per side base)", w, sharpe(y), "SPY+QQQ", "SPY/QQQ 1-minute, daily")
    lo, hi = 0.0, 60.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if at_cost(mid).mean() > 0 else (lo, mid)
    live["breakeven_bp_per_side"] = lo * 2
    x = at_cost(1)
    g = nw(x, SPYX.rename("spy"))
    abn = x - g["beta"]["spy"] * SPYX.reindex(x.index)
    conc = {"share_of_alpha_best_10_abnormal_days": float(abn.nlargest(10).sum() / abn.sum()), "share_of_alpha_march_april_2020": float(abn["2020-03-01":"2020-04-30"].sum() / abn.sum()),
            "share_of_alpha_by_year": {int(k): float(v / abn.sum()) for k, v in abn.groupby(abn.index.year).sum().items()},
            "excess_return_by_year": {int(k): float(v) for k, v in x.groupby(x.index.year).sum().items()}}
    for lab, keep in (("without_best_10_abnormal_days", x.drop(abn.nlargest(10).index)), ("without_best_10_excess_days", x.drop(x.nlargest(10).index)),
                      ("without_best_and_worst_10", x.drop(x.nlargest(10).index.union(x.nsmallest(10).index))), ("without_2022", x[x.index.year != 2022]), ("without_2020", x[x.index.year != 2020])):
        gg = nw(keep, SPYX.rename("spy"))
        conc[lab] = {"sharpe": sharpe(keep), "alpha": gg["alpha"], "t": gg["t"], "sum_excess": float(keep.sum())}
        register("meanrev_etf_opt_1540", "audit2-concentration", lab, "2016-2026", sharpe(keep), "sub-sample diagnostic, not a strategy", "SPY/QQQ 1-minute, daily")
    conc["sum_excess_all_days"] = float(x.sum())
    live["concentration"] = conc
    se_sel = EST["meanrev_etf_opt"][0]["se"]
    lv = M["live_reversal_1540"]
    alt = {}
    for lab, se in (("penalty_scaled_by_2016_21_se", lv["dev"]["vs_spy"]["ir_se"]), ("penalty_scaled_by_selection_sample_se", se_sel)):
        c = se * emax(1 + 0.1 * 71)
        est = [{"ir": lv["dev"]["vs_spy"]["ir"], "se": lv["dev"]["vs_spy"]["ir_se"], "corr": c}, {"ir": lv["hold"]["vs_spy"]["ir"], "se": lv["hold"]["vs_spy"]["ir_se"], "corr": 0}]
        alt[lab] = {"correction": c, "p_ir_gt_0": float(ss.norm.sf(0, *posterior(est, *PRIOR["index_reversal"])))}
    live["selection_penalty_scale"] = alt
    out["live_1540"] = live

    for p in (1, 2, 3):
        a = M["overlays"][f"meanrev_etf_opt__ov_o{p}"]
        for w in ("dev", "hold"):
            register(f"meanrev_etf_opt__ov_o{p}", "audit2-overlay-cash", "overlay excess with T-bill deducted on the BIL share", w, a[w]["sharpe"], "corrected cash basis", "record return streams, BIL")
    return out


def main():
    M, ctx = first_pass()
    A = json.loads((AUD / "analysis.json").read_text())
    res = {"meta": {"frozen_first_pass_sha256": FROZEN_SHA,
                    "seen_before_first_pass": "name searches showed: streams.py constants RF, SPYX, QQQX; signatures and one-line docstrings of inv_vol_book and hold; streams.py line 144 (15:40 file name); analyse.py constants at lines 53 and 55 (IREV, TREND) and function names",
                    "tolerances": {"sharpe": 0.02, "t": 0.1, "probability": 0.03}},
           "comparison": compare(A, M)}
    res["red_team"] = red_team(A, M, ctx)
    res["first_pass"] = M
    res["registry_rows"] = REG_ROWS
    (AUD / "second_check.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print("written", AUD / "second_check.json", "registry rows", len(REG_ROWS))


if __name__ == "__main__":
    main()
