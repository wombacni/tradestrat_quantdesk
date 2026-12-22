"""Q3 books from existing records with rules fixed in advance. Choice on data to 2021-12-31 only.
Weights: month end t, returns through t-1, traded at close t, earn from t+1. 5 bp per unit of weight moved.
Vol target 10%: trailing 63d vol through t-1, monthly, cap 2x, financing T-bill+1.5%, 5 bp per unit of leverage."""
from lib import *
from quantdesk import validation as va
import json
R = pd.read_pickle(OUT + "/panel.pkl"); N = pd.read_pickle(OUT + "/naive.pkl")
U = {"core3": ["mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"],
     "live5": ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt"],
     "core3+dec4": ["mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt", "xa_trend", "tsy_eom", "crypto_trend", "muni_cef_january"]}
def erc(C):
    n = len(C); w = np.ones(n) / n / np.sqrt(np.diag(C))
    for _ in range(2000):                      # cyclical coordinate descent, equal budgets
        w0 = w.copy()
        for i in range(n):
            b = C[i] @ w - C[i, i] * w[i]; w[i] = (-b + np.sqrt(b * b + 4 * C[i, i] / n)) / (2 * C[i, i])
        if np.abs(w - w0).max() < 1e-10 * w.max(): break
    return w / w.sum()
def mv(C):                                     # long-only minimum variance, active set
    a = np.arange(len(C))
    while True:
        x = np.linalg.solve(C[np.ix_(a, a)], np.ones(len(a)))
        if (x >= 0).all(): break
        a = a[x > 0] if (x > 0).any() else a[[x.argmax()]]
    w = np.zeros(len(C)); w[a] = x / x.sum(); return w
def targets(X, how):
    S = X.shift(1); me = pf.month_ends(X.index); T = pd.DataFrame(0., index=me, columns=X.columns)
    for d in me:
        h = S.loc[:d].iloc[-252:]; av = [c for c in X if h[c].notna().sum() >= 126 and h[c].std() > 1e-6 and pd.notna(X.at[d, c])]
        if not av: continue
        s = h[av].std().to_numpy(); K = h[av].corr(min_periods=100).fillna(0).to_numpy()
        K = .5 * K + .5 * np.eye(len(av)); C = K * np.outer(s, s)          # correlations shrunk 50% to zero
        C0 = h[av].corr(min_periods=100).fillna(0).to_numpy() * np.outer(s, s)
        w = {"EW": lambda: np.ones(len(av)) / len(av), "IV": lambda: (1 / s) / (1 / s).sum(), "ERC": lambda: erc(C0), "MV": lambda: mv(C / s.mean()**2)}[how]()
        T.loc[d, av] = w
    return T
def vt(r, target=.10, cap=2., spread=.015):
    v = r.rolling(63, min_periods=40).std().shift(1) * 252**.5; me = pf.month_ends(r.index)
    L = pd.Series(np.nan, index=r.index); L[me] = (target / v).clip(upper=cap)[me]; L = L.shift(1).ffill()
    f = rf.reindex(r.index); out = L * r + (1 - L) * f - (L - 1).clip(lower=0) * spread / 252 - L.diff().abs().fillna(0) * 5e-4
    return out.where(L.notna()), L
def book(cols, how):
    X = R[cols].dropna(how="all"); b = pf.run_book(X, targets(X, how), 5.); r = b["ret"]; first = b["active"][b["active"]].index[0]
    return r.loc[first:], b
B, info, W = {}, {}, {}
for u, cols in U.items():
    for how in ("EW", "IV", "ERC", "MV"):
        r, b = book(cols, how); B[f"{u}|{how}|raw"] = r; W[f"{u}|{how}"] = b["weights"].loc[S0:DEV_END].mean()
        l, L = vt(r); B[f"{u}|{how}|vt10"] = l; info[f"{u}|{how}|vt10"] = float(L.loc[S0:DEV_END].mean())
