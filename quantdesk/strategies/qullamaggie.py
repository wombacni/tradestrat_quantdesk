"""Qullamaggie swing setups on daily bars: breakout, episodic pivot, parabolic short.

A daily-bar approximation of Kristjan Kullamägi's three setups ("My 3 timeless setups that
have made me tens of millions", qullamaggie.com, 2021, and his FAQ). He enters on the
opening-range high of the entry day with a stop at the low of the day; we only have daily
bars, so entries are buy-stops (sell-stops for the short) placed after the close and every
fill is simulated bar by bar. The module therefore runs its own event-driven simulator and
returns daily net returns in ``StrategyOutput.returns`` (like the opening family); the
``weights`` it returns are the end-of-day position weights, for display only, not orders for
the engine.

Modes (``mode``): ``breakout``, ``ep`` (episodic pivot), ``both`` and ``parabolic_short``.

**Universe (our parameters, he gives none).** Common stocks with a raw close of at least
``min_price``, a ``dv_window``-day average dollar volume of at least ``min_dollar_volume`` and
``min_history`` valid bars, all measured up to the close of day t. ADR% =
100 * (mean(high/low, 20) - 1). Data guards (``guards``): bars with an invalid range or zero
volume are dropped; a ticker is locked for ``guard_days`` after an unconfirmed jump (|move| >
50% on volume below 2x its average, the shape of a missed split adjustment) or after a
spike-and-reverse print (known the day after the spike).

**Breakout.** Leader: in the top ``top_pct`` of the universe by the return over any of
``mom_windows`` (1, 3, 6 months), ranked every day. ADR% >= ``adr_min``. Consolidation: the
highest high of the last ``base_max`` days (the pivot) was set at least ``base_min`` days ago
(so the price has stayed below it since); the lowest low since the pivot is at most
``base_depth_adr`` ADRs below it and lies in the older half of the base (higher lows); the
close is within ``near_adr`` ADR of the pivot and above a rising ``ma``-day average; the pivot
is at least ``prior_move`` above the lowest low of the last ``prior_window`` days. Order:
buy-stop at the pivot for the next day.

**Episodic pivot.** Gap up of at least ``ep_gap`` (open over prior close) on volume at least
``ep_vol_mult`` x the prior ``ep_vol_window``-day average; optionally no rally of more than
``ep_flat_max`` over the prior ``ep_flat_window`` days. Entry proxy ``ep_entry``: ``close``
(buy the gap day's close, stop at its low: all known shortly before the close), ``next_high``
(buy-stop the next day above the gap day's high) or ``next_open``.

**Fills.** Buy-stop fills at max(open, trigger) if the high reaches it; no fill otherwise.
If the open gaps so far above the trigger that the stop would be wider than
``max_stop_adr`` ADR, the order is cancelled at the open. Stop on the entry day
(``entry_stop``): the true stop is the low of the day *so far* at the moment of the fill,
which daily bars do not show. ``prior_low`` (default) uses the prior day's low, ``adr`` one
ADR below the fill, ``oracle`` the entry day's own low and no entry-day stop check (look-ahead,
an upper bound for sensitivity only). Unless ``oracle``, a bar that touches both the trigger
and the stop counts as stopped. From the next day the stop is the entry day's low (if
higher). Stops fill at the stop or at the open when it gaps through. Trades whose stop is
wider than ``max_stop_adr`` ADR at the order are skipped; a stop closer than
``min_stop_adr`` ADR to the fill is widened to that distance (our parameter).

**Exits.** ``partial``: sell ``partial_frac`` at the close (market-on-close) ``partial_days``
days after the entry and move the stop to break-even (a stop above the close then exits at
the next open). Trail the rest: the first close below the ``trail_ma``-day average exits at the
next open. No time exit.

**Parabolic short.** Up at least ``ps_move_small`` (``ps_move_large`` when the average dollar
volume is at least ``ps_large_dv``, our size proxy) from the lowest low of the last
``ps_window`` days, with ``ps_up_days`` or more up closes in a row. Entry ``ps_entry``:
``red_close`` (short the close of the first down day, stop at its high) or ``low_break``
(sell-stop below the last up day's low). Cover with a limit at the prior close's
``ps_target``-day average, or at the stop. Borrow cost ``borrow_bps_year`` on the short
notional, daily; availability of borrow is not modelled.

**Portfolio.** Fixed fractional risk ``risk_pct`` of equity per trade (to the stop at the
fill), a position cap ``pos_cap``, gross cap ``max_gross``, at most ``max_positions``. Orders
of one day are filled in priority order (breakouts: momentum percentile; EPs: volume ratio,
before breakouts in ``both``) until capacity runs out. Idle cash earns nothing.

**Costs** (``costs``, all x ``cost_mult``): half the spread on every fill, modelled as
max(half a tick of $0.01 on the raw price, ``hs_10m_bps`` x (dollar volume / $10M)^-0.5)
clipped to [``hs_min_bps``, ``hs_max_bps``]; stop orders slip ``slip_stop_adr`` x ADR, market
and close orders ``slip_market_bps``; commission ``comm_share`` per share (min ``comm_min``,
at most ``comm_max_pct`` of value) on an account of ``capital`` dollars (IBKR fixed pricing).
"""

from __future__ import annotations

import json
import logging
import warnings
import weakref
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .base import StrategyOutput

log = logging.getLogger(__name__)

PANEL = True     # the pipeline passes daily OHLCV (data.load_panel) instead of closes

SUMMARY = {
    "breakout": ("Buy the strongest stocks of the last 1-6 months when they break out of a "
                 "tight consolidation, with the stop at the low of the entry day. Sell part "
                 "after a few days, move the stop to break-even and trail the rest with the "
                 "10-day average. Daily-bar version of Kullamägi's breakout setup."),
    "ep": ("Buy a stock that gaps up 10% or more on several times its usual volume (an "
           "'episodic pivot'), stop at the low of the gap day, trail with the 10-day "
           "average. Daily-bar version of Kullamägi's EP setup."),
    "both": "Breakouts and episodic pivots in one book (Kullamägi's long setups).",
    "parabolic_short": ("Short a stock after a parabolic run of several up days on the first "
                        "down day, stop at that day's high, cover into the 10-day average. "
                        "Borrow availability is not modelled."),
}

