# ruff: noqa: E501
"""Shared tools of the etf_allocation screens (search of 26 to 28 Dec 2026).

THE CUT: every loader here drops all rows after DEV_END (2021-12-31) before anything is computed.
TIMING (lag 1): a target decided on closes to day t is filled at the close of t+1 and earns from t+2.
COSTS: ``cost`` is per side on every unit traded (0.0005 base, 0.0010 double); idle cash earns the
T-bill, borrowed cash pays the bill plus ``spread``. Weights drift between trades.
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts" / "nl" / "data"))
import loaders  # noqa: E402
import loaders_xasset as lx  # noqa: E402

DEV_END = "2021-12-31"
STORE = Path(os.environ["QUANTDESK_STORE"])
TRIALS = Path(__file__).with_name("trials.csv")
RNG_SEED = 20261226


def prices(tickers, field="adj_close", start=None):
    """Wide closes of funds, cut at DEV_END, on SPY's calendar."""
    want = sorted(set(tickers) | {"SPY"})
    p = lx.load_etf_panel(field, want, start=start, end=DEV_END)
    p = p[p["SPY"].notna()]
    assert p.index.max() <= pd.Timestamp(DEV_END)
    return p[list(dict.fromkeys(tickers))]


def bill(index):
    """Daily T-bill return for the days of ``index`` (rate of the day before, calendar days)."""
    r = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")["dtb3"]
    r = r[:DEV_END].reindex(index.union(r[:DEV_END].index)).ffill().reindex(index).shift(1).bfill()
    days = pd.Series(index, index=index).diff().dt.days.fillna(1)
    return r / 100 / 360 * days


def yahoo_index(sym, field="close"):
    """Daily store series such as ``_iVIX`` cut at DEV_END."""
    return pd.read_parquet(STORE / "daily" / f"{sym}.parquet")[field].loc[:DEV_END]


def french_market():
    """French US market total return and bill, daily, 1926-07 to DEV_END (decimals)."""
    f = loaders.french_us_factors("daily", "ff3")
    f = f.loc[:DEV_END]
    return f


def rebalance_days(index, freq):
    """Boolean: decision days. ``W`` last session of the week, ``M`` of the month, ``D`` all."""
    if freq == "D":
        return pd.Series(True, index=index)
    key = index.to_period("W-FRI" if freq == "W" else "M")
    s = pd.Series(key, index=index)
    out = s != s.shift(-1)
    out.iloc[-1] = False
    return out


def simulate(target, rets, rf, cost=0.0005, spread=0.005, lag=1):
    """Net daily returns. ``target``: rows only on decision days (NaN row = no order)."""
    cols = list(target.columns)
    r = rets[cols].fillna(0.0).to_numpy()
    idx = rets.index
    t = target.reindex(idx)
    has = t.notna().any(axis=1).to_numpy()
    tv = t.fillna(0.0).to_numpy()
    c = rf.reindex(idx).to_numpy()
    n, k = r.shape
    w = np.zeros(k)
    out = np.zeros(n)
    turn = np.zeros(n)
    expo = np.zeros((n, k))
    for i in range(n):
        expo[i] = w
        cash = 1.0 - w.sum()
        cr = c[i] if cash >= 0 else c[i] + spread / 252
        g = float(w @ r[i]) + cash * cr
        w = w * (1 + r[i]) / (1 + g)
        j = i - lag
        if j >= 0 and has[j]:
            tr = np.abs(tv[j] - w).sum()
            g -= tr * cost
            turn[i] = tr
            w = tv[j].copy()
        out[i] = g
    first = np.argmax(turn > 0) + 1
    s = slice(first, None)
    return (pd.Series(out, idx).iloc[s], pd.Series(turn, idx).iloc[s],
            pd.DataFrame(expo, idx, cols).iloc[s])


def maxdd(x):
    v = (1 + x).cumprod()
    return float((v / v.cummax().clip(lower=1.0) - 1).min())


def sharpe(x, rf):
    e = x - rf.reindex(x.index)
    return float(e.mean() / e.std() * np.sqrt(252)) if e.std() > 0 else np.nan


def cagr(x):
    return float((1 + x).prod() ** (252 / len(x)) - 1)


def alpha_t(x, b, rf, lags=10):
    """Alpha a year, Newey-West t and beta of excess x on excess b (b may be a DataFrame)."""
    y = (x - rf.reindex(x.index)).to_numpy()
    b = b.to_frame() if isinstance(b, pd.Series) else b
    bx = b.reindex(x.index).sub(rf.reindex(x.index), axis=0).to_numpy()
    X = np.column_stack([np.ones(len(y)), bx])
    xi = np.linalg.inv(X.T @ X)
    co = xi @ X.T @ y
    u = (y - X @ co)[:, None] * X
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    v = xi @ s @ xi
    return float(co[0] * 252), float(co[0] / np.sqrt(v[0, 0])), float(co[1])


