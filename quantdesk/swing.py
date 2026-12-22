"""Momentum swing trading on point-in-time index leaders: a daily-bar, event-driven simulator.

Research module (family ``momentum_swing``); not a registered strategy. Generalised from the
event loop of ``strategies/qullamaggie.py`` (long only, stop-order entries) with its own,
simpler cost model for large caps.

Contract (docs/RESULTS.md): everything decided at the close of day ``t`` uses bars up to and
including ``t``; orders are placed for ``t+1`` and filled from its open. Nothing in
:func:`features`, :func:`build_orders` or :func:`simulate` looks at a bar after the day it is
deciding on.

- :func:`features`: eligibility (membership, price, dollar volume, history), composite momentum
  rank (6-1 and 12-1 month return, 52-week-high proximity), the leader mask.
- :func:`build_orders`: setups S1 breakout, S2 pullback continuation, S3 volatility contraction,
  S4 impulse (gap) continuation, each a buy-stop with a setup low.
- :func:`simulate`: fills (buy-stop at max(open, trigger); a bar touching trigger and stop counts
  as stopped; stops that gap through fill at the open), failure exit, chandelier or 20-day EMA
  trail, optional partial sale at 2R with the stop moved to break-even, a time backstop, risk
  sizing with position, count and gross caps, slot priority by momentum rank, costs.
- :func:`run_swing`: one call from bars to net returns (idle cash at the T-bill rate, and the
  variant with idle cash in the benchmark), exposure and trade table.
- :func:`equal_weight`, :func:`momentum_hold`: the benchmarks (equal weight of the point-in-time
  universe; plain top-k momentum holding with monthly rebalance).

Parameters live in ``config/research/momentum_swing.yaml`` (:func:`load_params`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk import store

CONFIG = Path(__file__).resolve().parents[1] / "config" / "research" / "momentum_swing.yaml"


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG).read_text())


def load_params(overrides: dict | None = None, path: str | Path | None = None) -> dict:
    """The ``defaults`` section of the research config with ``overrides`` applied."""
    p = dict(load_config(path)["defaults"])
    p.update(overrides or {})
    return p


# ------------------------------------------------------------------------------- data
@dataclass
class Bars:
    """Daily OHLCV as aligned (T, N) float arrays, the raw close, the dollars traded per day and a
    (T, N) lock mask."""
    index: pd.DatetimeIndex
    cols: list[str]
    O: np.ndarray  # noqa: E741
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    R: np.ndarray                                  # raw (unadjusted) close
    D: np.ndarray                                  # dollars traded, at the prices of the day
    lock: np.ndarray | None = None                 # True: data guard, not tradable
    cache: dict = field(default_factory=dict)

    @classmethod
    def from_frames(cls, frames: dict, lock: pd.DataFrame | None = None) -> Bars:
        """``frames``: open, high, low, close, volume (and close_raw) wide DataFrames.

        Pass ``dollar_volume`` (``store.dollar_volume``) computed on the full history when the
        frames stop at an end date: a later split also rescales the volume before it."""
        idx = frames["close"].index
        cols = list(frames["close"].columns)

        def arr(f):
            return frames[f].reindex(index=idx, columns=cols).to_numpy(dtype=float)
        C = arr("close")
        R = arr("close_raw") if "close_raw" in frames else C.copy()
        R = np.where(np.isfinite(R), R, C)
        dollars = frames.get("dollar_volume")
        if dollars is None:
            dollars = store.dollar_volume(frames["close"],
                                          frames.get("close_raw", frames["close"]),
                                          frames["volume"])
        D = dollars.reindex(index=idx, columns=cols).to_numpy(dtype=float)
        lk = None if lock is None else lock.reindex(index=idx, columns=cols).to_numpy(bool)
        return cls(pd.DatetimeIndex(idx), cols, arr("open"), arr("high"), arr("low"), C,
                   arr("volume"), R, D, lk)

    def slice_to(self, end) -> Bars:
        """Bars up to and including ``end`` (a copy, so the caches stay separate)."""
        n = int(self.index.searchsorted(pd.Timestamp(end), side="right"))
        sl = slice(0, n)
        return Bars(self.index[sl], self.cols, self.O[sl], self.H[sl], self.L[sl], self.C[sl],
                    self.V[sl], self.R[sl], self.D[sl],
                    None if self.lock is None else self.lock[sl])


def _roll(a: np.ndarray, n: int, fn: str, minp: int | None = None) -> np.ndarray:
    return getattr(pd.DataFrame(a).rolling(n, min_periods=minp or n), fn)().to_numpy(float)


def _shift(a: np.ndarray, k: int) -> np.ndarray:
    if k == 0:
        return a
    out = np.full_like(a, np.nan, dtype=float)
    out[k:] = a[:-k]
    return out


def _rank_pct(a: np.ndarray) -> np.ndarray:
    return pd.DataFrame(a).rank(axis=1, pct=True).to_numpy(float)


def _cached(b: Bars, key, fn, used: tuple = ()):
    """``fn()`` once per bars, key and the very same objects in ``used``. The entry keeps those
    objects and compares them with ``is``: an ``id()`` in the key is not enough, because Python
    gives the id of a dead array to a new one."""
    entries = b.cache.setdefault(key, [])
    for objs, value in entries:
        if len(objs) == len(used) and all(x is y for x, y in zip(objs, used, strict=True)):
            return value
    value = fn()
    entries.append((used, value))
    return value


def indicators(b: Bars) -> dict:
    """ATR(14), EMAs, SMAs and rolling extremes: pure functions of the bars up to each day."""
    def build():
        C, H, L = b.C, b.H, b.L
        pc = _shift(C, 1)
        with np.errstate(invalid="ignore"):
            tr = np.fmax(H - L, np.fmax(np.abs(H - pc), np.abs(L - pc)))
        out = {"atr": _roll(tr, 14, "mean"), "pc": pc}
        for n in (10, 20):
            out[f"ema{n}"] = pd.DataFrame(C).ewm(span=n, adjust=False, min_periods=n) \
                .mean().to_numpy(float)
        for n in (50, 200):
            out[f"sma{n}"] = _roll(C, n, "mean")
        return out
    return _cached(b, "ind", build)


def clean_bars(frames: dict, guard_days: int = 60) -> tuple[dict, pd.DataFrame]:
    """Invalid bars (zero volume, inconsistent range) become NaN; returns ``(frames, lock)``.

    ``lock`` marks stock-days inside ``guard_days`` after an unconfirmed jump (a move beyond 50%
    on volume below twice its average: the shape of a missed split adjustment) or after a
    spike-and-reverse print (known the next day, so the lock starts the day after)."""
    O, H, L, C, V = (frames[k] for k in ("open", "high", "low", "close", "volume"))  # noqa: E741
    ok = (O.notna() & H.notna() & L.notna() & C.notna() & (L > 0) & (H >= L) & (V > 0)
          & (O <= H * 1.001) & (O >= L * 0.999) & (C <= H * 1.001) & (C >= L * 0.999))
    out = {k: v.where(ok) for k, v in frames.items() if k in ("open", "high", "low", "close",
                                                              "volume")}
    for k in ("close_raw", "dollar_volume"):
        if k in frames:
            out[k] = frames[k]
    Cc, Vc = out["close"], out["volume"]
    r1 = Cc / Cc.ffill(limit=5).shift(1) - 1
    avgv = Vc.rolling(50, min_periods=20).mean().shift(1)
    with np.errstate(invalid="ignore"):
        big = r1.abs() > 0.5
        unconf = big & ~(Vc >= 2 * avgv.fillna(np.inf))
        nxt = r1.shift(-1)
        spike = (r1.abs() > 0.25) & (np.sign(r1) != np.sign(nxt)) & (nxt.abs() > 0.7 * r1.abs())
    flag = (unconf | spike.shift(1, fill_value=False)).astype(float)
    lock = flag.rolling(guard_days, min_periods=1).max() > 0
    return out, lock


def members_mask(membership: pd.DataFrame, index: pd.DatetimeIndex, cols: list[str]
                 ) -> np.ndarray:
    """(T, N) bool from membership intervals ``ticker, start, end`` (end exclusive, NaT = open)."""
    col = {c: i for i, c in enumerate(cols)}
    M = np.zeros((len(index), len(cols)), dtype=bool)
    for tk, s, e in zip(membership["ticker"], membership["start"], membership["end"],
                        strict=True):
        j = col.get(tk)
        if j is None:
            continue
        a = int(index.searchsorted(pd.Timestamp(s)))
        z = len(index) if pd.isna(e) else int(index.searchsorted(pd.Timestamp(e)))
        if z > a:
            M[a:z, j] = True
    return M


# ------------------------------------------------------------------------- features
def features(b: Bars, members: np.ndarray, bench: np.ndarray, p: dict) -> dict:
    """Eligibility, composite momentum rank and the leader mask (values at t use data to t).

    ``members``: (T, N) bool point-in-time membership. ``bench``: (T,) benchmark close.
    """
    key = ("feat", p["min_price"], p["min_dollar_volume"], p["min_history"], p["top_pct"],
           p["trend_filter"], p["ma_rise_days"], p["rs_filter"])

    def build():
        ind = indicators(b)
        C = b.C
        valid = np.isfinite(C)
        nobs = np.cumsum(valid, axis=0)
        dv = _roll(np.where(valid, b.D, np.nan), 50, "mean", 30)
        with np.errstate(invalid="ignore"):
            elig = (members & valid & (np.nan_to_num(b.R) >= p["min_price"])
                    & (np.nan_to_num(dv) >= p["min_dollar_volume"])
                    & (nobs >= p["min_history"]) & np.isfinite(ind["atr"]))
        if b.lock is not None:
            elig &= ~b.lock
        lastc = pd.DataFrame(C).ffill(limit=5).to_numpy(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            r61 = _shift(lastc, 21) / _shift(lastc, 126) - 1
            r121 = _shift(lastc, 21) / _shift(lastc, 252) - 1
            prox = lastc / _roll(lastc, 252, "max", 200)
        comps = []
        for x in (r61, r121, prox):
            comps.append(_rank_pct(np.where(elig & np.isfinite(x), x, np.nan)))
        score = np.mean(comps, axis=0)               # NaN when any component is missing
        rank = _rank_pct(np.where(elig, score, np.nan))
        with np.errstate(invalid="ignore", divide="ignore"):
            br3 = bench / _shift(bench[:, None], 63)[:, 0] - 1
            br6 = bench / _shift(bench[:, None], 126)[:, 0] - 1
            c3 = lastc / _shift(lastc, 63) - 1
            c6 = lastc / _shift(lastc, 126) - 1
            lead = elig & (rank >= 1 - p["top_pct"] - 1e-9)
            if p["trend_filter"]:
                s50 = ind["sma50"]
                lead &= (C > s50) & (s50 > _shift(s50, int(p["ma_rise_days"]))) \
                    & (s50 > ind["sma200"])
            if p["rs_filter"]:
                lead &= (c3 > br3[:, None]) & (c6 > br6[:, None])
        return {"elig": elig, "rank": rank, "leader": lead & np.isfinite(rank), "score": score,
                "lastc": lastc}
    return _cached(b, key, build, (members, bench))


def market_ok(bench: np.ndarray, p: dict) -> np.ndarray:
    """Benchmark close above its N-day average (``market_filter`` none | 50 | 200)."""
    mf = str(p["market_filter"])
    if mf in ("none", "None", "0"):
        return np.ones(len(bench), dtype=bool)
    n = int(mf)
    with np.errstate(invalid="ignore"):
        return np.nan_to_num(bench) > np.nan_to_num(_roll(bench[:, None], n, "mean")[:, 0],
                                                    nan=np.inf)


# -------------------------------------------------------------------------- setups
def build_orders(b: Bars, F: dict, bench: np.ndarray, p: dict) -> dict[int, list[dict]]:
    """Buy-stop orders keyed by the day they are decided (the close of t, for day t+1)."""
    ind = indicators(b)
    H, L, C, O, V = b.H, b.L, b.C, b.O, b.V  # noqa: E741
    atr = ind["atr"]
    lead, rank = F["leader"], F["rank"]
    mk = market_ok(bench, p)[:, None]
    T = len(b.index)
    ev: dict[int, list] = {}

    def add(mask, kind, trig, stop_ref, keyfn=None):
        ts, js = np.nonzero(mask & mk & np.isfinite(trig) & np.isfinite(stop_ref))
        for t, j in zip(ts, js, strict=True):
            if t + 1 >= T:
                continue
            ev.setdefault(int(t), []).append(
                {"j": int(j), "kind": kind, "trig": float(trig[t, j]),
                 "stop_ref": float(stop_ref[t, j]), "prio": float(np.nan_to_num(rank[t, j])),
                 "key": keyfn(t, j) if keyfn else None})

    setups = set(p["setups"])
    with np.errstate(invalid="ignore", divide="ignore"):
        if "S1" in setups:
            n = int(p["s1_len"])
            hh = _roll(H, n, "max")
            ll = _roll(L, int(p["s1_base_len"]), "min")
            m = lead & (C >= (1 - p["s1_near"]) * hh)
            if p["s1_base"]:
                bl = int(p["s1_base_len"])
                rng = _roll(H, bl, "max") - ll
                m &= rng < p["s1_base_atr"] * atr
            add(m, "S1", hh, ll)
        if "S2" in setups:
            hc = _roll(C, 15, "max")
            ll40 = _roll(L, 40, "min")
            ema = ind[f"ema{int(p['s2_ema'])}"] if f"ema{int(p['s2_ema'])}" in ind \
                else pd.DataFrame(C).ewm(span=int(p["s2_ema"]), adjust=False).mean().to_numpy()
            depth = (hc - C) / atr
            m = (lead & (C < ema) & ((hc - ll40) / atr >= p["s2_run_atr"])
                 & (depth >= p["s2_depth_min"]) & (depth <= p["s2_depth_max"]))
            add(m, "S2", H, L)
        if "S3" in setups:
            pr, ph, pl = H - L, _shift(H, 1), _shift(L, 1)
            inside = (H < ph) & (L > pl)
            nr = pr <= _roll(pr, int(p["s3_nr"]), "min")
            add(lead & (inside | nr), "S3", H, L)
        if "S4" in setups:
            pc, patr = ind["pc"], _shift(atr, 1)
            avgv = _shift(_roll(V, 50, "mean", 30), 1)
            gap = (O >= (1 + p["s4_gap"]) * pc) & ((O - pc) >= p["s4_gap_atr"] * patr) \
                & (V >= p["s4_volume"] * avgv) & F["elig"]
            gts, gjs = np.nonzero(gap)
            for g, j in zip(gts, gjs, strict=True):
                for t in range(int(g), min(int(g) + int(p["s4_days"]), T - 1)):
                    if not mk[t, 0] or not F["elig"][t, j] or not np.isfinite(C[t, j]):
                        continue
                    if p["s4_leader"] and not lead[t, j]:
                        continue
                    if C[t, j] < L[g, j]:      # closed below the gap day's low: setup dead
                        break
                    ev.setdefault(int(t), []).append(
                        {"j": int(j), "kind": "S4", "trig": float(H[g, j]),
                         "stop_ref": float(L[g, j]), "prio": float(np.nan_to_num(rank[t, j])),
                         "key": ("S4", int(j), int(g))})
    return ev


# ----------------------------------------------------------------------- simulator
def simulate(b: Bars, p: dict, orders: dict[int, list[dict]]) -> dict:
    """Event loop over the days. ``orders[t]``: buy-stops decided at the close of t.

    Returns daily returns with idle cash at zero (``ret``), the end-of-day gross exposure
    (``gross``), open positions (``npos``), the trade list and counters."""
    ind = indicators(b)
    O, H, L, C = b.O, b.H, b.L, b.C  # noqa: E741
    atr, ema20 = ind["atr"], ind["ema20"]
    T, _ = C.shape
    lastc = pd.DataFrame(C).ffill().to_numpy(float)
    cm = float(p["cost_mult"])
    c_mkt = cm * p["cost_bps"] / 1e4
    c_stop = cm * (p["cost_bps"] + p["slip_stop_bps"]) / 1e4
    cash, eq_prev = 1.0, 1.0
    ret, gross, npos = np.zeros(T), np.zeros(T), np.zeros(T, dtype=int)
    pos: dict[int, dict] = {}
    trades: list[dict] = []
    used: set = set()
    last_exit: dict[int, int] = {}
    stats = {"orders": 0, "filled": 0, "no_capacity": 0, "stopped_entry_day": 0, "no_fill": 0}
    pending: list[dict] = []

    def mv(q, t):
        px = C[t, q["j"]]
        return q["shares"] * (px if np.isfinite(px) else lastc[t, q["j"]])

    def sell(q, t, px, frac, reason, stop_order):
        """Sell ``frac`` of the original shares (None = all that is left) at ``px``."""
        nonlocal cash
        sh = q["shares"] if frac is None else min(q["shares0"] * frac, q["shares"])
        cost = sh * px * (c_stop if stop_order else c_mkt)
        cash += sh * px - cost
        q["pnl"] += sh * (px - q["px"]) - cost
        q["costs"] += cost
        q["shares"] -= sh
        if frac is None or q["shares"] < 1e-12:
            q.update(exit=t, reason=reason, exit_px=px)
            trades.append(q)
            last_exit[q["j"]] = t
            del pos[q["j"]]

    def stop_reason(q):
        return q["stop_kind"]

    for t in range(T):
        # 1. open positions: gap through the stop, flagged exits, stop, partial target
        for j in list(pos):
            q = pos[j]
            o, h, lo = O[t, j], H[t, j], L[t, j]
            if not np.isfinite(o):
                q["stale"] += 1
                if q["stale"] > p["max_stale"]:
                    sell(q, t, float(lastc[t, j]), None, "no data", False)
                continue
            q["stale"] = 0
            if o <= q["stop"]:
                sell(q, t, float(o), None, stop_reason(q), True)
            elif q["exit_open"]:
                sell(q, t, float(o), None, q["exit_open"], False)
            elif lo <= q["stop"]:
                sell(q, t, float(q["stop"]), None, stop_reason(q), True)
            elif p["partial"] and not q["partial"] and h >= q["target"]:
                q["partial"] = True
                sell(q, t, float(max(o, q["target"])), p["partial_frac"], "partial", False)
                if q["px"] > q["stop"]:
                    q["stop"], q["stop_kind"] = q["px"], "breakeven"
        # 2. entries: buy-stops decided at the close of t-1, by momentum rank
        gross_now = sum(abs(mv(q, t - 1)) for q in pos.values()) if t else 0.0
        for od in sorted(pending, key=lambda x: -x["prio"]):
            j = od["j"]
            if j in pos or (od["key"] is not None and od["key"] in used):
                continue
            if t - last_exit.get(j, -10**6) < p["cooldown"]:
                continue
            o, h, lo = O[t, j], H[t, j], L[t, j]
            a = atr[t - 1, j]
            if not (np.isfinite(o) and np.isfinite(a) and a > 0):
                continue
            if h < od["trig"]:
                stats["no_fill"] += 1
                continue
            fill = float(max(o, od["trig"]))
            stop = min(max(od["stop_ref"], fill - p["stop_atr"] * a),
                       fill - p["min_risk_atr"] * a)
            risk = fill - stop
            if risk <= 0:
                continue
            if len(pos) >= p["max_positions"]:
                stats["no_capacity"] += 1
                continue
            notional = min(eq_prev * p["risk_pct"] / (risk / fill), p["pos_cap"] * eq_prev,
                           p["max_gross"] * eq_prev - gross_now)
            if notional < p["min_pos"] * eq_prev:
                stats["no_capacity"] += 1
                continue
            cost = notional * c_stop
            sh = notional / fill
            cash -= notional + cost
            gross_now += notional
            q = {"j": j, "kind": od["kind"], "t_sig": t - 1, "entry": t, "px": fill,
                 "stop": stop, "stop_kind": "stop", "risk": risk, "shares": sh, "shares0": sh,
                 "pnl": -cost, "costs": cost, "partial": False, "exit_open": None, "stale": 0,
                 "hc": fill, "target": fill + p["partial_r"] * risk, "notional0": notional,
                 "eq0": eq_prev, "risk_eq": sh * risk}
            pos[j] = q
            if od["key"] is not None:
                used.add(od["key"])
            stats["filled"] += 1
            if lo <= stop:             # the bar touched trigger and stop: assume the stop
                stats["stopped_entry_day"] += 1
                sell(q, t, float(stop), None, "stop", True)
            elif p["partial"] and h >= q["target"]:
                q["partial"] = True
                sell(q, t, float(q["target"]), p["partial_frac"], "partial", False)
                q["stop"], q["stop_kind"] = max(q["stop"], q["px"]), "breakeven"
        # 3. the close: trailing stop, failure exit, trailing signal, backstop
        for j in list(pos):
            q = pos[j]
            c = C[t, j]
            if not np.isfinite(c):
                continue
            held = t - q["entry"]
            q["hc"] = max(q["hc"], c)
            if p["trail"] == "chandelier":
                a = atr[t, j]
                if np.isfinite(a):
                    new = q["hc"] - p["chandelier_atr"] * a
                    if new > q["stop"]:
                        q["stop"], q["stop_kind"] = new, "trail"
            elif held >= 1 and np.isfinite(ema20[t, j]) and c < ema20[t, j]:
                q["exit_open"] = "trail"
            if held == int(p["fail_days"]) and not q["partial"] \
                    and (c - q["px"]) / q["risk"] < p["fail_r"]:
                q["exit_open"] = "failure"
            if held >= p["max_hold"] and not q["exit_open"]:
                q["exit_open"] = "time"
        eq = cash + sum(mv(q, t) for q in pos.values())
        ret[t] = eq / eq_prev - 1
        gross[t] = sum(mv(q, t) for q in pos.values()) / eq
        npos[t] = len(pos)
        eq_prev = eq
        pending = []
        for od in orders.get(t, []):
            stats["orders"] += 1
            if od["j"] not in pos:
                pending.append(od)
    open_pos = [dict(q, exit=None, reason="open") for q in pos.values()]
    return {"ret": ret, "gross": gross, "npos": npos, "trades": trades, "open": open_pos,
            "stats": stats, "lastc": lastc}


def trade_table(sim: dict, b: Bars) -> pd.DataFrame:
    """One row per round trip: ``id, symbol, side, entry_date, exit_date, days, ret, r_multiple,
    exit_reason, setup`` (``ret`` net on the trade's own capital; open trades marked at the
    last close, reason ``open``)."""
    T = len(b.index)
    rows = []
    for q in sim["trades"] + sim["open"]:
        j = q["j"]
        pnl = q["pnl"]
        if q["reason"] == "open":
            pnl += q["shares"] * (sim["lastc"][T - 1, j] - q["px"])
        x = q["exit"] if q["exit"] is not None else T - 1
        rows.append({"symbol": b.cols[j], "side": "long",
                     "entry_date": b.index[q["entry"]].strftime("%Y-%m-%d"),
                     "exit_date": b.index[x].strftime("%Y-%m-%d"), "days": int(x - q["entry"]),
                     "ret": pnl / q["notional0"], "r_multiple": pnl / q["risk_eq"],
                     "exit_reason": q["reason"], "setup": q["kind"],
                     "weight": q["notional0"] / q["eq0"]})
    df = pd.DataFrame(rows, columns=["symbol", "side", "entry_date", "exit_date", "days", "ret",
                                     "r_multiple", "exit_reason", "setup", "weight"])
    df = df.sort_values(["entry_date", "symbol"]).reset_index(drop=True)
    df.insert(0, "id", np.arange(1, len(df) + 1))
    return df


# ------------------------------------------------------------------------ one run
def daily_rf(rates: pd.Series | None, index: pd.DatetimeIndex) -> np.ndarray:
    """Daily T-bill return (3-month bill rate, % p.a., /252) on ``index``; zeros if no rates."""
    if rates is None or len(rates) == 0:
        return np.zeros(len(index))
    return (rates.reindex(index, method="ffill").fillna(0.0).to_numpy(float) / 100 / 252)


def run_swing(b: Bars, members: np.ndarray, bench: np.ndarray, p: dict,
              rates: pd.Series | None = None) -> dict:
    """Features, orders, simulation, and the return series.

    ``ret``: idle cash earns the T-bill rate. ``ret_bench_idle``: idle cash sits in the
    benchmark instead. ``ret_cash0``: idle cash earns nothing. Cash weight at the start of day t
    is one minus the previous close's gross exposure."""
    F = features(b, members, bench, p)
    orders = build_orders(b, F, bench, p)
    sim = simulate(b, p, orders)
    idx = b.index
    cw = 1.0 - _shift(sim["gross"][:, None], 1)[:, 0]
    cw = np.where(np.isfinite(cw), cw, 1.0)
    br = np.r_[0.0, bench[1:] / bench[:-1] - 1]
    br = np.nan_to_num(br)
    r0 = sim["ret"]
    out = {
        "ret": pd.Series(r0 + cw * daily_rf(rates, idx), idx),
        "ret_cash0": pd.Series(r0, idx),
        "ret_bench_idle": pd.Series(r0 + cw * br, idx),
        "exposure": pd.Series(sim["gross"], idx),
        "n_pos": pd.Series(sim["npos"], idx),
        "trades": trade_table(sim, b), "stats": sim["stats"], "features": F, "orders": orders,
    }
    return out


