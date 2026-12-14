"""Next-day mean reversion in index ETFs (family ``meanrev_index``).

Four pre-registered variants (``variant``), all decided at the close of day ``t`` with data up
to and including that close, held over day ``t+1`` (the engine's contract):

- ``ibs``     (A1): long the next session when the internal bar strength
  IBS = (close - low) / (high - low) is below ``ibs_entry`` (0.2); the position is closed at the
  next close unless IBS is again below the threshold.
- ``rsi2``    (A2): Connors' rule: long when RSI(``rsi_len``) < ``rsi_entry`` and the close is
  above its ``trend_len``-day average; exit when the close is above its ``exit_ma``-day average.
- ``ret5_ls`` (A3): Baltussen, van Bekkum & Da (2019) style long-short: weight =
  -sign(sum of the last ``ret_window`` daily returns).
- ``ibs_vix`` (A4): A1 with the position scaled by VIX / its ``vix_window``-day median (only
  past and current closes), capped at ``vix_cap`` (Nagel 2012: reversal pays more when
  liquidity is scarce).

Equal capital per ETF: each ETF has a slot of ``1 / len(universe)``; the book's gross is capped
at 1 (it only binds for ``ibs_vix``). Unused capital is cash (the engine pays nothing on it; the
research script adds the T-bill rate and reports both).

IBS needs the day's high and low. ``run(prices, params, ohlc=None)`` takes them from ``ohlc``
(``{"high": df, "low": df}``); the daily dashboard build only loads closes, so the IBS variants
then hold nothing and report ``needs OHLC`` (the RSI and 5-day variants run on closes alone).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StrategyOutput

VARIANTS = {
    "ibs": "A1 · IBS < {ibs_entry:g}, exit at the next close",
    "rsi2": "A2 · RSI({rsi_len}) < {rsi_entry:g} above the {trend_len}-day average, "
            "exit above the {exit_ma}-day average",
    "ret5_ls": "A3 · long-short against the sign of the last {ret_window} days",
    "ibs_vix": "A4 · A1 scaled by VIX / its 1-year median (cap {vix_cap:g})",
}
NEEDS_OHLC = {"ibs", "ibs_vix"}

SUMMARY = ("Next-day mean reversion in the big index ETFs (SPY, QQQ, IWM, DIA): buy an ETF at "
           "the close after a weak day and sell it at a later close. Index returns have been "
           "negatively autocorrelated since about 2000 (Baltussen, van Bekkum & Da 2019). Four "
           "pre-registered rules: internal bar strength, Connors' RSI(2), a 5-day long-short "
           "rule and IBS scaled by VIX. Research status: judged against exposure-matched "
           "buy-and-hold and random entries, not just its own Sharpe.")

REFERENCES = [
    {"authors": "Baltussen, van Bekkum & Da", "year": 2019,
     "venue": "Journal of Financial Economics",
     "title": "Indexing and Stock Market Serial Dependence Around the World",
     "url": "https://www3.nd.edu/~zda/Indexing.pdf",
     "takeaway": "Index returns turned from positively to negatively autocorrelated around "
                 "2000 as indexing grew; trading against a 5-day measure earned a gross Sharpe "
                 "of about 0.6-0.7, which costs may eat. Basis of A3."},
    {"authors": "Nagel", "year": 2012, "venue": "Review of Financial Studies",
     "title": "Evaporating Liquidity", "url": "https://doi.org/10.1093/rfs/hhs066",
     "takeaway": "Short-term reversal returns are pay for providing liquidity and rise with "
                 "the VIX: basis of the VIX scaling in A4."},
]
# A2 follows Connors & Alvarez, "Short Term Trading Strategies That Work" (2009), a practitioner
# book with no peer-reviewed out-of-sample test; not linked because no copy was checked.

KNOWN_BIASES = [
    "Signal and fill at the same close: IBS and RSI use the close they trade at. A real order "
    "must be sent before the close; the research tests a 15:50 signal on SPY/QQQ 1-minute bars.",
    "Yahoo adjusted daily OHLC; early IWM/DIA highs and lows are less reliable than SPY's.",
    "No market impact; costs are a flat rate per unit of turnover. Engine cash earns nothing; "
    "the research adds the T-bill rate and reports both.",
]

DEFAULTS: dict = {
    "universe": ["SPY", "QQQ", "IWM", "DIA"],
    "variant": "ibs",
    "ibs_entry": 0.2,
    "rsi_len": 2, "rsi_entry": 10.0, "trend_len": 200, "exit_ma": 5,
    "ret_window": 5,
    "vix": "^VIX", "vix_window": 252, "vix_cap": 2.0,
    "max_gross": 1.0,
}


def _p(params: dict) -> dict:
    p = {**DEFAULTS, **(params or {})}
    if p["variant"] not in VARIANTS:
        raise ValueError(f"unknown variant {p['variant']!r}; choose from {list(VARIANTS)}")
    return p


# --------------------------------------------------------------------------- interface
def tickers(params: dict) -> list[str]:
    p = _p(params)
    out = list(p["universe"])
    if p["variant"] == "ibs_vix" and p["vix"] not in out:
        out.append(p["vix"])
    return out


def rules(params: dict) -> list[dict]:
    p = _p(params)
    v = p["variant"]
    entry = {"ibs": f"IBS = (close − low) / (high − low) below {p['ibs_entry']:g}",
             "ibs_vix": f"IBS below {p['ibs_entry']:g}",
             "rsi2": f"RSI({p['rsi_len']}) below {p['rsi_entry']:g} and close above the "
                     f"{p['trend_len']}-day average",
             "ret5_ls": f"sign of the last {p['ret_window']} daily returns, traded against"}[v]
    exit_ = {"ibs": "next close (kept while IBS stays low)",
             "ibs_vix": "next close (kept while IBS stays low)",
             "rsi2": f"close above the {p['exit_ma']}-day average",
             "ret5_ls": "sign flips"}[v]
    out = [
        {"step": "Universe", "label": ", ".join(p["universe"]),
         "value": f"equal capital per ETF · gross ≤ {p['max_gross']:g}"},
        {"step": "Rule", "label": VARIANTS[v].format(**p), "value": "pre-registered, no tuning"},
        {"step": "Entry", "label": entry,
         "value": "long and short" if v == "ret5_ls" else "long only"},
        {"step": "Exit", "label": exit_, "value": "decided and filled at the close"},
    ]
    if v == "ibs_vix":
        out.append({"step": "Size", "label": f"× VIX / its {p['vix_window']}-day median",
                    "value": f"capped at {p['vix_cap']:g}"})
    return out


# -------------------------------------------------------------------------- indicators
def ibs(close: pd.DataFrame, high: pd.DataFrame, low: pd.DataFrame) -> pd.DataFrame:
    """Internal bar strength; NaN when the bar has no range."""
    rng = (high - low).where(lambda x: x > 0)
    return ((close - low) / rng).clip(0.0, 1.0)


def rsi(close: pd.DataFrame, n: int = 2) -> pd.DataFrame:
    """Wilder RSI (smoothing alpha 1/n), computed per column on its own valid history."""
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    with np.errstate(divide="ignore", invalid="ignore"):
        out = 100 - 100 / (1 + up / dn)
    return out.where(dn > 0, 100.0).where(up.notna())


def vix_scale(vix: pd.Series, window: int = 252, cap: float = 2.0) -> pd.Series:
    """VIX / its rolling median over ``window`` closes up to and including t, capped."""
    med = vix.rolling(window, min_periods=window // 2).median()
    return (vix / med).clip(upper=cap)


def state_machine(entry: np.ndarray, exit_: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Long/flat state per column: enter on ``entry``, leave on ``exit_`` (checked only while
    long, from the day after entry), flat wherever ``valid`` is False."""
    pos = np.zeros(entry.shape)
    T, N = entry.shape
    for j in range(N):
        on = False
        for t in range(T):
            if not valid[t, j]:
                on = False
            elif on:
                on = not exit_[t, j]
            else:
                on = bool(entry[t, j])
            pos[t, j] = 1.0 if on else 0.0
    return pos


