"""Q4 drawdown bootstrap, leverage, forward Sharpe after shrinkage; Q5 three hurdles; chart files."""
from lib import *
import json
R = pd.read_pickle(OUT + "/panel.pkl"); N = pd.read_pickle(OUT + "/naive.pkl"); B = pd.read_pickle(OUT + "/books.pkl"); J = {}
core = R["portfolio_core"].loc[S0:END].dropna(); rfn = float(rf.iloc[-60:].mean() * 252); J["rf_now"] = rfn
h = ev.load_path("portfolio_core")[0].exposure.reindex(core.index).to_numpy()
x = ex(core).to_numpy(); m = ex(spy.loc[S0:END]).to_numpy(); s0 = sr(x)
fr = pd.read_parquet("data/store/ext/french/daily.parquet")["mkt_rf"]; J["mkt_1963"] = dict(sr=sr(fr), mean=float(fr.mean() * 252), n=len(fr)); print(J)
def sims(block, H=756, B_=10000, seed=3):
    from quantdesk.validation import stationary_bootstrap_indices as f
    return f(len(x), B_, block, np.random.default_rng(seed))[:, :H]
def ddp(z):
    e = np.cumprod(1 + z, 1); d = (e / np.maximum(np.maximum.accumulate(e, 1), 1) - 1).min(1)
    return dict(p10=float((d < -.1).mean()), p20=float((d < -.2).mean()), p30=float((d < -.3).mean()), med=float(np.median(d)), q95=float(np.percentile(d, 5)), p_loss3y=float((e[:, -1] < 1).mean()), med_cagr=float(np.median(e[:, -1]) ** (1 / 3) - 1))
rows = []
for block in (21, 63):
    I = sims(block)
    for tgt in ("estimated", "half", "zero"):
        k = {"estimated": 1, "half": .5, "zero": 0}[tgt]; z = x - x.mean() * (1 - k)
        for L in (1, 1.5, 2., 3.):
            if L > 1 and (block == 63 or tgt == "zero"): continue
            for fin in ("look-through", "book-level"):
                if L == 1 and fin == "book-level": continue
                bor = np.maximum(L * h - 1, 0) if fin == "look-through" else L - 1
                y = L * z - .015 / 252 * bor; rows.append(dict(series="portfolio_core", block=block, sharpe_case=tgt, lev=L, fin=fin, sr=sr(y), **ddp(y[I] + rfn / 252)))
    for nm, z in {"SPY": m, "SPY half": m - m.mean() / 2}.items(): rows.append(dict(series=nm, block=block, sharpe_case="", lev=1, fin="", sr=sr(z), **ddp(z[I] + rfn / 252)))
D = pd.DataFrame(rows); D.to_csv(OUT + "/t4_drawdown.csv", index=False); print(D.round(3).to_string())
# forward Sharpe ---------------------------------------------------------------
ERP, rows = .05, []
cand = {"portfolio_core": core, "core3+dec4|ERC|raw": B["core3+dec4|ERC|raw"], "core3+dec4|EW|raw": B["core3+dec4|EW|raw"], "core3|EW|raw": B["core3|EW|raw"]}
for n, r in cand.items():
    y = ex(r.loc[S0:END]); p = nw(y, ex(spy).reindex(y.index).to_frame("SPY")); rv = p["resid"].std() * 252**.5; T = len(y) / 252; rs = sr(p["resid"])
    for tau in (.2, .3, .5):
        k = tau**2 / (tau**2 + 1 / T); vol = y.std() * 252**.5; b = p["beta"]["SPY"]
        for hc in (1, .5): rows.append(dict(book=n, tau=tau, selection_haircut=hc, resid_sr=rs, k=k, beta=b, vol=vol, sr_beta_only=b * ERP / vol, fwd_sr=(b * ERP + hc * k * rs * rv) / vol, fwd_excess=b * ERP + hc * k * rs * rv, fwd_resid_sr=hc * k * rs))
F = pd.DataFrame(rows); F.to_csv(OUT + "/t4_forward.csv", index=False); print(F.round(3).to_string())
# drawdown at forward Sharpe
I = sims(21)
for n, target in {"portfolio_core": None, "core3+dec4|ERC|raw": None, "core3+dec4|EW|raw": None}.items():
    f = F.query("book==@n and tau==.3 and selection_haircut==.5").fwd_sr.iloc[0]; y = ex(cand[n].loc[S0:END]).to_numpy(); y = y - y.mean() + f * y.std() / 252**.5
    print("DD at fwd SR", n, round(f, 2), {k: round(v, 3) for k, v in ddp(y[I] + rfn / 252).items()}); J["dd_fwd_" + n] = dict(sr=f, **ddp(y[I] + rfn / 252))
