#!/usr/bin/env python
"""Audit (team 1A, task D, part 1): recompute every published headline number.

Own code only: nothing is imported from ``quantdesk``. Input: ``history/snapshots`` (records) and
the price store (read only, for SPY/QQQ/BIL returns, the T-bill rate and trading calendars).
Output: statistics and flags only, no price series.

    QUANTDESK_STORE=/path/to/data/store python scripts/nl/audit/recompute_headlines.py

Headline rule (docs/RESULTS.md): days with oos=1 and holdout=0; if no day has holdout=1, the days
with oos=1; if no day has oos=1, all days. Metric: Sharpe of ``ret`` or, for
``information_ratio``, Sharpe of ``ret`` minus the benchmark. Annualisation 252, std ddof=1.
Bootstrap: stationary block bootstrap (Politis-Romano), 2,000 draws, mean block 21 days,
percentile interval. Deflated Sharpe: Bailey and Lopez de Prado (2014).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

ROOT = Path(__file__).resolve().parents[3]
SNAP = ROOT / "history" / "snapshots"
STORE = Path(os.environ.get("QUANTDESK_STORE",
                            "data/store"))
OUT = ROOT / "docs" / "research" / "next-level" / "audit" / "recompute_headlines.json"

TD = 252
N_BOOT = 2000
BLOCK = 21
SEED = 12345
EULER = 0.5772156649015329
N_PROGRAMME = 5000

DAX_IDS = {"orb_dax_futures", "open_eu_orb"}
# what idle cash earns in ``ret`` (read from meta.json of each record)
CASH_TBILL = ("mom_rot_", "dual_momentum_etf", "swing_", "vix_")
MARKET_NEUTRAL = {"pairs_coint", "pairs_distance", "resid_reversal_sp500",
                  "sector_rel_reversal_monthly", "sector_rel_reversal_event",
                  "sector_rel_reversal_conditioned"}
INTRADAY = {"open_us_orb", "open_eu_orb", "orb_dax_futures"}


# ----------------------------------------------------------------------------- store
def close_returns(ticker: str) -> pd.Series:
    d = pd.read_parquet(STORE / "daily" / f"{ticker}.parquet")
    return d["close"].sort_index().pct_change(fill_method=None)


def calendar(ticker: str) -> pd.DatetimeIndex:
    return pd.read_parquet(STORE / "daily" / f"{ticker}.parquet").sort_index().index


def tbill_daily(idx: pd.DatetimeIndex) -> pd.Series:
    r = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"], index_col="date")["dtb3"]
    r = r.sort_index()
    # rate known at the previous close
    prev = r.reindex(r.index.union(idx)).ffill().shift(1)
    return (prev.reindex(idx) / 100.0 / TD).fillna(0.0)


# ----------------------------------------------------------------------------- statistics
def sharpe(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(TD)) if sd > 0 else 0.0


def cagr(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    tot = np.prod(1 + x)
    return float(tot ** (TD / len(x)) - 1) if tot > 0 else float("nan")


def max_dd(x: np.ndarray, from_start: bool = True) -> float:
    eq = np.cumprod(1 + np.asarray(x, float))
    if from_start:
        eq = np.concatenate([[1.0], eq])
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def stationary_boot(x: np.ndarray, n_boot: int = N_BOOT, block: float = BLOCK,
                    seed: int = SEED) -> tuple[float, float]:
    """95% percentile interval of the annualised Sharpe, stationary block bootstrap."""
    x = np.asarray(x, float)
    n = len(x)
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    p = 1.0 / block
    for s in range(0, n_boot, 200):
        c = min(200, n_boot - s)
        new = rng.random((c, n)) < p
        new[:, 0] = True
        starts = rng.integers(0, n, size=(c, n))
        pos = np.arange(n)
        last_new = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
        idx = (np.take_along_axis(starts, last_new, axis=1) + pos - last_new) % n
        xb = x[idx]
        sd = xb.std(axis=1, ddof=1)
        out[s:s + c] = np.where(sd > 0, xb.mean(axis=1) / np.where(sd > 0, sd, 1), 0.0)
    out *= np.sqrt(TD)
    return float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))


def pw_block(x: np.ndarray) -> float:
    """Politis-White (2004) block length for the stationary bootstrap, Patton et al. (2009)."""
    x = np.asarray(x, float)
    n = len(x)
    e = x - x.mean()
    kn = max(5, int(np.log10(n)))
    m_max = int(np.ceil(np.sqrt(n))) + kn
    acv = np.array([e[k:] @ e[:n - k] / n for k in range(m_max + 1)])
    rho = np.abs(acv[1:] / acv[0])
    crit = 2 * np.sqrt(np.log10(n) / n)
    mhat = next((m for m in range(len(rho) - kn + 1) if np.all(rho[m:m + kn] < crit)), None)
    if mhat is None:
        sig = np.nonzero(rho >= crit)[0]
        mhat = int(sig[-1]) + 1 if len(sig) else 1
    M = min(2 * max(mhat, 1), m_max)
    k = np.arange(-M, M + 1)
    lam = np.clip(2 * (1 - np.abs(k / M)), 0, 1)
    g = acv[np.abs(k)]
    G, g0 = np.sum(lam * np.abs(k) * g), np.sum(lam * g)
    b = (G ** 2 / g0 ** 2) ** (1 / 3) * n ** (1 / 3) if g0 > 0 else 1.0
    return float(np.clip(b, 1.0, np.ceil(min(3 * np.sqrt(n), n / 3))))


def auto_block(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    return max(pw_block(x), pw_block((x - x.mean()) ** 2))


def deflated_sharpe(x: np.ndarray, n_trials: int, var_per_period: float) -> float:
    x = np.asarray(x, float)
    sr = x.mean() / x.std(ddof=1)
    g3, g4 = float(skew(x)), float(kurtosis(x, fisher=False))
    if n_trials < 2 or var_per_period <= 0:
        sr0 = 0.0
    else:
        sr0 = np.sqrt(var_per_period) * ((1 - EULER) * norm.ppf(1 - 1 / n_trials)
                                         + EULER * norm.ppf(1 - 1 / (n_trials * np.e)))
    den = np.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
    return float(norm.cdf((sr - sr0) * np.sqrt(len(x) - 1) / den))


# ----------------------------------------------------------------------------- records
def load_records() -> list[tuple[str, str]]:
    out = []
    for p in sorted(SNAP.glob("*/*/summary.json")):
        out.append((p.parts[-3], p.parts[-2]))
    return out


def rj(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def trial_sharpes(run: str, sid: str, all_dirs: dict) -> tuple[list[float], str]:
    """Trial values in the units of the headline metric, from the record's own files."""
    d = SNAP / run / sid
    # lag-1 reruns have no grid files: use the 14 Dec grid (lag 0), as the original did
    if run.endswith("lag1") and sid != "portfolio_core":
        d = SNAP / "local-2026-12-14" / sid
    sens = rj(d / "sensitivity.json")
    rows = [r["is"] for r in sens["rows"] if r.get("is") is not None] if sens else []
    if "__ov_" in sid:
        return rows, "sensitivity.rows.is (own overlay grid)"
    if sid.startswith("mom_rot") or sid == "dual_momentum_etf":
        dt = pd.read_csv(d / "design_trials.csv")
        return rows + dt["is_ir"].dropna().tolist(), \
            "sensitivity.rows.is (IR) + design_trials.is_ir"
    if sid.startswith("swing_"):
        dt = pd.read_csv(d / "design_trials.csv")
        return rows + dt["d_ir_sel"].dropna().tolist(), \
            "sensitivity.rows.is + design_trials.d_ir_sel (IR with idle cash in benchmark, " \
            "not the headline metric)"
    if sid in ("pairs_coint", "pairs_distance"):
        t = pd.read_csv(d / "trials.csv")
        return t["sharpe_5bp"].tolist(), "trials.csv sharpe_5bp (grid only)"
    if sid == "pullback_stocks_st":
        t = pd.read_csv(d / "trials.csv")
        dt = pd.read_csv(d / "design_trials.csv")
        return t["full_ir"].tolist() + dt["d_ir"].dropna().tolist(), \
            "trials.csv full_ir + design_trials.d_ir"
    if sid.startswith("qm_"):
        t = pd.read_csv(d / "trials.csv")
        dt = pd.read_csv(d / "design_trials.csv")
        return t["dev_sharpe"].tolist() + dt["sharpe"].dropna().tolist(), \
            "trials.csv dev_sharpe + design_trials.sharpe"
    if sid in ("open_us_orb", "open_eu_orb"):
        t = pd.read_csv(d / "trials.csv")
        tick = "QQQ" if sid == "open_us_orb" else "^GDAXI"
        return t.loc[t["ticker"] == tick, "sharpe_unit_base"].tolist(), \
            f"trials.csv sharpe_unit_base, {tick}"
    if sid == "meanrev_index_etf":
        t = pd.read_csv(d / "trials.csv")
        t = t[t["cost_mult"] == 1]
        return t["sharpe_no_cash_2008_2026"].tolist(), "trials.csv sharpe_no_cash (cost_mult 1)"
    if sid == "resid_reversal_sp500":
        t = pd.read_csv(d / "trials.csv")
        return t.loc[t["cost_bps"] == 5, "sharpe_2012_2026"].tolist(), "trials.csv 5 bp"
    if sid.startswith("portfolio_"):
        if run.endswith("lag1"):
            comp = [all_dirs[(run, c)]["point_sharpe"] for c in
                    ("mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt")]
            own = all_dirs[(run, sid)]["point_sharpe"]
            return comp + [own], "headline Sharpe of the three lag-1 components + own"
        sch = rj(SNAP / "local-2026-12-14" / "portfolio_multi" / "sensitivity.json")["rows"]
        sch = [r["oos"] for r in sch if r["params"]["view"] == "unlevered"]
        comp = [all_dirs[c]["point_sharpe"] for c in
                ("mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt", "orb_dax_futures",
                 "pairs_coint")]
        return sch + comp, "Sharpe of the three schemes + the five component records"
    return rows, "sensitivity.rows.is (own grid)"