REFERENCES = [
    {"authors": "Kullamägi", "year": 2021, "venue": "qullamaggie.com",
     "title": "My 3 timeless setups that have made me tens of millions",
     "url": "https://qullamaggie.com/my-3-timeless-setups-that-have-made-me-tens-of-millions/",
     "takeaway": "Source of the rules: top 1-2% by 1/3/6-month return, prior move 30-100%+, "
                 "2 weeks-2 months consolidation, opening-range-high entry, stop at the low "
                 "of the day no wider than the ADR, sell 1/3-1/2 after 3-5 days, trail on "
                 "the 10/20-day; EP gap 10%+; parabolic +50-100% (large) / +300-1000% "
                 "(small caps), 3-5+ up days, cover at the 10/20-day."},
    {"authors": "Kullamägi", "year": 2021, "venue": "qullamaggie.com", "title": "FAQ",
     "url": "https://qullamaggie.com/faq/",
     "takeaway": "Risk per trade 'most of the time 0.3-0.5%, rarely more than 1%'; positions "
                 "'generally 5%-25% with most being around 10-15%'; ADR = average daily range "
                 "in % over 20 sessions. No price, liquidity or ADR floor and no market "
                 "filter are stated (checked 13 Dec 2026)."},
    {"authors": "Jegadeesh & Titman", "year": 1993, "venue": "Journal of Finance",
     "title": "Returns to Buying Winners and Selling Losers",
     "url": "https://doi.org/10.1111/j.1540-6261.1993.tb04702.x",
     "takeaway": "3-12 month winners keep winning for months: the basis of the leader scan."},
    {"authors": "George & Hwang", "year": 2004, "venue": "Journal of Finance",
     "title": "The 52-Week High and Momentum Investing",
     "url": "https://doi.org/10.1111/j.1540-6261.2004.00695.x",
     "takeaway": "Stocks near their highs keep outperforming: buying the break of a "
                 "consolidation high is a version of this."},
    {"authors": "Han, Yang & Zhou", "year": 2013,
     "venue": "Journal of Financial and Quantitative Analysis",
     "title": "A New Anomaly: The Cross-Sectional Profitability of Technical Analysis",
     "url": "https://doi.org/10.1017/S0022109013000586",
     "takeaway": "Moving-average timing pays mainly in volatile, small, information-uncertain "
                 "stocks: the reason this family trades them, not large caps."},
    {"authors": "Bernard & Thomas", "year": 1989, "venue": "Journal of Accounting Research",
     "title": "Post-Earnings-Announcement Drift: Delayed Price Response or Risk Premium?",
     "url": "https://doi.org/10.2307/2491062",
     "takeaway": "Prices drift after earnings surprises: the economic story behind the EP."},
    {"authors": "Gervais, Kaniel & Mingelgrin", "year": 2001, "venue": "Journal of Finance",
     "title": "The High-Volume Return Premium",
     "url": "https://doi.org/10.1111/0022-1082.00349",
     "takeaway": "Stocks with unusually high volume tend to rise afterwards: why the EP "
                 "requires heavy volume."},
    {"authors": "Bali, Cakici & Whitelaw", "year": 2011, "venue": "Journal of Financial Economics",
     "title": "Maxing Out: Stocks as Lotteries and the Cross-Section of Expected Returns",
     "url": "https://doi.org/10.1016/j.jfineco.2010.08.014",
     "takeaway": "Stocks with extreme recent up days underperform: the case for the parabolic "
                 "short."},
    {"authors": "D'Avolio", "year": 2002, "venue": "Journal of Financial Economics",
     "title": "The Market for Borrowing Stock",
     "url": "https://doi.org/10.1016/S0304-405X(02)00206-4",
     "takeaway": "Borrow is expensive or unavailable exactly for small, volatile, heavily "
                 "traded 'special' stocks: the parabolic short's binding constraint."},
    {"authors": "Shumway", "year": 1997, "venue": "Journal of Finance",
     "title": "The Delisting Bias in CRSP Data",
     "url": "https://doi.org/10.1111/j.1540-6261.1997.tb03818.x",
     "takeaway": "Delisted stocks' final returns are large and negative and often missing: "
                 "a store without delisted stocks flatters long small-cap strategies."},
    {"authors": "Corwin & Schultz", "year": 2012, "venue": "Journal of Finance",
     "title": "A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices",
     "url": "https://doi.org/10.1111/j.1540-6261.2012.01729.x",
     "takeaway": "Spreads fall steeply with liquidity; used as a sanity check on our "
                 "spread model."},
    {"authors": "Bailey & López de Prado", "year": 2014, "venue": "Journal of Portfolio Management",
     "title": "The Deflated Sharpe Ratio",
     "url": "https://doi.org/10.3905/jpm.2014.40.5.094",
     "takeaway": "Every variant tried is counted when judging the best one."},
]

KNOWN_BIASES = [
    "Survivorship, at its worst here: the store has no delisted stocks (of the tickers alive in "
    "any year, essentially none stop trading later). Small, volatile momentum stocks that "
    "collapsed and were delisted are missing from the long side's losers, so a positive long "
    "result is not trustworthy evidence on this data; a negative or zero result is informative.",
    "Parabolic short: stocks that collapsed and were delisted (profitable shorts) and stocks "
    "bought out at a premium (losing shorts) are both missing; the direction of the bias is "
    "unknown. Borrow availability is not modelled: hard-to-borrow names may not have been "
    "shortable at all.",
    "Daily bars only: the opening-range-high entry and the low-of-day stop are approximated "
    "(buy-stop above the prior high, prior day's low as the entry-day stop, a bar touching both "
    "counts as stopped). Intraday order of high and low is unknown.",
    "Yahoo adjusted OHLC. Dollar volume (filters, spread model) uses the close without dividend "
    "adjustment x split-adjusted volume; a source without a raw close falls back to adjusted close "
    "x volume, which later dividends shrink. Bad prints and missed split adjustments in small "
    "caps are only partly caught by the guards.",
    "Spread and slippage are a stated model, not measured quotes; no market impact beyond it, "
    "no partial fills; orders of one day are filled in priority order, not time order.",
]

DEFAULTS: dict = {
    "mode": "breakout",
    "universe": [], "universe_label": "US stocks",
    # universe (ours)
    "min_price": 5.0, "min_dollar_volume": 5e6, "dv_window": 50, "adr_len": 20,
    "adr_min": 5.0, "min_history": 130, "guards": True, "guard_days": 60,
    # leaders
    "mom_windows": [21, 63, 126], "top_pct": 0.02,
    # breakout
    "base_min": 10, "base_max": 40, "base_depth_adr": 3.0, "near_adr": 1.0,
    "higher_lows": True, "ma": 20, "ma_rising_days": 5, "prior_move": 0.30,
    "prior_window": 63, "contraction": None,
    # episodic pivot
    "ep_gap": 0.10, "ep_vol_mult": 3.0, "ep_vol_window": 50, "ep_flat_window": 126,
    "ep_flat_max": None, "ep_entry": "close", "ep_adr_min": None,
    # parabolic short
    "ps_window": 20, "ps_move_small": 3.0, "ps_move_large": 0.5, "ps_large_dv": 2.5e8,
    "ps_up_days": 3, "ps_entry": "red_close", "ps_target": 10,
    # entry and stop
    "entry_stop": "prior_low", "max_stop_adr": 1.0, "min_stop_adr": 0.25,
    # exits
    "partial": True, "partial_days": 3, "partial_frac": 1 / 3, "breakeven": True,
    "trail_ma": 10, "max_stale": 5,
    # portfolio
    "risk_pct": 0.005, "pos_cap": 0.20, "max_gross": 1.0, "max_positions": 10,
    "min_pos": 0.01,
    # market filter (secondary sources, not his rule)
    "market_filter": "none", "market": "QQQ",
    # costs
    "cost_mult": 1.0, "capital": 100_000,
    "costs": {"hs_10m_bps": 10.0, "hs_min_bps": 1.0, "hs_max_bps": 50.0, "tick": 0.01,
              "slip_stop_adr": 0.03, "slip_market_bps": 2.0, "comm_share": 0.005,
              "comm_min": 1.0, "comm_max_pct": 0.01, "borrow_bps_year": 3000.0},
    # dashboard
    "snapshot": None,
}


