# ruff: noqa: E501
"""Area risk_budget: the loss-limited books of the search as (net return, risky share, benchmark, T-bill), cut at the end of
development by the areas' own loaders, and the arithmetic of holding them at a scale. See params.yaml (written first)."""

from __future__ import annotations

import csv
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
SCRATCH = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/risk_budget")
SCRATCH.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE.parent / "portfolio"))
import lib  # noqa: E402  (portfolio's: refuses rows after 2021-12-31)

C = yaml.safe_load((HERE / "params.yaml").read_text())
S = C["financing"]["headline"]


def scaled(net, rf, expo, k, spread=S, bps=5.0, bill=0.0, per_year=252):
    """A book held at scale k, restored daily: its excess return times k, a loan for what is above the money, the reset trades.
    ``bill``: percent a year paid on the loan where the book's own idle money earns nothing (coins); else 0, as rf holds it."""
    x = net - rf
    loan = np.maximum(k * expo - 1, 0)
    return rf + k * x - loan * (spread + bill) / 100 / per_year - k * np.abs(x) * loan * bps / 1e4


def at(d: pd.DataFrame, k: float, spread: float = S) -> pd.Series:
    coin = "bill" in d
    return scaled(d.net, d.rf, d.expo, k, spread, 10.0 if coin else 5.0, d.bill if coin else 0.0, 365.25 if coin else 252)


def year_of(d):
    return 365.25 if "bill" in d else 252


def cagr(r, per_year=252):
    return float(np.expm1(np.log1p(np.asarray(r)).mean() * per_year))


def scale_for_loss(d, target, spread=S, hi=12.0):
    lo = 0.0
    for _ in range(24):
        k = (lo + hi) / 2
        q = at(d, k, spread).to_numpy()
        lo, hi = (k, hi) if q.min() > -1 and lib.max_dd(q) > target else (lo, k)
    return lo


def scale_for_vol(d):
    return float((d.bench - d.rf).std() / (d.net - d.rf).std())


def month_rows(ix):
    m = np.asarray(ix.year * 12 + ix.month)
    cut = np.flatnonzero(np.r_[True, m[1:] != m[:-1]])
    return np.split(np.arange(len(ix)), cut[1:])