# diagnostics: book without crypto (2 extra variants), and ERC/EW yearly
import importlib.util, io, contextlib
src = open(OUT + "/a2_books.py").read().split("B, info, W = {}")[0]; exec(src)
for how in ("ERC", "EW"):
    c = [a for a in U["core3+dec4"] if a != "crypto_trend"]; r, _ = book(c, how)
    for w, (a, b) in {"dev": (S0, DEV_END), "2022on": (H0, END), "all": (S0, END)}.items():
        q = r.loc[a:b]; print("no crypto", how, w, {k: round(v, 2) for k, v in stats(q).items()}, "minus core", round(sr(ex(q)) - sr(ex(core.loc[a:b])), 2), np.round(ci(ex(q), ex(core.loc[a:b])), 2)); J[f"nocrypto_{how}_{w}"] = sr(ex(q))
# double cost for the two headline books needs ret_2x of components: not done
# Q5 hurdles --------------------------------------------------------------------
rows = []
A = pd.concat([R, B[["core3+dec4|ERC|raw", "core3+dec4|EW|raw"]], N[["60/40"]]], axis=1).loc[S0:END]
for n in A:
    r = A[n].dropna(); y = ex(r); s = spy.reindex(r.index); q = qqq.reindex(r.index); p = nw(y, ex(s).to_frame("SPY")); e = p["resid"]; o = dict(id=n, start=r.index[0].date(), sr=sr(y))
    o["ir_spy"] = sr(r - s); o["irs_lo"], o["irs_hi"] = ci(r - s); o["ir_qqq"] = sr(r - q); o["irq_lo"], o["irq_hi"] = ci(r - q)
    o["beta"] = p["beta"]["SPY"]; o["resid_sr"] = sr(e); o["r_lo"], o["r_hi"] = ci(e); o["alpha_t"] = p["t"]
    d, u = r.loc[:DEV_END], r.loc[H0:]; 
    for w, z in (("dev", d), ("ho", u)):
        pp = nw(ex(z), ex(spy).reindex(z.index).to_frame("SPY")); o[f"resid_sr_{w}"] = sr(pp["resid"]); o[f"ir_{w}"] = sr(z - spy.reindex(z.index)); o[f"dsr_{w}"] = sr(ex(z)) - sr(ex(spy.reindex(z.index)))
    o["d_spy"] = sr(y) - sr(ex(s)); o["d_lo"], o["d_hi"] = ci(y, ex(s)); k = y.std() / ex(s).std(); bl = min(k, 1) * s + (1 - min(k, 1)) * rf.reindex(s.index)
    o["dd"] = dd(r); o["dd_blend"] = dd(bl); o["cagr"] = cagr(r); o["cagr_spy"] = cagr(s)
    g = lambda lo, a, b: "pass" if lo > 0 and a > 0 and b > 0 else "lean" if a > 0 and b > 0 else "fail"
    o["A_beat_spy"] = g(o["irs_lo"], o["ir_dev"], o["ir_ho"]); o["B_uncorrelated"] = g(o["r_lo"], o["resid_sr_dev"], o["resid_sr_ho"]) if abs(o["beta"]) <= .3 else "n/a (beta)"
    c = g(o["d_lo"], o["dsr_dev"], o["dsr_ho"]); o["C_equity_like"] = (c if o["dd"] > o["dd_blend"] else "fail") if o["beta"] >= .3 else "n/a (beta)"; rows.append(o)
H = pd.DataFrame(rows).set_index("id"); H.to_csv(OUT + "/t5_hurdles.csv"); print(H.round(2).T.to_string())
json.dump(J, open(OUT + "/a3.json", "w"), indent=1)
# charts --------------------------------------------------------------------------
best = "core3+dec4|ERC|raw"; rows = []
P = {"portfolio_core": core, "mom_rot_ndx100": R["mom_rot_ndx100"], "mom_rot_sp500": R["mom_rot_sp500"], "meanrev_etf_opt": R["meanrev_etf_opt"], **{c: N[c] for c in N}, **{c: B[c] for c in B if not c.startswith("core3|IV|raw")}}
for n, r in P.items():
    r = r.loc[S0:END].dropna(); st = stats(r); rows.append(dict(book=n, sharpe=st["sr"], lo=st["lo"], hi=st["hi"], maxdd=st["dd"], sharpe_2022on=sr(ex(r.loc[H0:])), beta_spy=nw(ex(r), ex(spy).reindex(r.index).to_frame("SPY"))["beta"]["SPY"]))
pd.DataFrame(rows).round(4).to_csv(OUT + "/chart_books.csv", index=False)
q = {"portfolio_core": core, "SPY": spy, "SPY/cash vol-matched": N["SPY/bills vol-matched"], "best fixed rule (core3+dec4 ERC)": B[best], "1/N of the same seven": B["core3+dec4|EW|raw"]}
L = []
for n, r in q.items(): e = (1 + r.loc[S0:END]).cumprod().resample("ME").last(); e.loc[pd.Timestamp("2010-08-31")] = 1.; L.append(e.sort_index().rename("equity").rename_axis("date").reset_index().assign(book=n))
pd.concat(L)[["date", "book", "equity"]].round(5).to_csv(OUT + "/chart_equity.csv", index=False); print(pd.concat(L).groupby("book").equity.last())