def _p(params: dict | None) -> dict:
    p = {**DEFAULTS, **(params or {})}
    p["costs"] = {**DEFAULTS["costs"], **((params or {}).get("costs") or {})}
    if isinstance(p["mom_windows"], int):
        p["mom_windows"] = [p["mom_windows"]]
    return p


# --------------------------------------------------------------------------- interface
def tickers(params: dict) -> list[str]:
    p = _p(params)
    out = list(p["universe"])
    if p["market_filter"] != "none" and p["market"] not in out:
        out.append(p["market"])
    return out


def rules(params: dict) -> list[dict]:
    p = _p(params)
    c = p["costs"]
    uni = {"step": "Universe", "label": p.get("universe_label") or "US stocks",
           "value": f"raw close ≥ ${p['min_price']:g} · {p['dv_window']}-day $ volume ≥ "
                    f"${p['min_dollar_volume'] / 1e6:g}M"}
    stop_rule = {"prior_low": "prior day's low on the entry day, then the entry day's low",
                 "adr": "1 ADR below the fill on the entry day, then the entry day's low",
                 "oracle": "entry day's low (look-ahead, sensitivity only)"}[p["entry_stop"]]
    size = {"step": "Size", "label": f"risk {p['risk_pct']:.2%} of equity to the stop",
            "value": f"≤ {p['pos_cap']:.0%} per position · ≤ {p['max_positions']} positions · "
                     f"gross ≤ {p['max_gross']:.0%}"}
    cost = {"step": "Costs", "label": "half spread by price and liquidity, slippage, "
                                      "commission",
            "value": f"stop slip {c['slip_stop_adr']:.0%} ADR · ${c['comm_share']}/share"}
    if p["mode"] == "parabolic_short":
        return [uni,
                {"step": "Setup", "label": f"+{p['ps_move_small']:.0%} (large: "
                                           f"+{p['ps_move_large']:.0%}) from the "
                                           f"{p['ps_window']}-day low",
                 "value": f"≥ {p['ps_up_days']} up days in a row"},
                {"step": "Entry", "label": {"red_close": "short the close of the first down "
                                                         "day",
                                            "low_break": "sell-stop below the last up day's "
                                                         "low"}[p["ps_entry"]],
                 "value": f"stop at that day's high · ≤ {p['max_stop_adr']:g} ADR"},
                {"step": "Exit", "label": f"cover at the {p['ps_target']}-day average",
                 "value": f"borrow {c['borrow_bps_year'] / 100:g}% a year"},
                size, cost]
    out = [uni]
    if p["mode"] in ("breakout", "both"):
        wins = "/".join(f"{w // 21}" for w in p["mom_windows"])
        out += [{"step": "Leaders", "label": f"top {p['top_pct']:.0%} by {wins}-month return",
                 "value": f"ADR ≥ {p['adr_min']:g}% · prior move ≥ {p['prior_move']:.0%}"},
                {"step": "Base", "label": f"{p['base_min']}-{p['base_max']} days below the "
                                          f"high, depth ≤ {p['base_depth_adr']:g} ADR",
                 "value": f"higher lows · above rising {p['ma']}-day average"},
                {"step": "Breakout", "label": "buy-stop above the consolidation high",
                 "value": f"fill at max(open, trigger) · stop ≤ {p['max_stop_adr']:g} ADR"}]
    if p["mode"] in ("ep", "both"):
        ent = {"close": "buy the gap day's close", "next_high": "buy-stop above the gap "
                                                                "day's high",
               "next_open": "buy the next open"}[p["ep_entry"]]
        out.append({"step": "Episodic pivot",
                    "label": f"gap ≥ {p['ep_gap']:.0%} on ≥ {p['ep_vol_mult']:g}x volume",
                    "value": ent})
    out += [{"step": "Stop", "label": stop_rule, "value": "gap through fills at the open"},
            {"step": "Exit", "label": (f"sell {p['partial_frac']:.0%} after "
                                       f"{p['partial_days']} days, stop to break-even"
                                       if p["partial"] else "no partial sale"),
             "value": f"rest: first close below the {p['trail_ma']}-day average, next open"},
            size, cost]
    if p["market_filter"] != "none":
        out.append({"step": "Market", "label": f"new entries only when {p['market']} 10-day "
                                               "average is above the 20-day, both rising",
                    "value": "secondary sources, not his rule"})
    return out


# ------------------------------------------------------------------------------ panel
@dataclass(eq=False)          # identity, not content: panels are keys of the feature cache
class Panel:
    """Daily OHLCV as aligned (T, N) float arrays plus the market closes."""
    index: pd.DatetimeIndex
    cols: list[str]
    O: np.ndarray  # noqa: E741
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    R: np.ndarray                       # raw (unadjusted) close
    market: dict = field(default_factory=dict)   # ticker -> close array (T,)
    info: dict = field(default_factory=dict)

    @classmethod
    def from_frames(cls, frames: dict, tradable: list[str] | None = None,
                    market: tuple = ("SPY", "QQQ")) -> Panel:
        close = frames["close"].sort_index()
        idx = close.index
        cols = [c for c in (tradable if tradable is not None else close.columns)
                if c in close.columns]

        def arr(f):
            df = frames.get(f)
            if df is None:
                return np.full((len(idx), len(cols)), np.nan, dtype=np.float32)
            return df.reindex(index=idx, columns=cols).to_numpy(dtype=np.float32)
        R = arr("close_raw")
        C = arr("close")
        R = np.where(np.isfinite(R), R, C)
        mk = {m: close[m].to_numpy(dtype=float) for m in market if m in close.columns}
        return cls(idx, cols, arr("open"), arr("high"), arr("low"), C, arr("volume"), R, mk)


def _roll(a: np.ndarray, n: int, fn: str) -> np.ndarray:
    return getattr(pd.DataFrame(a).rolling(n, min_periods=n), fn)().to_numpy(dtype=np.float32)


def _dollar_volume(C: np.ndarray, R: np.ndarray, V: np.ndarray, block: int = 500) -> np.ndarray:
    """Dollars traded per day as they were at the time (``store.dollar_volume``: the close without
    dividend adjustment x split-adjusted volume), in blocks of columns to save memory. Without a
    raw close (``R`` equals ``C``) this is ``C * V``."""
    from .. import store

    out = np.empty(C.shape, dtype=np.float32)
    for a in range(0, C.shape[1], block):
        s = slice(a, a + block)
        out[:, s] = store.dollar_volume(pd.DataFrame(C[:, s]), pd.DataFrame(R[:, s]),
                                        pd.DataFrame(V[:, s])).to_numpy(dtype=np.float32)
    return out


def _shift(a: np.ndarray, k: int) -> np.ndarray:
    if k <= 0:
        return a
    out = np.full_like(a, np.nan)
    out[k:] = a[:-k]
    return out


# panel -> {key: arrays}. Weak keys compared by identity (Panel has eq=False): the entries of a
# panel vanish with it and can never serve another one. Do not key by id(): Python reuses the id
# of a dead object, and a new panel would receive the features of the old one.
_CACHE: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


