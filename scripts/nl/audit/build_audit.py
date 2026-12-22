# ruff: noqa: E501, E741
"""Builds audit/audit.json and fills the tables of audit/AUDIT.md (between <!-- T:name --> and <!-- /T -->) from the measured
JSON files. Only VERDICT below is hand-written (judgement)."""
import json
import re
from pathlib import Path

import numpy as np
from streams import SPEC

A = Path(__file__).resolve().parents[3] / "docs/research/next-level/audit"
J = {n: json.load(open(A / f"{n}.json")) for n in ("analysis", "recompute_headlines", "rederive_momentum", "rederive_reversal", "second_check")}
O = J["analysis"]
LIVE = "meanrev_etf_opt@15:40"
# verdict: improve = worth work; hold = keep the record, no work; retire. (judgement, reasons in the row)
V = {
    LIVE: ("improve", "Best 10 days give all of the alpha, 2020 and 2022 give 96%; tested on SPY and QQQ only, the live book adds IWM and DIA and reads the IEX feed", "Keep as one fixed ensemble at 15:40; log IEX against consolidated prices"),
    "mom_rot_ndx100": ("improve", "Five names, 44% volatility in 2022-26, top 5 names 68% of the holdout gain, survivorship before 2019", "Merge with mom_rot_sp500 into one broad, tranched, risk-scaled book"),
    "mom_rot_sp500": ("improve", "Same bet as ndx100; level with SPY only on its own rebalance day (3rd best of 21)", "Merge, spread the rebalance over the month"),
    "dual_momentum_etf": ("improve", "A SPY trend rule in disguise (trend beta 0.33, t 7.5); one asset at a time; alpha gone once trend is counted", "Replace by a diversified trend book"),
    "portfolio_core": ("improve", "63% of its weight sits in a sleeve that is 19% invested and earns no interest; two of three parts are the same bet", "Rebuild with separate risk sources and interest on cash"),
    "mom_rot_sectors": ("hold", "Momentum beta 0.52 and nothing left; ETF list chosen with hindsight", "No work; drop from paper when a better book exists"),
    "orb_dax_futures": ("hold", "Best alpha t of all (1.96), about what the luckiest of 30 would show; CFD quotes, cannot be traded on Alpaca", "Only with a futures broker and an unseen market"),
    "open_eu_orb": ("hold", "Same rule as orb_dax_futures at CFD costs; negative at double cost", "Keep one of the two records"),
    "pairs_coint": ("hold", "0.1% a year at 2% exposure; same-close fill; no gain since 2022", "No work"),
    "portfolio_multi": ("retire", "97% pairs by weight, 0.6% volatility, earns almost nothing", "Remove"),
    "meanrev_etf_opt": ("retire", "Lag-1 form loses the effect in 2011-21; only the 15:40 form is worth keeping", "Replace the record by the 15:40 rule"),
    "meanrev_index_etf": ("retire", "Published Sharpe 0.78 needs the closing price it fills at; alpha 0.0% at lag 1", "Replace by the 15:40 rule"),
    "meanrev_etf_fresh": ("retire", "Sharpe 0.73 becomes 0.00 at lag 1: no edge on 22 other ETFs", "Close"),
    "meanrev_etf_book": ("retire", "Sharpe 0.59 becomes 0.0 at lag 1, alpha -4.4% (t -2.0)", "Close"),
    "sector_rel_resid_mom": ("retire", "SPY with extra steps: R2 0.92, alpha -0.8%; weights not normalised", "Close"),
    "sector_rel_high_leaders": ("retire", "Market beta, alpha -1.7%", "Close"),
    "vix_term_regime": ("retire", "A trend rule (trend beta 0.35, t 13); alpha -3.5% since 2022, drawdown larger than SPY", "Close"),
    "vix_spike_spy": ("retire", "15 episodes; -39% in 2008", "Close"),
    "vix_vrp_spy": ("retire", "Beta 0.68 and no alpha", "Close"),
    "sector_rel_reversal_monthly": ("retire", "No gross edge", "Close"),
    "sector_rel_reversal_event": ("retire", "No gross edge, 3 positions", "Close"),
    "sector_rel_reversal_conditioned": ("retire", "No gross edge", "Close"),
    "resid_reversal_sp500": ("retire", "Costs exceed the gross return", "Close"),
    "pairs_distance": ("retire", "Loses after cost", "Close"),
    "open_us_orb": ("retire", "No edge on QQQ or SPY", "Close"),
    "pullback_stocks_st": ("retire", "95% SPY; the stock part subtracts", "Close"),
    "swing_ndx100": ("retire", "6% invested, no alpha", "Close"),
    "swing_sp500": ("retire", "Loses since 2022 (Sharpe -0.70)", "Close"),
    "qm_breakout": ("retire", "Loses before costs", "Close"),
    "qm_episodic_pivot": ("retire", "Same-close fill, outlier trades, loses since 2024", "Close"),
    "qm_parabolic_short": ("retire", "Sharpe 0.44 is a same-close fill; -0.20 and -1.08 at lag 1; borrow unknown", "Close"),
}


