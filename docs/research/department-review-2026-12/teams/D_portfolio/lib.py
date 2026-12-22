"""Shared loading and statistics. Read-only use of the project. EXPLORATORY analysis."""
import os, sys
sys.dont_write_bytecode = True
ROOT = "<repo>"
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np, pandas as pd
from quantdesk import evidence as ev, portfolio as pf
from pathlib import Path
ev.CACHE = Path(ROOT + "/.claude/worktrees/fix/data/cache/corrections")  # read-only cache of the corrected paths
S0, DEV_END, H0, END = "2010-09-01", "2021-12-31", "2022-01-01", "2026-12-11"
NL = ROOT + "/data/store/nl_results/"
cal = ev.nyse_days("2004-01-01", END)
rf = ev.tbill(cal)
spy, qqq, ief = (ev.benchmark(s).reindex(cal).fillna(0) for s in ("SPY", "QQQ", "IEF"))

def record(sid):
    p, oos, _ = ev.load_path(sid)
    r = p.ret().where(oos == 1).dropna()
    r = ev.to_nyse(r)
    r = r.loc[:END]
    return r.reindex(cal[(cal >= r.index[0]) & (cal <= r.index[-1])]).fillna(0.0)

def _nl(sid):
    f = NL + sid
    if sid == "rb_core":
        L = [pd.read_parquet(f + f"/{k}_daily.parquet").query("book=='rule' and cell=='average'").set_index("date")["net"] for k in ("dev", "locked")]
    elif sid == "xa_trend":
        L = [pd.read_parquet(f + f"/{k}_daily.parquet").query("series=='average'").set_index("date")["net"] for k in ("dev", "locked")]
    elif sid == "tsy_eom":
        L = [pd.read_csv(f + f"/{k}_daily.csv", index_col=0, parse_dates=True)["net"] for k in ("dev", "locked")]
    elif sid == "muni_cef_january":
        L = [pd.read_csv(f + f"/{k}_daily.csv", parse_dates=["date"], low_memory=False).query("path=='grid_average'").set_index("date")["net"] for k in ("dev", "locked")]
    elif sid == "crypto_trend":
        L = [pd.read_parquet(f + "/sleeve_on_sessions.parquet")["net"], pd.read_parquet(f + "/locked/sleeve_on_sessions.parquet")["net"]]
    r = pd.concat(L); r.index = pd.DatetimeIndex(r.index)
    r = r[~r.index.duplicated()].sort_index()
    return r[r.index.isin(cal)]

OLD = ["portfolio_core", "mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf", "meanrev_etf_opt",
       "meanrev_etf_opt_1540", "vix_term_regime", "orb_dax_futures", "pairs_coint"]
NEW = ["rb_core", "xa_trend", "tsy_eom", "crypto_trend", "muni_cef_january"]
def load_all():
    return pd.DataFrame({**{k: record(k) for k in OLD}, **{k: _nl(k) for k in NEW}}).reindex(cal)

def ex(r): r = r.dropna(); return r - rf.reindex(r.index)
def sr(x): x = np.asarray(x, float); return float(x.mean() / x.std(ddof=1) * 252**.5)
def dd(r): e = (1 + r).cumprod(); return float((e / e.cummax().clip(lower=1) - 1).min())
def cagr(r): return float((1 + r).prod() ** (252 / len(r)) - 1)
def boot_idx(n, B=4000, block=21, seed=1):
    from quantdesk.validation import stationary_bootstrap_indices as f
    return f(n, B, block, np.random.default_rng(seed)).astype(np.int32)
_IX = {}
def ci(a, b=None, B=4000, block=21):
    """95% stationary bootstrap interval of the Sharpe of a (or Sharpe a minus Sharpe b, paired). Inputs excess returns."""
    a = np.asarray(a, float); n = len(a)
    ix = _IX.setdefault((n, B, block), boot_idx(n, B, block))
    f = lambda z: (lambda s: s.mean(1) / s.std(1, ddof=1) * 252**.5)(z[ix])
    d = f(a) if b is None else f(a) - f(np.asarray(b, float))
    return [float(v) for v in np.percentile(d, [2.5, 97.5])]
def nw(y, X):
    """OLS with Newey-West errors; X DataFrame of excess regressors. alpha annualised."""
    d = pd.concat([y.rename("y"), X], axis=1).dropna(); Y = d["y"].to_numpy(); Z = np.column_stack([np.ones(len(d)), d.iloc[:, 1:]])
    P = np.linalg.inv(Z.T @ Z); b = P @ Z.T @ Y; e = Y - Z @ b; u = Z * e[:, None]; S = u.T @ u
    L = int(4 * (len(d) / 100) ** (2 / 9))
    for k in range(1, L + 1): g = u[k:].T @ u[:-k]; S += (1 - k / (L + 1)) * (g + g.T)
    V = P @ S @ P; resid = pd.Series(e + b[0], index=d.index)
    return dict(alpha=b[0] * 252, alpha_se=V[0, 0]**.5 * 252, t=b[0] / V[0, 0]**.5, beta=dict(zip(X.columns, b[1:])), r2=1 - e.var() / Y.var(), resid=resid)
def stats(r, a=None, b=None):
    r = r.loc[a:b].dropna(); x = ex(r); lo, hi = ci(x)
    return dict(sr=sr(x), lo=lo, hi=hi, cagr=cagr(r), vol=float(r.std() * 252**.5), dd=dd(r))