_LRU = {"elig": 3, "rank": 3}      # large per-variant arrays: keep only the latest few


def _cache(panel: Panel, key: tuple, fn):
    mine = _CACHE.setdefault(panel, {})
    if key not in mine:
        lim = _LRU.get(key[0])
        if lim:
            old = [x for x in mine if x[0] == key[0]]
            for x in old[:max(0, len(old) - lim + 1)]:
                del mine[x]
        mine[key] = fn()
    return mine[key]


def clear_cache() -> None:
    _CACHE.clear()


# --------------------------------------------------------------------------- features
def base_features(panel: Panel, p: dict) -> dict:
    """Cleaned bars, ADR, dollar volume, guards and base eligibility (point in time)."""
    pkey = ("prep", p["dv_window"], p["adr_len"], p["guard_days"])
    key = ("elig", p["min_price"], p["min_dollar_volume"], p["min_history"], p["guards"],
           *pkey[1:])

    def prep():
        O, H, L, C, V = panel.O, panel.H, panel.L, panel.C, panel.V  # noqa: E741
        with np.errstate(invalid="ignore", divide="ignore"):
            ok = (np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
                  & (L > 0) & (H >= L) & (V > 0)
                  & (O <= H * 1.001) & (O >= L * 0.999) & (C <= H * 1.001) & (C >= L * 0.999))
        n_bad = int((~ok & np.isfinite(C)).sum())
        Oc, Hc, Lc, Cc = (np.where(ok, x, np.nan).astype(np.float32) for x in (O, H, L, C))
        Vc = np.where(ok, V, np.nan).astype(np.float32)
        with np.errstate(invalid="ignore", divide="ignore"):
            adr = (_roll(Hc / Lc, p["adr_len"], "mean") - 1).astype(np.float32)   # fraction
            dv = _roll(_dollar_volume(Cc, panel.R, Vc), p["dv_window"], "mean")
            avgv = _shift(_roll(Vc, 50, "mean"), 1)
            prevc = _shift(Cc, 1)
            # last valid close, to measure moves across dropped bars
            lastc = pd.DataFrame(Cc).ffill(limit=5).to_numpy(dtype=np.float32)
            r1 = Cc / _shift(lastc, 1) - 1
        nobs = np.cumsum(ok, axis=0)
        # guard flags are always computed; ``guards`` decides whether they apply
        with np.errstate(invalid="ignore"):
            big = np.abs(np.log1p(np.nan_to_num(r1))) > np.log(1.5)
            unconf = big & ~(np.nan_to_num(Vc) >= 2 * np.nan_to_num(avgv, nan=np.inf))
            nxt = np.vstack([r1[1:], np.full((1, r1.shape[1]), np.nan)])
            spike = (np.abs(np.nan_to_num(r1)) > 0.25) & (np.sign(r1) != np.sign(nxt)) & \
                (np.abs(np.nan_to_num(nxt)) > 0.7 * np.abs(np.nan_to_num(r1)))
        flag = unconf | np.vstack([np.zeros((1, C.shape[1]), bool), spike[:-1]])
        guard = pd.DataFrame(flag.astype(np.float32)).rolling(
            int(p["guard_days"]), min_periods=1).max().to_numpy() > 0
        return {"O": Oc, "H": Hc, "L": Lc, "C": Cc, "V": Vc, "adr": adr, "dv": dv,
                "avgv": avgv, "prevc": prevc, "guard": guard, "ok": ok, "nobs": nobs,
                "n_bad_bars": n_bad}

    P0 = _cache(panel, pkey, prep)

    def elig():
        with np.errstate(invalid="ignore"):
            el = (np.nan_to_num(panel.R) >= p["min_price"]) & \
                (np.nan_to_num(P0["dv"]) >= p["min_dollar_volume"]) & \
                (P0["nobs"] >= p["min_history"]) & np.isfinite(P0["adr"]) & P0["ok"]
        return {"elig_noguard": el, "elig": el & ~P0["guard"] if p["guards"] else el}
    E = _cache(panel, key, elig)
    return {**P0, **E, "_pid": pkey, "_key": key}


def _sma(panel: Panel, B: dict, n: int) -> np.ndarray:
    return _cache(panel, ("sma", n, B["_pid"]), lambda: _roll(B["C"], n, "mean"))


def momentum_ranks(panel: Panel, B: dict, windows: list[int], elig_key: str = "elig"
                   ) -> np.ndarray:
    """Highest cross-sectional percentile over the windows' returns, among eligible stocks."""
    def build():
        best = np.full(B["C"].shape, np.nan, dtype=np.float32)
        lastc = pd.DataFrame(B["C"]).ffill(limit=5).to_numpy(dtype=np.float32)
        el = B[elig_key]
        for w in windows:
            with np.errstate(invalid="ignore", divide="ignore"):
                r = B["C"] / _shift(lastc, w) - 1
            v = np.where(el & np.isfinite(r), r, np.nan)
            rk = pd.DataFrame(v).rank(axis=1, pct=True).to_numpy(dtype=np.float32)
            best = np.fmax(best, rk)
        return best
    return _cache(panel, ("rank", tuple(windows), B["_key"], elig_key), build)


def _market_ok(panel: Panel, p: dict) -> np.ndarray:
    T = len(panel.index)
    if p["market_filter"] == "none":
        return np.ones(T, dtype=bool)
    m = panel.market.get(p["market"])
    if m is None:
        log.warning("market filter needs %s; ignored", p["market"])
        return np.ones(T, dtype=bool)
    s = pd.Series(m)
    f, sl = s.rolling(10).mean(), s.rolling(20).mean()
    return ((f > sl) & (f > f.shift(1)) & (sl > sl.shift(1))).to_numpy()


def pivot_base(H: np.ndarray, L: np.ndarray, W: int) -> dict:
    """The consolidation below the highest high of the last ``W`` days, per cell (t, j):
    ``pivot`` (that high), ``age`` (days since it), ``low`` (lowest low after it, inf if none)
    and ``low_age`` (days since that low). Uses bars t-W+1..t only."""
    T, N = H.shape
    best = np.full((T, N), -np.inf, dtype=np.float32)
    age = np.zeros((T, N), dtype=np.int16)
    low = np.full((T, N), np.inf, dtype=np.float32)
    low_age = np.zeros((T, N), dtype=np.int16)
    run = np.full((T, N), np.inf, dtype=np.float32)       # min L over t-k+1..t
    run_age = np.zeros((T, N), dtype=np.int16)
    for k in range(W):
        hk = np.nan_to_num(_shift(H, k), nan=-np.inf)
        new = hk > best
        best = np.where(new, hk, best)
        age = np.where(new, k, age).astype(np.int16)
        low = np.where(new, run, low)
        low_age = np.where(new, run_age, low_age).astype(np.int16)
        lk = np.nan_to_num(_shift(L, k), nan=np.inf)
        lower = lk < run
        run = np.where(lower, lk, run)
        run_age = np.where(lower, k, run_age).astype(np.int16)
    return {"pivot": np.where(np.isfinite(best), best, np.nan).astype(np.float32),
            "age": age, "low": low, "low_age": low_age}


