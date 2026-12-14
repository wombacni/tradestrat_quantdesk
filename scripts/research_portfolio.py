"""The desk's strategy book: combine five out-of-sample research records into one portfolio.

    .venv/bin/python scripts/research_portfolio.py

Design (components, three weighting schemes, windows, costs, statistics) is fixed in
``config/research/portfolio.yaml``, written before any combined result was computed. Reads the
components' ``returns.csv`` (column ``ret``, days with ``oos`` = 1 only) and SPY, QQQ, IEF
adjusted closes from the local store (read only, never written, benchmark series never saved).
Writes the record ``history/snapshots/local-2026-12-14/portfolio_multi/`` (P2 headline; P1, P3
in ``sensitivity.json``) plus ``components.json``. Reusable code: ``quantdesk/portfolio.py``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import portfolio as pf  # noqa: E402
from quantdesk import store  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.report import read_record, write_record  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "research" / "portfolio.yaml").read_text())
RUN = CFG["run"]
RUN_DATE = RUN.removeprefix("local-")
OUT = ROOT / "history" / "snapshots" / RUN / CFG["record_id"]
HOLDOUT_START = pd.Timestamp("2022-01-01")
DEV_END = pd.Timestamp("2021-12-31")
SCHEMES = {
    "P1": ("equal", None),
    "P2": ("inverse_vol", None),
    "P3": ("inverse_vol", ["mom_ndx", "mom_sp", "etf_rev"]),
}
STRESS = {
    "2008 crisis (2008-09-01 to 2009-03-09)": ("2008-09-01", "2009-03-09"),
    "2020 crash (2020-02-19 to 2020-03-23)": ("2020-02-19", "2020-03-23"),
    "2022 bear (2022-01-03 to 2022-10-12)": ("2022-01-03", "2022-10-12"),
}
N_BOOT = 2000


def _git(*a) -> str | None:
    try:
        return subprocess.run(
            ["git", *a], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def sl(s, a=None, b=None):
    """Slice a Series or DataFrame by inclusive dates."""
    out = s
    if a is not None:
        out = out[out.index >= pd.Timestamp(a)]
    if b is not None:
        out = out[out.index <= pd.Timestamp(b)]
    return out


def ci(r: pd.Series) -> dict:
    r = r.dropna()
    s = va.sharpe_ci(r, n_boot=N_BOOT)
    return {"sharpe": s["sharpe"], "lo": s["lo"], "hi": s["hi"], "n": len(r)}


def stats(r: pd.Series, bench: pd.Series | None = None) -> dict:
    """Level statistics, Sharpe interval and, with ``bench``, the relative statistics."""
    r = r.dropna()
    out = pf.perf(r)
    c = ci(r)
    out["sharpe_lo"], out["sharpe_hi"] = c["lo"], c["hi"]
    if bench is not None:
        b = bench.reindex(r.index).fillna(0.0)
        ir = ci(r - b)
        out["ir"], out["ir_lo"], out["ir_hi"] = ir["sharpe"], ir["lo"], ir["hi"]
        out.update({f"{k}_vs_spy": v for k, v in pf.alpha_beta(r, b).items()})
        bp = pf.perf(b)
        out["bench_sharpe"], out["bench_cagr"] = bp["sharpe"], bp["cagr"]
        out["bench_vol"], out["bench_max_dd"] = bp["vol"], bp["max_dd"]
    return out


def sharpe_diff(a: pd.Series, b: pd.Series, seed: int = 1) -> dict:
    """Paired stationary bootstrap of Sharpe(a) - Sharpe(b) on their common days."""
    d = pd.concat([a, b], axis=1, keys=["a", "b"]).dropna()
    x = d.to_numpy(dtype=float)
    n = len(x)
    blk = va.auto_block_length(x[:, 0] - x[:, 1])
    rng = np.random.default_rng(seed)
    idx = va.stationary_bootstrap_indices(n, N_BOOT, blk, rng)
    xa, xb = x[:, 0][idx], x[:, 1][idx]
    with np.errstate(divide="ignore", invalid="ignore"):
        sa = xa.mean(axis=1) / xa.std(axis=1, ddof=1)
        sb = xb.mean(axis=1) / xb.std(axis=1, ddof=1)
    diff = (sa - sb) * np.sqrt(252)
    pt = (x[:, 0].mean() / x[:, 0].std(ddof=1) - x[:, 1].mean() / x[:, 1].std(ddof=1)) * np.sqrt(
        252
    )
    return {
        "diff": float(pt),
        "lo": float(np.quantile(diff, 0.025)),
        "hi": float(np.quantile(diff, 0.975)),
        "n": n,
    }


def load_components():
    rets, oos, rets2, recs = {}, {}, {}, {}
    for k, v in CFG["components"].items():
        rec = read_record(ROOT / v["record"])
        d = rec["returns"]
        rets[k], oos[k], rets2[k] = d["ret"], d["oos"], d["ret_2x"]
        recs[k] = rec
    return rets, oos, rets2, recs


def load_benchmarks() -> dict[str, pd.Series]:
    px = store.read_daily(["SPY", "QQQ", "IEF"], fields=["close"])["close"]
    r = px.pct_change().dropna(how="all")
    spy, qqq, ief = r["SPY"], r["QQQ"], r["IEF"]
    ix = spy.index.intersection(ief.index)
    b6040 = pf.monthly_rebalanced(spy.reindex(ix), ief.reindex(ix), 0.6)
    return {"SPY": spy, "QQQ": qqq, "6040": b6040}


def main() -> None:
    rets, oos, rets2, recs = load_components()
    R = pf.component_matrix(rets, oos)
    R2 = pf.component_matrix(rets2, oos)
    bench = load_benchmarks()
    rates = store.read_rates()
    cost = CFG["rules"]["rebalance_cost_bp_per_unit"]
    cost2 = CFG["rules"]["rebalance_cost_double"]

    books, books2 = {}, {}
    for sid, (scheme, members) in SCHEMES.items():
        t = pf.target_weights(R, scheme, members)
        books[sid] = {"targets": t, **pf.run_book(R, t, cost)}
        t2 = pf.target_weights(R2, scheme, members)
        books2[sid] = pf.run_book(R2, t2, cost2)

    p2 = books["P2"]
    ncomp = (p2["weights"] > 0).sum(axis=1)
    a_start = ncomp[ncomp >= 3].index[0]  # window A: first day with >= 3 components in the book
    b_start = p2["active"][p2["active"]].index[0]
    b_starts = {k: books[k]["active"][books[k]["active"]].index[0] for k in SCHEMES}
    last = R.index[-1]
    spy = bench["SPY"].reindex(R.index).fillna(0.0)
    qqq = bench["QQQ"].reindex(R.index).fillna(0.0)
    b6040 = bench["6040"].reindex(R.index).fillna(0.0)

    wins = {
        "A_headline": (a_start, DEV_END),
        "A_holdout": (HOLDOUT_START, last),
        "A_all": (a_start, last),
        "B_union": (b_start, last),
    }

    # ----------------------------------------------------------- unlevered statistics
    res: dict = {"windows": {k: [str(v[0].date()), str(v[1].date())] for k, v in wins.items()}}
    res["schemes"] = {}
    for sid in SCHEMES:
        r, r2 = books[sid]["ret"], books2[sid]["ret"]
        res["schemes"][sid] = {}
        for w, (a, b) in wins.items():
            act = sl(books[sid]["active"], a, b)
            rr = sl(r, a, b)[act]
            s = stats(rr, spy)
            s["double_cost"] = stats(sl(r2, a, b)[act], spy)
            res["schemes"][sid][w] = s
    res["benchmarks"] = {}
    for name, series in (("SPY", spy), ("QQQ", qqq), ("6040", b6040)):
        res["benchmarks"][name] = {}
        for w, (a, b) in wins.items():
            s = stats(sl(series, a, b), spy)
            res["benchmarks"][name][w] = s

    # --------------------------------------------------------------- components alone
    res["components"] = {}
    best_vs = {}
    a, b = wins["A_headline"]
    for c in R.columns:
        res["components"][c] = {}
        for w, (wa, wb) in wins.items():
            x = sl(R[c], wa, wb).dropna()
            res["components"][c][w] = stats(x, spy) if len(x) > 60 else None
        x = sl(R[c], a, b).dropna()
        if len(x) > 60:
            best_vs[c] = {
                "p2_minus_component": sharpe_diff(sl(books["P2"]["ret"], a, b).reindex(x.index), x),
                "p3_minus_component": sharpe_diff(sl(books["P3"]["ret"], a, b).reindex(x.index), x),
            }
    res["sharpe_diff_vs_components_headline"] = best_vs
    res["sharpe_diff_vs_spy"] = {
        sid: {
            w: sharpe_diff(
                sl(books[sid]["ret"], *wins[w])[sl(books[sid]["active"], *wins[w])],
                sl(spy, *wins[w]),
            )
            for w in ("A_headline", "A_holdout", "A_all")
        }
        for sid in SCHEMES
    }

    # -------------------------------------------------------- volatility-matched view
    lev = {}
    res["vol_matched"] = {}
    for sid in SCHEMES:
        L = pf.leverage_path(books[sid]["ret"], books[sid]["active"], spy, cap=2.0)
        lr = pf.apply_leverage(books[sid]["ret"], L, rates, spread=0.005, cost_bp=cost)
        lev[sid] = {"L": L, "ret": lr}
        res["vol_matched"][sid] = {}
        for w, (wa, wb) in wins.items():
            x = sl(lr, wa, wb).dropna()
            if len(x) < 60:
                continue
            s = stats(x, spy)
            Lw = sl(L, wa, wb).dropna()
            s["mean_leverage"] = float(Lw.mean())
            s["share_at_cap"] = float((Lw >= 2.0 - 1e-9).mean())
            s["sharpe_diff_vs_spy"] = sharpe_diff(x, sl(spy, wa, wb))
            res["vol_matched"][sid][w] = s

    # ---------------------------------------------------- correlation, risk, weights
    cm = sl(R, a, b)
    res["correlation"] = {
        "pairwise_headline": cm.corr(min_periods=250).round(3).to_dict(),
        "pairwise_all_oos": R.corr(min_periods=250).round(3).to_dict(),
        "all_five_common": R.dropna().corr().round(3).to_dict(),
        "all_five_common_days": int(len(R.dropna())),
        "all_five_common_span": [str(R.dropna().index[0].date()), str(R.dropna().index[-1].date())],
    }
    res["risk_contribution"] = {}
    res["avg_weight"] = {}
    for sid in SCHEMES:
        res["risk_contribution"][sid] = {}
        res["avg_weight"][sid] = {}
        for w, (wa, wb) in wins.items():
            W = sl(books[sid]["weights"], wa, wb)
            rc = pf.risk_contributions(W, sl(R, wa, wb), sl(books[sid]["ret_gross"], wa, wb))
            res["risk_contribution"][sid][w] = rc.round(4).to_dict()
            res["avg_weight"][sid][w] = W.mean().round(4).to_dict()

    # --------------------------------------------------------------------- stress
    res["stress"] = {}
    for name, (s0, s1) in STRESS.items():
        row = {}
        for sid in ("P2", "P3", "P1"):
            act = sl(books[sid]["active"], s0, s1)
            x = sl(books[sid]["ret"], s0, s1)[act]
            if len(x) < 5:
                row[sid] = None
                continue
            eq = (1 + x).cumprod()
            row[sid] = {
                "return": float(eq.iloc[-1] - 1),
                "max_dd": float((eq / eq.cummax() - 1).min()),
                "days": int(len(x)),
                "coverage": float(len(x) / len(sl(spy, s0, s1))),
                "components": sorted(
                    c for c in R.columns if (sl(books[sid]["weights"], s0, s1)[c] > 0).any()
                ),
            }
        for nm, ser in (("SPY", spy), ("QQQ", qqq), ("6040", b6040)):
            x = sl(ser, s0, s1)
            eq = (1 + x).cumprod()
            row[nm] = {
                "return": float(eq.iloc[-1] - 1),
                "max_dd": float((eq / eq.cummax() - 1).min()),
            }
        res["stress"][name] = row

    # --------------------------------------------------- deflated Sharpe, trial count
    n_comp_trials = sum(v["trials"] for v in CFG["components"].values())
    n_trials = len(SCHEMES) + n_comp_trials
    head = sl(p2["ret"], a, b)[sl(p2["active"], a, b)]
    trial_sr = [res["schemes"][s]["A_headline"]["sharpe"] for s in SCHEMES] + [
        res["components"][c]["A_headline"]["sharpe"]
        for c in R.columns
        if res["components"][c]["A_headline"]
    ]
    dsr = va.deflated_sharpe(head, trial_sr, n_trials=n_trials)
    dsr3 = va.deflated_sharpe(head, trial_sr, n_trials=len(SCHEMES))
    res["deflated_by_scheme"] = {
        sid: va.deflated_sharpe(
            sl(books[sid]["ret"], a, b)[sl(books[sid]["active"], a, b)], trial_sr, n_trials=n_trials
        )
        for sid in SCHEMES
    }
    res["deflated"] = {
        "n_trials": n_trials,
        "dsr": dsr,
        "dsr_schemes_only": dsr3,
        "trial_sharpes_used": trial_sr,
    }

    # ----------------------------------------------------- verdicts and the two records
    scratch = Path("/private/tmp/claude-501/s/939403706260/scratchpad/portfolio/results.json")
    for sid, rid in (("P2", CFG["record_id"]), ("P3", "portfolio_core")):
        write_scheme_record(sid, rid, res, books, books2, R, recs, a, b, last, b_starts[sid])
    comp = components_json(res, books, recs, R)
    (OUT / "components.json").write_text(
        json.dumps(va.json_safe(comp), indent=1, allow_nan=False) + "\n"
    )
    core = OUT.parent / "portfolio_core"
    core_comp = dict(comp)
    core_comp["weights_monthly"] = {"P3": comp["weights_monthly"]["P3"]}
    core_comp["risk_contribution"] = {"P3": comp["risk_contribution"]["P3"]}
    core_comp["avg_weight"] = {"P3": comp["avg_weight"]["P3"]}
    core_comp["vol_matched"] = {"P3": comp["vol_matched"]["P3"]}
    (core / "components.json").write_text(
        json.dumps(va.json_safe(core_comp), indent=1, allow_nan=False) + "\n"
    )
    scratch = Path("/private/tmp/claude-501/s/939403706260/scratchpad/portfolio/results.json")
    scratch.parent.mkdir(parents=True, exist_ok=True)
    scratch.write_text(json.dumps(va.json_safe(res), indent=1, allow_nan=False))
    print("wrote", OUT, OUT.parent / "portfolio_core")


STRESS_META = {k: list(v) for k, v in STRESS.items()}


def decide(h: dict, dsr: float | None, sharpe_point: float) -> str:
    """docs/RESULTS.md section 9 with the information ratio vs SPY as the relative test."""
    if h["ir_lo"] > 0 and h["double_cost"]["ir"] > 0 and (dsr or 0) >= 0.95:
        return "pass"
    if sharpe_point < 0:
        return "loses"
    if h["ir"] < 0:
        return "lags_benchmark"
    if h["ir_lo"] > 0:
        return "inconclusive"
    return "no_edge"


def write_scheme_record(sid, rid, res, books, books2, R, recs, a, b, last, start) -> None:
    core = sid == "P3"
    bk = books[sid]
    ncomp = (bk["weights"] > 0).sum(axis=1)
    h = res["schemes"][sid]["A_headline"]
    ho = res["schemes"][sid]["A_holdout"]
    dsr = res["deflated_by_scheme"][sid]
    n_trials = res["deflated"]["n_trials"]
    ir2x = h["double_cost"]["ir"]
    verdict = decide(h, dsr, h["sharpe"])
    out = pd.DataFrame(
        {
            "ret": bk["ret"],
            "oos": (R.index >= a).astype(int),
            "holdout": (R.index >= HOLDOUT_START).astype(int),
            "exposure": bk["weights"].abs().sum(axis=1),
            "ret_2x": books2[sid]["ret"],
            "n_pos": ncomp,
        }
    )
    out = sl(out, start)
    text = verdict_text(res, sid)
    name = (
        "Core book: momentum and ETF reversal (inverse volatility)"
        if core
        else "Strategy book: momentum, reversal, DAX and pairs (inverse volatility)"
    )
    summary = {
        "id": rid,
        "name": name,
        "family": "portfolio",
        "stage": "research",
        "verdict": verdict,
        "verdict_text": text,
        "metric": "sharpe",
        "benchmark": "SPY",
        "benchmarks": ["QQQ"],
        "universe": (
            "Nasdaq-100 and S&P 500 momentum rotation and index-ETF reversal (out-of-sample "
            "records), monthly inverse-volatility weights"
            if core
            else "Five out-of-sample research records combined: Nasdaq-100 and S&P 500 "
            "momentum rotation, index-ETF reversal, DAX opening range (futures costs), "
            "cointegration pairs; monthly inverse-volatility weights"
        ),
        "point": h["sharpe"],
        "lo": h["sharpe_lo"],
        "hi": h["sharpe_hi"],
        "double_cost": h["double_cost"]["sharpe"],
        "deflated_sharpe": dsr,
        "n_trials": n_trials,
        "period": [str(a.date()), str(b.date())],
        "run_date": RUN_DATE,
        "source": "Component records' returns.csv (days with oos = 1); SPY, QQQ, IEF from the "
        "local store, Yahoo daily bars (adjusted)",
        "holdout": {
            "period": [str(HOLDOUT_START.date()), str(last.date())],
            "point": ho["sharpe"],
            "lo": ho["sharpe_lo"],
            "hi": ho["sharpe_hi"],
            "read_count": 1,
            "information_ratio": ho["ir"],
            "ir_lo": ho["ir_lo"],
            "ir_hi": ho["ir_hi"],
        },
        "information_ratio": {
            "point": h["ir"],
            "lo": h["ir_lo"],
            "hi": h["ir_hi"],
            "double_cost": ir2x,
        },
        "alpha_vs_spy_ann": h["alpha_ann_vs_spy"],
        "alpha_t": h["alpha_t_vs_spy"],
        "beta_vs_spy": h["beta_vs_spy"],
        "caveats": caveats(res, sid),
    }
    if core:
        summary["parent"] = "portfolio_multi"
    members = ["mom_ndx", "mom_sp", "etf_rev"] if core else list(R.columns)
    meta = {
        "command": ".venv/bin/python scripts/research_portfolio.py",
        "run_date": RUN_DATE,
        "git_sha": _git("rev-parse", "--short", "HEAD"),
        "design": "config/research/portfolio.yaml (pre-registered 2026-12-14T09:04Z, before any "
        "combined result)",
        "data_source": "Component records' returns.csv; SPY, QQQ, IEF adjusted closes from the "
        "local store (in memory only, not saved)",
        "returns_source": f"{sid} (inverse volatility, monthly) unlevered, net of component "
        "costs and 5 bp per unit of weight traded between components",
        "components": {
            k: {
                "record": CFG["components"][k]["record"],
                "run_date": recs[k]["summary"].get("run_date"),
                "id": recs[k]["summary"]["id"],
                "first_oos_day": str(R[k].dropna().index[0].date()),
                "trials": CFG["components"][k]["trials"],
                "command": recs[k]["meta"].get("command"),
            }
            for k in members
        },
        "windows": res["windows"],
        "stress_windows": STRESS_META,
        "record_flags": "oos = 1 from the first day three components are in the P2 book "
        f"({a.date()}); holdout = 1 from 2022-01-01. Days before the book's first weights are not "
        "in the file; earlier days in the file (oos = 0) are the full-union view with fewer "
        "components",
        "cash": "Idle cash is not modelled: the book is fully allocated among available "
        "components; the components handle their own cash. The volatility-matched view earns the "
        "T-bill rate on unlevered cash and pays T-bill + 0.5% on borrowing.",
        "costs": "Component paths already net of their costs (ret; ret_2x at double). Rebalancing "
        "5 bp per unit of weight traded (10 bp in the double-cost version).",
        "known_biases": [
            "The components were picked after their results were seen: the combination is "
            "optimistic (selection bias), and its deflated Sharpe counts only the trials we "
            "know of",
            "Inherits each component's biases: survivorship (no delisted stocks) in the momentum "
            "books" + ("" if core else " and pairs, CFD quote instead of the future for the DAX"),
            "Component out-of-sample paths are walk-forward with parameters re-chosen each fold; "
            "the book adds one more layer of choice (scheme) on top",
        ],
    }
    if core:
        meta["vol_matched_levered"] = {
            "label": "LEVERED view, not the record's return path: P3 scaled to SPY's trailing "
            "252-day volatility at month ends, cap 2x, borrowing at T-bill + 0.5%, unlevered "
            "cash at the T-bill rate, 5 bp per unit of leverage changed",
            "windows": {
                w: {
                    k: v
                    for k, v in s.items()
                    if k
                    in (
                        "sharpe",
                        "sharpe_lo",
                        "sharpe_hi",
                        "cagr",
                        "vol",
                        "max_dd",
                        "ir",
                        "ir_lo",
                        "ir_hi",
                        "mean_leverage",
                        "share_at_cap",
                        "bench_cagr",
                        "bench_vol",
                        "sharpe_diff_vs_spy",
                    )
                }
                for w, s in res["vol_matched"]["P3"].items()
            },
        }
    sens = sensitivity(res, a, b, sid if core else None)
    costs = [
        {
            "cost_mult": 1,
            "sharpe": h["sharpe"],
            "cagr": h["cagr"],
            "note": "components at their base cost, 5 bp rebalancing",
        },
        {
            "cost_mult": 2,
            "sharpe": h["double_cost"]["sharpe"],
            "cagr": h["double_cost"]["cagr"],
            "note": "components' ret_2x, 10 bp rebalancing",
        },
    ]
    write_record(OUT.parent / rid, summary, out, meta, sensitivity=sens, costs=costs)
    print(rid, verdict, text)


def f2(x) -> str:
    return "n/a" if x is None else f"{x:+.2f}"


def verdict_text(res: dict, sid: str) -> str:
    h = res["schemes"][sid]["A_headline"]
    ho = res["schemes"][sid]["A_holdout"]
    spy = res["benchmarks"]["SPY"]["A_headline"]
    sd = res["sharpe_diff_vs_spy"][sid]["A_headline"]
    win = res["windows"]["A_headline"]
    lead = (
        f"{win[0]} to {win[1]}: Sharpe {h['sharpe']:.2f} [{h['sharpe_lo']:.2f}, "
        f"{h['sharpe_hi']:.2f}] against SPY {spy['sharpe']:.2f} (difference {f2(sd['diff'])}, "
        f"interval {f2(sd['lo'])} to {f2(sd['hi'])}); CAGR {h['cagr']:.1%} against SPY "
        f"{spy['cagr']:.1%} at volatility {h['vol']:.1%}; information ratio vs SPY {f2(h['ir'])} "
        f"[{f2(h['ir_lo'])}, {f2(h['ir_hi'])}] ({f2(h['double_cost']['ir'])} at double cost). "
        f"Holdout 2022 onward: Sharpe {ho['sharpe']:.2f}, IR {f2(ho['ir'])} "
        f"[{f2(ho['ir_lo'])}, {f2(ho['ir_hi'])}]. Deflated Sharpe "
        f"{res['deflated_by_scheme'][sid]:.2f} with {res['deflated']['n_trials']} trials. "
    )
    if sid == "P2":
        w = res["avg_weight"]["P2"]["A_headline"]["pairs"]
        return (
            "Effectively a pairs book because of the weighting rule: inverse volatility gives the "
            f"cointegration pairs {w:.0%} of the weight, so it earns almost nothing. "
            + lead
            + "It does not lose money; it trails SPY on return. The components were chosen after "
            "their results were seen, so this is optimistic."
        )
    return (
        "P3 of the pre-registered schemes (inverse volatility over Nasdaq-100 momentum, S&P 500 "
        "momentum and index-ETF reversal), promoted to its own record after P2 turned out to be "
        "95% pairs. " + lead + "The components were chosen after their results were seen, so "
        "this is optimistic."
    )


def caveats(res: dict, sid: str = "P2") -> list[str]:
    start = res["windows"]["A_headline"][0]
    n = res["deflated"]["n_trials"]
    out = [
        "Selection bias: the components were picked after their results were seen; the "
        f"combination is optimistic. The deflated Sharpe counts {n} trials (3 schemes plus the "
        "components' own trials) and is a lower bound, since other records were looked at and "
        "not used",
    ]
    if sid == "P3":
        out.append(
            "Promoted to its own record after seeing that P2 (the headline of portfolio_multi) is "
            "95% pairs by weight. P3 was one of the three pre-registered schemes (config/research/"
            "portfolio.yaml), but being singled out after the P2 result makes it a selected "
            "outcome; its deflated Sharpe uses the same trial count as P2's"
        )
    else:
        out.append(
            "Weights are inverse volatility: the cointegration pairs stream has about 2% gross "
            "exposure and very low volatility, so it takes 95% of the P2 weight and the book is "
            "effectively a pairs book; P3 (momentum and reversal only) is the record "
            "portfolio_core"
        )
    out += [
        f"Headline window starts {start}, the first day three components are in the P2 book (a "
        "component enters after 126 out-of-sample days); the full union from 2004 (fewer "
        "components) is in sensitivity.json and components.json",
        "The 2022-2026 holdout belongs to the momentum and reversal components and was read "
        "before by each of them"
        + (" (DAX holdout 2024 onward read twice)" if sid != "P3" else "")
        + "; the book's read is not an independent test of those components",
        "The volatility-matched view is levered (cap 2x, T-bill + 0.5% on borrowing)"
        + ("; the cap binds, so the book does not reach SPY's volatility" if sid != "P3" else ""),
        "Inherited biases: survivorship (no delisted stocks) in the momentum books"
        + (
            " and pairs, the DAX series is a CFD quote traded at assumed futures costs"
            if sid != "P3"
            else ""
        ),
    ]
    return out


def sensitivity(res: dict, a, b, only: str | None = None) -> dict:
    rows = []
    for sid in [only] if only else SCHEMES:
        for view in ("unlevered", "vol_matched"):
            src = res["schemes"][sid] if view == "unlevered" else res["vol_matched"][sid]
            h = src.get("A_headline")
            ho = src.get("A_holdout")
            un = src.get("B_union")
            if not h:
                continue
            rows.append(
                {
                    "params": {"scheme": sid, "view": view},
                    "is": un["sharpe"] if un else None,
                    "oos": h["sharpe"],
                    "cagr": h["cagr"],
                    "max_dd": h["max_dd"],
                    "vol": h["vol"],
                    "ir_vs_spy": h["ir"],
                    "ir_lo": h["ir_lo"],
                    "ir_hi": h["ir_hi"],
                    "holdout_sharpe": ho["sharpe"] if ho else None,
                    "holdout_ir": ho["ir"] if ho else None,
                    "trades": None,
                }
            )
    return {
        "metric": "sharpe",
        "period": [str(a.date()), str(b.date())],
        "axes": {
            "scheme": [only] if only else ["P1", "P2", "P3"],
            "view": ["unlevered", "vol_matched"],
        },
        "rows": rows,
        "chosen": {"scheme": only or "P2", "view": "unlevered"},
        "n_trials_total": res["deflated"]["n_trials"],
        "note": "is = Sharpe over the full union window (every day the book holds a component, "
        "from 2004, fewer components early); oos = Sharpe over the headline window (at least "
        "three components in the P2 book, development period). P1 equal weight, P2 inverse "
        "volatility (headline of portfolio_multi), P3 inverse volatility without DAX and pairs "
        "(portfolio_core). vol_matched = LEVERED view (SPY's trailing volatility, cap 2x, "
        "financing T-bill + 0.5%), not the record's return path",
    }


def components_json(res: dict, books: dict, recs: dict, R: pd.DataFrame) -> dict:
    weights = {}
    for sid in SCHEMES:
        t = books[sid]["targets"]
        t = t[(t > 0).any(axis=1)]
        weights[sid] = {
            "columns": list(t.columns),
            "dates": [d.strftime("%Y-%m-%d") for d in t.index],
            "rows": t.round(4).to_numpy().tolist(),
            "note": "target weights decided at each month end, applied from the next day",
        }
    return {
        "components": {
            k: {
                "record_id": recs[k]["summary"]["id"],
                "record": CFG["components"][k]["record"],
                "run_date": recs[k]["summary"].get("run_date"),
                "trials": CFG["components"][k]["trials"],
                "first_oos_day": str(R[k].dropna().index[0].date()),
                "last_day": str(R[k].dropna().index[-1].date()),
            }
            for k in R.columns
        },
        "weights_monthly": weights,
        "correlation": res["correlation"],
        "risk_contribution": res["risk_contribution"],
        "avg_weight": res["avg_weight"],
        "stress": res["stress"],
        "windows": res["windows"],
        "vol_matched": {
            sid: {
                w: {
                    k: v
                    for k, v in s.items()
                    if k in ("sharpe", "cagr", "vol", "max_dd", "mean_leverage", "share_at_cap")
                }
                for w, s in d.items()
            }
            for sid, d in res["vol_matched"].items()
        },
        "deflated": res["deflated"],
    }


if __name__ == "__main__":
    main()