print(pd.DataFrame(W).T.round(3).to_string())
B = pd.DataFrame(B); B.to_pickle(OUT + "/books.pkl")
c0 = R["portfolio_core"]; g = (B["core3|IV|raw"] - c0).loc[S0:END]; print("rebuild of portfolio_core: corr", B["core3|IV|raw"].loc[S0:END].corr(c0.loc[S0:END]), "maxgap", g.abs().max())
def row(n, r, ref=c0):
    o = dict(book=n)
    for w, (a, b) in {"dev": (S0, DEV_END), "ho": (H0, END), "all": (S0, END)}.items():
        x = r.loc[a:b].dropna(); s = stats(x); m = ex(spy).reindex(x.index); p = nw(ex(x), m.to_frame("SPY"))
        o.update({f"{w}_{k}": v for k, v in s.items()}); o[f"{w}_beta"] = p["beta"]["SPY"]; o[f"{w}_a"] = p["alpha"]; o[f"{w}_t"] = p["t"]; o[f"{w}_se"] = p["alpha_se"]
        for k, y in {"core": ref, "spy": spy}.items():
            y = y.reindex(x.index); 
            if y.notna().all(): lo, hi = ci(ex(x), ex(y)); o[f"{w}_d{k}"] = sr(ex(x)) - sr(ex(y)); o[f"{w}_d{k}_lo"], o[f"{w}_d{k}_hi"] = lo, hi
    return o
T = pd.DataFrame([row(c, B[c]) for c in B]).set_index("book"); T["lev_dev"] = pd.Series(info)
show = ["dev_sr", "dev_lo", "dev_hi", "dev_vol", "dev_dd", "dev_beta", "dev_t", "dev_dcore", "dev_dcore_lo", "dev_dcore_hi", "dev_dspy", "ho_sr", "ho_lo", "ho_hi", "ho_dd", "ho_vol", "ho_beta", "ho_t", "all_sr", "all_lo", "all_hi", "all_dd", "all_cagr", "all_beta", "all_a", "all_t", "all_dspy", "all_dspy_lo", "all_dspy_hi", "lev_dev"]
T.to_csv(OUT + "/t3_books.csv"); print(T[show].round(2).to_string())
# marginal value: equal-risk (inverse-vol) pair of portfolio_core and one stream
print("\n== portfolio_core + one stream, inverse vol")
rows = []
for s in ["xa_trend", "tsy_eom", "crypto_trend", "muni_cef_january", "orb_dax_futures", "meanrev_etf_opt_1540"]:
    X = R[["portfolio_core", s]]; b = pf.run_book(X, targets(X, "IV"), 5.); f = R[s].first_valid_index(); st = max(pd.Timestamp(S0), f + pd.DateOffset(months=7))
    r = b["ret"].loc[st:]; o = row("core+" + s, r); o["start"] = st.date(); o["core_same_dev"] = sr(ex(c0.loc[st:DEV_END])); o["w"] = b["weights"][s].loc[st:].mean(); 
    o["alone_dev"] = sr(ex(R[s].loc[st:DEV_END])); o["alone_ho"] = sr(ex(R[s].loc[H0:END])); rows.append(o)
M = pd.DataFrame(rows).set_index("book"); M.to_csv(OUT + "/t3_marginal.csv")
print(M[["start", "w", "alone_dev", "alone_ho", "core_same_dev", "dev_sr", "dev_dcore", "dev_dcore_lo", "dev_dcore_hi", "ho_sr", "ho_dcore", "ho_dcore_lo", "ho_dcore_hi", "all_dcore", "all_dcore_lo", "all_dcore_hi", "all_vol"]].round(2).to_string())
best = T["dev_sr"].idxmax(); print("chosen on dev:", best)
tr = T["dev_sr"].tolist()
x = ex(B[best].loc[S0:DEV_END])
for n in (24, 30, 554): print("DSR", n, va.deflated_sharpe(x, tr, n_trials=n) if True else None)