def breakout_signals(panel: Panel, B: dict, p: dict) -> dict:
    """Breakout candidates at the close of t: mask, trigger (pivot) and priority."""
    H, L, C, adr = B["H"], B["L"], B["C"], B["adr"]
    rank = momentum_ranks(panel, B, p["mom_windows"])
    with np.errstate(invalid="ignore"):
        lead = B["elig"] & (np.nan_to_num(rank) >= 1 - p["top_pct"]) & \
            (np.nan_to_num(adr) >= p["adr_min"] / 100)
        ma = _sma(panel, B, int(p["ma"]))
        trend = (C >= ma) & (ma > _shift(ma, int(p["ma_rising_days"])))
        if p["contraction"]:
            r5 = _cache(panel, ("r5", B["_pid"]), lambda: _roll(H / L, 5, "mean") - 1)
            trend &= r5 <= p["contraction"] * adr
    lead &= trend
    W = int(p["base_max"])
    pv = _cache(panel, ("pivot", W, B["_pid"]), lambda: pivot_base(H, L, W))
    pw = int(p["prior_window"])
    pre = _cache(panel, ("lmin", pw, B["_pid"]), lambda: _roll(L, pw, "min"))
    hmax, age = pv["pivot"], pv["age"]
    with np.errstate(invalid="ignore", divide="ignore"):
        c = lead & (age >= int(p["base_min"])) & \
            (hmax / pv["low"] - 1 <= p["base_depth_adr"] * adr) & \
            (C >= hmax * (1 - p["near_adr"] * adr)) & (hmax / pre - 1 >= p["prior_move"])
        if p["higher_lows"]:          # the base's low lies in its older half
            c &= 2 * pv["low_age"] >= age
    trig = np.where(c, hmax, np.nan).astype(np.float32)
    mask = np.isfinite(trig)
    return {"mask": mask, "trigger": trig, "prio": np.nan_to_num(rank), "rank": rank,
            "lead": lead}


def ep_signals(panel: Panel, B: dict, p: dict) -> dict:
    O, H, C, V = B["O"], B["H"], B["C"], B["V"]  # noqa: E741
    prevc = B["prevc"]
    w = int(p["ep_vol_window"])
    avgv = B["avgv"] if w == 50 else _shift(_roll(V, w, "mean"), 1)
    elig_prev = _shift(B["elig"].astype(np.float32), 1) > 0
    with np.errstate(invalid="ignore", divide="ignore"):
        gap = O / prevc - 1
        vr = V / avgv
        m = elig_prev & np.isfinite(C) & (gap >= p["ep_gap"]) & (vr >= p["ep_vol_mult"])
        if p["ep_flat_max"] is not None:
            fw = int(p["ep_flat_window"])
            past = prevc / _shift(prevc, fw) - 1
            m &= np.nan_to_num(past, nan=np.inf) <= p["ep_flat_max"]
        if p["ep_adr_min"] is not None:
            m &= np.nan_to_num(_shift(B["adr"], 1)) >= p["ep_adr_min"] / 100
        # guard: no locked ticker (the gap itself may be the reason for a lock: use t-1)
        if p["guards"]:
            m &= ~_shift(B["guard"].astype(np.float32), 1).astype(bool)
    return {"mask": m, "trigger": H, "prio": np.nan_to_num(vr), "vr": vr, "gap": gap}


def ps_signals(panel: Panel, B: dict, p: dict) -> dict:
    """Parabolic setup at the close of t (the entry rule decides on t+1)."""
    C, L = B["C"], B["L"]
    lmin = _cache(panel, ("lmin", int(p["ps_window"]), B["_pid"]),
                  lambda: _roll(L, int(p["ps_window"]), "min"))
    with np.errstate(invalid="ignore", divide="ignore"):
        run = C / lmin - 1
        up = np.nan_to_num(C > B["prevc"]).astype(np.int16)
    streak = np.zeros_like(up)
    for t in range(1, len(up)):
        streak[t] = (streak[t - 1] + 1) * up[t]
    thr = np.where(np.nan_to_num(B["dv"]) >= p["ps_large_dv"], p["ps_move_large"],
                   p["ps_move_small"])
    m = B["elig"] & (np.nan_to_num(run) >= thr) & (streak >= p["ps_up_days"])
    return {"mask": m, "prio": np.nan_to_num(run), "run": run}


# ------------------------------------------------------------------------- costs
def half_spread(price_raw: float, dv: float, c: dict) -> float:
    """Half the quoted spread as a fraction of price (see module docstring)."""
    tick = 0.5 * c["tick"] / max(price_raw, 1e-6)
    liq = c["hs_10m_bps"] * (max(dv, 1.0) / 1e7) ** -0.5
    liq = min(max(liq, c["hs_min_bps"]), c["hs_max_bps"]) / 1e4
    return max(tick, liq)


def _fill_cost(notional: float, price_raw: float, dv: float, adr: float, kind: str,
               p: dict) -> float:
    """Cost of one fill in equity units (start capital = 1). kind: stop | market."""
    c = p["costs"]
    m = p["cost_mult"]
    frac = half_spread(price_raw, dv, c)
    frac += c["slip_stop_adr"] * adr if kind == "stop" else c["slip_market_bps"] / 1e4
    shares = notional * p["capital"] / max(price_raw, 1e-6)
    comm = max(c["comm_min"], c["comm_share"] * shares) / p["capital"]
    comm = min(comm, c["comm_max_pct"] * notional)
    return m * (notional * frac + comm)


# --------------------------------------------------------------------- simulator
def build_events(panel: Panel, p: dict) -> dict:
    """Candidate orders keyed by the day they are decided (close of t)."""
    B = base_features(panel, p)
    T, N = B["C"].shape
    mode = p["mode"]
    ev: dict[int, list] = {}
    mk = _market_ok(panel, p)
    n_noguard = {}

    def add(t, j, **kw):
        ev.setdefault(int(t), []).append({"j": int(j), **kw})

    if mode in ("breakout", "both"):
        S = breakout_signals(panel, B, p)
        ts, js = np.nonzero(S["mask"] & mk[:, None])
        for t, j in zip(ts, js, strict=True):
            add(t, j, kind="BO", side=1, mode="stop", trig=float(S["trigger"][t, j]),
                stop_ref=float(B["L"][t, j]), prio=float(S["prio"][t, j]),
                adr=float(B["adr"][t, j]))
        n_noguard["BO"] = int(S["mask"].sum())
    if mode in ("ep", "both"):
        S = ep_signals(panel, B, p)
        ts, js = np.nonzero(S["mask"] & mk[:, None])
        e = p["ep_entry"]
        for t, j in zip(ts, js, strict=True):
            a = float(B["adr"][t, j]) if np.isfinite(B["adr"][t, j]) else np.nan
            add(t, j, kind="EP", side=1, mode={"close": "close", "next_high": "stop",
                                               "next_open": "open"}[e],
                trig=float(S["trigger"][t, j]), stop_ref=float(B["L"][t, j]),
                prio=10.0 + float(S["prio"][t, j]), adr=a)
    if mode == "parabolic_short":
        S = ps_signals(panel, B, p)
        ts, js = np.nonzero(S["mask"] & mk[:, None])
        for t, j in zip(ts, js, strict=True):
            if p["ps_entry"] == "red_close":
                if t + 1 < T:
                    add(t + 1, j, kind="PS", side=-1, mode="close_if_red", trig=np.nan,
                        stop_ref=np.nan, prio=float(S["prio"][t, j]), adr=np.nan)
            else:
                add(t, j, kind="PS", side=-1, mode="stop", trig=float(B["L"][t, j]),
                    stop_ref=float(B["H"][t, j]), prio=float(S["prio"][t, j]),
                    adr=float(B["adr"][t, j]))
    return {"ev": ev, "B": B, "mk": mk}


