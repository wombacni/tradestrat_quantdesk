"""Momentum pullback (short-term swing): buy market leaders after a clean pullback, when they turn.

Three stages, all decided at the close of day ``t`` with information up to ``t`` only:

1. **Leaders.** Eligible stocks (point-in-time S&P 500 members with a price and liquidity floor
   when a ``universe`` is given, else the configured ticker list) are ranked every day on
   intermediate momentum (``score``: 12-1 month return, 6-month return, nearness to the 52-week
   high, or a composite of their cross-sectional ranks). The top ``top_pct`` are leaders. The
   ranking is cross-sectional, so in a falling market the leaders are the stocks that hold up
   best. Optional: close above its 200-day average (``trend_filter``) and a 6-month return above
   the market's (``beat_market``).
2. **Pullback.** Inside the last ``high_window`` days the stock made a closing high at least
   ``min_days_from_high`` days ago and has since fallen to a correction low between
   ``depth_min`` and ``depth_max`` (in units of ``depth_unit``: ``atr`` = 20-day average absolute
   daily close change, or ``pct``). Without fundamentals, "no structural change" is
   approximated by price and volume: a correction that contains a one-day fall beyond
   ``shock_atr`` ATR (on volume above ``shock_vol`` x its 50-day average, when volume is known)
   is rejected (``shock_filter``), and optionally one that closed below the 200-day average
   (``no_break_200``).
3. **Trigger.** ``trigger``: ``ema_10_20`` / ``ema_10_50`` (fast EMA crosses above the slow one),
   ``reclaim_ema10`` (close back above the 10-day EMA after ``n_below`` closes below it),
   ``breakout`` (close above the highest close of the previous ``breakout_days``) or ``none``
   (control: leaders bought any day, no pullback and no trigger). The trigger must come within
   ``max_days_from_low`` days of the correction low.

**Exits** (asymmetric). Initial stop at the correction low, an ATR stop below the entry, or the
tighter of the two (``stop``). Failure exit: a trade that is not ``working`` (highest close since
entry at least ``work_atr`` ATR above the entry) is closed once it has been held ``fail_days``
and closes no more than ``fail_atr`` ATR above the entry. Working trades are managed only by the
trailing exit (``trail``: close below the 10- or 20-day EMA, 10/20 EMA cross down, or a
chandelier ``chand_atr`` ATR below the highest close) and optionally a break-even stop.
``max_hold`` is a backstop only.

**Portfolio.** ``slots`` positions of ``1 / slots``; signals ranked by ``rank_by`` (momentum or
pullback tightness), at most ``max_new_per_day`` new entries per day. Optional market regime
filter on new entries (``regime``) and what happens to open trades when it turns off
(``regime_exit``), optional book-level volatility targeting (``vol_target``, Barroso &
Santa-Clara 2015) and an ``idle_asset`` (e.g. SPY) that holds unused capital.

Fills are at the signal-day close (the engine's convention); a real order would fill next day.
All price logic uses closes only, so the strategy runs the same on the close-only daily Yahoo
feed; volume is used when a ``universe`` provides it.
"""

from __future__ import annotations

import hashlib
import logging
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .base import StrategyOutput

log = logging.getLogger(__name__)

SUMMARY = ("Short-term swing trades in market leaders: among the stocks with the strongest "
           "6-12 month momentum, wait for a pullback that leaves the trend intact and contains "
           "no news-like crash day, then buy when the price turns back up. Trades that do not "
           "get going within a few days are cut; trades that work are held with a trailing exit.")

