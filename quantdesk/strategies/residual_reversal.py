"""Weekly residual reversal in S&P 500 stocks (family ``residual_reversal``).

Everything at row ``t`` uses data up to the close of ``t`` only:

1. **Sector ETF.** At each month end, every stock is assigned the SPDR sector ETF whose
   two-factor regression (SPY + that ETF) on the previous ``sector_window`` (252) daily returns
   has the highest R-squared. Only ETFs with a full window qualify (XLRE from late 2016, XLC
   from mid 2019). The choice is used from the next day on. This avoids today's (not point in
   time) sector labels.
2. **Residual.** Day-t return minus the fitted value (intercept + SPY + sector ETF) of an OLS
   regression over the ``beta_window`` (60) days ending at ``t-1``: an out-of-sample residual.
3. **Signal.** Sum of the last ``signal_days`` (5) residuals divided by the 60-day standard
   deviation of the residuals.
4. **News screen** (crude stand-in for an earnings filter, the store has no calendar): no new
   entry if any day in ``t-5..t`` had an overnight gap |open / previous close - 1| larger than
   ``gap_sigma`` (3) times the stock's 60-day daily volatility. Needs opens; skipped without.
5. **Portfolio.** Five overlapping tranches; tranche ``i % 5`` is re-formed at the close of
   day ``i``: long the bottom decile of the signal, short the top decile, equal weight within a
   side, 0.5 gross per side, 1/5 of the capital per tranche. Buy/hold band: a name already in
   the tranche is kept while it is in the extreme quintile. Between re-formations a tranche
   holds its shares (weights drift with prices), so the engine charges every real trade and no
   free daily rebalancing (which would itself be a reversal trade).

Variants (``variant``): ``b1`` as above; ``b2`` tranche gross x VIX / its 1-year median, capped
at ``vix_cap`` (2); ``b3`` long side only, hedged with a short SPY position sized by the long
basket's trailing 60-day beta; ``b4`` the same construction on the raw 5-day return (the naive
reversal baseline). ``skip: 1`` ranks on the signal of ``t-1`` (bid-ask bounce check).

``run(prices, params, universe=None, panel=None)``: ``universe`` is a date x ticker boolean
frame of names that may be held (point-in-time membership, price and liquidity floor) and
``panel`` may hold ``{"open": df}`` for the news screen. Without them (the daily dashboard build)
every configured stock with a price is eligible and the screen is off.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StrategyOutput

SECTOR_ETFS = ["XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"]

SUMMARY = ("Weekly reversal of stock-specific moves in S&P 500 stocks: each stock's daily "
           "return is cleaned of the market (SPY) and its best-fitting sector ETF, and the "
           "stocks whose residual fell most over five days are bought while those that rose "
           "most are sold short, for about a week. A crude gap filter stands in for an earnings "
           "calendar. Research status: the open question is whether the edge clears costs.")

REFERENCES = [
    {"authors": "Blitz, Huij, Lansdorp & Verbeek", "year": 2013,
     "venue": "Journal of Financial Markets", "title": "Short-Term Residual Reversal",
     "url": "https://doi.org/10.1016/j.finmar.2012.10.003",
     "takeaway": "Reversal of factor-model residuals earned far more than reversal of raw "
                 "returns and, in large caps, survived costs (1990-2008): the signal here."},
    {"authors": "Dai, Medhat, Novy-Marx & Rizova", "year": 2024,
     "venue": "Financial Analysts Journal",
     "title": "Reversals and the Returns to Liquidity Provision",
     "url": "https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf",
     "takeaway": "Industry-relative reversal with earnings-announcement returns removed earned "
                 "58 bp a month after decimalisation (May 2001-2021, t = 3.3, gross, monthly "
                 "value-weighted) against 18 bp (t = 0.6) for standard reversal."},
    {"authors": "Nagel", "year": 2012, "venue": "Review of Financial Studies",
     "title": "Evaporating Liquidity", "url": "https://doi.org/10.1093/rfs/hhs066",
     "takeaway": "Reversal returns are pay for providing liquidity and are predictable from "
                 "the VIX: basis of the VIX-scaled variant."},
    {"authors": "Novy-Marx & Velikov", "year": 2016, "venue": "Review of Financial Studies",
     "title": "A Taxonomy of Anomalies and Their Trading Costs",
     "url": "https://doi.org/10.1093/rfs/hhv063",
     "takeaway": "High-turnover anomalies rarely survive costs; a buy/hold band is the most "
                 "effective simple mitigation: used here (enter at the decile, keep in the "
                 "quintile)."},
]

KNOWN_BIASES = [
    "Survivorship: no delisted stocks. Share of point-in-time S&P 500 members with prices about "
    "53% in 2001-07, 62% in 2008-09, 74% in 2010-19, 93% in 2020-26. Losers that collapsed are "
    "missing, and the long side would have bought them: results before 2010 are flagged.",
    "The gap screen is a crude stand-in for an earnings calendar, not an earnings filter.",
    "Ticker reuse and renames in the membership file; the data layer is being repaired.",
    "Short positions assumed always borrowable at 50 bp a year (research only), no "
    "hard-to-borrow names, no recalls. Fills at the signal-day close, no market impact.",
]

DEFAULTS: dict = {
    "universe": [], "universe_label": "stocks",
    "variant": "b1",                # b1 | b2 | b3 | b4
    "market": "SPY", "sector_etfs": SECTOR_ETFS,
    "beta_window": 60, "sector_window": 252, "signal_days": 5,
    "gap_screen": True, "gap_sigma": 3.0, "gap_lookback": 5,
    "decile": 0.1, "keep_quantile": 0.2, "tranches": 5, "gross_per_side": 0.5,
    "min_names": 20, "skip": 0,
    "vix": "^VIX", "vix_window": 252, "vix_cap": 2.0,
}
VARIANTS = {"b1": "B1 · residual reversal, long-short",
            "b2": "B2 · B1 with gross x VIX / 1-year median (cap {vix_cap:g})",
            "b3": "B3 · long losers only, short SPY x trailing beta",
            "b4": "B4 · raw 5-day return reversal (naive baseline)"}


def _p(params: dict) -> dict:
    p = {**DEFAULTS, **(params or {})}
    if p["variant"] not in VARIANTS:
        raise ValueError(f"unknown variant {p['variant']!r}; choose from {list(VARIANTS)}")
    return p


# --------------------------------------------------------------------------- interface
def tickers(params: dict) -> list[str]:
    p = _p(params)
    out = list(dict.fromkeys([*p["universe"], p["market"], *p["sector_etfs"]]))
    if p["variant"] == "b2":
        out.append(p["vix"])
    return out


def rules(params: dict) -> list[dict]:
    p = _p(params)
    sig = ("raw 5-day return" if p["variant"] == "b4" else
           f"{p['signal_days']}-day sum of residuals / their {p['beta_window']}-day sd")
    out = [
        {"step": "Universe", "label": p.get("universe_label") or "stocks",
         "value": "S&P 500 members · raw close > $5 · 60-day median $ volume > $20M "
                  "(local store)"},
        {"step": "Residual", "label": f"return − fit on SPY + best sector ETF "
                                      f"({p['beta_window']}-day OLS to t−1)",
         "value": f"sector ETF re-chosen monthly by R² over {p['sector_window']} days"},
        {"step": "Signal", "label": sig,
         "value": f"skip {p['skip']} day" if p["skip"] else "ranked at the close"},
        {"step": "Entry", "label": f"long bottom {p['decile']:.0%}, short top {p['decile']:.0%}"
         if p["variant"] != "b3" else f"long bottom {p['decile']:.0%}, short SPY × beta",
         "value": f"no new entry after a gap > {p['gap_sigma']:g}σ in {p['gap_lookback'] + 1} "
                  "days" if p["gap_screen"] else "no gap screen"},
        {"step": "Hold", "label": f"{p['tranches']} daily tranches, re-formed every "
                                  f"{p['tranches']} days",
         "value": f"kept while in the extreme {p['keep_quantile']:.0%}"},
        {"step": "Size", "label": f"{p['gross_per_side']:g} gross per side, equal weight",
         "value": VARIANTS[p["variant"]].format(**p)},
    ]
    return out


# --------------------------------------------------------------------------- building blocks
def _roll(x: np.ndarray, n: int) -> np.ndarray:
    """Rolling sum over ``n`` rows ending at each row; NaN unless all ``n`` values are finite.

    Cumulative sums on a NaN-zeroed copy, with a count of finite values (fast, causal)."""
    ok = np.isfinite(x)
    v = np.where(ok, x, 0.0)
    c = np.cumsum(v, axis=0)
    k = np.cumsum(ok, axis=0)
    out = c.copy()
    out[n:] = c[n:] - c[:-n]
    cnt = k.copy()
    cnt[n:] = k[n:] - k[:-n]
    out[:n - 1] = np.nan
    return np.where(cnt == n, out, np.nan)


def _roll1(x: np.ndarray, n: int) -> np.ndarray:
    """``_roll`` for a 1-D series, returned as a column vector."""
    return _roll(x.reshape(-1, 1), n)


def _shift(a: np.ndarray, k: int = 1) -> np.ndarray:
    out = np.full_like(a, np.nan)
    if k < len(a):
        out[k:] = a[:-k] if k else a
    return out


def _fit(y: np.ndarray, m: np.ndarray, s: np.ndarray, n: int) -> tuple:
    """Rolling two-factor OLS of each column of ``y`` on (m, s) over ``n`` rows ending at each
    row. Returns intercept, beta_m, beta_s and R-squared (NaN where the window is incomplete).

    ``y`` is T x N, ``m`` and ``s`` are T-vectors (NaN where the factor has no data)."""
    m2, s2 = m.reshape(-1, 1), s.reshape(-1, 1)
    yv = np.where(np.isfinite(m2) & np.isfinite(s2), y, np.nan)
    Sy = _roll(yv, n)
    Syy = _roll(yv * yv, n)
    Smy = _roll(yv * m2, n)
    Ssy = _roll(yv * s2, n)
    Sm, Ss = _roll1(m, n), _roll1(s, n)
    Smm, Sss, Sms = _roll1(m * m, n), _roll1(s * s, n), _roll1(m * s, n)
    Cmm, Css, Cms = Smm - Sm ** 2 / n, Sss - Ss ** 2 / n, Sms - Sm * Ss / n
    Cmy, Csy, Cyy = Smy - Sm * Sy / n, Ssy - Ss * Sy / n, Syy - Sy ** 2 / n
    with np.errstate(divide="ignore", invalid="ignore"):
        det = Cmm * Css - Cms ** 2
        bm = (Css * Cmy - Cms * Csy) / det
        bs = (Cmm * Csy - Cms * Cmy) / det
        a = (Sy - bm * Sm - bs * Ss) / n
        r2 = (bm * Cmy + bs * Csy) / Cyy
    return a, bm, bs, r2


def month_end_rows(index: pd.DatetimeIndex) -> np.ndarray:
    """Boolean per row: last trading day of its month, judged only by the next row (the final
    row is never a month end, since the next day is unknown)."""
    per = index.to_period("M")
    out = np.zeros(len(index), dtype=bool)
    out[:-1] = per[:-1] != per[1:]
    return out


def prepare(close: pd.DataFrame, factors: pd.DataFrame, params: dict,
            open_: pd.DataFrame | None = None) -> dict:
    """Residual signal, raw 5-day return, gap flags, sector choice and market betas.

    ``close``: stocks (adjusted, T x N). ``factors``: the market and sector ETF closes on the
    same index. All outputs at row t use rows up to t.
    """
    p = _p(params)
    idx = close.index
    C = close.to_numpy(dtype=float)
    y = C / _shift(C) - 1
    F = factors.reindex(idx)
    fr = (F / F.shift(1) - 1).to_numpy(dtype=float)
    fcols = list(F.columns)
    m = fr[:, fcols.index(p["market"])]
    secs = [s for s in p["sector_etfs"] if s in fcols]
    T, N = y.shape
    n, ns = int(p["beta_window"]), int(p["sector_window"])

    # 1. sector choice at month ends (R-squared over ns days), used from the next row on
    me = month_end_rows(idx)
    best = np.full((T, N), -np.inf)
    choice_me = np.full((T, N), -1)
    yme = np.where(me.reshape(-1, 1), 0.0, np.nan)  # rows used for the choice
    for k, sname in enumerate(secs):
        _, _, _, r2 = _fit(y, m, fr[:, fcols.index(sname)], ns)
        r2 = r2 + yme
        better = np.isfinite(r2) & (r2 > best)
        best = np.where(better, r2, best)
        choice_me = np.where(better, k, choice_me)
    ch = pd.DataFrame(np.where(me.reshape(-1, 1), choice_me, np.nan), index=idx)
    ch = ch.ffill().shift(1)
    choice = ch.fillna(-1).to_numpy(dtype=int, copy=True)

    # 2. out-of-sample residual: betas from the n rows ending at t-1
    resid = np.full((T, N), np.nan)
    if not secs:  # no sector ETFs at all (tiny fallback universe): market-only residual
        m2 = m.reshape(-1, 1)
        yv = np.where(np.isfinite(m2), y, np.nan)
        Sy, Sm, Smy, Smm = _roll(yv, n), _roll1(m, n), _roll(yv * m2, n), _roll1(m * m, n)
        with np.errstate(divide="ignore", invalid="ignore"):
            b = (Smy - Sm * Sy / n) / (Smm - Sm ** 2 / n)
        a = (Sy - b * Sm) / n
        resid = y - (_shift(a) + _shift(b) * m2)
        choice = np.zeros((T, N), dtype=int)
    for k, sname in enumerate(secs):
        sel = choice == k
        if not sel.any():
            continue
        s = fr[:, fcols.index(sname)]
        a, bm, bs, _ = _fit(y, m, s, n)
        a, bm, bs = _shift(a), _shift(bm), _shift(bs)
        fit = a + bm * m.reshape(-1, 1) + bs * s.reshape(-1, 1)
        resid = np.where(sel, y - fit, resid)

    # 3. signal
    rs = pd.DataFrame(resid, index=idx)
    sd = rs.rolling(n, min_periods=int(0.75 * n)).std().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        sig = _roll(resid, int(p["signal_days"])) / sd
    raw5 = C / _shift(C, int(p["signal_days"])) - 1

    # 4. gap flags (overnight gap beyond gap_sigma x 60-day vol of t-60..t-1)
    gap = np.zeros((T, N), dtype=bool)
    if open_ is not None:
        op = open_.reindex(index=idx, columns=close.columns).to_numpy(dtype=float)
        g = np.abs(op / _shift(C) - 1)
        vol = _shift(pd.DataFrame(y).rolling(n, min_periods=int(0.75 * n)).std().to_numpy())
        big = (g > p["gap_sigma"] * vol) & np.isfinite(g) & np.isfinite(vol)
        gap = pd.DataFrame(big.astype(float)).rolling(int(p["gap_lookback"]) + 1,
                                                      min_periods=1).max().to_numpy() > 0

    # single-factor market beta over the n rows ending at t (B3 hedge)
    Sy, Sm = _roll(y, n), _roll1(m, n)
    Smy, Smm = _roll(y * m.reshape(-1, 1), n), _roll1(m * m, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        beta = (Smy - Sm * Sy / n) / (Smm - Sm ** 2 / n)
    return {"index": idx, "cols": list(close.columns), "close": C, "signal": sig,
            "raw5": raw5, "gap": gap, "choice": choice, "sectors": secs, "beta": beta,
            "has_open": open_ is not None}


# --------------------------------------------------------------------------- portfolio
def build(prep: dict, params: dict, eligible: np.ndarray | None = None,
          market_close: np.ndarray | None = None, vix: np.ndarray | None = None,
          detail: bool = False) -> dict:
    """Tranche portfolio from a ``prepare`` result. Returns the weight matrix (stocks plus a
    final market column for the B3 hedge), trades and diagnostics."""
    p = _p(params)
    C = prep["close"]
    T, N = C.shape
    key = prep["raw5"] if p["variant"] == "b4" else prep["signal"]
    key = _shift(key, int(p["skip"])) if p["skip"] else key
    ok = np.isfinite(key) & np.isfinite(C)
    if eligible is not None:
        ok &= eligible
    gap = prep["gap"] if p["gap_screen"] else np.zeros_like(ok)
    pct = pd.DataFrame(np.where(ok, key, np.nan)).rank(axis=1, pct=True).to_numpy()
    nvalid = ok.sum(axis=1)
    scale = np.ones(T)
    if p["variant"] == "b2" and vix is not None:
        v = pd.Series(vix)
        med = v.rolling(int(p["vix_window"]), min_periods=int(p["vix_window"]) // 2).median()
        scale = np.clip((v / med).to_numpy(), None, p["vix_cap"])
        scale = np.where(np.isfinite(scale), scale, 1.0)
    hedge = p["variant"] == "b3"
    mk = market_close if market_close is not None else np.full(T, np.nan)

    K = int(p["tranches"])
    sh = np.zeros((K, N))          # shares per unit of initial capital, per tranche
    shm = np.zeros(K)              # market hedge shares per tranche
    side = np.zeros((K, N), dtype=np.int8)
    entry = np.zeros((K, N), dtype=int)
    W = np.zeros((T, N))
    Wm = np.zeros(T)
    Pf = pd.DataFrame(C).ffill(limit=5).to_numpy()
    trades = []
    lo, hi = p["decile"], 1 - p["decile"]
    klo, khi = p["keep_quantile"], 1 - p["keep_quantile"]
    for i in range(T):
        P = Pf[i]
        k = i % K
        # close out tranche k, then re-form it
        held = side[k]
        if nvalid[i] >= p["min_names"]:
            q = pct[i]
            longs = ok[i] & (((q <= lo) & ~gap[i]) | ((held == 1) & (q <= klo)))
            shorts = ok[i] & (((q > hi) & ~gap[i]) | ((held == -1) & (q > khi)))
            if hedge:
                shorts = np.zeros(N, dtype=bool)
        else:
            longs = shorts = np.zeros(N, dtype=bool)
        new = np.zeros(N, dtype=np.int8)
        new[longs], new[shorts] = 1, -1
        # trades: positions that end or flip
        for j in np.nonzero((held != 0) & (new != held))[0]:
            e = entry[k, j]
            px0, px1 = Pf[e, j], P[j]
            trades.append((j, e, i, int(held[j]),
                           float(held[j] * (px1 / px0 - 1)) if np.isfinite(px1) else np.nan))
        started = (new != 0) & (new != held)
        entry[k, started] = i
        side[k] = new
        g = p["gross_per_side"] * scale[i] / K
        w = np.zeros(N)
        nl, ns_ = int(longs.sum()), int(shorts.sum())
        if nl:
            w[longs] = g / nl
        if ns_:
            w[shorts] = -g / ns_
        with np.errstate(divide="ignore", invalid="ignore"):
            sh[k] = np.where(np.isfinite(P) & (P > 0), w / P, 0.0)
        shm[k] = 0.0
        if hedge and nl and np.isfinite(mk[i]):
            b = prep["beta"][i][longs]
            b = np.where(np.isfinite(b), b, 1.0)
            shm[k] = -(w[longs] * b).sum() / mk[i]
        W[i] = np.nan_to_num(sh.sum(axis=0) * P)
        Wm[i] = shm.sum() * mk[i] if np.isfinite(mk[i]) else 0.0
    out = {"W": W, "Wm": Wm, "n_trades": len(trades)}
    open_pos = [(j, int(entry[k, j]), int(side[k, j])) for k in range(K)
                for j in np.nonzero(side[k])[0]]
    out["open"] = open_pos
    if detail:
        out["trades"] = trades
    else:
        out["trades"] = trades[-200:]
    return out


# ---------------------------------------------------------------------------------- run
def run(prices: pd.DataFrame, params: dict, universe: pd.DataFrame | None = None,
        panel: dict | None = None, detail: bool = False) -> StrategyOutput:
    p = _p(params)
    etfs = {p["market"], *p["sector_etfs"], p["vix"]}
    if universe is not None:
        stocks = [c for c in universe.columns if c in prices.columns and c not in etfs]
    else:
        stocks = [c for c in p["universe"] if c in prices.columns and c not in etfs]
    idx = prices.index
    fcols = [c for c in [p["market"], *p["sector_etfs"]] if c in prices.columns]
    notes = []
    if p["market"] not in prices.columns or not stocks:
        return StrategyOutput(weights=pd.DataFrame(0.0, index=idx, columns=prices.columns),
                              extras={"kind": "meanrev", "family": "residual_reversal",
                                      "variant": p["variant"], "n_trades": 0,
                                      "note": "needs the market ETF and stocks", "stats": {},
                                      "table": None, "trades": []})
    if len(fcols) == 1:
        notes.append("no sector ETFs: market-only residuals")
    fcols_use, par = prices[fcols], p
    open_ = (panel or {}).get("open")
    if open_ is None and p["gap_screen"]:
        notes.append("no opening prices: gap screen off")
    if universe is None:
        notes.append("configured list, every stock eligible (no membership or liquidity data)")
    prep = prepare(prices[stocks], fcols_use, par, open_)
    elig = (universe.reindex(index=idx, columns=stocks).fillna(False).to_numpy(dtype=bool)
            if universe is not None else None)
    vix = prices[p["vix"]].to_numpy(dtype=float) if p["vix"] in prices.columns else None
    if p["variant"] == "b2" and vix is None:
        notes.append("no VIX series: gross not scaled")
    res = build(prep, par, elig, prices[p["market"]].to_numpy(dtype=float), vix, detail)
    W = pd.DataFrame(res["W"], index=idx, columns=stocks)
    W[p["market"]] = res["Wm"]
    weights = W.reindex(columns=prices.columns).fillna(0.0)
    extras = _extras(prep, res, p, idx, stocks, notes)
    if detail:
        extras["prep"] = prep
        extras["all_trades"] = res["trades"]
        extras["stocks"] = stocks
    return StrategyOutput(weights=weights, extras=extras)


def _extras(prep, res, p, idx, stocks, notes) -> dict:
    tr = [t for t in res["trades"] if np.isfinite(t[4])]
    rets = np.array([t[4] for t in tr]) if tr else np.array([])
    days = np.array([t[2] - t[1] for t in tr]) if tr else np.array([])
    stats = ({"trades": res["n_trades"], "open": len(res["open"]),
              "win_rate": float((rets > 0).mean()), "avg_ret": float(rets.mean()),
              "avg_days": float(days.mean()), "median_days": float(np.median(days))}
             if len(rets) else {"trades": res["n_trades"], "open": len(res["open"])})
    t = len(idx) - 1
    secs = prep["sectors"]
    rows = []
    for j, e, s in sorted(res["open"], key=lambda x: (x[2], x[0])):
        c = prep["choice"][t, j]
        sg = prep["signal"][t, j]
        rows.append({"ticker": stocks[j], "position": float(s),
                     "signal": float(sg) if np.isfinite(sg) else None,
                     "sector": secs[c] if 0 <= c < len(secs) else None,
                     "since": idx[e].strftime("%Y-%m-%d")})
    seen, uniq = set(), []
    for r in rows:
        if (r["ticker"], r["position"]) not in seen:
            seen.add((r["ticker"], r["position"]))
            uniq.append(r)
    return {"kind": "meanrev", "family": "residual_reversal", "variant": p["variant"],
            "note": "; ".join(notes) or None, "n_trades": res["n_trades"], "stats": stats,
            "table": {"title": "Open positions",
                      "columns": [{"key": "signal", "label": "Signal", "fmt": "num1"},
                                  {"key": "sector", "label": "Sector ETF", "fmt": "text"},
                                  {"key": "position", "label": "Side", "fmt": "pos"}],
                      "rows": uniq},
            "trades": [{"ticker": stocks[j], "side": s, "entry": idx[e].strftime("%Y-%m-%d"),
                        "exit": idx[x].strftime("%Y-%m-%d"), "days": int(x - e), "ret": r}
                       for j, e, x, s, r in tr[-15:][::-1]]}