def simulate(panel: Panel, p: dict, events: dict | None = None, close_lag: int = 0) -> dict:
    """Event-driven daily simulation. Returns daily net returns, exposure and trades.
    ``events`` (tests): ``{"ev": {t: [order, ...]}, "B": base_features, "mk": bool (T,)}``.

    ``close_lag`` (only the orders filled at a close: ``close`` and ``close_if_red``): 0 decides
    and fills at the same close, which needs the close before it exists. 1 takes the decision
    (signal, red day, market filter, stop level, ADR) from day t and fills at the close of t+1;
    if that close is at or beyond the stop there is no trade. Days held, the partial sale and
    the trailing exit count from the entry day. Stop orders (breakouts) are not affected.
    ``costs`` in the result is the part of each day's return taken by costs and borrow."""
    if close_lag < 0:
        raise ValueError("close_lag must be >= 0")
    E = events if events is not None else build_events(panel, p)
    B, ev = E["B"], E["ev"]
    O, H, L, C = B["O"], B["H"], B["L"], B["C"]  # noqa: E741
    adrA, dvA, R = B["adr"], B["dv"], panel.R
    T, N = C.shape
    trail = _sma(panel, B, int(p["trail_ma"]))
    tgt_ma = _sma(panel, B, int(p["ps_target"])) if p["mode"] == "parabolic_short" else None
    borrow = p["costs"]["borrow_bps_year"] / 1e4 / 252 * p["cost_mult"]
    lastc = pd.DataFrame(C).ffill().to_numpy()
    cash, eq_prev = 1.0, 1.0
    ret = np.zeros(T)
    day_cost, cost_share = np.zeros(T), np.zeros(T)
    waiting: dict[int, list] = {}      # close orders that fill ``close_lag`` sessions later
    gl, gs, npos = np.zeros(T), np.zeros(T), np.zeros(T, dtype=int)
    wts: dict[int, np.ndarray] = {}
    pos: dict[int, dict] = {}
    trades: list[dict] = []
    pending: list[dict] = []
    stats = {"orders": 0, "filled": 0, "skipped_wide": 0, "cancelled_gap": 0,
             "no_capacity": 0, "stopped_entry_day": 0}
    oracle = p["entry_stop"] == "oracle"

    def mv(q, t):
        px = C[t, q["j"]]
        return q["shares"] * (px if np.isfinite(px) else lastc[t, q["j"]])

    def gross_now(t):
        return sum(abs(mv(q, t)) for q in pos.values())

    def close_part(q, t, px, frac, reason, kind):
        """Sell ``frac`` of the original shares (or the rest) at ``px``."""
        nonlocal cash
        j = q["j"]
        sh = q["shares"] if frac is None else q["shares0"] * frac
        sh = min(sh, q["shares"])
        notional = abs(sh * px)
        cost = _fill_cost(notional, float(R[t, j]) if np.isfinite(R[t, j]) else px,
                          float(np.nan_to_num(dvA[t, j], nan=1e7)), q["adr"], kind, p)
        cash += sh * px - cost
        day_cost[t] += cost
        q["pnl"] += abs(sh) * (px - q["px"]) * q["side"] - cost
        q["gross_pnl"] += abs(sh) * (px - q["px"]) * q["side"]
        q["costs"] += cost
        q["shares"] -= sh
        if frac is None or abs(q["shares"]) < 1e-12:
            q.update(exit=t, reason=reason, exit_px=px)
            trades.append(q)
            del pos[j]

    def open_pos(od, t, fill, stop, kind, eq_ref):
        nonlocal cash
        j, side = od["j"], od["side"]
        adr = od["adr"] if np.isfinite(od["adr"]) else float(np.nan_to_num(adrA[t, j]))
        risk = (fill - stop) * side
        if risk <= 0 or not np.isfinite(risk):
            return None
        floor = p["min_stop_adr"] * adr * fill
        if risk < floor:              # a stop a few cents away is noise: widen it
            risk = floor
            stop = fill - side * floor
        if risk / fill > p["max_stop_adr"] * adr:
            stats["cancelled_gap"] += 1
            return None
        if len(pos) >= p["max_positions"]:
            stats["no_capacity"] += 1
            return None
        notional = eq_ref * p["risk_pct"] / (risk / fill)
        notional = min(notional, p["pos_cap"] * eq_ref,
                       p["max_gross"] * eq_ref - gross_now(t))
        if notional < p["min_pos"] * eq_ref:
            stats["no_capacity"] += 1
            return None
        sh = notional / fill
        cost = _fill_cost(notional, float(R[t, j]) if np.isfinite(R[t, j]) else fill,
                          float(np.nan_to_num(dvA[t, j], nan=1e7)), adr, kind, p)
        cash -= side * notional + cost
        day_cost[t] += cost
        q = {"j": j, "side": side, "kind": od["kind"], "t_sig": od["t_sig"], "entry": t,
             "px": fill, "stop": stop, "stop0": stop, "risk": risk, "shares": side * sh,
             "shares0": side * sh, "adr": adr, "pnl": -cost, "gross_pnl": 0.0, "costs": cost,
             "partial": False, "exit_open": None, "stale": 0, "w0": notional / eq_ref,
             "risk_eq": sh * risk, "notional0": notional, "eq0": eq_ref}
        pos[j] = q
        stats["filled"] += 1
        return q

    for t in range(T):
        # 1. open positions: exits at the open, stops, targets
        for j in list(pos):
            q = pos[j]
            o, h, lo = O[t, j], H[t, j], L[t, j]
            if not np.isfinite(o):
                q["stale"] += 1
                if q["stale"] > p["max_stale"]:
                    close_part(q, t, float(lastc[t, j]), None, "no data", "market")
                continue
            q["stale"] = 0
            if q["exit_open"]:
                close_part(q, t, float(o), None, q["exit_open"], "market")
                continue
            s = q["stop"]
            if q["side"] > 0:
                if o <= s:
                    close_part(q, t, float(o), None, "stop", "stop")
                elif lo <= s:
                    close_part(q, t, float(s), None, "stop", "stop")
            else:
                tg = q.get("target")
                if o >= s:
                    close_part(q, t, float(o), None, "stop", "stop")
                elif h >= s:
                    close_part(q, t, float(s), None, "stop", "stop")
                elif tg is not None and np.isfinite(tg) and lo <= tg:
                    close_part(q, t, float(min(o, tg)), None, "target", "market")
        # 2. orders from the last close: buy/sell stops and market-on-open
        entered_today = []
        for od in sorted(pending, key=lambda x: -x["prio"]):
            j = od["j"]
            if j in pos:
                continue
            o, h, lo = O[t, j], H[t, j], L[t, j]
            if not np.isfinite(o):
                continue
            side = od["side"]
            if od["mode"] == "open":
                fill = float(o)
            elif side > 0:
                if h < od["trig"]:
                    continue
                fill = float(max(o, od["trig"]))
            else:
                if lo > od["trig"]:
                    continue
                fill = float(min(o, od["trig"]))
            adr = od["adr"] if np.isfinite(od["adr"]) else float(np.nan_to_num(adrA[t - 1, j]))
            od = {**od, "adr": adr}
            if oracle:
                stop = float(lo if side > 0 else h)
            elif p["entry_stop"] == "adr" and od["kind"] != "PS":
                stop = fill * (1 - adr)
            else:
                stop = od["stop_ref"]
            kind = "market" if od["mode"] == "open" else "stop"
            q = open_pos(od, t, fill, stop, kind, eq_prev)
            if q is None:
                continue
            entered_today.append(q)
            stop = q["stop"]
            if not oracle:      # a bar touching trigger and stop counts as stopped
                if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
                    stats["stopped_entry_day"] += 1
                    close_part(q, t, float(stop), None, "stop", "stop")
        # 3. the close: entries at the close, stop update, partial sale, trailing signal
        for od in sorted(waiting.pop(t, []), key=lambda x: -x["prio"]):
            j = od["j"]
            if j in pos or not np.isfinite(C[t, j]):
                continue
            if not (C[t, j] - od["stop"]) * od["side"] > 0:  # closed at or beyond the stop
                stats["beyond_stop"] = stats.get("beyond_stop", 0) + 1
                continue
            q = open_pos(od, t, float(C[t, j]), od["stop"], "market", eq_prev)
            if q is not None:
                q["closed_entry"] = True
        for od in sorted(ev.get(t, []) if not close_lag else [], key=lambda x: -x["prio"]):
            if od["mode"] not in ("close", "close_if_red"):
                continue
            j = od["j"]
            if j in pos or not np.isfinite(C[t, j]):
                continue
            stats["orders"] += 1
            if od["mode"] == "close_if_red" and not (C[t, j] < B["prevc"][t, j]):
                continue
            if not E["mk"][t] and p["market_filter"] != "none":
                continue
            stop = float(L[t, j] if od["side"] > 0 else H[t, j])
            od = {**od, "t_sig": t, "adr": float(np.nan_to_num(adrA[t, j]))}
            q = open_pos(od, t, float(C[t, j]), stop, "market", eq_prev)
            if q is not None:
                q["closed_entry"] = True
        for j in list(pos):
            q = pos[j]
            c = C[t, j]
            if not np.isfinite(c):
                continue
            if q["entry"] == t and not q.get("closed_entry") and not oracle:
                q["stop"] = max(q["stop"], float(L[t, j])) if q["side"] > 0 else \
                    min(q["stop"], float(H[t, j]))
            held = t - q["entry"]
            if q["side"] < 0:
                q["target"] = float(tgt_ma[t, j]) if np.isfinite(tgt_ma[t, j]) else None
                continue
            part = bool(p["partial"]) and (q["kind"] == "BO" or p["partial"] == "all")
            if part:
                if not q["partial"] and held == int(p["partial_days"]):
                    q["partial"] = True
                    close_part(q, t, float(c), p["partial_frac"], "partial", "market")
                    if p["breakeven"]:
                        q["stop"] = max(q["stop"], q["px"])
            start = int(p["partial_days"]) if part else 1
            if held >= start and np.isfinite(trail[t, j]) and c < trail[t, j]:
                q["exit_open"] = "trail"
            elif c < q["stop"]:
                q["exit_open"] = "breakeven"
        # mark to market, borrow
        short_val = sum(-mv(q, t) for q in pos.values() if q["side"] < 0)
        cash -= short_val * borrow
        day_cost[t] += short_val * borrow
        for q in pos.values():
            if q["side"] < 0:
                q["pnl"] -= abs(mv(q, t)) * borrow
                q["costs"] += abs(mv(q, t)) * borrow
        eq = cash + sum(mv(q, t) for q in pos.values())
        ret[t] = eq / eq_prev - 1
        gl[t] = sum(mv(q, t) for q in pos.values() if q["side"] > 0) / eq
        gs[t] = short_val / eq
        npos[t] = len(pos)
        if pos:
            wts[t] = np.array([[q["j"], mv(q, t) / eq] for q in pos.values()])
        cost_share[t] = day_cost[t] / eq_prev
        eq_prev = eq
        # close orders of a lagged run: decided on today's close, filled ``close_lag`` days on
        for od in ev.get(t, []) if close_lag else []:
            j = od["j"]
            if od["mode"] not in ("close", "close_if_red") or j in pos:
                continue
            if od["mode"] == "close_if_red" and not (C[t, j] < B["prevc"][t, j]):
                continue
            if not E["mk"][t] and p["market_filter"] != "none":
                continue
            stats["orders"] += 1
            waiting.setdefault(t + close_lag, []).append(
                {**od, "t_sig": t, "adr": float(np.nan_to_num(adrA[t, j])),
                 "stop": float(L[t, j] if od["side"] > 0 else H[t, j])})
        # 4. orders for the next day
        pending = []
        for od in ev.get(t, []):
            if od["mode"] in ("close", "close_if_red") or od["j"] in pos:
                continue
            stats["orders"] += 1
            if od["mode"] == "stop" and p["entry_stop"] == "prior_low" or od["kind"] == "PS":
                dist = (od["trig"] - od["stop_ref"]) * od["side"] / od["trig"]
                if not (dist > 0) or dist > p["max_stop_adr"] * od["adr"]:
                    stats["skipped_wide"] += 1
                    continue
            pending.append({**od, "t_sig": t})
    for q in list(pos.values()):           # still open at the end: mark at the last close
        q["open_at_end"] = True
    return {"returns": ret, "costs": cost_share, "gross_long": gl, "gross_short": gs,
            "npos": npos, "trades": trades, "open": list(pos.values()), "stats": stats, "B": B,
            "weights": wts, "lastc": lastc}


