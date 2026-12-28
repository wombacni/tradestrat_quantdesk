# ruff: noqa: B905, E501, E702, E731, E741, I001
"""Checker's own build of ml_setting_persistence (from the frozen plan and config alone).

Indexing: fill k = last row of the k-th calendar month of a unit. Holding period m runs from the
fill close m-1 to the fill close m. P[m] = position held in period m (decided at fill m-1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LB = (1, 3, 6, 9, 12, 18, 24)
CHOICE, WIN, LEAST, LEAST_RS, SHARE = 120, 36, 24, 6, 0.6666666667


class Unit:
    """ret: DataFrame dates x members of daily returns (NaN = no value)."""

    def __init__(self, ret: pd.DataFrame, rf: np.ndarray | None = None):
        ret = ret[ret.notna().any(axis=1)]
        self.dates = ret.index
        self.cols = list(ret.columns)
        v = ret.to_numpy(float)
        has = ~np.isnan(v)
        idx = np.cumprod(1.0 + np.where(has, v, 0.0), axis=0)
        idx[np.cumsum(has, axis=0) == 0] = np.nan
        cnt = np.zeros_like(v)
        c = np.cumsum(has, axis=0)
        cnt = c.copy()
        cnt[25:] = c[25:] - c[:-25]
        self.index, self.present = idx, cnt > 5
        per = self.dates.year * 12 + self.dates.month - 1
        last = np.r_[per[1:] != per[:-1], True]
        self.F = np.flatnonzero(last)
        self.month = np.asarray(per)[self.F]          # year*12+month-1 of fill k
        assert (np.diff(self.month) == 1).all(), "a calendar month without rows"
        K, N = len(self.F), v.shape[1]
        self.K, self.N = K, N
        self.H = np.full((K, N), np.nan)
        self.H[1:] = idx[self.F[1:]] / idx[self.F[:-1]] - 1.0
        # T-bill over each holding period (rf: daily rate on the unit's rows)
        self.Hrf = np.zeros(K)
        if rf is not None:
            g = np.cumprod(1.0 + rf)
            self.Hrf[1:] = g[self.F[1:]] / g[self.F[:-1]] - 1.0

    def lookback(self, L):
        out = np.full((self.K, self.N), np.nan)
        for k in range(L, self.K):
            s, s0 = self.F[k] - 1, self.F[k - L] - 1
            if s0 < 0:
                continue
            ok = self.present[s] & self.present[s0]
            out[k, ok] = self.index[s, ok] / self.index[s0, ok] - 1.0
        return out

    def member_vol(self):
        both = np.zeros((self.K, self.N), bool)
        both[1:] = self.present[self.F[1:]] & self.present[self.F[:-1]]
        x = np.where(both, self.H, np.nan)
        out = np.full((self.K, self.N), np.nan)
        for k in range(1, self.K):
            w = x[max(0, k - WIN):k]                   # periods k-36 .. k-1
            n = (~np.isnan(w)).sum(axis=0)
            ok = n >= LEAST
            if ok.any():
                out[k, ok] = np.nanstd(w[:, ok], axis=0, ddof=1)
        return out


def raw_weights(u: Unit, rule: str, L: int, vol=None):
    """Raw book decided at fill k; rows of NaN where there is no book."""
    lb = u.lookback(L)
    W = np.full((u.K, u.N), np.nan)
    for k in range(u.K):
        has = ~np.isnan(lb[k])
        if rule in ("RS", "LONG"):
            n = has.sum()
            if n < LEAST_RS:
                continue
            x = lb[k, has]
            srt = np.sort(x)
            # percentile rank, ties averaged
            pct = (np.searchsorted(srt, x, "left") + np.searchsorted(srt, x, "right") + 1) / 2 / n
            top = pct > SHARE
            w = np.zeros(u.N)
            ntop = top.sum()
            members = np.flatnonzero(has)
            if ntop:
                w[members[top]] = 1.0 / ntop
            if rule == "RS":
                w[members] -= 1.0 / n
                if not ntop:          # everything tied: no book
                    continue
            W[k] = w
        else:
            use = has & (np.nan_to_num(vol[k]) > 0)
            if not use.any():
                continue
            w = np.zeros(u.N)
            w[use] = np.sign(lb[k, use]) / vol[k, use] / use.sum()
            W[k] = w
    return W


def gross_of(u: Unit, W: np.ndarray, long_only=False):
    """Gross return of period m from the weights decided at fill m-1."""
    g = np.full(u.K, np.nan)
    for m in range(1, u.K):
        w = W[m - 1]
        if np.isnan(w[0]):
            continue
        nz = w != 0
        assert not np.isnan(u.H[m, nz]).any()
        g[m] = w[nz] @ u.H[m, nz] - (w.sum() * u.Hrf[m] if long_only else 0.0)
    return g


def equal_risk(u: Unit, W: np.ndarray, long_only=False):
    """Positions P[m] (period m), equal risk by the book's own gross returns."""
    g = gross_of(u, W, long_only)
    P = np.full((u.K, u.N), np.nan)
    for k in range(u.K - 1):
        if np.isnan(W[k, 0]):
            continue
        w = g[max(0, k - WIN):k]                       # periods ending at fill k-36 .. k-1
        w = w[~np.isnan(w)]
        if len(w) < LEAST:
            continue
        v = np.std(w, ddof=1) * np.sqrt(12)
        if v > 0:
            P[k + 1] = W[k] / v
    return P