REFERENCES = [
    {"authors": "Jegadeesh & Titman", "year": 1993, "venue": "Journal of Finance",
     "title": "Returns to Buying Winners and Selling Losers",
     "url": "https://doi.org/10.1111/j.1540-6261.1993.tb04702.x",
     "takeaway": "Past 3-12 month winners keep outperforming for months: stage 1 selects them."},
    {"authors": "George & Hwang", "year": 2004, "venue": "Journal of Finance",
     "title": "The 52-Week High and Momentum Investing",
     "url": "https://doi.org/10.1111/j.1540-6261.2004.00695.x",
     "takeaway": "Nearness to the 52-week high predicts returns at least as well as past "
                 "returns: tested as a ranking score."},
    {"authors": "Jegadeesh", "year": 1990, "venue": "Journal of Finance",
     "title": "Evidence of Predictable Behavior of Security Returns",
     "url": "https://doi.org/10.1111/j.1540-6261.1990.tb05110.x",
     "takeaway": "One-month returns reverse while 12-month returns continue: buying a recent "
                 "dip in a long-term winner combines both effects."},
    {"authors": "Lehmann", "year": 1990, "venue": "Quarterly Journal of Economics",
     "title": "Fads, Martingales, and Market Efficiency", "url": "https://doi.org/10.2307/2937816",
     "takeaway": "Weekly winners and losers reverse the following week: short pullbacks tend to "
                 "bounce, but the edge is small next to trading costs."},
    {"authors": "Da, Liu & Schaumburg", "year": 2014, "venue": "Management Science",
     "title": "A Closer Look at the Short-Term Return Reversal",
     "url": "https://doi.org/10.1287/mnsc.2013.1766",
     "takeaway": "Moves without fundamental news reverse; moves driven by cash-flow news do not: "
                 "the reason to reject pullbacks that contain a news-like crash day."},
    {"authors": "Bernard & Thomas", "year": 1989, "venue": "Journal of Accounting Research",
     "title": "Post-Earnings-Announcement Drift: Delayed Price Response or Risk Premium?",
     "url": "https://doi.org/10.2307/2491062",
     "takeaway": "Prices keep drifting in the direction of earnings surprises: a gap down on "
                 "results is a poor dip to buy."},
    {"authors": "Medhat & Schmeling", "year": 2022, "venue": "Review of Financial Studies",
     "title": "Short-term Momentum", "url": "https://doi.org/10.1093/rfs/hhab055",
     "takeaway": "Last month's losers reverse only on low turnover; on high turnover they keep "
                 "falling: heavy-volume declines are excluded."},
    {"authors": "Han, Yang & Zhou", "year": 2013,
     "venue": "Journal of Financial and Quantitative Analysis",
     "title": "A New Anomaly: The Cross-Sectional Profitability of Technical Analysis",
     "url": "https://doi.org/10.1017/S0022109013000586",
     "takeaway": "Moving-average timing adds value mainly in volatile, information-uncertain "
                 "stocks; in liquid large caps expect a smaller effect."},
    {"authors": "Han, Zhou & Zhu", "year": 2016, "venue": "Journal of Financial Economics",
     "title": "A Trend Factor: Any Economic Gains from Using Information over Investment "
              "Horizons?", "url": "https://doi.org/10.1016/j.jfineco.2016.01.029",
     "takeaway": "Moving averages over short and long horizons together predict the cross "
                 "section better than any single horizon."},
    {"authors": "Barroso & Santa-Clara", "year": 2015, "venue": "Journal of Financial Economics",
     "title": "Momentum Has Its Moments", "url": "https://doi.org/10.1016/j.jfineco.2014.11.010",
     "takeaway": "Momentum's volatility is predictable; scaling exposure by it cuts crash risk: "
                 "tested as book-level volatility targeting."},
    {"authors": "Daniel & Moskowitz", "year": 2016, "venue": "Journal of Financial Economics",
     "title": "Momentum Crashes", "url": "https://doi.org/10.1016/j.jfineco.2015.12.002",
     "takeaway": "Momentum crashes after bear markets, when the market rebounds: why the regime "
                 "filter is tested (as an option, not imposed)."},
    {"authors": "Sullivan, Timmermann & White", "year": 1999, "venue": "Journal of Finance",
     "title": "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap",
     "url": "https://doi.org/10.1111/0022-1082.00184",
     "takeaway": "Searching many rule variants inflates results: every variant tried is counted "
                 "in the deflated Sharpe."},
]

KNOWN_BIASES = [
    "Survivorship: the store has no delisted stocks. Share of point-in-time S&P 500 members with "
    "prices: about 47% in 2000, 53% in 2001-07, 62% in 2008-09, 74% in 2010-19, 93% in 2020-26. "
    "Collapsed and acquired names are missing, which flatters a long-only stock strategy and its "
    "downturn results most before 2010; treat pre-2010 numbers as indicative only.",
    "Ticker reuse and renames in the membership file: some old members map to a different "
    "company in the store, some renamed members are missing.",
    "Yahoo adjusted closes. The liquidity floor uses the split-adjusted close without dividend "
    "adjustment x volume. Single-day spike-and-reverse prints exist (e.g. BRK-A/BRK-B).",
    "Fills at the signal-day close; a real order fills next day. Costs are the engine's rate per "
    "unit of turnover; no cash yield on unused capital.",
]

DEFAULTS: dict = {
    "universe": [], "universe_label": "stocks",
    # stage 1: leaders
    "score": "composite", "top_pct": 0.2, "trend_filter": "sma200", "beat_market": False,
    "market": "SPY", "min_history": 260,
    # stage 2: pullback
    "high_window": 40, "min_days_from_high": 3, "depth_unit": "atr", "depth_min": 2.0,
    "depth_max": 8.0, "atr_len": 20, "shock_filter": True, "shock_atr": 3.0, "shock_vol": 2.0,
    "no_break_200": False, "max_abs_move": 0.4, "spike_guard": True,
    # stage 3: trigger
    "trigger": "reclaim_ema10", "n_below": 2, "breakout_days": 5, "max_days_from_low": 10,
    # exits
    "stop": "low", "stop_atr": 2.0, "fail_days": 3, "fail_atr": 0.0, "work_atr": 1.0,
    "trail": "ema10", "chand_atr": 3.0, "breakeven": False, "max_hold": 120,
    # portfolio
    "lag": 0, "slots": 20, "rank_by": "momentum", "max_new_per_day": 5, "sizing": "equal",
    "regime": "none", "regime_exit": "hold", "breadth_min": 0.5, "vol_target": None,
    "vol_window": 63, "max_leverage": 1.0, "idle_asset": None,
}