def published_basis(run, sid, summ, d, hm, n_own, trials):
    """Reproduce a published deflated Sharpe that was computed on something else than the
    headline series (ddof=0, as the original code does)."""
    d0 = SNAP / run / sid
    if sid in ("pairs_coint", "pairs_distance", "qm_breakout", "qm_episodic_pivot",
               "qm_parabolic_short", "open_us_orb", "open_eu_orb"):
        s = pd.read_csv(d0 / "series.csv", parse_dates=["date"]).set_index("date")
        if sid.startswith("pairs"):
            col, a, b = "chosen_net_5bp", None, None
            what = "series.csv chosen_net_5bp, full sample (in-sample chosen set)"
            tr = trials
        elif sid.startswith("qm_"):
            col, a, b = "chosen_net_base", "2001-01-01", "2023-12-31"
            what = "series.csv chosen_net_base 2001-2023 (in-sample chosen set)"
            tr = pd.read_csv(d0 / "trials.csv")["dev_sharpe"].tolist()
        else:
            tk = "QQQ" if sid == "open_us_orb" else "^GDAXI"
            col, a, b = f"{tk}_chosen_unit_base", None, "2023-12-31"
            what = f"series.csv {col} to 2023 (in-sample chosen set)"
            tr = trials
        x = s[col].loc[a:b].dropna().to_numpy()
        return {"series": what, "series_sharpe": sharpe(x),
                "value": deflated_sharpe(x, n_own, float(np.var(tr, ddof=0)) / TD)}
    return None