def r2(x, n=3):
    if isinstance(x, dict):
        return {k: r2(v, n) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [r2(v, n) for v in x]
    return round(x, n) if isinstance(x, float) else x


def pct(p):
    q = 5 * round(p * 20)
    return "<5%" if q < 5 else ">95%" if q > 95 else f"{q}%"


def rng(pr, key):
    v = [pr[n][key] for n in ("base", "skeptical", "open")]
    return min(v), max(v)


rec = {}
for r in J["recompute_headlines"]["records"]:
    rec[r["id"]] = r                                    # records are listed oldest run first; the newest wins


def entry(k):
    live = k == LIVE
    s = O["live_reversal_1540"] if live else O["strategies"][k]
    ver, flaw, act = V[k]
    pr = s["probability"]
    dev, hold = s["dev"], s["hold"]
    vb = lambda w: w["vs_spy" if live else "vs_bench"]  # noqa: E731
    e = {"id": k, "name": "Index-ETF reversal with the 15:40 price (what the live book trades)" if live else SPEC[k][0], "family": "index_reversal" if live else SPEC[k][1],
         "verdict": ver, "main_flaw": flaw, "recommendation": act, "benchmark": "SPY" if live else s["bench"],
         "timing": "price seen at 15:40" if live else {"ok": "tradable as recorded", "lag1": "record not tradable; audit's lag-1 path used", "lag0": "only a same-close path exists: upper bound"}[SPEC[k][5]],
         "holdout_start": "2022" if live or k not in ("open_us_orb", "open_eu_orb", "orb_dax_futures", "qm_breakout", "qm_episodic_pivot", "qm_parabolic_short") else "2024",
         "excess_sharpe": {w: {"value": s[w]["sharpe"], "ci95": s[w]["ci"]} for w in ("dev", "hold")},
         "alpha": {w: {"annual": vb(s[w])["alpha"], "t": vb(s[w])["t"], "beta": list(vb(s[w])["beta"].values())[0]} for w in ("dev", "hold", "all")},
         "probability": {n: {q: v for q, v in p.items()} for n, p in pr.items() if n not in ("evidence", "holdout_check")}, "evidence": pr["evidence"]}
    if not live:
        e |= {"volatility": {w: s[w]["vol"] for w in ("dev", "hold")}, "max_drawdown_excess": {w: s[w]["max_dd"] for w in ("dev", "hold", "all")},
              "min_detectable_sharpe": {"dev": dev["min_detectable_sharpe"], "hold": hold["min_detectable_sharpe"]},
              "six_factor": {q: s["six"][q] for q in ("alpha", "t", "r2", "beta", "beta_t")}, "eight_factor": {q: s["eight"][q] for q in ("alpha", "t", "r2", "beta", "beta_t")},
              "corr_spy": s["corr_spy"], "alpha_vs_core": s.get("vs_core", {}).get("alpha"), "t_vs_core": s.get("vs_core", {}).get("t")}
        q = rec[k]
        e["headline"] = {"run": q["run"], "metric": q["published"]["metric"], "published": q["published"]["point"], "recomputed": q["recomputed"]["point"],
                         "published_ci": [q["published"]["lo"], q["published"]["hi"]], "dsr_published": q["published"]["deflated_sharpe"],
                         "dsr_5000_trials_null_variance": (q["recomputed"].get("dsr") or {}).get("n5000_null_var")}
    return e


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows)])


E = [entry(k) for k in V]
order = {"improve": 0, "hold": 1, "retire": 2}
E.sort(key=lambda e: (order[e["verdict"]], -e["probability"]["base"]["p_ir_gt_0"]))
ov = O["overlays"]
pv = [v["probability"]["base"]["p_ir_gt_0"] for v in ov.values()]


def f(x):
    return f"{x:.2f}".replace("-", "−")


def ci(d):
    return f"{f(d['value'])} [{f(d['ci95'][0])}, {f(d['ci95'][1])}]"


def ap(d):
    return f"{100 * d['annual']:+.1f}% ({f(d['t'])})".replace("-", "−")


T = {}
T["verdicts"] = table(["Strategy", "Verdict", "P(alpha > 0)", "P(alpha IR > 0.3)", "P(net Sharpe > 0)", "P(net Sharpe > 0.3)", "Main flaw"],
                      [[f"`{e['id']}`", f"**{e['verdict']}**", f"{pct(e['probability']['base']['p_ir_gt_0'])} ({pct(rng(e['probability'], 'p_ir_gt_0')[0])} to {pct(rng(e['probability'], 'p_ir_gt_0')[1])})", pct(e["probability"]["base"]["p_ir_gt_03"]),
                        pct(e["probability"]["base"]["p_sr_gt_0"]), pct(e["probability"]["base"]["p_sr_gt_03"]), e["main_flaw"]] for e in E]
                      + [["18 VIX overlays (`*__ov_*`)", "**retire**", f"{pct(float(np.median(pv)))} (median; best cell {pct(max(pv))})", "<5%", "as base", "as base", "Lower the Sharpe of the base in 17 of 18 cases since 2022; built on same-close bases"]])