def _p(params: dict) -> dict:
    return {**DEFAULTS, **(params or {})}


@dataclass
class Universe:
    """Point-in-time eligibility (date x ticker, True = may be bought that day) and volume."""
    eligible: pd.DataFrame
    volume: pd.DataFrame | None = None
    description: str = ""


# --------------------------------------------------------------------------- interface
def tickers(params: dict) -> list[str]:
    p = _p(params)
    out = list(p["universe"])
    for t in (p["market"] if p["regime"] != "none" or p["beat_market"] else None,
              p["idle_asset"]):
        if t and t not in out:
            out.append(t)
    return out


_TRIG = {"ema_10_20": "10-day EMA crosses above the 20-day",
         "ema_10_50": "10-day EMA crosses above the 50-day",
         "reclaim_ema10": "close back above the 10-day EMA",
         "breakout": "close above the highest close of the last {breakout_days} days",
         "none": "none (control: buy leaders any day)"}
_TRAIL = {"ema10": "close below the 10-day EMA", "ema20": "close below the 20-day EMA",
          "cross": "10-day EMA crosses below the 20-day",
          "chandelier": "close {chand_atr:g} ATR below the highest close"}
_SCORE = {"mom_12_1": "12-1 month return", "mom_6": "6-month return",
          "high52": "nearness to the 52-week high",
          "composite": "12-1 m, 6 m return and 52-week-high nearness (rank average)"}


def rules(params: dict) -> list[dict]:
    p = _p(params)
    unit = "ATR" if p["depth_unit"] == "atr" else ""
    depth = (f"{p['depth_min']:g}–{p['depth_max']:g} ATR" if unit
             else f"{p['depth_min']:.0%}–{p['depth_max']:.0%}")
    filt = [x for x, on in (("no news-like crash day", p["shock_filter"]),
                            ("no close below 200-day", p["no_break_200"])) if on]
    stop = {"low": "close below the correction low",
            "atr": f"close {p['stop_atr']:g} ATR below entry",
            "tighter": f"correction low or {p['stop_atr']:g} ATR, whichever is closer"}[p["stop"]]
    out = [
        {"step": "Universe", "label": p.get("universe_label") or "stocks",
         "value": f"{p['slots']} slots, ≤ {p['max_new_per_day']} new a day"},
        {"step": "Leaders", "label": f"Top {p['top_pct']:.0%} by {_SCORE[p['score']]}",
         "value": "above 200-day" if p["trend_filter"] == "sma200" else "no trend filter"},
        {"step": "Pullback", "label": f"From a high of the last {p['high_window']} days",
         "value": depth + (" · " + ", ".join(filt) if filt else "")},
        {"step": "Entry", "label": _TRIG[p["trigger"]].format(**p),
         "value": f"within {p['max_days_from_low']} days of the low"},
        {"step": "Stop", "label": stop,
         "value": f"cut after {p['fail_days']} days if not working"},
        {"step": "Exit", "label": _TRAIL[p["trail"]].format(**p),
         "value": f"once ≥ {p['work_atr']:g} ATR up · backstop {p['max_hold']} days"},
    ]
    if p["regime"] != "none":
        out.append({"step": "Regime", "label": f"New entries only when {p['regime']}",
                    "value": "close all when off" if p["regime_exit"] == "close" else "hold"})
    if p["idle_asset"]:
        out.append({"step": "Idle cash", "label": f"Unused slots held in {p['idle_asset']}",
                    "value": "market plus selection"})
    return out


# -------------------------------------------------------------------------- indicators
def _ema(df: pd.DataFrame, span: int) -> np.ndarray:
    return df.ewm(span=span, adjust=False, min_periods=span).mean().to_numpy()


