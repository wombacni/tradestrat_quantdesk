"""Sector-relative stock strategies (family ``sector_relative``), research only.

Pre-registered in ``docs/research/sector-relative-plan.md`` (amended 21 Dec: lag 1 headline).
Pure numpy building blocks; nothing here reads files or prices from the store, and the module is
not registered in the daily dashboard. The research script is ``scripts/research_sector_relative.py``.

Timing contract
---------------
Every signal row ``s`` uses data up to the close of ``s`` only. A target set at signal row ``s``
is *executed* at the close of row ``s + lag`` and earns the return of the next row (the engine
contract: weights at the close of ``e`` earn ``e + 1``). ``lag = 1`` is the realism rule of
``docs/WORKPLAN.md`` (decide on data to the close of t-1, order in at the close of t); ``lag = 0``
is the same-close upper bound that cannot be traded.

Definitions shared by all candidates
------------------------------------
* ``elig`` (T x N bool): point-in-time S&P 500 member, raw close and dollar-volume floors (built by
  the script from the repo's ``b_data``).
* ``labels``: sector id per name (``(N,)``, today's labels) or per name and date (``(T, N)``, the
  R²-chosen ETF of ``residual_reversal``), ``-1`` = none.
* ``ok`` (from :func:`sector_panel`): eligible, at least ``min_history`` days of prices, a label and
  a sector with at least ``min_sector`` eligible names on that date.
* Peer baseline: median over the *other* ``ok`` names of the same sector, same date (leave one out).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SUMMARY = ("Sector-relative stock rules on S&P 500 members: a stock's return, its distance from "
           "the 52-week high or its residual momentum is measured against the median of its own "
           "sector, so sector bets drop out. Pre-registered candidates (reversal and momentum) "
           "with a one-day execution lag.")

DEFAULTS: dict = {
    "min_history": 252, "min_sector": 15, "lag": 1, "gap_screen": True,
    "cost_bps": 5.0, "borrow_bps_year": 50.0,
    # A1
    "L": 21, "q": 0.20, "gross": 1.0, "min_side": 3,
    # B1
    "near_enter": 0.90, "near_keep": 0.80, "hedge": False, "beta_window": 60,
    # B2
    "theta": 1.0, "theta_exit": 0.0, "cap": 0.05, "lookback": 252, "skip": 21,
}


def _p(params: dict | None) -> dict:
    return {**DEFAULTS, **(params or {})}


# --------------------------------------------------------------------------- helpers
def month_end_rows(index: pd.DatetimeIndex) -> np.ndarray:
    """Row numbers of the last trading day of each month (the final row is never one)."""
    per = index.to_period("M")
    flag = np.zeros(len(index), dtype=bool)
    flag[:-1] = per[:-1] != per[1:]
    return np.nonzero(flag)[0]


def _shift(a: np.ndarray, k: int) -> np.ndarray:
    out = np.full(a.shape, np.nan)
    if 0 < k < len(a):
        out[k:] = a[:-k]
    elif k == 0:
        out = a.astype(float).copy()
    return out


def lab_at(labels: np.ndarray, t: int) -> np.ndarray:
    """Labels at row ``t`` for static ``(N,)`` or dated ``(T, N)`` labels."""
    return labels if labels.ndim == 1 else labels[t]


def loo_median(x: np.ndarray, labels: np.ndarray, peers: np.ndarray,
               rows: np.ndarray | None = None) -> np.ndarray:
    """Leave-one-out sector median of ``x`` (T x N).

    For every row in ``rows`` (default all) and every name with a finite ``x`` and a label: the
    median of ``x`` over the ``peers`` (bool T x N) of the same sector, excluding the name itself
    when it is a peer. NaN when no other peer exists. Rows not asked for stay NaN. Uses only the
    values of that same row, so a later row never changes an earlier one.
    """
    T, N = x.shape
    out = np.full((T, N), np.nan)
    rr = np.arange(T) if rows is None else np.asarray(rows)
    for t in rr:
        lab = lab_at(labels, t)
        xt, pt = x[t], peers[t]
        fin = np.isfinite(xt)
        for g in np.unique(lab[(lab >= 0) & fin]):
            tgt = np.nonzero((lab == g) & fin)[0]
            pidx = np.nonzero((lab == g) & fin & pt)[0]
            n = len(pidx)
            if n == 0:
                continue
            vals = xt[pidx]
            order = np.argsort(vals, kind="stable")
            s = vals[order]
            pos = np.empty(n, dtype=int)
            pos[order] = np.arange(n)
            full_med = float(np.median(s))
            is_peer = pt[tgt]
            # non-peers: median over all n peers
            out[t, tgt[~is_peer]] = full_med
            if n < 2:
                continue
            n1 = n - 1
            k = pos[np.searchsorted(pidx, tgt[is_peer])]   # rank of each peer target in s
            if n1 % 2 == 1:
                m = (n1 - 1) // 2
                med = np.where(k <= m, s[m + 1], s[m])
            else:
                a, b = n1 // 2 - 1, n1 // 2
                lo = np.where(k <= a, s[a + 1], s[a])
                hi = np.where(k <= b, s[b + 1], s[b])
                med = (lo + hi) / 2
            out[t, tgt[is_peer]] = med
    return out


def sector_panel(close: np.ndarray, elig: np.ndarray, labels: np.ndarray,
                 min_history: int = 252, min_sector: int = 15) -> dict:
    """Eligibility masks. ``base``: eligible and labelled (peer set for return diffs); ``ok``:
    base, enough history and a sector of at least ``min_sector`` such names on that date."""
    T, N = close.shape
    hist = np.cumsum(np.isfinite(close), axis=0) >= min_history
    lab = np.broadcast_to(labels, (T, N)) if labels.ndim == 1 else labels
    base = elig & (lab >= 0) & np.isfinite(close)
    cand = base & hist
    ok = np.zeros((T, N), dtype=bool)
    for t in range(T):
        c = cand[t]
        if not c.any():
            continue
        lt = lab[t]
        cnt = np.bincount(lt[c], minlength=int(lab.max()) + 1)
        big = cnt >= min_sector
        ok[t] = c & big[np.where(lt >= 0, lt, 0)]
    return {"base": base, "ok": ok, "hist": hist}


def sector_counts(mask: np.ndarray, labels: np.ndarray, t: int) -> dict[int, np.ndarray]:
    """Name indices per sector at row ``t`` for a 1-D bool ``mask`` of that row."""
    lab = lab_at(labels, t)
    return {int(g): np.nonzero(mask & (lab == g))[0] for g in np.unique(lab[mask])}


# --------------------------------------------------------------------------- signals
def rel_return(C: np.ndarray, ok: np.ndarray, labels: np.ndarray, rows: np.ndarray,
               L: int, end_lag: int = 0) -> np.ndarray:
    """Return from ``t-end_lag-L`` to ``t-end_lag`` minus the leave-one-out sector median."""
    R = _shift(C, end_lag) / _shift(C, end_lag + L) - 1
    return R - loo_median(R, labels, ok, rows)


def nearness(C: np.ndarray, window: int = 252) -> np.ndarray:
    """Close over the maximum of the last ``window`` closes (incl. today)."""
    mx = pd.DataFrame(C).rolling(window, min_periods=window).max().to_numpy()
    return C / mx


def daily_diff(C: np.ndarray, base: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """Daily return minus the leave-one-out sector median daily return (peers: ``base``)."""
    r = C / _shift(C, 1) - 1
    return r - loo_median(r, labels, base)


def residual_te(dd: np.ndarray, n: int, skip: int) -> np.ndarray:
    """Tracking error of ``dd`` over the ``n`` days ending ``skip`` rows ago, times sqrt(n)."""
    sd = pd.DataFrame(dd).rolling(n, min_periods=n).std().to_numpy()
    return _shift(sd, skip) * np.sqrt(n)


# --------------------------------------------------------------------------- target builders
def a1_targets(C: np.ndarray, ok: np.ndarray, labels: np.ndarray, gap: np.ndarray,
               rows: np.ndarray, params: dict, signal: np.ndarray | None = None,
               tradable: np.ndarray | None = None) -> np.ndarray:
    """A1: sector-neutral long-short reversal on the relative L-day return.

    Per sector with ``floor(q n) >= min_side``: long the lowest ``k = floor(q n)``, short the
    highest, held names stay while within the extreme ``floor(2 q n)``; new entries are blocked by
    the gap screen. Gross ``gross`` split equally across the sectors that trade; equal weight
    within a side. ``signal`` overrides the relative return (baselines); ``tradable`` (T x N bool)
    restricts the names that may be ranked (A3).
    """
    p = _p(params)
    T, N = C.shape
    s_all = rel_return(C, ok, labels, rows, int(p["L"])) if signal is None else signal
    q, k_min = float(p["q"]), int(p["min_side"])
    out = np.zeros((len(rows), N))
    pl = np.zeros(N, dtype=bool)
    ps = np.zeros(N, dtype=bool)
    for j, t in enumerate(rows):
        use = ok[t] & np.isfinite(s_all[t])
        if tradable is not None:
            use &= tradable[t]
        sectors = []
        for g, idx in sector_counts(use, labels, t).items():
            n = len(idx)
            k = int(np.floor(q * n))
            if k < k_min:
                continue
            k2 = int(np.floor(2 * q * n))
            order = idx[np.argsort(s_all[t, idx], kind="stable")]
            low, high = order[:k], order[::-1][:k]
            low2, high2 = order[:k2], order[::-1][:k2]
            gp = gap[t] if p["gap_screen"] else np.zeros(N, dtype=bool)
            longs = [i for i in low if not gp[i]] + [i for i in low2 if pl[i] and i not in low]
            shorts = [i for i in high if not gp[i]] + [i for i in high2 if ps[i] and i not in high]
            sectors.append((longs, shorts))
        w = np.zeros(N)
        nl = np.zeros(N, dtype=bool)
        ns = np.zeros(N, dtype=bool)
        S = len(sectors)
        for longs, shorts in sectors:
            half = float(p["gross"]) / 2 / S
            if longs:
                w[longs] = half / len(longs)
                nl[longs] = True
            if shorts:
                w[shorts] = -half / len(shorts)
                ns[shorts] = True
        out[j] = w
        pl, ps = nl, ns
    return out


def baseline_reversal_targets(C: np.ndarray, elig: np.ndarray, hist: np.ndarray, gap: np.ndarray,
                              rows: np.ndarray, params: dict) -> np.ndarray:
    """Baseline for A1: plain 21-day return over the whole eligible universe (no sector), long
    the lowest and short the highest fraction ``q``, same band, gap screen, gross and timing."""
    p = _p(params)
    N = C.shape[1]
    R = C / _shift(C, int(p["L"])) - 1
    q = float(p["q"])
    out = np.zeros((len(rows), N))
    pl = np.zeros(N, dtype=bool)
    ps = np.zeros(N, dtype=bool)
    for j, t in enumerate(rows):
        use = elig[t] & hist[t] & np.isfinite(R[t])
        idx = np.nonzero(use)[0]
        n = len(idx)
        if n < 20:
            pl = ps = np.zeros(N, dtype=bool)
            continue
        k, k2 = int(np.floor(q * n)), int(np.floor(2 * q * n))
        order = idx[np.argsort(R[t, idx], kind="stable")]
        gp = gap[t] if p["gap_screen"] else np.zeros(N, dtype=bool)
        longs = [i for i in order[:k] if not gp[i]] + [i for i in order[:k2]
                                                       if pl[i] and i not in order[:k]]
        hi = order[::-1]
        shorts = [i for i in hi[:k] if not gp[i]] + [i for i in hi[:k2]
                                                     if ps[i] and i not in hi[:k]]
        w = np.zeros(N)
        if longs:
            w[longs] = float(p["gross"]) / 2 / len(longs)
        if shorts:
            w[shorts] = -float(p["gross"]) / 2 / len(shorts)
        out[j] = w
        pl, ps = w > 0, w < 0
    return out


def b1_targets(C: np.ndarray, ok: np.ndarray, labels: np.ndarray, gap: np.ndarray,
               rows: np.ndarray, params: dict) -> np.ndarray:
    """B1: within each sector, the top ``q`` by relative nearness to the 52-week high, subject
    to ``nearness >= near_enter``; kept while in the top 2q and ``nearness >= near_keep``.
    Equal capital per active sector, equal weight within, cash where nothing qualifies."""
    p = _p(params)
    N = C.shape[1]
    near = nearness(C, 252)
    rel = near - loo_median(near, labels, ok, rows)
    q = float(p["q"])
    out = np.zeros((len(rows), N))
    prev = np.zeros(N, dtype=bool)
    for j, t in enumerate(rows):
        use = ok[t] & np.isfinite(rel[t])
        secs = sector_counts(use, labels, t)
        S = len(secs)
        held = np.zeros(N, dtype=bool)
        w = np.zeros(N)
        gp = gap[t] if p["gap_screen"] else np.zeros(N, dtype=bool)
        for g, idx in secs.items():
            n = len(idx)
            k, k2 = max(1, int(np.floor(q * n))), max(1, int(np.floor(2 * q * n)))
            order = idx[np.argsort(-rel[t, idx], kind="stable")]
            top, top2 = order[:k], order[:k2]
            sel = [i for i in top if near[t, i] >= p["near_enter"] and not gp[i]]
            sel += [i for i in top2 if prev[i] and i not in top and near[t, i] >= p["near_keep"]]
            sel += [i for i in top if prev[i] and gp[i] and near[t, i] >= p["near_enter"]]
            sel = list(dict.fromkeys(sel))
            if sel:
                w[sel] = 1.0 / S / len(sel)
                held[sel] = True
        out[j] = w
        prev = held
    return out


def b2_signal(C: np.ndarray, ok: np.ndarray, base: np.ndarray, labels: np.ndarray,
              rows: np.ndarray, params: dict) -> np.ndarray:
    """B2 residual-momentum score: (12-1 month return minus leave-one-out sector median) divided
    by the tracking error of the daily return difference to the sector median over the same
    window (``base`` names are the peers of the daily difference). Rows in ``rows`` only."""
    p = _p(params)
    lb, sk = int(p["lookback"]), int(p["skip"])
    R = _shift(C, sk) / _shift(C, lb) - 1
    m = R - loo_median(R, labels, ok, rows)
    te = residual_te(daily_diff(C, base, labels), lb - sk, sk)
    with np.errstate(divide="ignore", invalid="ignore"):
        return m / te


def b2_targets(z: np.ndarray, ok: np.ndarray, gap: np.ndarray, rows: np.ndarray,
               params: dict) -> np.ndarray:
    """B2: enter ``z >= theta``, exit ``z < theta_exit``; weight ``min(1/N, cap)``, rest cash."""
    p = _p(params)
    N = z.shape[1]
    out = np.zeros((len(rows), N))
    prev = np.zeros(N, dtype=bool)
    for j, t in enumerate(rows):
        good = ok[t] & np.isfinite(z[t])
        gp = gap[t] if p["gap_screen"] else np.zeros(N, dtype=bool)
        enter = good & (z[t] >= p["theta"]) & ~gp
        keep = good & prev & (z[t] >= p["theta_exit"])
        held = enter | keep
        n = int(held.sum())
        if n:
            out[j, held] = min(1.0 / n, float(p["cap"]))
        prev = held
    return out


def baseline_momentum_targets(C: np.ndarray, elig: np.ndarray, hist: np.ndarray, gap: np.ndarray,
                              rows: np.ndarray, params: dict) -> np.ndarray:
    """Baseline for B: plain 12-1 return over the whole universe, top quintile, equal weight,
    fully invested; same gap screen and timing."""
    p = _p(params)
    N = C.shape[1]
    lb, sk = int(p["lookback"]), int(p["skip"])
    R = _shift(C, sk) / _shift(C, lb) - 1
    out = np.zeros((len(rows), N))
    prev = np.zeros(N, dtype=bool)
    for j, t in enumerate(rows):
        use = elig[t] & hist[t] & np.isfinite(R[t])
        idx = np.nonzero(use)[0]
        n = len(idx)
        if n < 20:
            prev = np.zeros(N, dtype=bool)
            continue
        k, k2 = int(np.floor(0.2 * n)), int(np.floor(0.4 * n))
        order = idx[np.argsort(-R[t, idx], kind="stable")]
        gp = gap[t] if p["gap_screen"] else np.zeros(N, dtype=bool)
        sel = [i for i in order[:k] if not gp[i]] + [i for i in order[:k2]
                                                     if prev[i] and i not in order[:k]]
        if sel:
            out[j, sel] = 1.0 / len(sel)
        prev = out[j] > 0
    return out


def relative_vol_turnover(C: np.ndarray, dollar_vol: np.ndarray, ok: np.ndarray,
                          labels: np.ndarray, rows: np.ndarray, which: str) -> np.ndarray:
    """A3 conditioning masks: C1 ``sd60 > peer median sd60``, C2 ``60-day median dollar volume <
    peer median``, C3 both. Uses data to the signal row only."""
    r = C / _shift(C, 1) - 1
    sd = pd.DataFrame(r).rolling(60, min_periods=45).std().to_numpy()
    out = np.zeros(C.shape, dtype=bool)
    if which in ("C1", "C3"):
        med = loo_median(sd, labels, ok, rows)
        c1 = sd > med
    if which in ("C2", "C3"):
        med2 = loo_median(dollar_vol, labels, ok, rows)
        c2 = dollar_vol < med2
    out[rows] = {"C1": lambda: c1, "C2": lambda: c2, "C3": lambda: c1 & c2}[which]()[rows]
    return out


# --------------------------------------------------------------------------- execution
def hold_weights(prices: np.ndarray, rows: np.ndarray, targets: np.ndarray, lag: int) -> np.ndarray:
    """Weights (T x M) from targets set at ``rows`` and executed at the close of ``rows + lag``.

    At each execution row the position is rebuilt to the target dollar weights at that day's
    price; until the next execution it holds shares (weights drift with prices). Weights at row
    ``e`` earn the return of ``e + 1`` in the backtest (``backtest`` in research_meanrev).
    """
    T, M = prices.shape
    P = pd.DataFrame(prices).ffill(limit=5).to_numpy()
    W = np.zeros((T, M))
    ex = [int(r) + int(lag) for r in rows]
    for j, e in enumerate(ex):
        if e >= T:
            break
        end = ex[j + 1] if j + 1 < len(ex) and ex[j + 1] < T else T
        with np.errstate(divide="ignore", invalid="ignore"):
            sh = np.where(np.isfinite(P[e]) & (P[e] > 0), targets[j] / P[e], 0.0)
        W[e:end] = np.nan_to_num(sh * P[e:end])
    return W


def basket_beta(C: np.ndarray, mkt: np.ndarray, rows: np.ndarray, targets: np.ndarray,
                window: int = 60) -> np.ndarray:
    """Trailing ``window``-day beta to the market of each target basket, from data to the signal
    row only (basket held at its target weights over the window)."""
    r = C / _shift(C, 1) - 1
    rm = mkt / _shift(mkt.reshape(-1, 1), 1).ravel() - 1
    out = np.ones(len(rows))
    for j, t in enumerate(rows):
        if t < window:
            continue
        w = targets[j]
        if not (w > 0).any():
            continue
        rb = np.nan_to_num(r[t - window + 1:t + 1]) @ w
        x = rm[t - window + 1:t + 1]
        if np.isfinite(x).all() and x.std() > 0:
            out[j] = float(np.cov(rb, x)[0, 1] / x.var(ddof=1))
    return out


# --------------------------------------------------------------------------- A2 (event driven)
SECTOR_ETF = {"Communication": "XLC", "Consumer Discretionary": "XLY", "Consumer Staples": "XLP",
              "Energy": "XLE", "Financials": "XLF", "Health Care": "XLV", "Industrials": "XLI",
              "Information Technology": "XLK", "Materials": "XLB", "Real Estate": "XLRE",
              "Utilities": "XLU"}


def a2_signals(C: np.ndarray, ok: np.ndarray, labels: np.ndarray,
               params: dict) -> tuple[np.ndarray, np.ndarray]:
    """A2 score ``z`` and the sector-crash flag per name, every row, data to that row only.

    ``z = (R(t-9..t) - leave-one-out sector median) / (sd_i * sqrt(10))``, ``sd_i`` the stock's
    daily return sd over the 60 days ending t-1. The crash flag is true when the sector's
    equal-weight 10-day return is below ``-crash_sigma`` times the sector's 60-day daily sd
    (ending t-1) times ``sqrt(10)``."""
    p = _p(params)
    n, sdn = int(p["z_days"]), int(p["sd_days"])
    T, N = C.shape
    r = C / _shift(C, 1) - 1
    R = C / _shift(C, n) - 1
    rel = R - loo_median(R, labels, ok)
    sd_i = _shift(pd.DataFrame(r).rolling(sdn, min_periods=int(0.75 * sdn)).std().to_numpy(), 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = rel / (sd_i * np.sqrt(n))
    lab = np.broadcast_to(labels, (T, N)) if labels.ndim == 1 else labels
    crash = np.zeros((T, N), dtype=bool)
    for g in np.unique(lab[lab >= 0]):
        m = ok & (lab == g) & np.isfinite(R) & np.isfinite(r)
        cnt = np.maximum(m.sum(axis=1), 1)
        sec_r10 = np.where(m, R, 0.0).sum(axis=1) / cnt
        sec_r1 = np.where(m, r, 0.0).sum(axis=1) / cnt
        sd_g = _shift(pd.Series(sec_r1).rolling(sdn, min_periods=int(0.75 * sdn)).std()
                      .to_numpy().reshape(-1, 1), 1).ravel()
        gate = (m.sum(axis=1) > 0) & (sec_r10 < -float(p["crash_sigma"]) * sd_g * np.sqrt(n))
        crash |= (lab == g) & gate.reshape(-1, 1)
    return z, crash


def a2_simulate(C: np.ndarray, E: np.ndarray, z: np.ndarray, crash: np.ndarray, gap: np.ndarray,
                ok: np.ndarray, etf_idx: np.ndarray, params: dict, lag: int) -> np.ndarray:
    """Weights (T x (N + K)): stocks first, then the K sector ETFs (shorts).

    Entry at signal row ``s`` if ``z <= -theta``, no crash, no gap, the sector has an ETF; filled
    at the close of ``s + lag``. Exit at the close of ``s' + lag`` for the first ``s'`` with
    ``z >= exit_z``, or at the close of ``entry + H`` (time stop). 1% of capital per position
    (capital fixed at 1), at most ``max_pos`` open (lowest z first), each hedged by a short of
    its sector ETF for the same dollar amount. Shares are held between trades."""
    p = _p(params)
    T, N = C.shape
    K = E.shape[1]
    Pc = pd.DataFrame(C).ffill(limit=5).to_numpy()
    Pe = pd.DataFrame(E).ffill(limit=5).to_numpy()
    size, H, maxp = float(p["pos_size"]), int(p["H"]), int(p["max_pos"])
    theta, exit_z = float(p["theta"]), float(p["exit_z"])
    sh = np.zeros(N)
    she = np.zeros(K)
    pos_she = np.zeros(N)
    open_e = np.full(N, -1)
    open_k = np.full(N, -1)
    W = np.zeros((T, N + K))
    for e in range(T):
        s = e - int(lag)
        if s >= 0:
            isopen = open_e >= 0
            if isopen.any():
                zs = z[s]
                ex = isopen & ((np.isfinite(zs) & (zs >= exit_z)) | ((e - open_e) >= H))
                for i in np.nonzero(ex)[0]:
                    she[open_k[i]] -= pos_she[i]
                    sh[i], pos_she[i], open_e[i], open_k[i] = 0.0, 0.0, -1, -1
            n_open = int((open_e >= 0).sum())
            slots = maxp - n_open
            if slots > 0:
                kk = etf_idx if etf_idx.ndim == 1 else etf_idx[s]
                kk_safe = np.where(kk >= 0, kk, 0)
                cand = (ok[s] & np.isfinite(z[s]) & (z[s] <= -theta) & ~gap[s] & ~crash[s]
                        & (open_e < 0) & np.isfinite(Pc[e]) & (kk >= 0)
                        & np.isfinite(Pe[e, kk_safe]) & np.isfinite(E[max(e - 1, 0), kk_safe]))
                idx = np.nonzero(cand)[0]
                if len(idx):
                    idx = idx[np.argsort(z[s, idx], kind="stable")][:slots]
                    for i in idx:
                        k = int(kk[i])
                        sh[i] = size / Pc[e, i]
                        pos_she[i] = size / Pe[e, k]
                        she[k] += pos_she[i]
                        open_e[i], open_k[i] = e, k
        W[e, :N] = np.nan_to_num(sh * Pc[e])
        W[e, N:] = -np.nan_to_num(she * Pe[e])
    return W
