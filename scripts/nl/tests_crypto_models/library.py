"""The library of the search: 20 measures over four windows, at 00:00 UTC, and the signals of the
map that a find is compared with.

Bars: 5 minutes for the window of 4 hours, 1 hour for the others. The windows of 1, 7 and 28 days
are put together from sums by day; the window of 4 hours is read from the last 48 bars of the day.
``until`` cuts a world off, so that the search cannot read a year it is not allowed to see.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import Bars, World

from .evaluate import neutral
from .features import Grid, Perp, inflated, own_volatility, past, premium, ranks, rolled, share
from .settings import CONFIG

S = CONFIG["search"]
MEASURES = ("ret", "ret_beta", "place", "vol", "rising", "largest_bar", "volume", "trades",
            "trade_size", "imb", "imb_beyond_ret", "response", "absorption", "top_volume",
            "illiquidity", "funding", "oi_change", "ratio_change", "perp_imb", "perp_over_spot")
OF_VOLUME = ("volume", "trades", "trade_size", "imb", "imb_beyond_ret", "response", "absorption",
             "top_volume", "illiquidity", "perp_imb")
NAMES = [f"{m}_{n}h" for m in MEASURES for n in S["windows"]]
FINE = 48                                   # bars of 5 minutes in the shortest window


# ------------------------------------------------------------------------------- a cut-off world
class Until:
    """A source of 5-minute bars that refuses every row from ``stop`` on."""

    def __init__(self, src, stop: int):
        self.src, self.stop = src, stop
        self.cols, self.times, self.names = src.cols, src.times[:stop], src.names

    def load(self, first: int, stop: int) -> dict:
        if stop > self.stop:
            raise ValueError("a row after the end of the search was asked for")
        return self.src.load(first, stop)


def until(w: World, end) -> World:
    """The world as it was at the end of day ``end``: every table is cut, the universe is computed
    again from what is left."""
    out, stop = copy.copy(w), pd.Timestamp(end) + pd.Timedelta(days=1)
    for name in ("spot", "um"):
        b = getattr(w, name)
        if b is None:
            continue
        n = int(np.searchsorted(b.times, stop, side="right"))
        new = copy.copy(b)
        new._cache = {}
        new.times = b.times[:n]
        for k in ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding",
                  "outage"):
            x = getattr(b, k)
            setattr(new, k, None if x is None else x[:n].copy())
        new.more = {k: v[:n].copy() for k, v in b.more.items()}
        setattr(out, name, new)
    for name, b in (("short", out.um), ("fine_spot", out.spot)):
        src = getattr(w, name)
        setattr(out, name, None if src is None or b is None else Until(src, 12 * len(b.times)))
    out.rf, out.usdt = (None if x is None else x.loc[:pd.Timestamp(end)] for x in (w.rf, w.usdt))
    out.universe, out.notes = {}, {}
    return out


# ------------------------------------------------------------------------- sums of bars by window
def _parts(o: dict) -> dict:
    """Per bar: what the measures add up. ``o``: close, before (last close), high, low, quote, buy,
    traded; any shape."""
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.log(o["close"] / o["before"])
    r = np.where(o["traded"] & np.isfinite(r), r, 0.0).astype(np.float64)
    q, net = o["quote"].astype(np.float64), 2.0 * o["buy"] - o["quote"]
    fell = r < 0
    return {"n": o["traded"].astype(float), "up": (r > 0).astype(float), "r": r, "rr": r * r,
            "size": np.abs(r), "q": q, "net": net, "nn": net * net, "rn": r * net,
            "q_fell": q * fell, "net_fell": net * fell}


def _from_sums(s: dict, largest: np.ndarray, bars: int) -> dict:
    """Measures from sums over a window of ``bars`` bars."""
    with np.errstate(invalid="ignore", divide="ignore"):
        n = float(bars)
        var = (s["rr"] - s["r"] ** 2 / n) / (n - 1)
        slope = (s["rn"] - s["r"] * s["net"] / n) / (s["nn"] - s["net"] ** 2 / n)
        out = {"vol": np.sqrt(np.maximum(var, 0)), "rising": s["up"] / s["n"],
               "largest_bar": largest / s["size"], "imb": s["net"] / s["q"],
               "response": slope * s["q"], "absorption": s["net_fell"] / s["q_fell"],
               "illiquidity": s["size"] / s["q"]}
    return {k: np.where(np.isfinite(v), v, np.nan) for k, v in out.items()}


def _top_volume(high, low, quote) -> np.ndarray:
    """Share of the volume in the top fifth of the window's range; each bar's volume lies evenly
    between its low and high. Bars on the first axis."""
    ok = np.isfinite(high) & np.isfinite(low)
    hi, lo = np.where(ok, high, -np.inf).max(axis=0), np.where(ok, low, np.inf).min(axis=0)
    high, low, quote = (np.where(ok, x, 0.0) for x in (high, low, quote))
    with np.errstate(invalid="ignore", divide="ignore"):
        line = hi - 0.2 * (hi - lo)
        part = np.where(high > low, (high - np.maximum(low, line)) / (high - low), high >= line)
        got = (np.clip(part, 0, 1) * quote).sum(axis=0) / quote.sum(axis=0)
    return np.where(hi > lo, got, np.nan)


def _by_day(b: Bars, rows: np.ndarray) -> dict[int, dict]:
    """Measures over 1, 7 and 28 days that end at midnight."""
    level = b.level
    before = np.vstack([np.full((1, b.n), np.nan, dtype=np.float32), level[:-1]])
    days, day = len(b.times) // 24, rows // 24

    def cut(x):
        return x[: 24 * days].reshape(days, 24, b.n)
    p = _parts({"close": b.close, "before": before, "quote": b.quote, "buy": b.buy,
                "traded": b.traded})
    top = cut(p["size"]).max(axis=1)
    p = {k: np.vstack([np.zeros((1, b.n)), np.cumsum(cut(v).sum(axis=1), axis=0)])
         for k, v in p.items()}
    out = {}
    for hours in S["windows"][1:]:
        n = hours // 24
        s = {k: v[day + 1] - v[np.maximum(day + 1 - n, 0)] for k, v in p.items()}
        got = _from_sums(s, rolled(top, n, True)[day], hours)
        got["top_volume"] = np.stack([_top_volume(
            b.high[max(r + 1 - hours, 0): r + 1], b.low[max(r + 1 - hours, 0): r + 1],
            b.quote[max(r + 1 - hours, 0): r + 1]) for r in rows])
        for v in got.values():
            v[day + 1 < n] = np.nan
        out[hours] = got
    return out


def _last_hours(src, rows: np.ndarray, coins: int, name: str) -> dict:
    """The same over the last 4 hours of 5-minute bars (all NaN without a source)."""
    out: dict = {}
    if src is None:
        return out
    cols = np.asarray(src.cols)
    for t, row in enumerate(rows):
        stop = 12 * (row + 1)
        x = src.load(stop - FINE - 12, stop)                 # an hour more, for the first close
        close = wd.forward_fill(np.array(x["close"]))
        o = {"close": np.asarray(x["close"])[12:], "before": close[11:-1],
             "quote": np.nan_to_num(x["quote"])[12:], "buy": np.nan_to_num(x["buy"])[12:],
             "traded": np.nan_to_num(x["trades"])[12:] > 0}
        p = _parts(o)
        got = _from_sums({k: v.sum(axis=0) for k, v in p.items()}, p["size"].max(axis=0), FINE)
        if name == "spot":
            got["top_volume"] = _top_volume(np.asarray(x["high"])[12:], np.asarray(x["low"])[12:],
                                            o["quote"])
        for k, v in got.items():
            out.setdefault(k, np.full((len(rows), coins), np.nan))[t, cols] = v
    return out


# --------------------------------------------------------------------------------- the 80 features
def build(g: Grid) -> dict[str, np.ndarray]:
    """name -> midnights x coins. The midnights are ``g.moments(24)``."""
    k = g.moments(24)
    w, b, r, day, use = g.w, g.b, g.rows[k], g.day[k], g.use[k]
    d = w.days_of(b)
    days = BASE["eligible"]["days"]
    usual_trades = wd.rolling_median(d.trades, days, days)[day]
    usual_volume = g.u.median_day[day]
    long = _vol_60(b, r)
    own = _by_day(b, r) | {S["windows"][0]: _last_hours(w.fine_spot, r, b.n, "spot")}
    perp = Perp(w, r)
    perps = _perp_measures(w, perp)
    quote, trades = np.nan_to_num(b.quote), np.nan_to_num(b.trades)
    out, fair = {}, use & ~inflated(g, k)
    for n in S["windows"]:
        m = own[n]
        none = np.full(use.shape, np.nan)
        x = {"ret": past(b.level, r, n)}
        x["ret_beta"] = x["ret"] - g.beta[k] * rd.market_mean(x["ret"], use)[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            hi, lo = rolled(b.high, n, True)[r], rolled(b.low, n, False)[r]
            x["place"] = (b.level[r] - lo) / np.where(hi > lo, hi - lo, np.nan)
            per = 12 if n == S["windows"][0] else 1           # bars an hour
            x["vol"] = m.get("vol", none) * np.sqrt(per) / long
            q, t = _window_sum(quote, r, n), _window_sum(trades, r, n)
            x["volume"] = q / (usual_volume * n / 24)
            x["trades"] = t / (usual_trades * n / 24)
            x["trade_size"] = (q / t) / (usual_volume / usual_trades)
        for name in ("rising", "largest_bar", "imb", "response", "absorption", "top_volume",
                     "illiquidity"):
            x[name] = m.get(name, none)
        x["imb_beyond_ret"] = neutral(x["imb"], fair & np.isfinite(x["ret"]),
                                      [ranks(x["ret"], use)])
        x["perp_imb"] = perps["imb", n] - _spot_imbalance(b, r, n)
        for name in ("funding", "oi_change", "ratio_change", "perp_over_spot"):
            x[name] = perps[name, n]
        out |= {f"{name}_{n}h": np.where(fair if name in OF_VOLUME else use, x[name], np.nan
                                         ).astype(np.float32) for name in MEASURES}
    return {name: out[name] for name in NAMES}


def _window_sum(x: np.ndarray, rows: np.ndarray, n: int) -> np.ndarray:
    return np.stack([x[max(r + 1 - n, 0): r + 1].sum(axis=0, dtype=float) for r in rows])


def _spot_imbalance(b: Bars, rows: np.ndarray, n: int) -> np.ndarray:
    return share(_window_sum(np.nan_to_num(b.buy), rows, n),
                 _window_sum(np.nan_to_num(b.quote), rows, n))


def _vol_60(b: Bars, rows: np.ndarray) -> np.ndarray:
    return own_volatility(b, rows, 60 * 24, 30 * 24) / np.sqrt(24)


def _perp_measures(w: World, p: Perp) -> dict:
    out = {}
    for n in S["windows"]:
        out["imb", n] = p.at(lambda k, n=n: _spot_imbalance(p.b, k, n))
        out["funding", n] = p.at(lambda k, n=n: _window_sum(np.nan_to_num(p.b.funding), k, n) / n)
        for name, table in (("oi_change", "oi"), ("ratio_change", "ls_all")):
            out[name, n] = p.at(lambda k, n=n, table=table: past(p.b.more[table], k, n))
    if p.b is None:
        return out | {("perp_over_spot", n): np.full((len(p.rows), p.n), np.nan)
                      for n in S["windows"]}
    # mean premium over the hours of the window, from all hours of the perpetual tables
    hours = np.arange(p.shift, min(len(w.spot.times), p.shift + len(p.b.times)))
    each = np.full((len(w.spot.times), p.n), np.nan, dtype=np.float32)
    q = Perp(w, hours)
    each[hours] = premium(w.spot.level[hours], q.at(lambda k: p.b.level[k]))
    rows = p.rows + p.shift
    for n in S["windows"]:
        s, c = (_window_sum(x, rows, n) for x in (np.nan_to_num(each), np.isfinite(each)))
        with np.errstate(invalid="ignore", divide="ignore"):
            out["perp_over_spot", n] = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    return out


# --------------------------------------------------------------------------- signals of the map
def map_signals(g: Grid) -> dict[str, np.ndarray]:
    """The simple signals that choose coins in cells of ``crypto_map``, at midnight: T2, T3, B1, B4
    and K6. Events and drawn tables are no ranking of all coins and are left out."""
    k = g.moments(24)
    b, r, day, d = g.b, g.rows[k], g.day[k], g.w.days_of(g.b)
    btc, out = b.col(g.w.code(BASE["bitcoin"])), {}
    for n in (4, 24, 72, 168, 336, 672, 1344):
        out[f"T past return {n}h"] = past(b.level, r, n)
    for n in (168, 672):
        x = out[f"T past return {n}h"]
        out[f"T3 against Bitcoin {n}h"] = x - g.u.beta_btc[day] * x[:, [btc]]
    for n in (4, 24, 168, 672):
        out[f"B1 imbalance {n}h"] = _spot_imbalance(b, r, n)
    p = Perp(g.w, r)
    out["B4 all-account ratio"] = p.at(lambda q: p.b.more["ls_all"][q])
    with np.errstate(invalid="ignore", divide="ignore"):
        out["B4 top over all"] = p.at(lambda q: p.b.more["ls_top"][q]) / out["B4 all-account ratio"]
        each = np.where(d.quote > 0, np.abs(d.past(1)) / d.quote, np.nan)
    out["B4 funding 72h"] = p.at(lambda q: _window_sum(np.nan_to_num(p.b.funding), q, 72))
    out["K6 illiquid"] = pd.DataFrame(each).rolling(30, min_periods=25).mean().to_numpy()[day]
    out["K6 lottery"] = rolled(d.past(1), 28, True)[day]
    return out