# ------------------------------------------------------------------------- output
def trade_rows(sim: dict, panel: Panel) -> list[dict]:
    """One row per trade: ticker, dates, R multiple (net and gross), exit reason."""
    idx, cols = panel.index, panel.cols
    T = len(idx)
    out = []
    for q in sim["trades"] + [dict(x, exit=None, reason="open") for x in sim["open"]]:
        j = q["j"]
        r0 = q["risk_eq"] if q["risk_eq"] > 0 else np.nan
        pnl, gross = q["pnl"], q["gross_pnl"]
        if q["reason"] == "open":
            last = float(sim["lastc"][T - 1, j])
            pnl += q["shares"] * (last - q["px"])
            gross += q["shares"] * (last - q["px"])
        x = q["exit"] if q["exit"] is not None else T - 1
        out.append({"ticker": cols[j], "setup": q["kind"], "side": int(q["side"]),
                    "signal": idx[q["t_sig"]].strftime("%Y-%m-%d"),
                    "entry": idx[q["entry"]].strftime("%Y-%m-%d"),
                    "exit": idx[q["exit"]].strftime("%Y-%m-%d") if q["exit"] is not None
                    else None,
                    "days": int(x - q["entry"]), "reason": q["reason"],
                    "r_mult": float(pnl / r0), "r_gross": float(gross / r0),
                    "pnl": float(pnl / q["eq0"]), "ret": float(pnl / q["notional0"]),
                    "stop_pct": float(q["risk"] / q["px"]), "weight": float(q["w0"]),
                    "partial": bool(q["partial"])})
    out.sort(key=lambda r: r["entry"])
    return out