def _state_rsi2(close: pd.DataFrame, p: dict) -> pd.DataFrame:
    """A2 state machine per ETF (1 = long)."""
    r = rsi(close, p["rsi_len"]).to_numpy()
    c = close.to_numpy(dtype=float)
    trend = close.rolling(p["trend_len"]).mean().to_numpy()
    ex = close.rolling(p["exit_ma"]).mean().to_numpy()
    with np.errstate(invalid="ignore"):
        pos = state_machine((r < p["rsi_entry"]) & (c > trend), c > ex, np.isfinite(c))
    return pd.DataFrame(pos, index=close.index, columns=close.columns)


def signals(close: pd.DataFrame, params: dict, high: pd.DataFrame | None = None,
            low: pd.DataFrame | None = None, vix: pd.Series | None = None) -> pd.DataFrame:
    """Unit positions per ETF (+1 long, -1 short, 0 flat; A4 scaled), before slot sizing.

    Every value at row t uses rows up to t only. Used by ``run`` and by the research script
    (which feeds it the 15:50 prices for the late-signal test).
    """
    p = _p(params)
    v = p["variant"]
    if v in NEEDS_OHLC:
        x = ibs(close, high, low)
        pos = (x < p["ibs_entry"]).astype(float).where(x.notna(), 0.0)
        if v == "ibs_vix":
            s = (vix_scale(vix, p["vix_window"], p["vix_cap"]).reindex(close.index)
                 if vix is not None else pd.Series(1.0, index=close.index))
            pos = pos.mul(s.fillna(1.0), axis=0)
    elif v == "rsi2":
        pos = _state_rsi2(close, p)
    else:  # ret5_ls
        r5 = close.pct_change(fill_method=None).rolling(p["ret_window"]).sum()
        pos = -np.sign(r5).fillna(0.0)
    return pos.where(close.notna(), 0.0).fillna(0.0)