def _rank_pct(x: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Cross-sectional percentile rank per row among ``ok`` cells (NaN elsewhere)."""
    v = np.where(ok & np.isfinite(x), x, np.nan)
    r = pd.DataFrame(v).rank(axis=1, pct=True).to_numpy()
    return r


# key -> (universe, result). The universe is kept and compared with ``is``: an ``id()`` in the key
# is not enough, because Python gives the id of a dead object to a new one.
_CACHE: dict = {}


def _fingerprint(prices: pd.DataFrame) -> str:
    """Hash of the whole price frame (labels, dates and every value)."""
    h = hashlib.blake2b(digest_size=16)
    h.update(repr((prices.shape, list(map(str, prices.columns)))).encode())
    h.update(np.ascontiguousarray(prices.index.asi8).tobytes())
    h.update(np.ascontiguousarray(prices.to_numpy(dtype=float)).tobytes())
    return h.hexdigest()


def _setup(prices: pd.DataFrame, cols: list[str], p: dict, universe: Universe | None) -> dict:
    """Indicators, leaders, pullback states and triggers (cached on data + stage parameters)."""
    keys = ("score", "top_pct", "trend_filter", "beat_market", "market", "min_history",
            "high_window", "min_days_from_high", "depth_unit", "depth_min", "depth_max",
            "atr_len", "shock_filter", "shock_atr", "shock_vol", "no_break_200", "max_abs_move",
            "spike_guard", "trigger", "n_below", "breakout_days", "max_days_from_low")
    ck = (_fingerprint(prices), tuple(cols), tuple(str(p[k]) for k in keys))
    if ck in _CACHE and _CACHE[ck][0] is universe:
        return _CACHE[ck][1]
    px = prices[cols]
    C = px.to_numpy(dtype=float)
    T, N = C.shape
    prev = np.vstack([np.full((1, N), np.nan), C[:-1]])
    r1 = C / prev - 1
    atr = pd.DataFrame(np.abs(C - prev)).rolling(p["atr_len"], min_periods=p["atr_len"]) \
        .mean().to_numpy()
    e10, e20, e50 = _ema(px, 10), _ema(px, 20), _ema(px, 50)
    sma200 = px.rolling(200, min_periods=200).mean().to_numpy()
    nobs = np.cumsum(np.isfinite(C), axis=0)

    # eligibility: universe mask (point in time) or every priced ticker of the list
    if universe is not None:
        elig = universe.eligible.reindex(index=px.index, columns=cols) \
            .to_numpy(dtype=float, na_value=0.0) > 0
    else:
        elig = np.ones((T, N), dtype=bool)
    elig &= np.isfinite(C) & (nobs >= p["min_history"]) & np.isfinite(atr)
    # data guards: no |1-day move| beyond max_abs_move in the last year, no spike-and-reverse
    big = np.nan_to_num(np.abs(r1)) > p["max_abs_move"]
    if p["spike_guard"]:
        nxt = np.vstack([r1[1:], np.full((1, N), np.nan)])
        spike = (np.abs(np.nan_to_num(r1)) > 4 * np.nan_to_num(atr / C, nan=1)) & \
                (np.sign(r1) != np.sign(nxt)) & (np.abs(np.nan_to_num(nxt))
                                                 > 0.7 * np.abs(np.nan_to_num(r1)))
        # known one day later: the reversal is the next bar
        big |= np.vstack([np.zeros((1, N), bool), spike[:-1]])
    recent_big = pd.DataFrame(big.astype(float)).rolling(252, min_periods=1).max() \
        .to_numpy() > 0
    elig &= ~recent_big

    # stage 1: momentum score and leaders
    def lag(a, k):
        return np.vstack([np.full((k, N), np.nan), a[:-k]])
    m121 = lag(C, 21) / lag(C, 252) - 1
    m6 = C / lag(C, 126) - 1
    hi252 = px.rolling(252, min_periods=200).max().to_numpy()
    h52 = C / hi252
    if p["score"] == "mom_12_1":
        score = m121
    elif p["score"] == "mom_6":
        score = m6
    elif p["score"] == "high52":
        score = h52
    else:
        with warnings.catch_warnings():          # rows before any stock is eligible
            warnings.simplefilter("ignore", RuntimeWarning)
            score = np.nanmean(np.stack([_rank_pct(m121, elig), _rank_pct(m6, elig),
                                         _rank_pct(h52, elig)]), axis=0)
    ok_score = elig & np.isfinite(score)
    rank = _rank_pct(score, ok_score)
    leader = ok_score & (rank >= 1 - p["top_pct"])
    if p["trend_filter"] == "sma200":
        leader &= C > sma200
    if p["beat_market"] and p["market"] in prices:
        mk = prices[p["market"]].to_numpy(dtype=float)
        mk6 = mk / np.r_[np.full(126, np.nan), mk[:-126]] - 1
        leader &= m6 > mk6[:, None]

    # stage 2: pullback state per day (high, correction low, depth, filters)
    vol = None
    if universe is not None and universe.volume is not None:
        vol = universe.volume.reindex(index=px.index, columns=cols).to_numpy(dtype=float)
    shock = np.nan_to_num(r1) <= -p["shock_atr"] * np.nan_to_num(lag(atr, 1) / prev, nan=np.inf)
    if vol is not None:
        avgv = pd.DataFrame(vol).rolling(50, min_periods=20).mean().to_numpy()
        shock &= ~(np.nan_to_num(vol) < p["shock_vol"] * np.nan_to_num(lag(avgv, 1), nan=0))
    below200 = np.isfinite(sma200) & (C < sma200)
    W = int(p["high_window"])
    hi_ = np.full((T, N), np.nan)
    lo_ = np.full((T, N), np.nan)
    since_hi = np.full((T, N), -1)
    since_lo = np.full((T, N), -1)
    bad = np.zeros((T, N), dtype=bool)
    rows = np.arange(W)[:, None]
    Cm = np.where(np.isfinite(C), C, -np.inf)
    for t in range(W, T):
        win = Cm[t - W + 1:t + 1]
        ih = win.argmax(axis=0)
        after = rows >= ih[None, :]
        lw = np.where(after & np.isfinite(win), win, np.inf)
        il = lw.argmin(axis=0)
        cidx = np.arange(N)
        hi_[t] = win[ih, cidx]
        lo_[t] = lw[il, cidx]
        since_hi[t] = W - 1 - ih
        since_lo[t] = W - 1 - il
        strict = rows > ih[None, :]
        b = np.zeros(N, dtype=bool)
        if p["shock_filter"]:
            b |= (shock[t - W + 1:t + 1] & strict).any(axis=0)
        if p["no_break_200"]:
            b |= (below200[t - W + 1:t + 1] & after).any(axis=0)
        bad[t] = b
    with np.errstate(divide="ignore", invalid="ignore"):
        depth = (hi_ - lo_) / atr if p["depth_unit"] == "atr" else 1 - lo_ / hi_
    in_zone = (depth >= p["depth_min"]) & (depth <= p["depth_max"])
    pulled = (since_hi >= p["min_days_from_high"]) & (since_lo < since_hi) & in_zone & ~bad
    too_deep = (since_hi >= p["min_days_from_high"]) & (depth > p["depth_max"])

    # stage 3: triggers (events on day t)
    def cross_up(a, b):
        ok = np.isfinite(a) & np.isfinite(b)
        return ok & (a > b) & (lag(np.where(ok, a <= b, False).astype(float), 1) == 1)
    trig = p["trigger"]
    if trig == "ema_10_20":
        fire = cross_up(e10, e20)
    elif trig == "ema_10_50":
        fire = cross_up(e10, e50)
    elif trig == "reclaim_ema10":
        below = np.isfinite(e10) & (C < e10)
        run = np.zeros((T, N))
        for t in range(1, T):
            run[t] = (run[t - 1] + 1) * below[t]
        fire = np.isfinite(e10) & (C > e10) & (lag(run, 1) >= p["n_below"])
    elif trig == "breakout":
        k = int(p["breakout_days"])
        prior = lag(px.rolling(k, min_periods=k).max().to_numpy(), 1)
        fire = np.isfinite(prior) & (C > prior)
    elif trig == "none":
        fire = np.ones((T, N), dtype=bool)
    else:
        raise ValueError(f"unknown trigger {trig!r}")
    fire = np.nan_to_num(fire).astype(bool)
    if trig == "none":
        cand = leader.copy()
    else:
        cand = leader & pulled & fire & (since_lo >= 1) & (since_lo <= p["max_days_from_low"])
    out = {"C": C, "atr": atr, "e10": e10, "e20": e20, "sma200": sma200, "score": score,
           "rank": rank, "leader": leader, "pulled": pulled, "too_deep": too_deep,
           "bad": bad, "depth": depth, "hi": hi_, "lo": lo_, "since_lo": since_lo,
           "cand": cand, "fire": fire, "elig": elig}
    if len(_CACHE) > 6:
        _CACHE.clear()
    _CACHE[ck] = (universe, out)
    return out


def _regime_ok(prices: pd.DataFrame, p: dict, S: dict) -> np.ndarray:
    T = len(prices)
    if p["regime"] == "none":
        return np.ones(T, dtype=bool)
    if p["regime"] == "breadth":
        C, ok = S["C"], S["elig"]
        e50 = pd.DataFrame(C).rolling(50, min_periods=50).mean().to_numpy()
        above = np.where(ok & np.isfinite(e50), C > e50, np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            share = np.nanmean(np.where(ok, above, np.nan), axis=1)
        return np.nan_to_num(share, nan=1.0) >= p["breadth_min"]
    if p["market"] not in prices:
        log.warning("regime filter needs %s in prices; ignored", p["market"])
        return np.ones(T, dtype=bool)
    m = prices[p["market"]]
    if p["regime"] == "sma200":
        ok = m > m.rolling(200, min_periods=200).mean()
    elif p["regime"] == "sma50":
        ok = m > m.rolling(50, min_periods=50).mean()
    elif p["regime"] == "ema_10_20":
        ok = m.ewm(span=10, adjust=False).mean() > m.ewm(span=20, adjust=False).mean()
    else:
        raise ValueError(f"unknown regime {p['regime']!r}")
    return ok.to_numpy(dtype=bool)


# ------------------------------------------------------------------------- simulation
def simulate(prices: pd.DataFrame, params: dict, universe: Universe | None = None) -> dict:
    p = _p(params)
    if universe is not None:
        cols = [c for c in universe.eligible.columns if c in prices.columns]
    else:
        cols = [u for u in p["universe"] if u in prices.columns]
    cols = [c for c in cols if c != p["idle_asset"]]
    idx = prices.index
    T, N = len(idx), len(cols)
    if N == 0 or T < 300:
        return {"W": np.zeros((T, N)), "cols": cols, "trades": [], "S": None, "open": {}}
    with np.errstate(divide="ignore", invalid="ignore"):   # NaN before listing / warm-up
        S = _setup(prices, cols, p, universe)
    C, atr, e10, e20 = S["C"], S["atr"], S["e10"], S["e20"]
    reg = _regime_ok(prices, p, S)
    slots = int(p["slots"])
    W = np.zeros((T, N))
    open_: dict[int, dict] = {}
    trades = []
    cand_rows = [np.nonzero(S["cand"][t])[0] for t in range(T)]
    trail = p["trail"]
    for t in range(T):
        # exits decided at the close of t
        for j in list(open_):
            tr = open_[j]
            c = C[t, j]
            held = t - tr["entry"]
            reason = None
            if not np.isfinite(c):
                tr["nan"] += 1
                if tr["nan"] > 5:
                    reason = "no data"
            else:
                tr["nan"] = 0
                tr["maxc"] = max(tr["maxc"], c)
                if not tr["working"] and tr["maxc"] >= tr["px"] + p["work_atr"] * tr["atr"]:
                    tr["working"] = True
                    if p["breakeven"]:
                        tr["stop_px"] = max(tr["stop_px"], tr["px"])
                if c < tr["stop_px"]:
                    reason = "stop"
                elif not tr["working"]:
                    if held >= p["fail_days"] and c <= tr["px"] + p["fail_atr"] * tr["atr"]:
                        reason = "failed"
                elif trail == "ema10" and c < e10[t, j]:
                    reason = "trail"
                elif trail == "ema20" and c < e20[t, j]:
                    reason = "trail"
                elif trail == "cross" and e10[t, j] < e20[t, j]:
                    reason = "trail"
                elif trail == "chandelier" and c < tr["maxc"] - p["chand_atr"] * atr[t, j]:
                    reason = "trail"
                if reason is None and held >= p["max_hold"]:
                    reason = "time"
                if reason is None and p["regime_exit"] == "close" and not reg[t]:
                    reason = "regime"
            if reason:
                tr.update(exit=t, reason=reason)
                trades.append(tr)
                del open_[j]
                continue
            W[t, j] = tr["w"]
        # entries at the close of t
        free = slots - len(open_)
        if free <= 0 or not reg[t]:
            continue
        cj = [j for j in cand_rows[t] if j not in open_]
        if not cj:
            continue
        if p["rank_by"] == "tightness":
            cj.sort(key=lambda j: S["depth"][t, j])
        else:
            cj.sort(key=lambda j: -S["rank"][t, j])
        for j in cj[:min(free, int(p["max_new_per_day"]))]:
            c, a = C[t, j], atr[t, j]
            lo = S["lo"][t, j]
            if p["trigger"] == "none" or not np.isfinite(lo):
                lo = c - p["stop_atr"] * a
            st = {"low": lo, "atr": c - p["stop_atr"] * a,
                  "tighter": max(lo, c - p["stop_atr"] * a)}[p["stop"]]
            w = 1.0 / slots
            if p["sizing"] == "inv_vol":
                ref = np.nanmedian((atr[t] / C[t])[S["elig"][t]]) if S["elig"][t].any() else a / c
                w = w * float(np.clip(ref / (a / c), 0.5, 1.5))
            open_[j] = {"j": j, "entry": t, "px": c, "atr": a, "stop_px": st, "init_stop": st,
                        "hi": S["hi"][t, j], "lo": S["lo"][t, j], "maxc": c, "working": False,
                        "w": w, "nan": 0, "exit": None, "reason": None,
                        "score": float(S["rank"][t, j])}
            W[t, j] = w
    # cap the gross of stock positions at 1 (inverse-vol sizing can exceed it)
    g = W.sum(axis=1)
    over = g > 1
    W[over] /= g[over][:, None]
    return {"W": W, "cols": cols, "trades": trades, "S": S, "open": open_, "reg": reg, "p": p}


def _vol_scale(prices: pd.DataFrame, W: pd.DataFrame, p: dict) -> pd.Series:
    """Book-level scale at each close from the book's own realised volatility up to that close."""
    r = prices[W.columns].pct_change(fill_method=None).fillna(0.0)
    port = (W.shift(1).fillna(0.0) * r).sum(axis=1)
    vol = port.rolling(int(p["vol_window"]), min_periods=20).std() * np.sqrt(252)
    gross = W.abs().sum(axis=1).rolling(int(p["vol_window"]), min_periods=20).mean()
    # volatility per unit of gross, so a half-empty book is not scaled up for being quiet
    unit = (vol / gross.replace(0, np.nan)).bfill()
    return (float(p["vol_target"]) / unit).clip(upper=float(p["max_leverage"])).fillna(1.0)


def _trade_rows(trades, cols, idx, C, lag: int = 0) -> list[dict]:
    """Round trips at their fill dates (signal date + ``lag``); not yet filled ones are left out.
    Returns, R and ATR multiples are measured from the fill close."""
    n = len(idx)
    out = []
    for tr in trades:
        j = tr["j"]
        e = tr["entry"] + lag
        if e >= n or not np.isfinite(C[e, j]):
            continue
        x_sig = tr["exit"]
        closed = x_sig is not None and x_sig + lag < n
        x = x_sig + lag if closed else n - 1
        last = C[:x + 1, j][np.isfinite(C[:x + 1, j])]
        px_x, px_e = float(last[-1]), float(C[e, j])
        risk = px_e - tr["init_stop"]
        out.append({
            "ticker": cols[j], "entry": idx[e].strftime("%Y-%m-%d"),
            "exit": idx[x].strftime("%Y-%m-%d") if closed else None,
            "ret": px_x / px_e - 1, "days": int(x - e),
            "reason": tr["reason"] if closed else "open",
            "r_mult": (px_x - px_e) / risk if risk > 0 else None,
            "atr_mult": (px_x - px_e) / tr["atr"] if tr["atr"] > 0 else None,
            "from_low_atr": (px_e - tr["lo"]) / tr["atr"]
            if np.isfinite(tr["lo"]) and tr["atr"] > 0 else None,
            "to_high": px_e / tr["hi"] - 1 if np.isfinite(tr["hi"]) else None,
            "weight": float(tr["w"])})
    return out


def trade_stats(rows: list[dict]) -> dict:
    if not rows:
        return {"trades": 0, "closed": 0, "open": 0, "win_rate": None, "avg_win": None,
                "avg_loss": None, "avg_days": None}
    ret = np.array([r["ret"] for r in rows])
    days = np.array([r["days"] for r in rows])
    win = ret > 0
    closed = sum(1 for r in rows if r["exit"])
    return {"trades": len(rows), "closed": closed, "open": len(rows) - closed,
            "win_rate": float(win.mean()), "avg_win": float(ret[win].mean()) if win.any() else None,
            "avg_loss": float(ret[~win].mean()) if (~win).any() else None,
            "avg_days": float(days.mean()), "median_days": float(np.median(days)),
            "max_days": int(days.max()),
            "avg_days_win": float(days[win].mean()) if win.any() else None,
            "avg_days_loss": float(days[~win].mean()) if (~win).any() else None}


def run(prices: pd.DataFrame, params: dict, universe: Universe | None = None,
        detail: bool = False) -> StrategyOutput:
    p = _p(params)
    sim = simulate(prices, p, universe)
    cols, idx = sim["cols"], prices.index
    lag = int(p["lag"])
    Wdf = pd.DataFrame(sim["W"], index=idx, columns=cols).shift(lag).fillna(0.0)
    if p["vol_target"]:
        Wdf = Wdf.mul(_vol_scale(prices, Wdf, p), axis=0)
    weights = Wdf.reindex(columns=prices.columns).fillna(0.0)
    idle = p["idle_asset"]
    if idle and idle in prices.columns:
        weights[idle] = weights[idle] + (1 - Wdf.sum(axis=1)).clip(lower=0) \
            * prices[idle].notna().astype(float)
    if sim["S"] is None:
        return StrategyOutput(weights=weights, extras={
            "kind": "pullback", "n_trades": 0, "assets": [], "trades": [],
            "stats": trade_stats([])})
    C = sim["S"]["C"]
    all_tr = sim["trades"] + list(sim["open"].values())
    all_tr.sort(key=lambda x: x["entry"])
    rows = _trade_rows(all_tr, cols, idx, C, lag)
    extras = {"kind": "pullback", "n_trades": len(rows), "trades": rows[-15:][::-1],
              "stats": trade_stats(rows), "assets": _state(sim, idx),
              "zone": {"unit": p["depth_unit"], "min": p["depth_min"], "max": p["depth_max"]},
              "regime_on": bool(sim["reg"][-1])}
    if detail:
        extras["all_trades"] = rows
    return StrategyOutput(weights=weights, extras=extras)


def _state(sim: dict, idx) -> list[dict]:
    """Current stage per stock for the Signals tab (leaders, setups and holdings only when the
    universe is large)."""
    S, cols = sim["S"], sim["cols"]
    t = len(idx) - 1
    held = {tr["j"]: tr for tr in sim["open"].values()}
    out = []
    for j, a in enumerate(cols):
        if not np.isfinite(S["C"][t, j]):
            continue
        if j in held:
            status = "in"
        elif not S["leader"][t, j]:
            status = "no_trend"
        elif S["cand"][t, j]:
            status = "triggered"
        elif S["pulled"][t, j]:
            status = "armed"
        elif S["bad"][t, j] or S["too_deep"][t, j]:
            status = "broken"
        else:
            status = "extended"
        if len(cols) > 80 and status == "no_trend":
            continue
        tr = held.get(j)
        e10 = S["e10"][t, j]
        out.append({
            "ticker": a, "status": status,
            "rank": float(S["rank"][t, j]) if np.isfinite(S["rank"][t, j]) else None,
            "depth": float(S["depth"][t, j]) if np.isfinite(S["depth"][t, j]) else None,
            "last": float(S["C"][t, j]), "high": float(S["hi"][t, j]),
            "stop": float(tr["stop_px"]) if tr else float(S["lo"][t, j]),
            "ema_gap": float(S["C"][t, j] / e10 - 1) if np.isfinite(e10) and e10 else None,
            "entry_date": idx[tr["entry"]].strftime("%Y-%m-%d") if tr else None,
            "working": bool(tr["working"]) if tr else None})
    order = {"in": 0, "triggered": 1, "armed": 2, "extended": 3, "broken": 4, "no_trend": 5}
    out.sort(key=lambda r: (order[r["status"]], -(r["rank"] or 0)))
    return out


# ------------------------------------------------------------------ local-store research
def research_data(params: dict, source: str = "local", start: str = "2000-01-01",
                  store=None) -> tuple[pd.DataFrame, Universe | None, dict]:
    """Prices and the point-in-time universe for a research run (``scripts/run_validation.py``).

    ``local``: every ticker that was ever an S&P 500 member and has prices in the store, plus the
    market ETF. Eligible on day t = member on t, raw close >= ``min_price`` and 50-day median
    dollar volume >= ``min_dollar_volume`` (information up to t). Other sources: the configured
    list, every ticker eligible.
    """
    from .. import store as st
    from ..data import load_prices

    p = _p(params)
    extra = [t for t in (p["market"], p["idle_asset"]) if t]
    if source != "local":
        px = load_prices(tickers(p) + extra, start, source=source).ffill(limit=5)
        return px, None, {"universe": "configured ticker list", "n_tickers": int(px.shape[1])}
    mem = st.read_membership(store)
    have = set(st.list_daily(store))
    members = sorted(set(mem["ticker"]) & have)
    panel = st.read_daily(sorted(set(members) | set(extra)), start=start,
                          fields=("close", "close_raw", "volume"), store=store)
    close = panel["close"].sort_index()
    close = close.loc[:, close.notna().any()]
    px = close.ffill(limit=5)
    cols = [c for c in px.columns if c in members]
    idx = px.index
    mask = np.zeros((len(idx), len(cols)), dtype=bool)
    pos = {c: i for i, c in enumerate(cols)}
    for r in mem.itertuples():
        if r.ticker in pos:
            lo = idx.searchsorted(r.start)
            hi = idx.searchsorted(r.end) if pd.notna(r.end) else len(idx)
            mask[lo:hi, pos[r.ticker]] = True
    raw = panel["close_raw"].reindex(index=idx, columns=cols)
    vol = panel["volume"].reindex(index=idx, columns=cols)
    dv = st.dollar_volume(panel["close"].reindex(index=idx, columns=cols), raw, vol) \
        .rolling(50, min_periods=20).median()
    liquid = (raw.ffill(limit=5) >= float(params.get("min_price", 5))) & \
        (dv >= float(params.get("min_dollar_volume", 1e7)))
    elig = pd.DataFrame(mask, index=idx, columns=cols) & liquid
    cover = []
    for y in range(idx[0].year, idx[-1].year + 1):
        d = idx[idx.year == y]
        if not len(d):
            continue
        on = st.members_on(d[len(d) // 2], mem)
        cover.append({"year": y, "members": len(on),
                      "with_price": sum(1 for t in on if t in pos)})
    info = {"universe": "point-in-time S&P 500 members with prices in the store, liquidity "
                        "floor (raw close, 50-day median dollar volume)",
            "n_tickers": len(cols), "n_member_tickers_ever": int(mem["ticker"].nunique()),
            "coverage_by_year": cover}
    uni = Universe(eligible=elig, volume=vol, description=info["universe"])
    return px, uni, info


def validation_report(out: StrategyOutput, bt, cost_bps: float) -> dict:
    """Trade statistics of one run for the validation snapshot (``all_trades`` needs detail)."""
    rows = (out.extras or {}).get("all_trades") or []
    rep = {"trades": trade_stats(rows)}
    if rows:
        df = pd.DataFrame(rows)
        q = df["days"].quantile([0.1, 0.25, 0.5, 0.75, 0.9, 0.99]).to_dict()
        rep["holding_days_quantiles"] = {str(k): float(v) for k, v in q.items()}
        rep["exit_reasons"] = df["reason"].value_counts().to_dict()
        rep["avg_r_multiple"] = float(df["r_mult"].dropna().mean())
        years = max(1e-9, len(bt.returns) / 252)
        rep["trades_per_year"] = float(len(df) / years)
    return rep
