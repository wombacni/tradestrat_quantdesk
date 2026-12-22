import json, pandas as pd
t1 = pd.read_csv("t1_naive.csv").set_index(["window", "book"]); b = pd.read_csv("t1_beta.csv").set_index(["window", "book"]); t3 = pd.read_csv("t3_books.csv", index_col=0); m = pd.read_csv("t3_marginal.csv", index_col=0)
d = pd.read_csv("t4_drawdown.csv"); f = pd.read_csv("t4_forward.csv"); a1, a3, a4 = (json.load(open(x)) for x in ("a1.json", "a3.json", "a4.json")); tl = pd.read_csv("t2_tail.csv", index_col=0)
F = []; S = lambda s: "computed:<teams>/D_portfolio/" + s
def add(l, v, u, s, n=""): F.append(dict(label=l, value=round(float(v), 4), unit=u, source=s, note=n))
rec = "record:history/snapshots/local-2026-12-22/portfolio_core/"
for l, v in (("portfolio_core Sharpe 2010-21", .9922), ("portfolio_core Sharpe 2010-21 lower", .4862), ("portfolio_core Sharpe 2010-21 upper", 1.5276), ("portfolio_core Sharpe 2022-26", .5294)): add(l, v, "excess Sharpe", rec + "summary.json")
add("SPY Sharpe 2010-21", .9639, "excess Sharpe", rec + "meta.json"); add("SPY Sharpe 2022-26", .3876, "excess Sharpe", rec + "meta.json")
mp = "record:docs/research/next-level/results/multi_premium/RESULT.md"; add("multi_premium Sharpe 2009-18", 1.09, "excess Sharpe", mp); add("multi_premium Sharpe 2019-26", .78, "excess Sharpe", mp, "not blind")
W = {"dev": "2010-21", "2022on": "2022-26", "all": "2010-26"}
for (w, n), r in b.iterrows():
    for k, u in (("expo", "avg exposure"), ("beta_spy", "beta"), ("beta_qqq", "beta"), ("a_spy", "alpha per year"), ("t_spy", "Newey-West t"), ("a_qqq", "alpha per year"), ("t_qqq", "Newey-West t"), ("r2", "R2 vs SPY"), ("resid_sr", "Sharpe of SPY-hedged residual"), ("rlo", "residual Sharpe lower 95%"), ("rhi", "residual Sharpe upper 95%"), ("mkt_share", "share of excess return explained by SPY beta"), ("upcap", "up capture (months)"), ("downcap", "down capture (months)")): add(f"{n} {k} {W[w]}", r[k], u, S("a1_beta.py"))
for (w, n), r in t1.iterrows():
    for k in ("sr", "lo", "hi", "dd"): add(f"{n} {k} {W[w]}", r[k], "excess Sharpe" if k != "dd" else "max drawdown", S("a1_beta.py"))
    if n != "portfolio_core" and pd.notna(r.core_minus): add(f"portfolio_core minus {n} {W[w]}", r.core_minus, "Sharpe difference", S("a1_beta.py"), f"95% [{r.dlo:.2f}, {r.dhi:.2f}]")
for k, v in a1["enb"].items():
    add(f"independent bets {k} (n={v['n']})", v["enb_daily"]["participation"], "eigenvalue count, daily", S("a1_beta.py"), "from " + v["start"]); add(f"average pairwise correlation {k}", v["daily_avg"], "daily correlation", S("a1_beta.py"))
for n, r in tl.iterrows(): add(f"{n} tail beta, worst 5% SPY days", r.tailbeta, "mean return / SPY mean return", S("a1_beta.py"))
for n, r in t3.iterrows():
    for k in ("dev_sr", "ho_sr", "all_sr", "all_lo", "all_hi", "all_dd", "all_beta"): add(f"book {n} {k}", r[k], "exploratory", S("a2_books.py"), "one of 24 variants; ho = 2022-26, semi-out-of-sample")
for n, r in m.iterrows():
    for w in ("dev", "ho"): add(f"{n}: Sharpe gain over portfolio_core {w}", r[f"{w}_dcore"], "Sharpe difference", S("a2_books.py"), f"95% [{r[w+'_dcore_lo']:.2f}, {r[w+'_dcore_hi']:.2f}]")
for _, r in d.iterrows(): add(f"P(drawdown>20% in 3y) {r.series} {r.sharpe_case} {r.lev}x {r.fin} block{r.block}", r.p20, "probability", S("a3_risk.py"), f"Sharpe {r.sr:.2f}; median drawdown {r.med:.3f}; P(>30%) {r.p30:.3f}")
for _, r in f[(f.tau == .3)].iterrows(): add(f"forward Sharpe {r.book} haircut {r.selection_haircut}", r.fwd_sr, "judgement-based estimate", S("a3_risk.py"), "beta x 5% equity premium + shrunk residual, prior sd 0.3")
for k, v in a4.items(): add("check " + k, v, "Sharpe / multiple / rank correlation", S("a4_checks.py"))
json.dump(F, open("figures.json", "w"), indent=1); print(len(F))