def month_draws(n, block, draws, seed, length=None):
    g = np.random.default_rng(seed)
    want = length or n
    s = g.integers(0, n, (draws, -(-want // block)))
    return ((s[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :want]) % n


def growth_interval(a: pd.Series, b: pd.Series, block, draws=None, per_year=252):
    """Difference of compound returns a year (points), 95% interval and share at or below zero; months drawn in blocks, paired."""
    M = month_rows(a.index)
    la, lb = np.log1p(a.to_numpy()), np.log1p(b.to_numpy())
    t = np.array([[la[i].sum(), lb[i].sum(), len(i)] for i in M])
    q = t[month_draws(len(M), block, draws or C["bootstrap"]["draws"], C["bootstrap"]["seed"])].sum(1)
    d = (np.expm1(q[:, 0] / q[:, 2] * per_year) - np.expm1(q[:, 1] / q[:, 2] * per_year)) * 100
    est = (np.expm1(la.mean() * per_year) - np.expm1(lb.mean() * per_year)) * 100
    return est, *np.percentile(d, [2.5, 97.5]), float((d <= 0).mean())


def log(rows):
    p = HERE / "trials.csv"
    cols = ["idea", "variant", "book", "period", "figure", "date"]
    seen = {tuple(r[c] for c in cols[:4]) for r in csv.DictReader(p.open())} if p.exists() else set()
    new = not p.exists()
    with p.open("a", newline="") as f:
        w = csv.DictWriter(f, cols)
        if new:
            w.writeheader()
        for r in rows:
            if tuple(str(r[c]) for c in cols[:4]) not in seen:
                w.writerow({**{c: r[c] for c in cols[:5]}, "date": str(date.today())})


def gates(mkt: pd.Series) -> dict:
    """Exposure paths (quarters, signal to t-1, traded at the close of t) on an index's daily total return."""
    from gates_abroad import gate_states
    from stagger import stagger

    e = {g: stagger(s) for g, s in gate_states(mkt).items()}
    return {**e, "mix": sum(e.values()) / 2}


def gated(book, rf, e, bps):
    return e * book + (1 - e) * rf - e.diff().abs().fillna(0) * bps / 1e4


def mix2(cols, w0):
    """Two parts reset at month ends, 5 bp (portfolio/long_two_part.py; copied, because importing that file runs it)."""
    import screen_risk as sr

    X, me = pd.concat(cols, axis=1).to_numpy(), sr.month_ends(cols[0].index).to_numpy()
    w0, out = np.array(w0), []
    w = w0.copy()
    for t, x in enumerate(X):
        r = w @ x
        w = w * (1 + x) / (1 + r)
        if me[t]:
            r -= np.abs(w - w0).sum() * 5e-4
            w = w0.copy()
        out.append(r)
    return pd.Series(out, cols[0].index)


def frame(net, expo, bench, rf):
    d = pd.DataFrame({"net": net, "expo": expo, "bench": bench, "rf": rf}).dropna()
    assert d.index[-1] <= pd.Timestamp("2024-12-31") and d.index.is_unique
    return d


def build() -> dict:
    import stagger as st

    m = lib.market()
    mk, rf = m["mkt"], m["rf"]
    E = gates(mk)
    a = C["books"]["index_mix"]["from"]
    out = {}
    for g in ("mix", "trend", "turn"):
        e = E[g].loc[a:]
        out[f"index_{g}"] = frame(gated(mk.loc[a:], rf.loc[a:], e, 10), e, mk.loc[a:], rf.loc[a:])
    W = lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1928-11-01":] - 0.01 / 252
    e, f = E["turn"].reindex(W.index), rf.reindex(W.index)
    Wf = gated(W, f, e, 10)
    out["winners_turn"] = frame(Wf, e, mk.reindex(W.index), f)
    out["winners_plain"] = frame(W, 1.0, mk.reindex(W.index), f)
    b = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"]
    days = W.loc["1963-01-02":].index
    b = b.reindex(days).fillna(0.0)
    out["long_two_part"] = frame(mix2([Wf.loc[days], b], [.5, .5]), .5 * e.loc[days] + .5, mk.loc[days], rf.loc[days])
    out["sixty_forty_long"] = frame(mix2([mk.loc[days], b], [.6, .4]), 1.0, mk.loc[days], rf.loc[days])
    # the desk's books: series rebuilt by portfolio/draft_series.py
    import draft_book as db

    get, bills, spy = db.get, db.RF, db.get("SPY")
    em = get("mom", "pos")
    out["mom"] = frame(get("mom"), em, spy, bills)
    out["mom_plain"] = frame(get("mom_plain"), 1.0, spy, bills)
    one = db.C["portfolios"]["A"]
    w = db.weights(one)
    X = db.frame(w, db.C["start"], one["end"])
    pos = pd.DataFrame({n: get(n, "pos").loc[db.C["starts"].get(n, "1900"):].reindex(X.index).fillna(0) for n in w.index})
    out["portfolio_a"] = frame(db.run(X, w), (pos * w).sum(axis=1), spy, bills)
    out["sixty_forty"] = frame(get("6040"), 1.0, spy, bills)
    calm = pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1).loc["2008-03-03":"2018-12-31"].mean(axis=1)
    half, idx, _ = st.books()["half 2008-18"]
    q = st.exposure(idx, "S1").reindex(half.index).fillna(1.0)
    out["two_part"] = frame(st.mix(st.filtered(half, lib.tbill(half.index), q, 5), calm), .5 * q + .5, spy, bills)
    return out


if __name__ == "__main__":
    b = build()
    pd.to_pickle(b, SCRATCH / "books.pkl")
    for k, d in b.items():
        s, z = lib.summary(d.net, d.rf), lib.summary(d.bench, d.rf)
        print(f"{k:18s} {d.index[0].date()} {d.index[-1].date()} net {s['cagr']:.1%} vol {s['vol']:.1%} SR {s['sharpe']:.2f} loss {s['mdd']:.0%} | bench {z['cagr']:.1%} {z['vol']:.1%} {z['sharpe']:.2f} {z['mdd']:.0%} | risky share {d.expo.mean():.2f} max {d.expo.max():.2f}")