def trade_stats(rows: list[dict]) -> dict:
    if not rows:
        return {"trades": 0, "win_rate": None, "avg_win_r": None, "avg_loss_r": None,
                "expectancy_r": None}
    r = np.array([x["r_mult"] for x in rows], dtype=float)
    d = np.array([x["days"] for x in rows], dtype=float)
    w = r > 0
    pnl = np.array([x["pnl"] for x in rows])
    srt = np.sort(pnl)[::-1]
    k5 = max(1, int(round(0.05 * len(pnl))))
    tot = pnl.sum()
    return {"trades": len(rows), "open": sum(1 for x in rows if x["reason"] == "open"),
            "win_rate": float(w.mean()),
            "avg_win_r": float(r[w].mean()) if w.any() else None,
            "avg_loss_r": float(r[~w].mean()) if (~w).any() else None,
            "expectancy_r": float(r.mean()),
            "expectancy_r_gross": float(np.mean([x["r_gross"] for x in rows])),
            "median_days": float(np.median(d)),
            "days_win": float(d[w].mean()) if w.any() else None,
            "days_loss": float(d[~w].mean()) if (~w).any() else None,
            "max_days": int(d.max()),
            "share_pnl_top5pct": float(srt[:k5].sum() / tot) if tot > 0 else None,
            "pnl_total": float(tot), "pnl_without_top10": float(srt[10:].sum()),
            "exit_reasons": pd.Series([x["reason"] for x in rows]).value_counts().to_dict()}


def _watchlist(sim: dict, panel: Panel, p: dict) -> list[dict]:
    t = len(panel.index) - 1
    B = sim["B"]
    out = []
    held = {q["j"]: q for q in sim["open"]}
    for j, q in held.items():
        out.append({"ticker": panel.cols[j], "status": "in", "setup": q["kind"],
                    "entry_date": panel.index[q["entry"]].strftime("%Y-%m-%d"),
                    "stop": float(q["stop"]), "last": float(sim["lastc"][t, j]),
                    "adr": float(q["adr"])})
    if p["mode"] in ("breakout", "both"):
        S = breakout_signals(panel, B, p)
        for j in np.nonzero(S["mask"][t])[0][:30]:
            if j not in held:
                out.append({"ticker": panel.cols[j], "status": "setup", "setup": "BO",
                            "trigger": float(S["trigger"][t, j]), "last": float(B["C"][t, j]),
                            "adr": float(B["adr"][t, j]), "rank": float(S["rank"][t, j])})
    return out


def _snapshot_summary(path: str | None) -> dict | None:
    """Headline numbers of the local-store research run, for the daily dashboard."""
    if not path:
        return None
    f = Path(__file__).resolve().parents[2] / path / "validation.json"
    try:
        v = json.loads(f.read_text())
        return v.get("headline")
    except Exception:       # missing or older snapshot: nothing to show
        return None


def run(prices, params: dict, detail: bool = False) -> StrategyOutput:
    """``prices``: a panel dict ``{"open", "high", "low", "close", "volume", "close_raw"}``
    (``data.load_panel``) or a :class:`Panel`. With closes only (a DataFrame) the family
    cannot simulate stops and reports itself as local data only (flat returns)."""
    p = _p(params)
    if isinstance(prices, pd.DataFrame) or (isinstance(prices, dict) and "high" not in prices):
        close = prices if isinstance(prices, pd.DataFrame) else prices["close"]
        return StrategyOutput(
            weights=pd.DataFrame(0.0, index=close.index, columns=close.columns),
            returns=pd.Series(0.0, index=close.index),
            extras={"kind": "qullamaggie", "local_only": True, "n_trades": 0,
                    "mode": p["mode"], "stats": trade_stats([]), "trades": [], "assets": [],
                    "local_result": _snapshot_summary(p["snapshot"]),
                    "note": "Needs daily open/high/low/volume: research runs on the local "
                            "store only."})
    panel = prices if isinstance(prices, Panel) else Panel.from_frames(
        prices, [c for c in (p["universe"] or prices["close"].columns)
                 if c in prices["close"].columns])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        sim = simulate(panel, p)
    idx = panel.index
    r = pd.Series(sim["returns"], index=idx)
    W = np.zeros((len(idx), len(panel.cols)))
    for t, a in sim["weights"].items():
        W[t, a[:, 0].astype(int)] = a[:, 1]
    weights = pd.DataFrame(W, index=idx, columns=panel.cols)
    rows = trade_rows(sim, panel)
    extras = {"kind": "qullamaggie", "mode": p["mode"], "n_trades": len(rows),
              "stats": trade_stats(rows), "trades": rows[-15:][::-1],
              "assets": _watchlist(sim, panel, p), "sim_stats": sim["stats"],
              "n_bad_bars": sim["B"]["n_bad_bars"],
              "local_result": _snapshot_summary(p["snapshot"])}
    if detail:
        extras["all_trades"] = rows
        extras["gross_long"] = pd.Series(sim["gross_long"], index=idx)
        extras["gross_short"] = pd.Series(sim["gross_short"], index=idx)
        extras["npos"] = pd.Series(sim["npos"], index=idx)
    return StrategyOutput(weights=weights, extras=extras, returns=r)


# ---------------------------------------------------------------- local research
def research_data(start: str = "2000-01-01", store=None, min_rows: int = 60) -> Panel:
    """Every common stock in the local store (plus SPY and QQQ for the benchmark and the
    market filter) as one :class:`Panel`. Read-only."""
    from .. import store as st

    uni = st.read_universe(store)
    stocks = set(uni.loc[uni["type"] == "stock", "ticker"])
    names = [t for t in st.list_daily(store) if t in stocks or t in ("SPY", "QQQ")]
    frames: dict[str, dict] = {f: {} for f in ("open", "high", "low", "close", "volume",
                                               "close_raw")}
    for t in names:
        df = st.read_daily_one(t, store)      # applies config/price_corrections.yaml
        df.index = pd.DatetimeIndex(df.index)
        df = df[df.index >= pd.Timestamp(start)]
        if len(df) < min_rows:
            continue
        for f in frames:
            frames[f][t] = df[f]
    fr = {f: pd.DataFrame(v).sort_index() for f, v in frames.items()}
    idx = fr["close"].index
    idx = idx[idx.dayofweek < 5]
    fr = {f: v.reindex(idx) for f, v in fr.items()}
    trad = [t for t in fr["close"].columns if t in stocks]
    panel = Panel.from_frames(fr, trad)
    panel.info = {"n_tickers": len(trad), "start": str(idx[0].date()),
                  "end": str(idx[-1].date()),
                  "universe": "every common stock in the local store (Yahoo, no delisted "
                              "names), point-in-time price, dollar-volume and ADR filters"}
    return panel
