# ruff: noqa: E501
"""Audit questions 1, 3 and 4: factor content, correlations, fixed-rule combinations, probabilities.

METHOD, written before the first run (22 Dec 2026)
- Basis: streams.py (net, excess of T-bill, tradable timing where a path exists).
- Regressions: OLS with Newey-West errors, 10 lags. Six factors = Ken French market, size, value, profitability,
  investment, momentum. Two further self-made SPY factors: IREV = -z(5-day SPY return), clipped at 2, times SPY excess
  return of the next day (signal at the same close, so a diagnosis, not a tradable stream); TREND = mean sign of the
  21, 63 and 252-day SPY return, signal one day old, times SPY excess return.
- Bootstrap: stationary, mean block 21 days, 5,000 draws, paired where two series are compared.
- Probabilities. Unit of skill = information ratio IR = alpha / residual volatility against SPY (QQQ for ndx100, the base
  strategy for overlays). Each strategy gives two estimates, development and holdout, with Newey-West standard errors.
  Every estimate is corrected downwards before use:
    selection   kappa * se * E[max of n_eff normals], n_eff = 1 + 0.1 (trials - 1); kappa 1 if parameters were chosen on the
                window, 0.5 if walk-forward (design choices leaked), 0 if the rule was fixed before; none in the holdout
    survivorship  points a year (SPEC) / residual volatility
    timing      0.10 for records that exist only at lag 0
  and gets extra noise: half of the correction, and 0.15 for skill that changes over time.
  Prior: normal, mean and sd by family (PRIOR, a judgement). Sensitivity: skeptical N(0, 0.15), open N(0.10, 0.40), and an
  empirical-Bayes prior fitted to the project's own corrected estimates. Posterior normal.
  Net Sharpe = c * SR_market + sqrt(1 - c^2) * IR, c = correlation with SPY, SR_market ~ N(0.35, 0.15) (judgement).
- Combinations: rule weights only, month end, 252-day volatility (126 minimum) through the day before, 5 bp on weight changes.
    ivcap  inverse volatility, at most 25% per stream (or 1/number of live streams if larger), sum 1
    erisk  every stream scaled to 10% volatility, at most 2x, times 1/number of live streams; gross above 1 pays 1.5% a year
           over T-bill
  Sets: P5 = the five single paper books; P5x = P5 + orb_dax_futures + pairs_coint (weak or uncorrelated, chosen because the
  project already combined exactly these); T = every single strategy with a tradable path, losers included; F = the same by
  family (equal-risk inside a family, then across families). Also PAPER = the six live books at equal capital.
  Windows: 2011-2021 and 2022-2026. Tests: against SPY (a SPY/T-bill mix at equal volatility has the same excess Sharpe),
  against the core book, against the best single part chosen on 2011-2021, and against a rule that every month holds the
  part with the best trailing Sharpe.

AMENDMENT after the first run (22 Dec 2026), four errors of mine, no rule of the method changed: (1) the survivorship
correction is a rate at full exposure and had not been scaled for books that are 1 to 10% invested (event reversal, pairs
distance, breakout, swing); (2) portfolio_multi is rebuilt from the tradable component streams (pairs stay lag 0) instead of
its lag-0 record; (3) flat bootstrap samples are dropped instead of giving NaN; (4) the 15:40 reversal rule that is traded
live gets its own probability. Added: Benjamini-Hochberg over the 30 alphas. First-run values are listed in AUDIT.md.

SECOND AMENDMENT after the independent check by worker E (audit/second_check.md): (1) bug, streams without trades for a year had
volatility 0 and broke the inverse-volatility weights (T_ivcap empty at 41 month ends); (2) leverage inside family books was
free, now the whole account's gross pays; (3) reversal overlays did not finance their T-bill share; (4) swing_ndx100 is compared
with QQQ like its record. Wording: c in "Net Sharpe" is the correlation with the strategy's benchmark. Development days of the
rotation books are lag 0 (the walk-forward path exists only there), T and F hold the DAX strategy once (futures costs), stress
months start in 2010-09 (a second table goes back to 2005). The empirical-Bayes prior is kept in the file but is no sensitivity
range: its spread sits on my arbitrary floor.
"""
import json
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import streams as st
from registry_add import add
from scipy.stats import norm