def cash_treatment(sid: str) -> str:
    if "__ov_" in sid:
        return "overlay cash earns BIL; base cash as in base record"
    if sid.startswith(CASH_TBILL):
        return "T-bill/BIL"
    if sid.startswith("portfolio_"):
        return "mixed (components differ)"
    return "none"


def main() -> None:
    spy, qqq = close_returns("SPY"), close_returns("QQQ")
    cal_us, cal_dax = calendar("SPY"), calendar("_iGDAXI")
    recs = load_records()
    ids = sorted({s for _, s in recs})
    print(f"{len(recs)} records, {len(ids)} distinct ids "
          f"({sum('__ov_' not in i for i in ids)} strategies, "
          f"{sum('__ov_' in i for i in ids)} overlays)")

    # first pass: headline total-return Sharpe per id (needed for the portfolio trial list)
    info: dict = {}
    for run, sid in recs:
        d = pd.read_csv(SNAP / run / sid / "returns.csv", parse_dates=["date"]).set_index("date")
        h = head_mask(d)
        ps = {"point_sharpe": sharpe(d.loc[h, "ret"].to_numpy())}
        info[(run, sid)] = ps
        if run != "local-2026-12-21-lag1":
            info[sid] = ps

    pooled_vix, pooled_sector = [], []
    for run, sid in recs:
        s = rj(SNAP / run / sid / "sensitivity.json")
        if s is None:
            continue
        v = [r["is"] for r in s["rows"] if r.get("is") is not None]
        if "__ov_" in sid or sid.startswith("vix_"):
            pooled_vix += v
        if sid.startswith("sector_rel"):
            pooled_sector += v

    out = []
    base_frames = {}
    for run, sid in recs:
        out.append(one_record(run, sid, spy, qqq, cal_us, cal_dax, info, pooled_vix,
                              pooled_sector, base_frames))
        r = out[-1]
        print(f"{run:24s} {sid:34s} pub {r['published'].get('point')!s:>8.8} "
              f"rec {r['recomputed']['point']:+.4f} flags {len(r['flags'])}")

    meta = {
        "method": {
            "n_boot": N_BOOT, "mean_block_days": BLOCK, "seed": SEED, "annualisation": TD,
            "std_ddof": 1,
            "dsr": "Bailey & Lopez de Prado 2014; variance = sample variance (ddof=1) of the "
                   "annualised trial values listed in trial_source, divided by 252; "
                   "'null' variance = 1/(T-1) per day (Sharpe estimator variance under no skill)",
            "bootstrap_flag_threshold": 0.1,
        },
        "pooled_vix_trials": len(pooled_vix), "pooled_sector_rows": len(pooled_sector),
        "n_records": len(out), "n_ids": len(ids),
        "registry_rows": [],
        "records": out,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():                  # keep the look-ahead probe results (lookahead_probe.py)
        prev = json.loads(OUT.read_text()).get("lookahead_probe")
        if prev:
            meta["lookahead_probe"] = prev
    OUT.write_text(json.dumps(meta, indent=1, default=float) + "\n")
    print("written", OUT)


def head_mask(d: pd.DataFrame) -> pd.Series:
    oos = d["oos"] == 1
    ho = d["holdout"] == 1
    if ho.any():
        return oos & ~ho
    if oos.any():
        return oos
    return pd.Series(True, index=d.index)


def one_record(run, sid, spy, qqq, cal_us, cal_dax, info, pooled_vix, pooled_sector,
               base_frames) -> dict:
    d0 = SNAP / run / sid
    summ, meta = rj(d0 / "summary.json"), rj(d0 / "meta.json")
    raw = pd.read_csv(d0 / "returns.csv", parse_dates=["date"])
    d = raw.set_index("date")
    flags: list[str] = []
    notes: list[str] = []

    metric = summ["metric"]
    bench_name = summ.get("benchmark")
    b = None
    if metric == "information_ratio":
        src = {"SPY": spy, "QQQ": qqq}[bench_name]
        b = src.reindex(d.index)
        if b.isna().any():
            flags.append(f"benchmark_missing_on_{int(b.isna().sum())}_days (set to 0)")
            b = b.fillna(0.0)

    def series(col, mask):
        x = d.loc[mask, col]
        return (x - b[mask]).to_numpy() if b is not None else x.to_numpy()

    hm, ho = head_mask(d), d["holdout"] == 1
    x = series("ret", hm)
    rec: dict = {"point": sharpe(x), "n_days": int(hm.sum()),
                 "start": str(d.index[hm][0].date()), "end": str(d.index[hm][-1].date()),
                 "cagr": cagr(d.loc[hm, "ret"]), "vol": float(d.loc[hm, "ret"].std() * np.sqrt(TD)),
                 "sharpe_total": sharpe(d.loc[hm, "ret"]),
                 "max_dd": max_dd(d.loc[hm, "ret"]),
                 "max_dd_without_start_point": max_dd(d.loc[hm, "ret"], from_start=False),
                 "avg_exposure": float(d.loc[hm, "exposure"].mean()) if "exposure" in d else None}
    lo, hi = stationary_boot(x)
    rec["lo"], rec["hi"] = lo, hi
    rec["auto_block_days"] = auto_block(x)
    rec["lo_auto"], rec["hi_auto"] = stationary_boot(x, block=rec["auto_block_days"])
    rec["double_cost"] = sharpe(series("ret_2x", hm)) if "ret_2x" in d else None
    if ho.any():
        xh = series("ret", ho)
        rec["holdout_point"] = sharpe(xh)
        rec["holdout_lo"], rec["holdout_hi"] = stationary_boot(xh)
        rec["holdout_lo_auto"], rec["holdout_hi_auto"] = stationary_boot(xh, block=auto_block(xh))
        rec["holdout_n"] = int(ho.sum())
        rec["holdout_cagr"] = cagr(d.loc[ho, "ret"])
        rec["holdout_max_dd"] = max_dd(d.loc[ho, "ret"])
        rec["holdout_double_cost"] = sharpe(series("ret_2x", ho)) if "ret_2x" in d else None

    pub = {k: summ.get(k) for k in ("metric", "benchmark", "point", "lo", "hi", "double_cost",
                                    "deflated_sharpe", "n_trials", "verdict", "period", "lag")}
    pho = summ.get("holdout") or {}
    pub.update(holdout_point=pho.get("point"), holdout_lo=pho.get("lo"), holdout_hi=pho.get("hi"),
               holdout_period=pho.get("period"))
    diff = {k: (rec[k] - pub[k]) for k in ("point", "lo", "hi", "double_cost", "holdout_point",
                                           "holdout_lo", "holdout_hi")
            if pub.get(k) is not None and rec.get(k) is not None}
    for k in ("point", "double_cost", "holdout_point"):
        if k in diff and abs(diff[k]) > 0.005:
            flags.append(f"mismatch_{k}: published {pub[k]:.4f} recomputed {rec[k]:.4f}")
    for k in ("lo", "hi", "holdout_lo", "holdout_hi"):
        if k in diff and abs(diff[k]) > 0.1:
            flags.append(f"ci_differs_{k}: published {pub[k]:.3f} recomputed(21d) {rec[k]:.3f} "
                         f"recomputed(auto block) {rec[k + '_auto']:.3f}")
    if pub.get("double_cost") is None and "ret_2x" in d:
        flags.append(f"double_cost_not_published (recomputed {rec['double_cost']:+.3f})")

    # period and holdout flags
    per = summ.get("period") or [None, None]
    if per[0] and (abs((pd.Timestamp(per[0]) - pd.Timestamp(rec['start'])).days) > 5
                   or abs((pd.Timestamp(per[1]) - pd.Timestamp(rec['end'])).days) > 5):
        flags.append(f"period_mismatch: summary {per} vs headline days "
                     f"{rec['start']}..{rec['end']}")
    if ho.any():
        if int((d.loc[ho, "oos"] != 1).sum()):
            flags.append("holdout_rows_with_oos_0")
        first_ho = str(d.index[ho][0].date())
        hp = pho.get("period")
        if hp and abs((pd.Timestamp(hp[0]) - pd.Timestamp(first_ho)).days) > 5:
            flags.append(f"holdout_period_mismatch: {hp[0]} vs first holdout row {first_ho}")
        if not pho:
            flags.append("holdout_rows_but_no_holdout_block_in_summary")
    else:
        post = hm & (d.index >= "2022-01-01")
        if post.any():
            notes.append(f"headline_includes_{int(post.sum())}_days_from_2022 (no holdout flags; "
                         f"not comparable with records whose headline stops at 2021)")
            pre = hm & (d.index < "2022-01-01")
            late = hm & (d.index >= "2022-01-01")
            rec["point_to_2021"] = sharpe(series("ret", pre))
            rec["point_from_2022"] = sharpe(series("ret", late))

    # data integrity
    if raw["date"].duplicated().any():
        flags.append(f"duplicated_dates: {int(raw['date'].duplicated().sum())}")
    if not raw["date"].is_monotonic_increasing:
        flags.append("dates_not_sorted")
    num = raw.drop(columns="date")
    cols_nan = [c for c in num.columns if num[c].isna().any()]
    if cols_nan:
        flags.append(f"nan_in: {cols_nan}")
    if np.isinf(num.to_numpy(float)).any():
        flags.append("inf_values")
    cal = cal_dax if sid in DAX_IDS else cal_us
    win = cal[(cal >= d.index[0]) & (cal <= d.index[-1])]
    missing, extra = win.difference(d.index), d.index.difference(cal)
    rec["calendar_missing_days"], rec["calendar_extra_days"] = len(missing), len(extra)
    if len(missing) or len(extra):
        msg = (f"calendar({'DAX' if sid in DAX_IDS else 'SPY'}): {len(missing)} missing, "
               f"{len(extra)} extra")
        if sid.startswith("portfolio_"):
            msg += " (books include DAX days)"
        (flags if sid not in DAX_IDS else notes).append(msg)
    if "exposure" in d:
        z = int(((d["ret"] == 0) & (d["exposure"] > 1e-9))[hm | ho].sum())
        nz = int(((d["ret"] != 0) & (d["exposure"] <= 1e-9))[hm | ho].sum())
        rec["days_ret0_with_exposure"], rec["days_ret_nonzero_without_exposure"] = z, nz
        if z > 0.01 * len(d):
            flags.append(f"ret_zero_with_exposure_on_{z}_days")
    if "ret_2x" in d:
        v = d["ret"] - d["ret_2x"]
        rec["days_ret2x_above_ret"] = int((v < -1e-10).sum())
        rec["worst_ret2x_above_ret"] = float(-v.min())
        if rec["days_ret2x_above_ret"]:
            flags.append(f"ret_2x_above_ret_on_{rec['days_ret2x_above_ret']}_days "
                         f"(max {rec['worst_ret2x_above_ret']:.2e})")
    if "ret_gross" in d:
        v = d["ret_gross"] - d["ret"]
        rec["days_ret_above_gross"] = int((v < -1e-10).sum())
        if rec["days_ret_above_gross"]:
            flags.append(f"ret_above_ret_gross_on_{rec['days_ret_above_gross']}_days "
                         f"(max {float(-v.min()):.2e})")
    else:
        notes.append("no ret_gross column")

    # lag metadata
    lag_s, lag_m = summ.get("lag"), (meta or {}).get("lag")
    rec["lag_summary"], rec["lag_meta"] = lag_s, lag_m
    ex = (meta or {}).get("execution")
    rec["execution_text"] = ex
    if lag_s is None:
        flags.append("lag_field_absent_in_summary" + (" (meta/caveats say lag 1)" if
                     (ex and "lag 1" in ex.lower()) or (ex and "t-1" in ex) or
                     any("Lag 1" in c for c in summ.get("caveats", [])) else ""))

    # comparable excess-over-cash Sharpe
    rf = tbill_daily(d.index)
    cash = cash_treatment(sid)
    rec["cash"] = cash
    if cash.startswith("T-bill") or cash.startswith("overlay"):
        rec["excess_sharpe"] = sharpe((d["ret"] - rf)[hm])
        rec["excess_basis"] = "ret - T-bill"
    elif sid in MARKET_NEUTRAL or sid in INTRADAY:
        rec["excess_sharpe"] = rec["sharpe_total"]
        rec["excess_basis"] = "ret (self-financing / intraday, idle cash earns nothing)"
    elif cash == "none" and "exposure" in d:
        rec["excess_sharpe"] = sharpe((d["ret"] - d["exposure"] * rf)[hm])
        rec["excess_basis"] = "ret - exposure x T-bill (idle cash earns nothing)"
    else:
        rec["excess_sharpe"] = None
        rec["excess_basis"] = "not determinable from the record"

    # costs.json
    costs = rj(d0 / "costs.json")
    if costs:
        res = []
        for e in costs:
            mult = e.get("cost_mult")
            res.append((e.get("bps_per_side"), mult, e.get("sharpe"), e.get("cagr")))
        base_bps = 2 if sid.startswith("meanrev_etf") and "__ov_" not in sid else 5
        ref = None
        for bps, mult, sh, cg in res:
            if mult == 1 or (mult is None and bps == base_bps):
                ref = (sh, cg)
        if ref:
            rec["costs_base_sharpe_published"] = ref[0]
            rec["costs_base_cagr_published"] = ref[1]
            if ref[0] is not None and abs(ref[0] - rec["sharpe_total"]) > 0.005:
                flags.append(f"costs.json base sharpe {ref[0]:.4f} vs recomputed "
                             f"{rec['sharpe_total']:.4f}")
            if ref[1] is not None and abs(ref[1] - rec["cagr"]) > 0.002:
                flags.append(f"costs.json base cagr {ref[1]:.4f} vs recomputed {rec['cagr']:.4f}")
        elif meta is not None:
            notes.append("costs.json has no entry at the base cost")

    # overlays: vs_base
    vs = summ.get("vs_base")
    if vs:
        base_id = summ["parent"]
        bd = base_frames.get(base_id)
        if bd is None:
            bd = pd.read_csv(SNAP / "local-2026-12-14" / base_id / "returns.csv",
                             parse_dates=["date"]).set_index("date")
            base_frames[base_id] = bd
        br = bd["ret"].reindex(d.index)
        for tag, mask in (("dev", hm), ("holdout", ho)):
            pairs = {"sharpe_base": sharpe(br[mask]), "sharpe_over": sharpe(d.loc[mask, "ret"]),
                     "dd_base": max_dd(br[mask], False),
                     "dd_over": max_dd(d.loc[mask, "ret"], False),
                     "cagr_base": cagr(br[mask]), "cagr_over": cagr(d.loc[mask, "ret"])}
            for k, v in pairs.items():
                pv = vs[tag].get(k)
                if pv is not None and abs(pv - v) > (0.005 if "sharpe" in k else 0.002):
                    flags.append(f"vs_base.{tag}.{k}: published {pv:.4f} recomputed {v:.4f}")
        rec["base_record"] = f"local-2026-12-14/{base_id} (lag 0)"

    # lag comparison of the lag-1 reruns
    lc = rj(d0 / "lag_comparison.json")
    if lc and "lag1" in lc:
        for tag, mask in (("headline", hm), ("holdout", ho)):
            p = lc["lag1"].get(tag) or {}
            for k, v in (("sharpe", sharpe(d.loc[mask, "ret"])), ("cagr", cagr(d.loc[mask, "ret"])),
                         ("max_dd", max_dd(d.loc[mask, "ret"], False))):
                if k in p and p[k] is not None and abs(p[k] - v) > 0.005:
                    flags.append(f"lag_comparison.lag1.{tag}.{k}: published {p[k]:.4f} "
                                 f"recomputed {v:.4f}")

    # deflated Sharpe
    trials, src = trial_sharpes(run, sid, info)
    n_own = summ.get("n_trials")
    dsr = {"published": summ.get("deflated_sharpe"), "n_trials_own": n_own,
           "trial_source": src, "n_trial_values": len(trials)}
    var_null = 1.0 / (len(x) - 1)
    if n_own:
        dsr["own_null_var"] = deflated_sharpe(x, n_own, var_null)
        dsr["n5000_null_var"] = deflated_sharpe(x, N_PROGRAMME, var_null)
    if len(trials) >= 3 and n_own:
        v = float(np.var(trials, ddof=1)) / TD
        dsr["trial_var_annual"] = v * TD
        dsr["own"] = deflated_sharpe(x, n_own, v)
        dsr["n5000"] = deflated_sharpe(x, N_PROGRAMME, v)
        v0 = float(np.var(trials, ddof=0)) / TD
        dsr["own_ddof0"] = deflated_sharpe(x, n_own, v0)
    else:
        notes.append("no trial Sharpes in the files: deflated Sharpe only with the null variance")
    pool = None
    if "__ov_" in sid or sid.startswith("vix_"):
        pool = pooled_vix
    elif sid.startswith("sector_rel"):
        pool = pooled_sector
    if pool and n_own:
        v = float(np.var(pool, ddof=1)) / TD
        dsr["pooled_family_var_annual"] = v * TD
        dsr["own_pooled_var"] = deflated_sharpe(x, n_own, v)
        dsr["n5000_pooled_var"] = deflated_sharpe(x, N_PROGRAMME, v)
    basis = published_basis(run, sid, summ, d, hm, n_own, trials)
    if basis:
        dsr["published_basis"] = basis
    pv = dsr.get("published")
    if pv is not None and dsr.get("own") is not None:
        cand = [dsr["own"], dsr.get("own_ddof0"), dsr.get("own_pooled_var")]
        if min(abs(pv - c) for c in cand if c is not None) > 0.05:
            tag = ("dsr_computed_on_in_sample_series" if basis else
                   "dsr_not_reproduced_from_files")
            flags.append(f"{tag}: published {pv:.3f}, on the headline series "
                         f"{dsr['own']:.3f} (ddof1) / {dsr['own_ddof0']:.3f} (ddof0)"
                         + (f"; reproduced {basis['value']:.3f} on {basis['series']}"
                            if basis else ""))
    rec["dsr"] = dsr

    # rule 9 (docs/RESULTS.md): pass only if interval above zero, survives double cost, DSR>=0.95
    cond = {"lo_above_0": bool((pub.get("lo") or -1) > 0),
            "double_cost_positive": bool((pub.get("double_cost") if pub.get("double_cost")
                                          is not None else (rec["double_cost"] or -1)) > 0),
            "dsr_ge_095": bool((pub.get("deflated_sharpe") or 0) >= 0.95)}
    rec["rule9"] = {**cond, "all_three": all(cond.values()), "verdict": pub["verdict"]}
    if pub["verdict"] == "pass" and not all(cond.values()):
        flags.append("verdict_pass_violates_rule9")
    if all(cond.values()) and pub["verdict"] != "pass":
        notes.append(f"meets all three rule-9 conditions but verdict is '{pub['verdict']}' "
                     f"(rule 9 says 'only if': not a violation; extra criteria or other labels)")
    return {"run": run, "id": sid, "published": pub, "recomputed": rec, "difference": diff,
            "flags": flags, "notes": notes}


if __name__ == "__main__":
    sys.exit(main())
