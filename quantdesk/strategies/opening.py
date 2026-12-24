"""Opening strategies: read the first minutes of the US or European session, trade the bias.

Mode ``orb`` - opening range breakout, one position per day at most, flat every night.

The first ``or_minutes`` of the session define the opening range (high / low) and the bias
(range candle up = long, down = short, unchanged = no trade). Three entry rules:

- ``open``   enter in the bias direction at the open of the first bar after the range (the rule
             of Zarattini & Aziz 2023: market order at 09:35 for a 5-minute range)
- ``break``  stop order at the range high (bias up) or low (bias down); the rule of Zarattini,
             Barbon & Aziz 2024
- ``either`` stop orders on both sides of the range, no bias (first side touched wins)

Stop: ``stop_atr`` x the 14-session ATR from the fill (null = the opposite side of the range).
Exit: ``eod`` (last bar's close), ``target`` (``target_r`` x the initial risk, a limit order) or
``trail`` (stop trails ``trail_atr`` x ATR behind the best close, never looser than the initial
stop). Optional filters decided before the entry: overnight gap size, relative volume of the
opening range, ATR regime, side.

Fill rules (the simulator, :func:`simulate`), written to never flatter the result:

- Bars may be 1-minute (local store: fills simulated on 1-minute bars, the range is the same as
  the 5-minute candle) or 5-minute (Yahoo sample). Everything works on the bar grid.
- The range and bias use only the bars inside the range; entries start with the next bar.
- ATR, gap, regime and relative-volume averages use prior sessions only.
- A stop entry fills at the trigger level or at the bar's open if the bar gaps through it.
- A stop loss fills at the stop or at the bar's open if it gaps through; in the entry bar itself
  a touch of the stop counts as stopped (the order of high and low inside a bar is unknown).
- Stop and target touched in the same bar: the stop. A target is never filled in the entry bar
  and is filled at the target price (no price improvement).
- A trailing stop for bar t uses closes up to bar t-1 only.
- ``either``: both sides touched in the same bar -> the side nearer the bar's open, and the
  opposite-side check above then usually books it as a loss.
- Costs per side in price units (dollars per share, index points): half the quoted ``spread``,
  ``slip_market`` on market orders (open entry, close exit) or ``slip_stop`` on stop orders
  (breakout entries, stop losses), and ``commission``; targets pay half the spread only. All
  multiplied by ``cost_mult``.
- Sizing: ``unit`` = one unlevered position (notional = equity); ``risk`` = ``risk_pct`` of
  equity at risk to the stop, capped at ``max_leverage`` x equity (the papers' sizing).

Days with data holes (range bars missing, session ending early or < 90% of the expected bars) are
skipped and counted; US half days (13:00 close) are traded and exit at their last bar.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .base import StrategyOutput

INTRADAY = True

SESSIONS = {  # local exchange time
    "US": {"tz": "America/New_York", "open": "09:30", "close": "16:00", "early": "13:00",
           "label": "US cash open"},
    "EU": {"tz": "Europe/Berlin", "open": "09:00", "close": "17:30", "early": None,
           "label": "Xetra open"},
}

DEFAULTS = {
    "or_minutes": 5, "entry": "break", "stop_atr": 0.10, "exit": "eod", "target_r": 10.0,
    "trail_atr": 0.5, "atr_days": 14, "side": "both",
    "gap_min_atr": None, "rvol_min": None, "rvol_days": 14, "atr_rank_min": None,
    "rank_days": 252, "sizing": "unit", "risk_pct": 0.01, "max_leverage": 4.0,
    "cost_mult": 1.0,
}
DEFAULT_COSTS = {"spread": 0.01, "slip_market": 0.005, "slip_stop": 0.01, "commission": 0.0}

SUMMARY = {
    "orb": ("The first minutes set an opening range and a bias. The range break (or the open "
            "after it) is traded with a tight stop and closed by the end of the day."),
}

REFERENCES = [
    {"authors": "Zarattini & Aziz", "year": 2023, "venue": "SSRN 4416622",
     "title": "Can Day Trading Really Be Profitable?",
     "url": "https://papers.ssrn.com/abstract=4416622",
     "takeaway": "QQQ, 2016 to Feb 2023: enter at 09:35 in the direction of the first "
                 "5-minute candle, stop at its other end, 10R target or the close, 1% risk, 4x "
                 "cap. +676% vs +169% buy and hold, 24% hit rate, +0.13R per trade; commission "
                 "only, no spread or slippage."},
    {"authors": "Zarattini, Barbon & Aziz", "year": 2024, "venue": "SSRN 4729284",
     "title": "A Profitable Day Trading Strategy for the U.S. Equity Market",
     "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284",
     "takeaway": "5-minute range break on the 20 'stocks in play' (highest opening relative "
                 "volume) with an ATR-fraction stop: net Sharpe 2.81, 2016-2023. Needs 1-minute "
                 "bars for thousands of stocks; not testable on index ETFs."},
    {"authors": "Crabel", "year": 1990, "venue": "Traders Press (book)",
     "title": "Day Trading with Short Term Price Patterns and Opening Range Breakout",
     "url": "https://openlibrary.org/search?q=crabel+opening+range+breakout",
     "takeaway": "Practitioner origin of the opening range breakout."},
]

KNOWN_BIASES = [
    "US bars are Alpaca SIP consolidated trade prints, not executable quotes; the 16:00 closing "
    "auction is not in the data, the end-of-day exit uses the 15:59 bar's close.",
    "DAX bars are the Dukascopy Germany 40 CFD bid quote, not the Xetra index or the future; "
    "its volume is a broker figure, so volume filters are not used on the DAX.",
    "No market impact, no partial fills, no queue position; stop orders assumed to fill at the "
    "trigger (or the gap-through open) plus a fixed slippage.",
    "Days with data holes are skipped (decided with the whole day's data), a small selection "
    "effect; their number is reported.",
]


def tickers(params: dict) -> list[str]:
    return []          # intraday strategies use bars, not daily closes


def intraday_tickers(params: dict) -> list[str]:
    return [params["ticker"]]


def _p(params: dict) -> dict:
    p = {**DEFAULTS, **params}
    if "exit" not in params:          # older configs: a target_r alone means a target exit
        p["exit"] = "target" if params.get("target_r") else "eod"
    p["costs"] = {**DEFAULT_COSTS, **(params.get("costs") or {})}
    return p


def rules(params: dict) -> list[dict]:
    p = _p(params)
    sess = SESSIONS[p["market"]]
    c = p["costs"]
    entry = {"open": "Open of the next bar, bias direction",
             "break": "Break of range high / low, bias direction",
             "either": "Break of either side"}[p["entry"]]
    stop = ("Opposite side of the range" if p["stop_atr"] is None
            else f"{p['stop_atr']:.0%} of {p['atr_days']}-day ATR")
    ex = {"eod": lambda: "at the close",
          "target": lambda: f"{p['target_r']:g}R target or the close",
          "trail": lambda: f"trail {p['trail_atr']:g} ATR behind the best close"}[p["exit"]]()
    filt = [f"|gap| ≥ {p['gap_min_atr']:g} ATR" if p["gap_min_atr"] else "",
            f"range volume ≥ {p['rvol_min']:g}x usual" if p["rvol_min"] else "",
            f"ATR percentile ≥ {p['atr_rank_min']:.0%}" if p["atr_rank_min"] else "",
            f"{p['side']} only" if p["side"] != "both" else ""]
    filt = [f for f in filt if f]
    size = ("one unlevered position" if p["sizing"] == "unit" else
            f"{p['risk_pct']:.1%} risk, ≤ {p['max_leverage']:g}x")
    return [
        {"step": "Market", "label": f"{p.get('label', p['ticker'])} · {sess['label']}",
         "value": f"{sess['open']}-{sess['close']} local"},
        {"step": "Range", "label": f"First {p['or_minutes']} minutes",
         "value": "candle up = long · down = short" if p["entry"] != "either" else "no bias"},
        {"step": "Entry", "label": entry, "value": ", ".join(filt) or "no filter"},
        {"step": "Stop", "label": "Initial stop", "value": stop},
        {"step": "Exit", "label": "Target or close", "value": ex},
        {"step": "Size", "label": "Position", "value": size},
        {"step": "Costs", "label": "Per side",
         "value": f"½ of {c['spread']:g} spread + {c['slip_market']:g} / {c['slip_stop']:g} "
                  f"slippage (market / stop) + {c['commission']:g} commission"},
    ]


# --------------------------------------------------------------------- session grid
@dataclass
class Grid:
    """Bars of every session on a common (day, bar-of-session) grid; NaN where missing."""
    days: pd.DatetimeIndex
    step: int                   # bar length in minutes
    Op: np.ndarray
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    n_expected: np.ndarray      # bars the session should have (half days fewer)
    valid: np.ndarray           # per day: usable (no holes)
    skip_reason: np.ndarray     # "" or why the day was skipped
    feats: pd.DataFrame         # per-day features known before the session (see _features)


def _bar_minutes(index: pd.DatetimeIndex) -> int:
    d = index.to_series().diff().dropna()
    d = d[d > pd.Timedelta(0)]
    return max(1, int(d.mode().iloc[0].total_seconds() // 60)) if len(d) else 5


def _early_closes(days: pd.DatetimeIndex) -> set:
    from ..store import us_early_closes
    if len(days) == 0:
        return set()
    return us_early_closes(range(days.min().year, days.max().year + 1))


def build_grid(bars: pd.DataFrame, market: str, atr_days: int = 14,
               rank_days: int = 252) -> Grid:
    """Pivot intraday bars (exchange-local, naive) to the session grid and flag holes."""
    s = SESSIONS[market]
    b = bars.between_time(s["open"], s["close"], inclusive="left").dropna(subset=["close"])
    b = b[~b.index.duplicated(keep="last")].sort_index()
    step = _bar_minutes(b.index)
    oh, om = (int(x) for x in s["open"].split(":"))
    ch, cm = (int(x) for x in s["close"].split(":"))
    n_full = ((ch * 60 + cm) - (oh * 60 + om)) // step
    day = b.index.normalize()
    days = pd.DatetimeIndex(day.unique())
    di = days.get_indexer(day)
    col = ((b.index - (day + pd.Timedelta(hours=oh, minutes=om))) // pd.Timedelta(minutes=step))
    col = np.asarray(col, dtype=int)
    keep = (col >= 0) & (col < n_full)
    arrs = {}
    for k in ("open", "high", "low", "close", "volume"):
        a = np.full((len(days), n_full), np.nan)
        v = b[k].to_numpy(dtype=float) if k in b else np.full(len(b), np.nan)
        a[di[keep], col[keep]] = v[keep]
        arrs[k] = a
    n_exp = np.full(len(days), n_full)
    if s["early"]:
        eh, em = (int(x) for x in s["early"].split(":"))
        n_early = ((eh * 60 + em) - (oh * 60 + om)) // step
        early = days.isin(sorted(_early_closes(days)))
        n_exp[early] = n_early
    have = np.isfinite(arrs["close"])
    n_have = have.sum(axis=1)
    last = np.where(have.any(axis=1), n_full - 1 - np.argmax(have[:, ::-1], axis=1), -1)
    reason = np.full(len(days), "", dtype=object)
    tol = max(1, 5 // step)                    # last bar may be up to 5 minutes early
    reason[n_have < 0.9 * n_exp] = "missing bars"
    reason[last < n_exp - 1 - tol] = "session ends early"
    first_k = max(1, 60 // step) + 1           # the longest range we test plus one bar
    reason[~have[:, :min(first_k, n_full)].all(axis=1)] = "missing opening bars"
    valid = reason == ""
    g = Grid(days=days, step=step, Op=arrs["open"], H=arrs["high"], L=arrs["low"],
             C=arrs["close"], V=arrs["volume"], n_expected=n_exp, valid=valid,
             skip_reason=reason, feats=pd.DataFrame())
    g.feats = _features(g, atr_days, rank_days)
    return g


def _features(g: Grid, atr_days: int, rank_days: int) -> pd.DataFrame:
    """Per-day values known before the session opens (prior sessions only)."""
    have = np.isfinite(g.C)
    idx_last = np.where(have.any(axis=1), g.C.shape[1] - 1 - np.argmax(have[:, ::-1], axis=1), 0)
    close = g.C[np.arange(len(g.days)), idx_last]
    hi, lo = np.nanmax(g.H, axis=1), np.nanmin(g.L, axis=1)
    f = pd.DataFrame({"open": g.Op[:, 0], "high": hi, "low": lo, "close": close}, index=g.days)
    pc = f["close"].shift(1)
    tr = pd.concat([f["high"] - f["low"], (f["high"] - pc).abs(), (f["low"] - pc).abs()],
                   axis=1).max(axis=1)
    f["prev_close"] = pc
    f["atr"] = tr.rolling(atr_days).mean().shift(1)       # known before today's open
    f["gap_atr"] = (f["open"] - pc).abs() / f["atr"]
    f["gap"] = f["open"] / pc - 1
    rel = f["atr"] / pc
    f["atr_rank"] = rel.rolling(rank_days, min_periods=rank_days // 2).rank(pct=True)
    return f


# ------------------------------------------------------------------------ simulator
def _first(mask: np.ndarray) -> np.ndarray:
    """Column of the first True per row, -1 if none."""
    any_ = mask.any(axis=1)
    return np.where(any_, np.argmax(mask, axis=1), -1)


def simulate(g: Grid, params: dict) -> pd.DataFrame:
    """One row per session: side, prices, exit reason, gross and cost in price units, R,
    leverage and net daily returns for both sizings (``ret_unit``, ``ret_risk``)."""
    p = _p(params)
    c = p["costs"]
    D, T = g.C.shape
    rows = np.arange(D)
    nk = int(np.ceil(p["or_minutes"] / g.step))
    if nk >= T:
        raise ValueError("opening range longer than the session")
    Op, H, L, C = g.Op, g.H, g.L, g.C
    f = g.feats
    o0 = Op[:, 0]
    with warnings.catch_warnings():       # all-NaN rows are skipped days
        warnings.simplefilter("ignore", RuntimeWarning)
        or_hi = np.nanmax(H[:, :nk], axis=1)
        or_lo = np.nanmin(L[:, :nk], axis=1)
    or_c = C[:, nk - 1]
    bias = np.sign(or_c - o0)
    bias = np.where(np.isfinite(bias), bias, 0.0)
    last_c = f["close"].to_numpy()
    atr = f["atr"].to_numpy()
    cols = np.arange(T)[None, :]
    after = cols >= nk

    # ---- eligibility (all known by the end of the range)
    ok = g.valid & np.isfinite(atr) & (atr > 0)
    if p["gap_min_atr"] is not None:
        ok &= (f["gap_atr"].to_numpy() >= p["gap_min_atr"])
    if p["atr_rank_min"] is not None:
        ok &= (f["atr_rank"].to_numpy() >= p["atr_rank_min"])
    # relative volume of the range vs the same window of the prior `rvol_days` sessions
    vol_or = np.nansum(g.V[:, :nk], axis=1)
    vol_or = np.where(np.isfinite(g.V[:, :nk]).any(axis=1), vol_or, np.nan)
    avg = pd.Series(vol_or).rolling(p["rvol_days"]).mean().shift(1).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        rvol = vol_or / avg
    if p["rvol_min"] is not None:
        ok &= np.nan_to_num(rvol, nan=-1.0) >= p["rvol_min"]

    # ---- entry
    with np.errstate(invalid="ignore"):
        up = after & (H >= or_hi[:, None])
        dn = after & (L <= or_lo[:, None])
    if p["entry"] == "open":
        side = bias.copy()
        fin = np.isfinite(Op) & after
        j = _first(fin)
        entry_px = np.where(j >= 0, Op[rows, np.maximum(j, 0)], np.nan)
        entry_kind = "market"
    elif p["entry"] in ("break", "either"):
        ju, jd = _first(up), _first(dn)
        if p["entry"] == "break":
            side = bias.copy()
            j = np.where(side > 0, ju, np.where(side < 0, jd, -1))
        else:
            big = T + 1
            ju_, jd_ = np.where(ju < 0, big, ju), np.where(jd < 0, big, jd)
            side = np.where(ju_ < jd_, 1.0, np.where(jd_ < ju_, -1.0, 0.0))
            both = (ju_ == jd_) & (ju_ < big)
            ob = Op[rows, np.minimum(ju_, T - 1)]
            nearer_up = np.abs(or_hi - ob) <= np.abs(ob - or_lo)
            side = np.where(both, np.where(nearer_up, 1.0, -1.0), side)
            j = np.where(side > 0, ju, np.where(side < 0, jd, -1))
        jj = np.maximum(j, 0)
        oj = Op[rows, jj]
        entry_px = np.where(side > 0, np.maximum(oj, or_hi), np.minimum(oj, or_lo))
        entry_px = np.where(j >= 0, entry_px, np.nan)
        entry_kind = "stop"
    else:
        raise ValueError(f"unknown entry {p['entry']!r}")
    if p["side"] == "long":
        side = np.where(side > 0, side, 0.0)
    elif p["side"] == "short":
        side = np.where(side < 0, side, 0.0)
    side = np.where(ok & (j >= 0) & np.isfinite(entry_px), side, 0.0)

    # ---- initial stop and risk
    if p["stop_atr"] is None:
        stop0 = np.where(side > 0, or_lo, or_hi)
    else:
        stop0 = entry_px - side * p["stop_atr"] * atr
    risk = side * (entry_px - stop0)
    side = np.where(np.isfinite(risk) & (risk > 0), side, 0.0)   # e.g. open beyond the stop
    tr_ = side != 0
    jj = np.where(tr_, np.maximum(j, 0), T)                       # T = never
    since = cols >= jj[:, None]
    s_ = side[:, None]

    # ---- stop path (trailing uses closes of completed bars only)
    stop_path = np.broadcast_to(stop0[:, None], (D, T)).copy()
    if p["exit"] == "trail":
        dist = (p["trail_atr"] * atr)[:, None]
        # best close in the trade direction, through bar t-1
        x = np.where(since & np.isfinite(C), s_ * C, -np.inf)
        best = np.maximum.accumulate(x, axis=1)
        best_prev = np.concatenate([np.full((D, 1), -np.inf), best[:, :-1]], axis=1)
        # long: max(stop0, best close - dist); short: min(stop0, lowest close + dist);
        # before any completed bar best_prev = -inf and the level is +-inf (no effect)
        with np.errstate(invalid="ignore"):
            lvl = s_ * (best_prev - dist)
        lvl = np.where(np.isnan(lvl), stop0[:, None], lvl)
        stop_path = np.where(s_ > 0, np.fmax(stop_path, lvl), np.fmin(stop_path, lvl))
    with np.errstate(invalid="ignore"):
        hit_stop = since & np.where(s_ > 0, L <= stop_path, H >= stop_path)
    js = _first(hit_stop)
    if p["exit"] == "target":
        tgt = entry_px + side * p["target_r"] * risk
        with np.errstate(invalid="ignore"):
            hit_tgt = (cols > jj[:, None]) & np.where(s_ > 0, H >= tgt[:, None],
                                                      L <= tgt[:, None])
        jt = _first(hit_tgt)
    else:
        tgt = np.full(D, np.nan)
        jt = np.full(D, -1)
    big = T + 1
    js_, jt_ = np.where(js < 0, big, js), np.where(jt < 0, big, jt)
    stopped = tr_ & (js_ <= jt_) & (js_ < big)
    targeted = tr_ & ~stopped & (jt_ < big)
    sp = stop_path[rows, np.minimum(js_, T - 1)]
    o_s = Op[rows, np.minimum(js_, T - 1)]
    gap_fill = np.where(side > 0, np.fmin(o_s, sp), np.fmax(o_s, sp))
    stop_px = np.where(js_ == jj, sp, gap_fill)
    exit_px = np.where(stopped, stop_px, np.where(targeted, tgt, last_c))
    reason = np.where(stopped, "stop", np.where(targeted, "target", "close"))
    reason = np.where(tr_, reason, "")

    # ---- costs (price units, round trip)
    half = c["spread"] / 2
    c_in = half + (c["slip_market"] if entry_kind == "market" else c["slip_stop"]) \
        + c["commission"]
    c_out = half + c["commission"] + np.where(stopped, c["slip_stop"],
                                              np.where(targeted, 0.0, c["slip_market"]))
    cost = np.where(tr_, (c_in + c_out) * p["cost_mult"], 0.0)
    gross = np.where(tr_, side * (exit_px - entry_px), 0.0)
    net = gross - cost
    with np.errstate(divide="ignore", invalid="ignore"):
        lev = np.where(tr_, np.minimum(p["risk_pct"] * entry_px / risk, p["max_leverage"]), 0.0)
        ret_unit = np.where(tr_, net / entry_px, 0.0)
        ret_risk = lev * ret_unit
        r_gross = np.where(tr_, gross / risk, np.nan)
        r_cost = np.where(tr_, cost / risk, np.nan)
    first = np.where(np.isfinite(or_c / o0), or_c / o0 - 1, np.nan)
    rest = last_c / or_c - 1
    out = pd.DataFrame({
        "side": side.astype(int), "bias": bias.astype(int), "valid": g.valid,
        "entry_bar": np.where(tr_, j, -1), "entry": np.where(tr_, entry_px, np.nan),
        "stop": np.where(tr_, stop0, np.nan), "exit": np.where(tr_, exit_px, np.nan),
        "reason": reason, "risk": np.where(tr_, risk, np.nan),
        "gross": gross, "cost": cost, "r_gross": r_gross, "r_cost": r_cost,
        "r_net": r_gross - r_cost, "lev": lev,
        "ret_unit": ret_unit, "ret_risk": ret_risk,
        "gross_unit": np.where(tr_, gross / entry_px, 0.0),
        "cost_unit": np.where(tr_, cost / entry_px, 0.0),
        "first": first, "rest": rest, "rvol": rvol,
        "gap": f["gap"].to_numpy(), "atr": atr,
    }, index=g.days)
    out.index.name = "date"
    return out


def daily_returns(log: pd.DataFrame, sizing: str = "unit") -> pd.Series:
    return log["ret_risk" if sizing == "risk" else "ret_unit"].rename("ret")


def trade_stats(log: pd.DataFrame, sizing: str = "unit") -> dict:
    """Per-trade statistics in R and in return terms."""
    t = log[log["side"] != 0]
    r = daily_returns(log, sizing)[log["side"] != 0]
    wins, losses = r[r > 0], r[r <= 0]
    rn = t["r_net"]
    n = len(t)
    years = len(log) / 252 if len(log) else np.nan
    t_stat = (r.mean() / r.std() * np.sqrt(n) if n > 2 and r.std() > 0 else None)
    gm, cm = t["gross_unit"].mean(), t["cost_unit"].mean()
    return {
        "sessions": int(len(log)), "skipped_days": int((~log["valid"]).sum()),
        "trades": int(n), "trades_per_year": float(n / years) if years else None,
        "long_trades": int((t["side"] > 0).sum()), "short_trades": int((t["side"] < 0).sum()),
        "hit_rate": float((r > 0).mean()) if n else None,
        "avg_win": float(wins.mean()) if len(wins) else None,
        "avg_loss": float(losses.mean()) if len(losses) else None,
        "avg_win_r": float(rn[rn > 0].mean()) if (rn > 0).any() else None,
        "avg_loss_r": float(rn[rn <= 0].mean()) if (rn <= 0).any() else None,
        "avg_r_gross": float(t["r_gross"].mean()) if n else None,
        "avg_r_net": float(rn.mean()) if n else None,
        "avg_cost_r": float(t["r_cost"].mean()) if n else None,
        "median_cost_r": float(t["r_cost"].median()) if n else None,
        "avg_gross_bps": float(gm * 1e4) if n else None,
        "avg_cost_bps": float(cm * 1e4) if n else None,
        "avg_cost_price": float(t["cost"].mean()) if n else None,
        "avg_risk_price": float(t["risk"].mean()) if n else None,
        "avg_risk_bps": float((t["risk"] / t["entry"]).mean() * 1e4) if n else None,
        # cost multiple at which the average trade nets zero (unit sizing)
        "breakeven_cost_mult": float(gm / cm) if n and cm > 0 else None,
        "breakeven_cost_price": (float(t["gross"].mean()) if n else None),
        "avg_leverage": float(t["lev"].mean()) if n else None,
        "share_lev_capped": None,
        "exit_reasons": {k: int(v) for k, v in t["reason"].value_counts().items()},
        "profit_factor": (float(wins.sum() / -losses.sum())
                          if len(losses) and losses.sum() < 0 else None),
        "t_stat": float(t_stat) if t_stat is not None else None,
    }


def run_intraday(bars: pd.DataFrame, params: dict, detail: bool = False) -> StrategyOutput:
    """``detail``: also return the whole session log (``extras["session_log"]``)."""
    p = _p(params)
    empty = StrategyOutput(weights=pd.DataFrame(), returns=pd.Series(dtype=float),
                           extras={"kind": "opening", "n_trades": 0, "sessions": [],
                                   "stats": {}})
    if bars is None or bars.empty:
        return empty
    g = build_grid(bars, p["market"], p["atr_days"], p["rank_days"])
    if len(g.days) == 0:
        return empty
    log = simulate(g, p)
    rets = daily_returns(log, p["sizing"])
    st = trade_stats(log, p["sizing"])
    cap = log.loc[log["side"] != 0, "lev"]
    st["share_lev_capped"] = (float((cap >= p["max_leverage"] - 1e-9).mean())
                              if len(cap) else None)
    holds = log.dropna(subset=["first", "rest"])
    holds = holds[np.sign(holds["first"]) != 0]
    st["bias_holds"] = (float((np.sign(holds["first"]) == np.sign(holds["rest"])).mean())
                        if len(holds) else None)
    st["first_date"] = log.index[0].strftime("%Y-%m-%d")
    st["last_date"] = log.index[-1].strftime("%Y-%m-%d")
    st["bar_minutes"] = g.step
    recent = log[["side", "first", "rest"]].assign(ret=rets).tail(20).iloc[::-1]
    recent.insert(0, "date", recent.index.strftime("%Y-%m-%d"))
    traded = log[log["side"] != 0]
    cost_bps = (float(traded["cost_unit"].mean() * 1e4 / 2) if len(traded) else None)
    return StrategyOutput(
        weights=pd.DataFrame(), returns=rets,
        extras={"kind": "opening", "n_trades": int(len(traded)), "mode": p["mode"],
                "market": p["market"], "sizing": p["sizing"],
                "cost_bps": cost_bps,            # average cost per side, bps of notional
                "sessions": recent.replace({np.nan: None}).to_dict("records"), "stats": st,
                **({"session_log": log} if detail else {})},
    )