T["evidence"] = table(["Strategy", "Published (metric)", "Honest Sharpe, development", "Holdout", "Alpha vs benchmark, all (t)", "Six-factor alpha (t)", "R²", "Max drawdown"],
                      [[f"`{e['id']}`", "n/a" if e["id"] == LIVE else f"{f(e['headline']['published'])} ({'IR' if e['headline']['metric'].startswith('info') else 'SR'})", ci(e["excess_sharpe"]["dev"]), ci(e["excess_sharpe"]["hold"]), ap(e["alpha"]["all"]),
                        "n/a" if e["id"] == LIVE else ap({"annual": e["six_factor"]["alpha"], "t": e["six_factor"]["t"]}), "n/a" if e["id"] == LIVE else f(e["six_factor"]["r2"]), "n/a" if e["id"] == LIVE else f"{100 * e['max_drawdown_excess']['all']:.0f}%".replace("-", "−")] for e in E])
bt = lambda e, q: f"{f(e['six_factor']['beta'][q])}" + ("*" if abs(e["six_factor"]["beta_t"][q]) > 2 else "")  # noqa: E731
T["betas"] = table(["Strategy", "Market", "Size", "Value", "Profitability", "Investment", "Momentum", "Index reversal", "SPY trend", "Alpha, 8 factors (t)"],
                   [[f"`{e['id']}`", *(bt(e, q) for q in ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")), *(f(e["eight_factor"]["beta"][q]) + ("*" if abs(e["eight_factor"]["beta_t"][q]) > 2 else "") for q in ("irev", "trend")), ap({"annual": e["eight_factor"]["alpha"], "t": e["eight_factor"]["t"]})]
                    for e in E if e["id"] != LIVE])
ids = O["correlation"]["ids"]
P6 = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt", "portfolio_core"]
cm = {n: np.array(O["correlation"][n], float) for n in ("daily", "stress")}
T["paper_corr"] = table(["All days / stress months", *(f"`{k}`" for k in P6)], [[f"`{a}`", *("1" if a == b else f"{f(cm['daily'][ids.index(a), ids.index(b)])} / {f(cm['stress'][ids.index(a), ids.index(b)])}" for b in P6)] for a in P6])
C = O["combinations"]
nm = {"PAPER_equal_capital": "Six live books, equal capital", "P5_ivcap": "Five single paper books, inverse volatility", "P5_erisk": "Five single paper books, equal risk", "P5x_ivcap": "P5 + DAX + pairs, inverse volatility †", "P5x_erisk": "P5 + DAX + pairs, equal risk †",
      "T_ivcap": "All 23 tradable-timing streams, inverse volatility", "T_erisk": "All 23, equal risk", "F_ivcap": "All 23 by family, inverse volatility", "F_erisk": "All 23 by family, equal risk"}
T["combos"] = table(["Combination", "Sharpe 2011-21", "Sharpe 2022-26", "Alpha vs SPY 2011-21 (t)", "Alpha 2022-26 (t)", "Sharpe minus SPY 2022-26, 95%", "Minus core 2022-26, 95%", "Minus best part 2022-26, 95%"],
                    [[nm[k], ci({"value": C[k]["dev"]["sharpe"], "ci95": C[k]["dev"]["ci"]}), ci({"value": C[k]["hold"]["sharpe"], "ci95": C[k]["hold"]["ci"]}), *(ap({"annual": C[k][w]["alpha_spy"], "t": C[k][w]["alpha_spy_t"]}) for w in ("dev", "hold")),
                      *(f"[{f(C[k]['hold'][q][0])}, {f(C[k]['hold'][q][1])}]" for q in ("diff_spy", "diff_core", "diff_best"))] for k in nm])

md = (A / "AUDIT.md").read_text()
for n, t in T.items():
    md, c = re.subn(rf"(<!-- T:{n} -->\n).*?(<!-- /T -->)", lambda m, t=t: m[1] + t + "\n" + m[2], md, flags=re.S)
    assert c == 1, n
(A / "AUDIT.md").write_text(md)
q = J["rederive_momentum"]
out = {"generated_from": [f"{n}.json" for n in J], "date": "2026-12-22", "basis": "daily net returns in excess of the T-bill; development = walk-forward days (rotation books at lag 0), holdout = frozen parameters at lag 1",
       "strategies": E, "overlays": {k: {"dev": v["dev"], "hold": v["hold"], "probability": v["probability"]} for k, v in ov.items()}, "correlation": O["correlation"], "family_correlation": O["family_correlation"], "effective_bets": O["bets"],
       "combinations": {k: {**v, "label": nm[k], "diff_fields": "[2.5%, 97.5%, share of draws at or below 0]"} for k, v in C.items()}, "multiple_testing": O["alpha_multiple_testing"], "calibration": O["calibration"], "empirical_bayes": O["empirical_bayes"],
       "rebalance_day": q["rebalance_offsets_lag1"], "live_1540_checks": J["second_check"]["red_team"]["live_1540"], "event_study_index_reversal": J["rederive_reversal"]["event_study"]}
txt = json.dumps(r2(out, 4), indent=1).replace("NaN", "null")
(A / "audit.json").write_text(txt)
print({v: sum(e["verdict"] == v for e in E) for v in order}, len(txt))