RNG = np.random.default_rng(20261222)
OUT = {}
FF = pd.read_parquet(st.STORE / "ext/french/daily.parquet")
z = -(st.SPY.pct_change(5) / (st.SPY.pct_change().rolling(63).std() * 5 ** .5)).clip(-2, 2)
IREV = (z.shift(1) * st.SPYX).rename("irev")
trend = sum(np.sign(st.SPY.pct_change(n)) for n in (21, 63, 252)) / 3
TREND = (trend.shift(2) * st.SPYX).rename("trend")
PRIOR = {"momentum": (0.10, 0.25), "trend": (0.05, 0.25), "index_reversal": (0.15, 0.30), "vix": (0.0, 0.25),
         "stock_reversal": (-0.10, 0.30), "pairs": (0.05, 0.30), "intraday": (0.0, 0.30), "swing": (-0.10, 0.30),
         "portfolio": (0.12, 0.25), "overlay": (0.0, 0.20)}

QB = ("mom_rot_ndx100", "swing_ndx100")            # records whose benchmark is QQQ


def sr(x):
    x = x.dropna()
    return float(x.mean() / x.std() * 252 ** .5) if len(x) > 20 and x.std() > 0 else None


def boot_idx(n, B, mean=21):
    new = RNG.random((B, n)) < 1 / mean
    new[:, 0] = True
    start = RNG.integers(0, n, (B, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, 1) + pos - last) % n