def run_book(u: Unit, P: np.ndarray, start: int, rate: np.ndarray, long_only=False,
             stop: int | None = None):
    """Gross, net and turnover of the positions P from period ``start``, entered from cash."""
    gross, net, turn = (np.full(u.K, np.nan) for _ in range(3))
    old = np.zeros(u.N)
    for m in range(start, u.K if stop is None else stop):
        w = P[m]
        assert not np.isnan(w).any(), "gap in a book"
        h = np.nan_to_num(u.H[m - 1])
        d = np.abs(w - old * (1.0 + h))
        nz = w != 0
        assert not np.isnan(u.H[m, nz]).any()
        gross[m] = w[nz] @ u.H[m, nz] - (w.sum() * u.Hrf[m] if long_only else 0.0)
        net[m] = gross[m] - d @ rate
        turn[m] = d.sum()
        old = w
    return gross, net, turn


def history_start(grosses):
    ok = ~np.isnan(np.array(grosses)).any(axis=0)
    bad = np.flatnonzero(~ok)
    return 0 if len(bad) == 0 else int(bad[-1]) + 1


def unit_setup(u: Unit, rule: str, long_only=False):
    vol = u.member_vol() if rule == "TS" else None
    Ps = [equal_risk(u, raw_weights(u, rule, L, vol), long_only) for L in LB]
    grosses = []
    for P in Ps:
        g = np.full(u.K, np.nan)
        for m in range(1, u.K):
            if not np.isnan(P[m, 0]):
                nz = P[m] != 0
                g[m] = P[m, nz] @ u.H[m, nz]
        grosses.append(g)
    return Ps, history_start(grosses)


def unit_books(u: Unit, Ps, h: int, rate: np.ndarray, use=range(7), long_only=False, months7=None):
    """All books of one unit at one cost level, settings ``use`` (indices into LB)."""
    use = list(use)
    singles = [run_book(u, Ps[i], h, rate, long_only) for i in use]
    net_s = np.array([s[1] for s in singles])
    gross_s = np.array([s[0] for s in singles])
    Pavg = np.mean([Ps[i] for i in use], axis=0)
    avg = run_book(u, Pavg, h, rate, long_only)
    year = u.month // 12
    picks = {}
    for k in range(u.K - 1):
        if u.month[k] % 12 != 11 or k - CHOICE < h:
            continue
        Y = year[k] + 1
        window = net_s[:, k - CHOICE:k]              # periods k-120 .. k-1 (end November)
        assert window.shape[1] == CHOICE and not np.isnan(window).any()
        s = window.sum(axis=1)
        picks[int(Y)] = int(np.argmax(s))            # first maximum = shortest look-back
    # whole calendar years of periods
    def periods(Y):
        m = np.flatnonzero(year == Y)
        return m if len(m) == 12 else None
    years = [Y for Y in picks if periods(Y) is not None and periods(Y)[0] >= h]
    out = {"singles": singles, "net_s": net_s, "gross_s": gross_s, "avg": avg, "picks": picks,
           "years": years, "h": h}
    if not years:
        return out
    def book(pickmap, ys):
        P = np.full((u.K, u.N), np.nan)
        for Y in ys:
            m = periods(Y)
            P[m] = Ps[use[pickmap[Y]]][m]
        start = periods(ys[0])[0]
        return run_book(u, P, start, rate, long_only, periods(ys[-1])[-1] + 1)
    out["choice"] = book(picks, years)
    old_years = [Y for Y in years if Y - 10 in picks]
    out["old_years"] = old_years
    if old_years:
        out["old"] = book({Y: picks[Y - 10] for Y in old_years}, old_years)
    out["D_months"] = np.concatenate([periods(Y) for Y in years])
    out["F_months"] = (np.concatenate([periods(Y) for Y in old_years]) if old_years
                       else np.array([], int))
    return out


def vol1(x):
    return x / (np.std(x, ddof=1) * np.sqrt(12))


def cluster(diffs, months, mult=1.73, lag=(2 / 3, 1 / 3)):
    """diffs: list of monthly difference arrays per unit; months: list of year*12+month-1."""
    x = np.concatenate(diffs)
    y = np.concatenate(months) // 12
    D = 12 * x.mean()
    ys = np.arange(y.min(), y.max() + 1)
    e = np.array([(12 * x[y == t] - D).sum() for t in ys])
    var = (e @ e + 2 * (lag[0] * (e[1:] @ e[:-1]) + lag[1] * (e[2:] @ e[:-2]))) / len(x) ** 2
    se = np.sqrt(max(var, 0.0))
    return {"est": float(D), "se": float(se), "low": float(D - mult * se),
            "high": float(D + mult * se), "unit_months": int(len(x)),
            "unit_years": int(len(x) // 12), "first_year": int(ys[0])}
