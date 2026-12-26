# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Shared code of the `events` search area: panel cut at the end of development, event books, trials log.

Conventions. ``sig`` is the session index whose close is the last information used; the order is filled at the close
of sig+1 (lag 1), the first return earned is that of sig+2, the last that of sig+1+hold. Everything is cut at
2021-12-31 BEFORE any figure is computed (locked period of the brief)."""
from __future__ import annotations

import csv
import datetime as dt
import functools
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from quantdesk import us_panel  # noqa: E402

CUT = pd.Timestamp("2021-12-31")
STORE = Path(os.environ["QUANTDESK_STORE"])
SCRATCH = Path(os.environ.get("EV_SCRATCH", "/private/tmp/claude-501/s/458681496549/scratchpad/search/events"))
TRIALS = HERE / "trials.csv"


@functools.lru_cache(None)
def panel():
    """Large, mid and small US stocks with dead names, 2016-01-04 to 2021-12-31."""
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2016-01-04", end=str(CUT.date()), lookback=0,
                      extra=["SPY", "IWM", "IJR", "IJH"], fields=("open",), verify=False)
    assert p.close.index[-1] <= CUT
    return p


@functools.lru_cache(None)
def base():
    p = panel()
    r = p.close.pct_change(fill_method=None)
    ends = p.delisting("by_reason_v1")
    last = p.close.apply(lambda s: s.last_valid_index())
    pos = p.close.index.get_indexer(last)
    for lab, x in ends.items():                       # what the holder gets on the day after the last price
        j = p.close.columns.get_loc(lab)
        if pos[j] + 1 < len(r):
            r.iat[pos[j] + 1, j] = x if x == x else 0.0
    dv = p.dollar_volume.rolling(60, min_periods=20).median()
    ok = p.member & (p.price >= 3) & (dv >= 5e6) & ~p.suspect
    big = band("r1000") & ok
    return dict(r=r, dv=dv, ok=ok, big=big, small=ok & ~big)


@functools.lru_cache(None)
def band(name):
    p = panel()
    q = us_panel.load(name, start="2016-01-04", end=str(CUT.date()), lookback=0, verify=False)
    return q.member.reindex(columns=p.close.columns, fill_value=False)


@functools.lru_cache(None)
def bench():
    """Equal-weight daily return of the tradable large and small stocks (yesterday's eligibility)."""
    b = base()
    f = lambda m: b["r"].where(m.shift(1, fill_value=False)).clip(-.9, 3).mean(axis=1).fillna(0)  # noqa: E731
    return pd.DataFrame({"big": f(b["big"]), "small": f(b["small"]),
                         "SPY": b["r"]["SPY"].fillna(0), "IWM": b["r"]["IWM"].fillna(0)})


@functools.lru_cache(None)
def tbill():
    x = pd.read_csv(STORE / "meta/rates.csv")
    x.columns = [c.lower() for c in x.columns]
    d = x.set_index(pd.to_datetime(x[x.columns[0]])).iloc[:, 1].astype(float)
    return (d.reindex(panel().close.index, method="ffill") / 100 / 252).fillna(0)


@functools.lru_cache(None)
def cikmap():
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik", "date"])
    m = m.dropna()
    m["cik"] = m["cik"].astype(str).str.zfill(10)
    return m.groupby(["cik", "label"])["date"].agg(["min", "max"]).reset_index()


def to_labels(ev: pd.DataFrame) -> pd.DataFrame:
    """cik + day -> panel label (the one listed closest to the day; the more traded of two share classes)."""
    ev = ev.copy()
    ev["cik"] = ev["cik"].astype(str).str.zfill(10)
    ev["_i"] = range(len(ev))
    x = ev.merge(cikmap(), on="cik")
    x = x[x["label"].isin(panel().close.columns)]
    d = x["day"]
    x["gap"] = np.maximum((pd.to_datetime(x["min"]) - d).dt.days, (d - pd.to_datetime(x["max"])).dt.days).clip(lower=0)
    x = x[x["gap"] <= 200].sort_values(["_i", "gap", "label"]).drop_duplicates("_i")
    return x.drop(columns=["_i", "min", "max", "gap"]).reset_index(drop=True)


def sig_index(day: pd.Series) -> np.ndarray:
    """Last session on or before the New York day on which the news was public (-1 if none)."""
    return panel().close.index.searchsorted(pd.DatetimeIndex(day), side="right") - 1


def ny(ts: pd.Series) -> pd.Series:
    return pd.to_datetime(ts, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)


def book(ev: pd.DataFrame, hold, cost=(5, 15), min_names=20, universe="ok", short=False, skip=0, start=None):
    """Calendar-time book of events (columns label, sig; optional `end` = exit session index).

    Returns per-event net-of-benchmark returns and the daily book: equal weight 1/max(n, min_names) in every live
    position, the rest in T-bills. One position per stock at a time."""
    b, bm = base(), bench()
    r = b["r"].to_numpy()
    ok, big = b[universe].to_numpy(), b["big"].to_numpy()
    cols = {c: j for j, c in enumerate(b["r"].columns)}
    T = len(r)
    LAST = last_session()
    act = np.zeros(T)
    port, bmk, costs, rows = np.zeros(T), np.zeros(T), np.zeros(T), []
    ev = ev[ev["label"].isin(cols)].drop_duplicates(["label", "sig"]).sort_values("sig")
    busy: dict[str, int] = {}
    B = bm[["small", "big"]].to_numpy()
    for e in ev.itertuples():
        s, j = int(e.sig) + skip, cols[e.label]
        if s < 0 or s + 2 >= T or not ok[s, j] or np.isnan(b["r"].iat[s + 1, j]) or busy.get(e.label, -1) > s + 1:
            continue
        x = min((int(e.end) if hasattr(e, "end") else s + 1 + hold), T - 1)
        x = min(x, LAST[j] + 1)                      # a stock that stopped trading leaves the book, its cash goes to T-bills
        if x <= s + 1:
            continue
        busy[e.label] = x
        k = int(big[s, j])
        q = np.nan_to_num(r[s + 2:x + 1, j])
        z = B[s + 2:x + 1, k]
        n = slice(s + 2, x + 1)
        act[n] += 1
        port[n] += q
        bmk[n] += z
        c = cost[0] if k else cost[1]
        costs[s + 2] += c / 1e4
        costs[x] += c / 1e4
        rows.append((e.label, s, x, k, np.prod(1 + q) - 1, np.prod(1 + z) - 1, 2 * c / 1e4))
    tr = pd.DataFrame(rows, columns=["label", "sig", "exit", "big", "ret", "bm", "cost"])
    idx = b["r"].index
    den = np.maximum(act, min_names)
    tb = tbill().to_numpy()
    sgn = -1 if short else 1
    d = pd.DataFrame({"n": act, "gross": sgn * port / den + (1 - act / den) * tb, "cost": costs / den,
                      "bm": bmk / den + (1 - act / den) * tb, "tb": tb}, index=idx)
    d["net"] = d["gross"] - d["cost"]
    d["net2"] = d["gross"] - 2 * d["cost"]
    if start is not None:
        d = d[d.index >= start]
        tr = tr[tr["sig"] >= idx.searchsorted(pd.Timestamp(start)) - 1]
    first = np.flatnonzero(d["n"].to_numpy() > 0)
    return tr, d.iloc[first[0]:] if len(first) else d


@functools.lru_cache(None)
def last_session():
    v = panel().close.notna().to_numpy()
    return len(v) - 1 - v[::-1].argmax(axis=0)


def tstat(x, lags=5):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    e = x - x.mean()
    v = e @ e / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def ols_alpha(y, X):
    A = np.column_stack([np.ones(len(y)), X])
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    e = y - A @ c
    XtX = np.linalg.inv(A.T @ A)
    S = (A * e[:, None]).T @ (A * e[:, None])
    for k in range(1, 6):
        G = (A[k:] * e[k:, None]).T @ (A[:-k] * e[:-k, None])
        S += (1 - k / 6) * (G + G.T)
    se = np.sqrt(np.diag(XtX @ S @ XtX))
    return c[0] * 252, c[0] / se[0], c[1:]


def summary(tr, d, bm_cols=("SPY", "small")):
    x = (tr["ret"] - tr["bm"]) * 1e4
    m = pd.Series(x.to_numpy(), index=pd.PeriodIndex(panel().close.index[tr["sig"]], freq="M"))
    mm = m.groupby(level=0).mean()
    # event mean with standard error clustered by month
    g = (m - m.mean()).groupby(level=0).sum()
    t = m.mean() / (np.sqrt((g ** 2).sum()) / len(m))
    net, ex = d["net"], d["net"] - d["tb"]
    eq = (1 + net).cumprod()
    f = bench().loc[d.index, list(bm_cols)].sub(d["tb"], axis=0)
    a, ta, be = ols_alpha(ex.to_numpy(), f.to_numpy())
    rel = d["net"] - d["bm"]
    yr = rel.groupby(rel.index.year).sum() * 100
    return dict(events=len(tr), names=round(d["n"].mean(), 1), ev_bp=round(m.mean(), 1), ev_t=round(t, 2),
                ev_med=round(x.median(), 1), hit=round((x > 0).mean() * 100),
                ret=round((eq.iloc[-1] ** (252 / len(d)) - 1) * 100, 1), vol=round(net.std() * 252 ** .5 * 100, 1),
                sharpe=round(ex.mean() / ex.std() * 252 ** .5, 2), dd=round((eq / eq.cummax() - 1).min() * 100, 1),
                net2=round(d["net2"].mean() * 252 * 100, 1),
                rel=round(rel.mean() * 252 * 100, 2), rel_t=round(tstat(rel), 2),
                rel2=round((d["net2"] - d["bm"]).mean() * 252 * 100, 2),
                alpha=round(a * 100, 2), alpha_t=round(ta, 2), beta=[round(float(v), 2) for v in be],
                turn=round(d["cost"].sum() / 1e-3 / (len(d) / 252), 1),
                years={int(k): round(v, 1) for k, v in yr.items()}, bigsplit=(
                    round(x[tr["big"] == 1].mean(), 1), round(x[tr["big"] == 0].mean(), 1)), n_months=len(mm))


def log(idea, variant, period, figure):
    new = not TRIALS.exists()
    with TRIALS.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerow([idea, variant, period, figure, dt.date.today().isoformat()])


def show(idea, variant, tr, d, period="2016-2021", **kw):
    s = summary(tr, d, **kw)
    print(f"\n== {idea} | {variant}")
    for k, v in s.items():
        print(f"   {k}: {v}", end=";" if k not in ("hit", "dd", "rel2", "turn") else "\n")
    print()
    log(idea, variant, period, f"events {s['events']}; per event vs size-matched EW {s['ev_bp']} bp (t {s['ev_t']}); "
        f"net {s['ret']}% Sharpe {s['sharpe']}; vs matched EW {s['rel']}%/y (t {s['rel_t']}), 2x cost {s['rel2']}")
    return s