# -------------------------------------------------------------------- benchmarks
def equal_weight(b: Bars, members: np.ndarray) -> pd.Series:
    """Daily equal-weight return of the point-in-time members (membership at the previous
    close, daily rebalanced, no costs); a basket, so it shows no single stock's price."""
    with np.errstate(invalid="ignore", divide="ignore"):
        r = b.C / _shift(pd.DataFrame(b.C).ffill(limit=5).to_numpy(float), 1) - 1
    m = _shift(members.astype(float), 1) > 0
    r = np.where(m & np.isfinite(r), r, np.nan)
    return pd.DataFrame(r, index=b.index).mean(axis=1).fillna(0.0)


def momentum_hold(b: Bars, F: dict, k: int, rates: pd.Series | None = None,
                  cost_bps: float = 5.0, cost_mult: float = 1.0, leaders_only: bool = False
                  ) -> dict:
    """Control: hold the top-``k`` by composite momentum (among eligible members; with
    ``leaders_only`` among the leader mask), equal weight, rebalanced at the last close of each
    month; costs on turnover; cash (if fewer than ``k`` qualify) earns the T-bill rate."""
    C = F["lastc"]
    T, N = C.shape
    idx = b.index
    ends = np.flatnonzero(np.r_[idx.month[1:] != idx.month[:-1], False])
    rf = daily_rf(rates, idx)
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.nan_to_num(b.C / _shift(C, 1) - 1)
    ret, expo = np.zeros(T), np.zeros(T)
    w = np.zeros(N)                    # weights at the previous close
    tgt = np.zeros(N)
    nxt = {int(e): None for e in ends}
    for t in range(T):
        # earn day t's return on yesterday's weights, then drift
        gross_ret = float(w @ R[t])
        ret[t] = gross_ret + (1 - w.sum()) * rf[t]
        if w.sum() > 0:
            w = w * (1 + R[t]) / (1 + ret[t])
        expo[t] = w.sum()
        if t in nxt:
            sc = np.where(F["leader"][t] if leaders_only else F["elig"][t], F["rank"][t], -np.inf)
            sc = np.where(np.isfinite(F["rank"][t]), sc, -np.inf)
            top = np.argsort(-sc)[:k]
            top = top[np.isfinite(sc[top])]
            tgt = np.zeros(N)
            tgt[top] = 1.0 / k
            ret[t] -= cost_mult * cost_bps / 1e4 * np.abs(tgt - w).sum()
            w = tgt
            expo[t] = w.sum()
    return {"ret": pd.Series(ret, idx), "exposure": pd.Series(expo, idx)}
