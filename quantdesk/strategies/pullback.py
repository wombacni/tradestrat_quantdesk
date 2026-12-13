"""Trend pullback: buy a strong trend after a real correction, when momentum turns back up.

For every asset, on each day ``t`` (only information up to the close of ``t``):

1. **Trend**: inside the last ``lookback`` days the asset made an up-move of at least
   ``min_return`` (from the lowest close before the high to the highest close).
2. **Correction**: since that high it fell back by at least ``retrace`` of the up-move
   (and by no more than ``max_retrace``, otherwise the trend is considered broken).
3. **Trigger**: the ``fast`` moving average crosses above the ``slow`` one *after* the
   correction low: momentum is regained.
4. **Exit**: only when the close falls below the correction low (the stop), or
   optionally when the fast average crosses back below the slow one.

Positions are equally sized at ``1 / max_positions`` of capital; when more signals
fire than free slots, the strongest prior up-moves get them.

The same logic runs long-term on indices (50 vs 200-day averages) and short-term on
single stocks (10/20 vs 50-day averages).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StrategyOutput

SUMMARY = ("Buys assets that had a strong run, corrected by at least a third of that run, and "
           "then show momentum again: the fast moving average crosses back above the slow one. "
           "The position is held until price breaks below the correction low.")

REFERENCES = [
    {"authors": "Jegadeesh & Titman", "year": 1993, "venue": "Journal of Finance",
     "title": "Returns to Buying Winners and Selling Losers",
     "url": "https://doi.org/10.1111/j.1540-6261.1993.tb04702.x",
     "takeaway": "Past 3-12 month winners keep outperforming: the basis for the 12-month filter."},
    {"authors": "Brock, Lakonishok & LeBaron", "year": 1992, "venue": "Journal of Finance",
     "title": "Simple Technical Trading Rules and the Stochastic Properties of Stock Returns",
     "url": "https://doi.org/10.1111/j.1540-6261.1992.tb04681.x",
     "takeaway": "Moving-average crossovers had predictive power on the Dow; later work shows "
                 "it weakened after costs, so the trigger is combined with a trend filter."},
    {"authors": "Moskowitz, Ooi & Pedersen", "year": 2012,
     "venue": "Journal of Financial Economics",
     "title": "Time Series Momentum", "url": "https://doi.org/10.1016/j.jfineco.2011.11.003",
     "takeaway": ("An asset's own past 12-month return predicts its future return "
                  "across asset classes.")},
    {"authors": "George & Hwang", "year": 2004, "venue": "Journal of Finance",
     "title": "The 52-Week High and Momentum Investing",
     "url": "https://doi.org/10.1111/j.1540-6261.2004.00695.x",
     "takeaway": "Nearness to the 52-week high explains much of momentum: pullbacks that hold "
                 "close to the high tend to resume."},
    {"authors": "Sullivan, Timmermann & White", "year": 1999, "venue": "Journal of Finance",
     "title": "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap",
     "url": "https://doi.org/10.1111/0022-1082.00184",
     "takeaway": "Testing many rule variants inflates results: why the Research tab reports "
                 "out-of-sample results and a deflated Sharpe ratio."},
]


def tickers(params: dict) -> list[str]:
    return list(params["universe"])


def rules(params: dict) -> list[dict]:
    p = params
    out = [
        {"step": "Universe", "label": f"{len(p['universe'])} {p.get('universe_label', 'assets')}",
         "value": f"max {p['max_positions']} at a time"},
        {"step": "Trend", "label": f"Up-move within {p['lookback'] // 21} months",
         "value": f"≥ {p['min_return']:.0%}"},
        {"step": "Correction", "label": "Pullback of the up-move",
         "value": f"≥ {p['retrace']:.0%}" + (f" · ≤ {p['max_retrace']:.0%}"
                                            if p.get("max_retrace", 1) < 1 else "")},
        {"step": "Entry", "label": f"{p['fast']}-day MA crosses above {p['slow']}-day MA",
         "value": "after the low"},
        {"step": "Exit", "label": "Close below the correction low",
         "value": "stop" + (" · or MA cross down" if p.get("exit_on_cross_down") else "")},
        {"step": "Sizing", "label": "Equal weight per position",
         "value": f"{1 / p['max_positions']:.0%} each"},
    ]
    return out


def _signals_for_asset(c: np.ndarray, fast: np.ndarray, slow: np.ndarray, p: dict):
    """Yield (entry_index, stop, strength, exit_index) trades for one asset; no look-ahead."""
    n = len(c)
    L = p["lookback"]
    cross_up = np.zeros(n, bool)
    cross_dn = np.zeros(n, bool)
    ok = ~np.isnan(fast) & ~np.isnan(slow)
    cross_up[1:] = ok[1:] & ok[:-1] & (fast[1:] > slow[1:]) & (fast[:-1] <= slow[:-1])
    cross_dn[1:] = ok[1:] & ok[:-1] & (fast[1:] < slow[1:]) & (fast[:-1] >= slow[:-1])
    trades = []
    t = p["slow"]
    while t < n:
        if not cross_up[t] or np.isnan(c[t]):
            t += 1
            continue
        w0 = max(0, t - L + 1)
        win = c[w0:t + 1]
        if np.isnan(win).any():
            t += 1
            continue
        ih = int(np.argmax(win))
        if ih == 0 or ih >= len(win) - 2:
            t += 1
            continue
        hi = win[ih]
        lo_before = float(np.min(win[:ih + 1]))
        up = hi / lo_before - 1
        after = win[ih:]
        il = int(np.argmin(after))
        lo_after = float(after[il])
        move = hi - lo_before
        retr = (hi - lo_after) / move if move > 0 else 0.0
        low_idx = w0 + ih + il
        if (up >= p["min_return"] and p["retrace"] <= retr <= p.get("max_retrace", 1.0)
                and low_idx < t):
            # in position from close t until a close below the low (or a cross down)
            stop = lo_after
            e = t + 1
            while e < n:
                if c[e] < stop or (p.get("exit_on_cross_down") and cross_dn[e]):
                    break
                e += 1
            trades.append({"entry": t, "exit": min(e, n), "stop": stop, "strength": up,
                           "retrace": retr, "high": hi})
            t = e + 1
            continue
        t += 1
    return trades


def run(prices: pd.DataFrame, params: dict) -> StrategyOutput:
    uni = [u for u in params["universe"] if u in prices and prices[u].notna().sum() > 300]
    px = prices[uni]
    idx = px.index
    n = len(idx)
    all_trades = []
    for a in uni:
        c = px[a].to_numpy(dtype=float)
        s = px[a]
        fast = s.rolling(params["fast"]).mean().to_numpy()
        slow = s.rolling(params["slow"]).mean().to_numpy()
        for tr in _signals_for_asset(c, fast, slow, params):
            all_trades.append({**tr, "ticker": a})

    # allocate slots day by day: earlier entries first, stronger up-move wins ties
    slots = params["max_positions"]
    size = 1.0 / slots
    w = np.zeros((n, len(uni)))
    col = {a: i for i, a in enumerate(uni)}
    busy = np.zeros(n, int)
    taken = []
    for tr in sorted(all_trades, key=lambda x: (x["entry"], -x["strength"])):
        s, e = tr["entry"], tr["exit"]
        if (busy[s:e] >= slots).any() or (w[s:e, col[tr["ticker"]]] > 0).any():
            continue
        w[s:e, col[tr["ticker"]]] = size   # weight decided at close s, exit decided at close e
        busy[s:e] += 1
        taken.append(tr)
    weights = pd.DataFrame(w, index=idx, columns=uni).reindex(columns=prices.columns).fillna(0.0)

    # current state per asset, for the Signals tab
    state = []
    L = params["lookback"]
    for a in uni:
        s = px[a].dropna()
        if len(s) < max(L, params["slow"]) + 2:
            continue
        win = s.iloc[-L:]
        hi_i = int(np.argmax(win.values))
        hi = float(win.iloc[hi_i])
        lo_b = float(win.iloc[:hi_i + 1].min())
        lo_a = float(win.iloc[hi_i:].min())
        up = hi / lo_b - 1
        retr = (hi - lo_a) / (hi - lo_b) if hi > lo_b else 0.0
        f = s.rolling(params["fast"]).mean().iloc[-1]
        sl = s.rolling(params["slow"]).mean().iloc[-1]
        open_tr = next((t for t in taken if t["ticker"] == a and t["exit"] >= n), None)
        if open_tr:
            status = "in"
        elif up < params["min_return"]:
            status = "no_trend"
        elif retr < params["retrace"]:
            status = "extended"
        elif retr > params.get("max_retrace", 1.0):
            status = "broken"
        else:
            status = "armed" if f <= sl else "triggered"
        state.append({
            "ticker": a, "status": status, "up_move": up, "retrace": retr,
            "last": float(s.iloc[-1]), "high": hi,
            "stop": float(open_tr["stop"]) if open_tr else lo_a,
            "ma_gap": float(f / sl - 1) if sl else None,
            "entry_date": idx[open_tr["entry"]].strftime("%Y-%m-%d") if open_tr else None,
        })
    order = {"in": 0, "triggered": 1, "armed": 2, "extended": 3, "broken": 4, "no_trend": 5}
    state.sort(key=lambda r: (order[r["status"]], -r["up_move"]))
    done = [{"ticker": t["ticker"], "entry": idx[t["entry"]].strftime("%Y-%m-%d"),
             "exit": idx[t["exit"]].strftime("%Y-%m-%d") if t["exit"] < n else None,
             "ret": float(px[t["ticker"]].iloc[min(t["exit"], n - 1)]
                          / px[t["ticker"]].iloc[t["entry"]] - 1),
             "days": int(min(t["exit"], n - 1) - t["entry"])}
            for t in sorted(taken, key=lambda x: x["entry"])]
    # The exit is a stop below the correction low, so every closed trade tends to be a loss and
    # winners stay open: score all trades, open ones marked to the last close.
    closed = [d for d in done if d["exit"]]
    wins = [d["ret"] for d in done if d["ret"] > 0]
    losses = [d["ret"] for d in done if d["ret"] <= 0]
    return StrategyOutput(weights=weights, extras={
        "kind": "pullback", "assets": state, "trades": done[-15:][::-1],
        "stats": {
            "trades": len(done), "closed": len(closed),
            "open": len(done) - len(closed),
            "win_rate": len(wins) / len(done) if done else None,
            "avg_win": float(np.mean(wins)) if wins else None,
            "avg_loss": float(np.mean(losses)) if losses else None,
            "avg_days": float(np.mean([d["days"] for d in done])) if done else None,
        },
    })
