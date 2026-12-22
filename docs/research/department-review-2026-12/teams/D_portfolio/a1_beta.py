"""Q1 beta decomposition and naive books; Q2 correlations; also saves panel.pkl"""
from lib import *
import json
R = load_all(); R.to_pickle(OUT + "/panel.pkl")
out = {}
print("== check against committed records")
for s in OLD:
    f = f"{ROOT}/history/snapshots/local-2026-12-22/{s}/returns.csv"
    if os.path.exists(f) and s != "orb_dax_futures":
        c = pd.read_csv(f, parse_dates=["date"]).query("oos==1").set_index("date")["ret"]
        d = (c - R[s]).dropna().abs(); print(s, len(d), "maxgap %.1e" % d.max())
print(R.apply(lambda c: pd.Series([c.first_valid_index(), c.last_valid_index()])).T.to_string())
WIN = {"dev": (S0, DEV_END), "2022on": (H0, END), "all": (S0, END)}
# naive books -----------------------------------------------------------------
b6040 = pf.monthly_rebalanced(spy, ief, .6)
def voltarget(r, target=.10, cap=1.5, win=63, spread=.015, cost=2., lag=1):
    v = r.rolling(win, min_periods=win // 2).std().shift(lag) * 252**.5
    L = pd.Series(np.nan, index=r.index); me = pf.month_ends(r.index); L[me] = (target / v).clip(upper=cap)[me]
    L = L.shift(1).ffill()
    return (L * r + (1 - L) * rf.reindex(r.index) - (L - 1).clip(lower=0) * spread / 252 - L.diff().abs().fillna(0) * cost / 1e4).where(L.notna())
core = R["portfolio_core"]
k = {w: float(ex(core.loc[a:b]).std() / ex(spy.loc[a:b]).std()) for w, (a, b) in WIN.items()}
kq = {w: float(ex(core.loc[a:b]).std() / ex(qqq.loc[a:b]).std()) for w, (a, b) in WIN.items()}
mixq = .5 * spy + .5 * qqq
kd = k["dev"]          # blend weight fixed on 2010-2021
N = pd.DataFrame({"SPY": spy, "QQQ": qqq, "60/40": b6040, "SPY/bills vol-matched": kd * spy + (1 - kd) * rf,
  "QQQ/bills vol-matched": kq["dev"] * qqq + (1 - kq["dev"]) * rf, "50/50 SPY/QQQ": mixq, "SPY vol target 10%": voltarget(spy)})
N.to_pickle(OUT + "/naive.pkl"); out["blend_weight"] = k; out["blend_weight_qqq"] = kq
print("blend weights", k, kq)
rows = []
for w, (a, b) in WIN.items():
    for n in ["portfolio_core", "mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"] + list(N):
        r = (R[n] if n in R else N[n]).loc[a:b].dropna(); st = stats(r); c = core.reindex(r.index)
        d = ci(ex(c), ex(r)) if n != "portfolio_core" and c.notna().all() else [np.nan] * 2
        rows.append(dict(window=w, book=n, **st, core_minus=sr(ex(c)) - sr(ex(r)) if c.notna().all() else np.nan, dlo=d[0], dhi=d[1]))
T = pd.DataFrame(rows); T.to_csv(OUT + "/t1_naive.csv", index=False); print(T.round(3).to_string())
# beta ------------------------------------------------------------------------
fr = pd.read_parquet("data/store/ext/french/daily.parquet"); fr.index = pd.DatetimeIndex(fr.index)
rows = []
for w, (a, b) in WIN.items():
    for n in ["portfolio_core", "mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"]:
        y = ex(R[n].loc[a:b]); m, q = ex(spy).reindex(y.index), ex(qqq).reindex(y.index)
        p = nw(y, m.to_frame("SPY")); q1 = nw(y, q.to_frame("QQQ")); z = nw(y, pd.concat([m, q], axis=1, keys=["SPY", "QQQ"]))
        F = fr[["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]].reindex(y.index).dropna(); g = nw(y.reindex(F.index), F)
        ex_, _ , _ = (None,)*3
        h = ev.load_path(n)[0].exposure.loc[a:b]; h = h[h.index.isin(y.index)]
        rl, rh = ci(p["resid"]); M = lambda s: (1 + s).resample("ME").prod() - 1
        mr, ms = M(R[n].loc[a:b].dropna()), M(spy.reindex(y.index)); up = ms > 0
        # lagged-beta hedge: rolling 252d beta through t-1
        yy, mm = ex(R[n]), ex(spy).reindex(ex(R[n]).index); rb = (yy.rolling(252).cov(mm) / mm.rolling(252).var()).shift(1)
        hh = (yy - rb * mm).loc[a:b].dropna(); hl = ci(hh)
        rows.append(dict(window=w, book=n, expo=h.mean(), beta_spy=p["beta"]["SPY"], a_spy=p["alpha"], se=p["alpha_se"], t_spy=p["t"], r2=p["r2"], beta_qqq=q1["beta"]["QQQ"], a_qqq=q1["alpha"], t_qqq=q1["t"],
            b2spy=z["beta"]["SPY"], b2qqq=z["beta"]["QQQ"], a_both=z["alpha"], t_both=z["t"], a_ff=g["alpha"], t_ff=g["t"], bmom=g["beta"]["mom"], resid_sr=sr(p["resid"]), rlo=rl, rhi=rh, rollhedge_sr=sr(hh), hlo=hl[0], hhi=hl[1],
            mkt_share=p["beta"]["SPY"] * m.mean() / y.mean(), upcap=mr[up].mean() / ms[up].mean(), downcap=mr[~up].mean() / ms[~up].mean()))
B = pd.DataFrame(rows); B.to_csv(OUT + "/t1_beta.csv", index=False); print(B.round(3).T.to_string())
# episodes
E = {"2018Q4": ("2018-10-01", "2018-12-31"), "2020Q1": ("2020-01-01", "2020-03-31"), "2020 crash": ("2020-02-20", "2020-03-23"), "2022": ("2022-01-01", "2022-12-31")}
A = pd.concat([R, N], axis=1); e = pd.DataFrame({k: (1 + A.loc[a:b]).prod() - 1 for k, (a, b) in E.items()}).where(lambda x: x != 0)
for k_, (a, b) in E.items(): e[k_ + " dd"] = [dd(A.loc[a:b, c].dropna()) if A.loc[a:b, c].notna().any() else np.nan for c in A]
e.to_csv(OUT + "/t1_episodes.csv"); print(e.round(3).to_string())
# correlations -------------------------------------------------------------------
sing = [c for c in R if c not in ("portfolio_core",)]
X = R.sub(rf, axis=0).loc[S0:END]; X["SPY"] = spy - rf; Mo = R.loc[S0:END].copy(); Mo["SPY"] = spy
Mo = Mo.resample("ME").apply(lambda s: (1 + s).prod(min_count=10) - 1)
cm, cd = Mo.corr(min_periods=36), X.corr(min_periods=250)
cm.stack().rename_axis(["id_a", "id_b"]).rename("corr_monthly").reset_index().to_csv(OUT + "/chart_corr.csv", index=False)
cm.to_csv(OUT + "/t2_corr_m.csv"); cd.to_csv(OUT + "/t2_corr_d.csv"); print("monthly\n", cm.round(2).to_string()); print("daily\n", cd.round(2).to_string())
def enb(C):
    l = np.linalg.eigvalsh(C); l = np.clip(l, 1e-12, None); p = l / l.sum(); return dict(participation=float(1 / (p**2).sum()), entropy=float(np.exp(-(p * np.log(p)).sum())))
def avg(C): C = np.asarray(C); return float(C[np.triu_indices(len(C), 1)].mean())
sets = {"equity5": ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt"], "core3": ["mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt"]}
sets["best10"] = ["mom_rot_ndx100", "mom_rot_sp500", "dual_momentum_etf", "meanrev_etf_opt", "vix_term_regime", "orb_dax_futures", "pairs_coint", "xa_trend", "tsy_eom", "crypto_trend"]
sets["core3+dec4"] = sets["core3"] + ["xa_trend", "tsy_eom", "crypto_trend", "muni_cef_january"]
res = {}
thr = (spy.loc[S0:END] - rf.loc[S0:END]).quantile(.05); tail = X.index[X["SPY"] <= thr]; tm = Mo.index[Mo["SPY"] <= Mo["SPY"].quantile(.15)]
for k_, s in sets.items():
    D = X[s].dropna(); Dm = Mo[s].dropna(); t = D.index.intersection(tail); tmm = Dm.index.intersection(tm)
    res[k_] = dict(n=len(s), start=str(D.index[0].date()), daily_avg=avg(D.corr()), monthly_avg=avg(Dm.corr()), tail_avg=avg(D.loc[t].corr()), n_tail=len(t), enb_daily=enb(D.corr()), enb_monthly=enb(Dm.corr()), enb_tail=enb(D.loc[t].corr()))
print(json.dumps(res, indent=1)); out["enb"] = res
tl = pd.DataFrame({c: dict(n=X[c].reindex(tail).notna().sum(), mean_ret=X[c].reindex(tail).mean(), hit=(X[c].reindex(tail) < 0).mean(), corr_spy_tail=X[c].reindex(tail).corr(X["SPY"]), tailbeta=X[c].reindex(tail).mean() / X["SPY"].reindex(tail)[X[c].reindex(tail).notna()].mean(), corr_spy=X[c].corr(X["SPY"])) for c in X}).T
tl.to_csv(OUT + "/t2_tail.csv"); print(thr, tl.round(4).to_string())
json.dump(out, open(OUT + "/a1.json", "w"), indent=1)