def boot_diff(x, b, rf, n=1000, block=21):
    """95% interval of Sharpe(x) minus Sharpe(b), paired circular block bootstrap."""
    rng = np.random.default_rng(RNG_SEED)
    a = np.column_stack([(x - rf.reindex(x.index)), (b.reindex(x.index) - rf.reindex(x.index))])
    m = len(a)
    k = int(np.ceil(m / block))
    d = []
    for _ in range(n):
        i = (rng.integers(0, m, k)[:, None] + np.arange(block)).ravel()[:m] % m
        z = a[i]
        q = z.mean(0) / z.std(0) * np.sqrt(252)
        d.append(q[0] - q[1])
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def report(name, x, rf, bench, turn=None, x2=None, expo=None, parts=3, quiet=False):
    """One dict of figures against ``bench`` (same days), printed as a block."""
    b = bench.reindex(x.index)
    r = rf.reindex(x.index)
    scale = (x - r).std() / (b - r).std()
    bm = r + scale * (b - r)
    a, t, beta = alpha_t(x, b, rf)
    lo, hi = boot_diff(x, b, rf)
    y = (1 + x).groupby(x.index.year).prod() - 1
    yb = (1 + b).groupby(b.index.year).prod() - 1
    d = np.log1p(y) - np.log1p(yb)
    cuts = np.array_split(np.arange(len(x)), parts)
    sub = [(sharpe(x.iloc[c], rf), sharpe(b.iloc[c], rf)) for c in cuts]
    o = dict(name=name, start=str(x.index[0].date()), end=str(x.index[-1].date()), ret=cagr(x),
             vol=float(x.std() * 252**0.5), sr=sharpe(x, rf), mdd=maxdd(x), b_ret=cagr(b),
             b_vol=float(b.std() * 252**0.5), b_sr=sharpe(b, rf), b_mdd=maxdd(b), bm_ret=cagr(bm),
             bm_mdd=maxdd(bm), dsr_lo=lo, dsr_hi=hi, alpha=a, t=t, beta=beta,
             turn=float(turn.mean() * 252) if turn is not None else np.nan,
             trades=float((turn > 0.02).mean() * 252) if turn is not None else np.nan,
             sr2=sharpe(x2, rf) if x2 is not None else np.nan,
             ret2=cagr(x2) if x2 is not None else np.nan, sub=sub,
             best_year=int(d.idxmax()), best_year_rel=float(d.max()), rel_total=float(d.sum()),
             years_ahead=f"{int((d > 0).sum())}/{len(d)}")
    if not quiet:
        s = " ".join(f"{p:.2f}/{q:.2f}" for p, q in sub)
        print(f"{name:34s} {o['start'][:7]}..{o['end'][:7]} ret {o['ret']:6.1%} vol {o['vol']:5.1%} "
              f"SR {o['sr']:.2f} dd {o['mdd']:.0%} | bench {o['b_ret']:.1%} SR {o['b_sr']:.2f} dd {o['b_mdd']:.0%}"
              f" samevol {o['bm_ret']:.1%} dd {o['bm_mdd']:.0%} | dSR [{lo:.2f},{hi:.2f}] a {a:.1%} t {t:.1f} b {beta:.2f}"
              f" | turn {o['turn']:.1f} trd {o['trades']:.0f} SR2x {o['sr2']:.2f} | sub {s}"
              f" | best {o['best_year']} {o['best_year_rel']:+.0%} of {o['rel_total']:+.0%} ahead {o['years_ahead']}")
    return o


def run(name, target, rets, rf, bench, idea=None, cost=0.0005, spread=0.005, log=True, note=""):
    x, tn, ex = simulate(target, rets, rf, cost, spread)
    x2, _, _ = simulate(target, rets, rf, 2 * cost, spread)
    o = report(name, x, rf, bench, tn, x2, ex)
    if log and idea:
        trial(idea, name, o, note)
    return x, ex, o


def trial(idea, variant, o, note=""):
    """Append one row to trials.csv; the same idea and variant on the same day is not repeated."""
    head = ["idea", "variant", "period", "ret", "vol", "sharpe", "maxdd", "bench_sharpe", "bench_maxdd",
            "alpha", "alpha_t", "turnover", "sharpe_double_cost", "note", "date"]
    f3 = lambda v: "" if v is None or v != v else f"{v:.3f}"  # noqa: E731
    row = [idea, variant, f"{o.get('start', '')}..{o.get('end', '')}"] + [
        f3(o.get(k, np.nan)) for k in ("ret", "vol", "sr", "mdd", "b_sr", "b_mdd", "alpha", "t", "turn", "sr2")
    ] + [note, str(date.today())]
    old = list(csv.reader(TRIALS.open())) if TRIALS.exists() else [head]
    old = [q for q in old if not (q[0] == idea and q[1] == variant)]
    with TRIALS.open("w", newline="") as h:
        csv.writer(h).writerows([*old, row])