def size(pos: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Slot sizing (1 / len(universe) per ETF) and the gross cap."""
    p = _p(params)
    w = pos * (1.0 / len(p["universe"]))
    g = w.abs().sum(axis=1)
    scale = (p["max_gross"] / g).where(g > p["max_gross"], 1.0)
    return w.mul(scale, axis=0)


# ------------------------------------------------------------------------------ trades
def trade_list(w: pd.DataFrame, rets: pd.DataFrame) -> list[dict]:
    """Runs of constant sign per ETF: entry/exit dates, days held, gross return per unit."""
    out = []
    for c in w.columns:
        s = np.sign(w[c].to_numpy())
        r = rets[c].reindex(w.index).fillna(0.0).to_numpy()
        size_ = np.abs(w[c].to_numpy())
        t, T = 0, len(s)
        while t < T:
            if s[t] == 0:
                t += 1
                continue
            k = t
            while k + 1 < T and s[k + 1] == s[t]:
                k += 1
            held = r[t + 1:k + 2]  # returns earned on t+1 .. k+1
            out.append({"ticker": c, "entry": w.index[t], "exit": w.index[min(k + 1, T - 1)],
                        "open": k + 1 >= T, "side": int(s[t]), "days": int(k - t + 1),
                        "size": float(size_[t:k + 1].mean()),
                        "ret": float(np.prod(1 + s[t] * held) - 1)})
            t = k + 1
    out.sort(key=lambda x: x["entry"])
    return out


def trade_stats(rows: list[dict]) -> dict:
    done = [r for r in rows if not r["open"]]
    if not done:
        return {"trades": 0, "open": len(rows)}
    ret = np.array([r["ret"] for r in done])
    days = np.array([r["days"] for r in done])
    return {"trades": len(done), "open": len(rows) - len(done),
            "win_rate": float((ret > 0).mean()), "avg_ret": float(ret.mean()),
            "avg_days": float(days.mean()), "median_days": float(np.median(days))}


# ---------------------------------------------------------------------------------- run
def run(prices: pd.DataFrame, params: dict, ohlc: dict | None = None) -> StrategyOutput:
    """Target weights at each close. ``ohlc`` = ``{"high": df, "low": df}`` (adjusted)."""
    p = _p(params)
    cols = [t for t in p["universe"] if t in prices.columns]
    close = prices[cols]
    high = (ohlc or {}).get("high")
    low = (ohlc or {}).get("low")
    note = None
    if p["variant"] in NEEDS_OHLC:
        ok = (high is not None and low is not None
              and all(c in high.columns and c in low.columns for c in cols))
        if not ok:
            note = "needs OHLC: the daily build loads closes only, so the IBS rule holds nothing"
            pos = pd.DataFrame(0.0, index=close.index, columns=cols)
        else:
            vix = prices[p["vix"]] if p["vix"] in prices.columns else None
            if p["variant"] == "ibs_vix" and vix is None:
                note = "no VIX series: positions are not scaled"
            pos = signals(close, p, high[cols].reindex(close.index),
                          low[cols].reindex(close.index), vix)
    else:
        pos = signals(close, p)
    w = size(pos, p)
    weights = w.reindex(columns=prices.columns).fillna(0.0)
    rets = close.pct_change(fill_method=None)
    rows = trade_list(w, rets)
    extras = {"kind": "meanrev", "family": "meanrev_index", "variant": p["variant"],
              "note": note, "n_trades": len([r for r in rows if not r["open"]]),
              "stats": trade_stats(rows), "table": _table(close, high, low, pos, p),
              "trades": [_trade_row(r) for r in rows[-15:][::-1]]}
    return StrategyOutput(weights=weights, extras=extras)


def _trade_row(r: dict) -> dict:
    return {"ticker": r["ticker"], "side": r["side"], "entry": r["entry"].strftime("%Y-%m-%d"),
            "exit": None if r["open"] else r["exit"].strftime("%Y-%m-%d"),
            "days": r["days"], "ret": r["ret"]}


def _table(close, high, low, pos, p) -> dict:
    """Current state per ETF for the Signals tab."""
    rows = []
    r2 = rsi(close, p["rsi_len"])
    sma = close.rolling(p["trend_len"]).mean()
    r5 = close.pct_change(fill_method=None).rolling(p["ret_window"]).sum()
    x = (ibs(close, high[close.columns].reindex(close.index), low[close.columns]
             .reindex(close.index))
         if high is not None and low is not None
         and all(c in high.columns and c in low.columns for c in close.columns) else None)
    for c in close.columns:
        s = close[c].dropna()
        if s.empty:
            continue
        d = s.index[-1]

        def v(f, d=d, c=c):
            return None if f is None or pd.isna(f.at[d, c]) else float(f.at[d, c])
        tr = None if pd.isna(sma.at[d, c]) else float(s.iloc[-1] / sma.at[d, c] - 1)
        rows.append({"ticker": c, "ibs": v(x), "rsi": v(r2), "trend": tr,
                     "ret5": v(r5), "position": float(pos.at[d, c])})
    return {"title": "Index ETFs now",
            "columns": [{"key": "ibs", "label": "IBS", "fmt": "num2"},
                        {"key": "rsi", "label": f"RSI({p['rsi_len']})", "fmt": "num0"},
                        {"key": "ret5", "label": f"{p['ret_window']}-day", "fmt": "pct1"},
                        {"key": "position", "label": "Signal", "fmt": "pos"}],
            "rows": rows}


# ------------------------------------------------------------------------------------------
# Follow-up 14 Dec 2026 (config/research/meanrev_ext.yaml): exits and regime filters on the IBS
# rule, and a risk-sized multi-ETF book. Additions only: nothing above changes. ``run`` does not
# use them; they serve scripts/research_meanrev_ext.py. Every value at row t uses rows up to t.
# ------------------------------------------------------------------------------------------
EXIT_RULES = ("next_close", "above_prior_high", "ibs_gt_0.5", "max_3d")
REGIMES = ("none", "spy_above_200d", "vix_above_1y_median")


def regime_gate(regime: str, index: pd.DatetimeIndex, spy_close: pd.Series | None = None,
                vix: pd.Series | None = None) -> pd.Series:
    """Boolean Series: may a new entry be taken at the close of each day?

    ``spy_above_200d``: SPY close > its 200-day mean including today; ``vix_above_1y_median``:
    VIX close > the median of the last 252 closes including today (at least 126 needed).
    Missing inputs or history give False (no entry).
    """
    if regime == "none":
        return pd.Series(True, index=index)
    if regime == "spy_above_200d":
        s = spy_close.reindex(index)
        return (s > s.rolling(200).mean()).fillna(False)
    if regime == "vix_above_1y_median":
        v = vix.reindex(index)
        return (v > v.rolling(252, min_periods=126).median()).fillna(False)
    raise ValueError(f"unknown regime {regime!r}; choose from {REGIMES}")


def hold_state(entry: np.ndarray, exit_: np.ndarray, valid: np.ndarray,
               max_days: int | None = None) -> np.ndarray:
    """Long/flat state per column with a hold counter.

    ``entry`` at t switches (or keeps) the position on and restarts the counter; otherwise a
    position is closed at t when ``exit_`` is true (checked from the day after entry) or, with
    ``max_days``, when t is ``max_days`` rows after the entry. A value of 1 at row t is held
    over t+1 (the engine's contract). Flat wherever ``valid`` is False.
    """
    pos = np.zeros(entry.shape)
    T, N = entry.shape
    for j in range(N):
        on, age = False, 0
        for t in range(T):
            if not valid[t, j]:
                on, age = False, 0
            elif entry[t, j]:
                on, age = True, 0
            elif on:
                age += 1
                if exit_[t, j] or (max_days is not None and age >= max_days):
                    on = False
            pos[t, j] = 1.0 if on else 0.0
    return pos


def ibs_positions(px: pd.DataFrame, hi: pd.DataFrame, lo: pd.DataFrame,
                  prev_high: pd.DataFrame, ibs_entry: float = 0.2, exit_rule: str = "next_close",
                  gate: pd.Series | None = None, valid: pd.DataFrame | None = None) -> pd.DataFrame:
    """Unit long positions of the IBS rule with an exit rule and an entry gate.

    ``px``, ``hi``, ``lo``: today's close, high, low as known at the decision (official values,
    or the 15:50 price and the high/low up to 15:50 for the late-signal test); ``prev_high``:
    the previous session's official high; ``gate``: may a new entry be taken (see
    :func:`regime_gate`). ``next_close`` reproduces rule A1 exactly.
    """
    if exit_rule not in EXIT_RULES:
        raise ValueError(f"unknown exit {exit_rule!r}; choose from {EXIT_RULES}")
    x = ibs(px, hi, lo)
    entry = (x < ibs_entry).fillna(False)
    if gate is not None:
        entry = entry & pd.DataFrame(np.repeat(gate.reindex(px.index).fillna(False)
                                               .to_numpy()[:, None], px.shape[1], axis=1),
                                     index=px.index, columns=px.columns)
    v = px.notna() if valid is None else valid
    if exit_rule == "next_close":
        ex, md = np.ones(px.shape, dtype=bool), None
    elif exit_rule == "ibs_gt_0.5":
        ex, md = (x > 0.5).to_numpy(), None
    else:
        ex = (px > prev_high).fillna(False).to_numpy()
        md = 3 if exit_rule == "max_3d" else None
    pos = hold_state(entry.to_numpy(), ex, v.to_numpy(), md)
    return pd.DataFrame(pos, index=px.index, columns=px.columns)


def risk_weights(pos: pd.DataFrame, rets: pd.DataFrame, risk: float = 0.0025,
                 vol_window: int = 60, w_cap: float = 0.5, max_gross: float = 1.0) -> pd.DataFrame:
    """Equal risk per signal: weight = ``risk`` / trailing daily volatility of that ETF.

    Volatility is the std of the last ``vol_window`` daily returns up to and including t (at
    least 20). Each weight is capped at ``w_cap``; if the weights sum above ``max_gross`` they
    are scaled down together so the gross is exactly ``max_gross``.
    """
    vol = rets.reindex_like(pos).rolling(vol_window, min_periods=20).std()
    w = (pos * risk / vol.where(vol > 0)).fillna(0.0).clip(upper=w_cap)
    g = w.sum(axis=1)
    return w.mul((max_gross / g).where(g > max_gross, 1.0), axis=0)