def boot(x, y=None, B=5000):
    """95% interval of the Sharpe of x, or of the Sharpe difference x - y (paired)."""
    v = x.to_numpy() if y is None else np.c_[x, y]
    res = []
    for _ in range(B // 500):
        i = boot_idx(len(v), 500)
        s = v[i]
        q = s.mean(1) / s.std(1) * 252 ** .5
        res.append(q if y is None else q[:, 0] - q[:, 1])
    q = np.concatenate(res)
    return [float(np.nanquantile(q, .025)), float(np.nanquantile(q, .975)), float((q <= 0).mean())]


def dd(x):
    e = (1 + x).cumprod()
    return float((e / e.cummax().clip(lower=1) - 1).min())


def reg(y, X, lags=10):
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d.y, sm.add_constant(d.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    rv = float(np.sqrt(m.resid.var() * 252))
    return {"alpha": float(m.params["const"] * 252), "t": float(m.tvalues["const"]), "r2": float(m.rsquared),
            "beta": {k: round(float(v), 3) for k, v in m.params.items() if k != "const"},
            "beta_t": {k: round(float(v), 1) for k, v in m.tvalues.items() if k != "const"},
            "resid_vol": rv, "ir": float(m.params["const"] * 252 / rv), "ir_se": float(m.bse["const"] * 252 / rv), "n": len(d)}


def split(k, x):
    h = pd.Timestamp(st.HOLD.get(k, "2022-01-01"))
    return x[x.index < h], x[x.index >= h]


# ------------------------------------------------------------------ question 3
def factors(S):
    six = FF[["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]]
    eight = six.join(IREV).join(TREND)
    core = S["portfolio_core"]
    for k, x in S.items():
        d, h = split(k, x)
        bench = st.QQQX if k in QB else st.SPYX
        r = {"start": str(x.index[0].date()), "end": str(x.index[-1].date()), "n": len(x)}
        for nm, w in (("all", x), ("dev", d), ("hold", h)):
            r[nm] = {"sharpe": sr(w), "ci": boot(w)[:2], "vol": float(w.std() * 252 ** .5), "mean": float(w.mean() * 252),
                     "max_dd": dd(w), "vs_bench": reg(w, bench.rename("b")), "min_detectable_sharpe": 2.8 / (len(w) / 252) ** .5}
        r["six"], r["eight"] = reg(x, six), reg(x, eight)
        r["six_hold"] = reg(h, six)
        r["capm"] = reg(x, st.SPYX.rename("spy"))
        r["corr_spy"], r["bench"] = float(x.corr(st.SPYX)), "QQQ" if k in QB else "SPY"
        if k != "portfolio_core":
            q = pd.concat([x, core], axis=1).dropna()
            r["vs_core"] = reg(q.iloc[:, 0], q.iloc[:, 1].rename("core"))
        OUT["strategies"][k] = r
    OUT["self_made_factors"] = {f.name: {"sharpe_2005_2026": sr(f.loc["2005":]), "corr_spy": float(f.loc["2005":].corr(st.SPYX))} for f in (IREV, TREND)}


# ------------------------------------------------------------------ question 4
def enb(C):
    w = np.clip(np.linalg.eigvalsh(C), 0, None)
    p = w / w.sum()
    p = p[p > 0]
    return {"entropy": float(np.exp(-(p * np.log(p)).sum())), "participation": float(1 / (p ** 2).sum())}


def correlations(S):
    X = pd.DataFrame(S)
    m = (1 + st.SPYX).groupby(st.SPYX.index.to_period("M")).prod() - 1
    m = m.loc["2010-09":]
    bad = m[m <= m.quantile(.15)].index
    st_days = X.index.to_period("M").isin(bad) & (X.index >= "2010-09")
    cal_days = ~X.index.to_period("M").isin(bad) & (X.index >= "2010-09")
    full, stress, calm = X.corr(min_periods=250), X[st_days].corr(min_periods=100), X[cal_days].corr(min_periods=100)
    wk = ((1 + X.fillna(0)).groupby(pd.Grouper(freq="W-FRI")).prod() - 1).where(X.notna().groupby(pd.Grouper(freq="W-FRI")).any()).corr(min_periods=52)
    OUT["correlation"] = {"ids": list(X), "daily": full.round(3).values.tolist(), "stress": stress.round(3).values.tolist(),
                          "calm": calm.round(3).values.tolist(), "weekly": wk.round(3).values.tolist(), "stress_months": [str(b) for b in bad],
                          "stress_def": "15% worst SPY months since 2010-09"}
    m5 = ((1 + st.SPYX).groupby(st.SPYX.index.to_period("M")).prod() - 1).loc["2005-01":]
    b5 = X.index.to_period("M").isin(m5[m5 <= m5.quantile(.15)].index)
    OUT["correlation"]["stress_since_2005"] = X[b5].corr(min_periods=100).round(3).values.tolist()
    single = [k for k in X if not k.startswith("portfolio")]
    paper = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt", "portfolio_core"]
    common = X[single].loc["2019-01-04":]                      # first day with all streams
    OUT["bets"] = {"singles_28": enb(common.corr().values), "singles_28_stress": enb(common[common.index.to_period("M").isin(bad)].corr().values),
                   "paper_6": enb(X[paper].dropna().corr().values), "paper_6_stress": enb(X[paper][st_days].dropna().corr().values),
                   "note": "eigenvalue count of the correlation matrix; equals the number of streams if all are uncorrelated"}
    f = pd.Series({k: st.SPEC[k][1] for k in X})
    fam = {a: {b: float(np.nanmean([full.loc[i, j] for i in f[f == a].index for j in f[f == b].index if i != j] or [np.nan])) for b in f.unique()} for a in f.unique()}
    OUT["family_correlation"] = fam


def equal_risk(X, target=.10, lev=2.0, fin=.015, cost=5e-4, inner=None):
    """inner: gross exposure of each column (family books), so that the whole account's leverage pays."""
    vol = (X.rolling(252, min_periods=126).std() * 252 ** .5).shift(1).loc[st.month_ends(X.index)]
    W = (target / vol).clip(upper=lev).where(X.notna().loc[vol.index])
    W = W.div(W.notna().sum(axis=1), axis=0)
    r = st.hold(X, W, cost)
    g = gross(W, X, inner)
    r = (r - (g - 1).clip(lower=0) * fin / 252).reindex(r.index)
    r.attrs["gross"] = float(g.reindex(r.index).mean())
    return r


def gross(W, X, inner=None):
    H = W.fillna(0).abs().reindex(X.index).ffill().shift(1).fillna(0)
    return (H if inner is None else H * inner.reindex(X.index).fillna(0)).sum(axis=1)


def family_gross(X, target=.10, lev=2.0):
    vol = (X.rolling(252, min_periods=126).std() * 252 ** .5).shift(1).loc[st.month_ends(X.index)]
    W = (target / vol).clip(upper=lev).where(X.notna().loc[vol.index])
    return gross(W.div(W.notna().sum(axis=1), axis=0), X)


def ivcap(X):
    n = X.notna().sum(axis=1).loc[st.month_ends(X.index)].max()
    return st.inv_vol_book(X, cap=max(.25, 1 / n))[0]


def combos(S):
    X = pd.DataFrame(S).loc["2010-03":]
    p5 = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt"]
    T = [k for k in X if st.SPEC[k][5] != "lag0" and not k.startswith("portfolio") and k != "open_eu_orb"]  # DAX once
    sets = {"P5": p5, "P5x": p5 + ["orb_dax_futures", "pairs_coint"], "T": T}
    B = {}
    for n, ids in sets.items():
        B[f"{n}_ivcap"], B[f"{n}_erisk"] = ivcap(X[ids]), equal_risk(X[ids])
    fam = pd.DataFrame({f: equal_risk(X[[k for k in T if st.SPEC[k][1] == f]], fin=0) for f in {st.SPEC[k][1] for k in T}})
    fam = fam[sorted(fam)]
    fg = pd.DataFrame({f: family_gross(X[[k for k in T if st.SPEC[k][1] == f]]) for f in fam})
    r, W = st.inv_vol_book(fam, cap=.25)
    B["F_ivcap"] = r - (gross(W, fam, fg).reindex(r.index) - 1).clip(lower=0) * .015 / 252
    B["F_erisk"] = equal_risk(fam, inner=fg)
    six = X[p5 + ["portfolio_core"]].dropna()
    B["PAPER_equal_capital"] = st.hold(six, pd.DataFrame(1 / 6, index=st.month_ends(six.index), columns=six.columns))
    core, res, rows = S["portfolio_core"], {}, []
    members = {**{f"{n}_{r}": i for n, i in sets.items() for r in ("ivcap", "erisk")}, "F_ivcap": T, "F_erisk": T, "PAPER_equal_capital": p5}
    for n, x in B.items():
        res[n] = {"members": members[n], "corr_core": float(x.corr(core))}
        best = max(members[n], key=lambda k: sr(X[k].loc["2011":"2021"]) or -9)
        roll = X[members[n]].expanding(252).mean() / X[members[n]].expanding(252).std()
        pick = roll.shift(1).loc[st.month_ends(X.index)].dropna(how="all")
        chase = st.hold(X[members[n]], pd.get_dummies(pick.idxmax(axis=1)).reindex(columns=members[n], fill_value=0).astype(float))
        for w, a, b in (("dev", "2011", "2021"), ("hold", "2022", "2026")):
            y = x.loc[a:b]
            d = pd.DataFrame({"x": y, "spy": st.SPYX, "core": core, "best": X[best], "chase": chase}).reindex(y.index).fillna(0)
            v = reg(d.x, d.spy)
            res[n][w] = {"sharpe": sr(d.x), "ci": boot(d.x)[:2], "vol": float(d.x.std() * 252 ** .5), "mean": float(d.x.mean() * 252), "max_dd": dd(d.x),
                         "alpha_spy": v["alpha"], "alpha_spy_t": v["t"], "beta_spy": v["beta"]["spy"], "sharpe_spy": sr(d.spy), "sharpe_core": sr(d.core),
                         "best_part": best, "sharpe_best_part": sr(d.best), "sharpe_chase": sr(d.chase),
                         "diff_spy": boot(d.x, d.spy), "diff_core": boot(d.x, d.core), "diff_best": boot(d.x, d.best)}
            rows.append(dict(candidate=f"combo_{n}", hypothesis_id="audit-lead-combos-v3", params="rule weights, see analyse.py header", dataset="record return streams",
                             period=f"{a}-{b}", purpose="robustness", result_sharpe=sr(d.x), note="existing streams, selection-biased parts"))
    OUT["combinations"] = res
    rows.append(dict(candidate="portfolio_core", hypothesis_id="audit-lead-core-rebuilt", params="P3 on walk-forward momentum + lag-1 reversal, T-bill on idle cash", dataset="record return streams",
                     period="2010-09..2021", purpose="robustness", result_sharpe=sr(core.loc[:"2021"]), note="honest basis of the core book"))
    rows.append(dict(candidate="portfolio_multi", hypothesis_id="audit-lead-multi-rebuilt", params="P2 on tradable component streams, pairs lag 0", dataset="record return streams",
                     period="2010-09..2026-12", purpose="robustness", result_sharpe=sr(S["portfolio_multi"]), note="honest basis of the multi book"))
    for f in (IREV, TREND):
        rows.append(dict(candidate=f"factor_{f.name}", hypothesis_id="audit-lead-factor", params="see analyse.py header", dataset="SPY daily", period="2005-2026", purpose="robustness", result_sharpe=sr(f.loc["2005":]), note="regressor only"))
    if "--no-registry" not in sys.argv:
        add(rows, "excess Sharpe")


# ------------------------------------------------------------------ question 1
def corrected(ir, se, sel, n, surv, rvol, lag0, scale=1.0):
    n_eff = 1 + .1 * (n - 1)
    e = (1 - .5772) * norm.ppf(1 - 1 / n_eff) + .5772 * norm.ppf(1 - 1 / (n_eff * np.e)) if n_eff > 1.05 else 0
    b = scale * ({"is": 1.0, "wf": .5}.get(sel, 0) * se * e + surv / 100 / rvol + (.10 if lag0 else 0))
    return ir - b, float(np.sqrt(se ** 2 + (b / 2) ** 2 + .15 ** 2)), float(b)


def posterior(est, m0, s0):
    w = [1 / s0 ** 2] + [1 / s ** 2 for _, s, *_ in est]
    v = 1 / sum(w)
    return v * (m0 * w[0] + sum(m * q for (m, *_), q in zip(est, w[1:], strict=True))), v ** .5


def probabilities(S):
    E = {}
    for k in S:
        _, fam, *_x, timing, sel, n, sd_, sh = st.SPEC[k]
        o = OUT["strategies"][k]
        a, b = o["dev"]["vs_bench"], o["hold"]["vs_bench"]
        E[k] = {"fam": fam, "c": o["corr_spy"] if k not in QB else float(S[k].corr(st.QQQX)), "raw": [(a["ir"], a["ir_se"]), (b["ir"], b["ir_se"])],
                "f": lambda q, a=a, b=b, sel=sel, n=n, sd_=sd_, sh=sh, t=timing: [corrected(a["ir"], a["ir_se"], sel, n, sd_, a["resid_vol"], t == "lag0", q),
                                                                              corrected(b["ir"], b["ir_se"], "pre", 1, sh, b["resid_vol"], t == "lag0", q)]}
    for k, o in OUT["overlays"].items():
        a, b = o["dev"], o["hold"]
        E[k] = {"fam": "overlay", "c": None, "raw": [(a["ir"], a["ir_se"]), (b["ir"], b["ir_se"])],
                "f": lambda q, a=a, b=b: [corrected(a["ir"], a["ir_se"], "wf", 90, 0, a["resid_vol"], False, q), corrected(b["ir"], b["ir_se"], "pre", 1, 0, b["resid_vol"], False, q)]}
    lv = OUT["live_reversal_1540"]
    a, b = lv["dev"]["vs_spy"], lv["hold"]["vs_spy"]
    E["LIVE"] = {"fam": "index_reversal", "c": lv["corr_spy"], "raw": [(a["ir"], a["ir_se"]), (b["ir"], b["ir_se"])],
                 "f": lambda q, a=a, b=b: [corrected(a["ir"], a["ir_se"], "is", 72, 0, a["resid_vol"], False, q), corrected(b["ir"], b["ir_se"], "pre", 1, 0, b["resid_vol"], False, q)]}
    # empirical Bayes: random-effects mean and spread of the 30 corrected estimates (DerSimonian-Laird)
    pt = []
    for k in S:
        m, s = posterior(E[k]["f"](1.0), 0, 1e3)
        pt.append((m, s))
    y, s = np.array(pt).T
    w = 1 / s ** 2
    mu = (w * y).sum() / w.sum()
    tau2 = max(0, ((w * (y - mu) ** 2).sum() - (len(y) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    w = 1 / (s ** 2 + tau2)
    mu, tau = float((w * y).sum() / w.sum()), float(max(tau2 ** .5, .05))
    OUT["empirical_bayes"] = {"mean": mu, "sd": tau, "n": len(y), "note": "estimates overlap in time and markets, so the spread is itself uncertain; sd floored at 0.05"}
    g = np.linspace(-4, 4, 4001)
    for k, e in E.items():
        r = {}
        for nm, (m0, s0), q in (("base", PRIOR[e["fam"]], 1), ("skeptical", (0, .15), 1), ("open", (.10, .40), 1), ("empirical", (mu, tau), 1), ("no_correction", PRIOR[e["fam"]], 0), ("double_correction", PRIOR[e["fam"]], 2)):
            m, sd = posterior(e["f"](q), m0, s0)
            r[nm] = {"mean": m, "sd": sd, "p_ir_gt_0": float(1 - norm.cdf(0, m, sd)), "p_ir_gt_03": float(1 - norm.cdf(.3, m, sd))}
            if e["c"] is not None:
                c = e["c"]
                ms, ss = c * .35 + (1 - c * c) ** .5 * m, float(np.hypot(c * .15, (1 - c * c) ** .5 * sd))
                r[nm].update(sr_mean=ms, sr_sd=ss, p_sr_gt_0=float(1 - norm.cdf(0, ms, ss)), p_sr_gt_03=float(1 - norm.cdf(.3, ms, ss)))
        c1 = e["f"](1.0)
        r["evidence"] = {"dev_ir": e["raw"][0], "hold_ir": e["raw"][1], "dev_correction": c1[0][2], "hold_correction": c1[1][2]}
        # what the model, fed with development data only, expected of the holdout
        m, sd = posterior(c1[:1], *PRIOR[e["fam"]])
        hm, hs, _ = c1[1]
        r["holdout_check"] = {"predicted": m, "seen": hm, "z": float((hm - m) / np.hypot(sd, hs)), "p_positive": float(1 - norm.cdf(0, m, np.hypot(sd, hs)))}
        (lv if k == "LIVE" else (OUT["strategies"] if k in S else OUT["overlays"])[k])["probability"] = r
    t = pd.Series({k: OUT["strategies"][k]["all"]["vs_bench"]["t"] for k in S})
    pv = pd.Series(1 - norm.cdf(t), t.index).sort_values()          # one-sided
    ok = pv <= .10 * np.arange(1, len(pv) + 1) / len(pv)
    OUT["alpha_multiple_testing"] = {"test": "alpha against the benchmark, whole evidence stream, one-sided", "best": pv.index[0], "best_t": float(t[pv.index[0]]), "best_p": float(pv.iloc[0]),
                                     "bh10_threshold_for_best": .10 / len(pv), "bh10_passes": int(np.flatnonzero(ok).max() + 1) if ok.any() else 0,
                                     "expected_best_t_if_all_zero": float((1 - .5772) * norm.ppf(1 - 1 / 30) + .5772 * norm.ppf(1 - 1 / (30 * np.e)))}
    zz = np.array([OUT["strategies"][k]["probability"]["holdout_check"]["z"] for k in S])
    pp = np.array([OUT["strategies"][k]["probability"]["holdout_check"]["p_positive"] for k in S])
    up = np.array([OUT["strategies"][k]["probability"]["holdout_check"]["seen"] > 0 for k in S])
    OUT["calibration"] = {"z_mean": float(zz.mean()), "z_sd": float(zz.std(ddof=1)), "share_abs_z_gt_2": float((abs(zz) > 2).mean()), "expected_positive": float(pp.sum()), "seen_positive": int(up.sum()),
                          "brier": float(((pp - up) ** 2).mean()), "brier_coin": .25, "n": len(zz), "g": len(g)}


def overlays():
    for f in sorted((st.SNAP / st.C).glob("*__ov_*")):
        base, o = f.name.split("__ov_")
        a, b = st.read(st.C, f.name), st.read(st.B, base)
        tb = "none" if base == "meanrev_etf_opt" else "tb"
        x, y = st.excess(a[a.oos == 1], tb), st.excess(b[b.oos == 1], tb)
        if tb == "none":                                       # the part (1 - m) sits in BIL and must pay the T-bill too
            m = (a.exposure / b.exposure).where(b.exposure > .05).ffill().fillna(1).clip(0, 1)
            m = m[~m.index.duplicated()].reindex(x.index).ffill().fillna(1)
            x = x - (1 - m) * st.RF.reindex(x.index)
        d = pd.concat([x, y], axis=1, keys=["x", "b"], sort=True).dropna()
        r = {}
        for nm, w in (("dev", d.loc[:"2021"]), ("hold", d.loc["2022":])):
            r[nm] = {**reg(w.x, w.b), "sharpe": sr(w.x), "sharpe_base": sr(w.b), "diff": boot(w.x, w.b, 2000), "max_dd": dd(w.x), "max_dd_base": dd(w.b)}
        OUT["overlays"][f.name] = r


def main():
    S, e15 = st.load_all()
    OUT["strategies"], OUT["overlays"] = {}, {}
    factors(S)
    x = e15["ret"] - .09 * st.RF.reindex(e15.index).fillna(0)   # average exposure 8 to 10%
    x = x[x.index.isin(st.CAL)]
    OUT["live_reversal_1540"] = {nm: {"sharpe": sr(w), "ci": boot(w)[:2], "vs_spy": reg(w, st.SPYX.rename("spy"))} for nm, w in (("dev", x.loc[:"2021"]), ("hold", x.loc["2022":]), ("all", x))}
    OUT["live_reversal_1540"]["corr_spy"] = float(x.corr(st.SPYX))
    overlays()
    correlations(S)
    combos(S)
    probabilities(S)
    (st.AUD / "analysis.json").write_text(json.dumps(OUT, indent=1))


if __name__ == "__main__":
    main()
