# ruff: noqa: E501
"""crypto-r06 step 1 (version 2), recomputed by the checker from the plan alone: the queue at the best price.

Own code; of the desk's scripts only the checker's own r06_check.py is imported. Readings of the open
sentences (numbers "R n" below): notes/crypto-r06_checker_queue.md.

    python r06_check_queue.py test      made-up books, results worked out by hand
    python r06_check_queue.py bars      the bar costs of the ranking's orders (step 0 with and without the change)
    python r06_check_queue.py run [i n] read the reduced trades and quotes, one coin-day at a time (resumable;
                                        "i n": only every n-th coin-day from i, for two processes)
    python r06_check_queue.py report    theta, the figure, the gate; only after `run`

Prices are held as whole numbers of 1e-10, so that "at our price" is an exact comparison. A sale is a
purchase with all prices negated.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r06_check as s0  # noqa: E402  the checker's own step 0

REPO = HERE.parents[3]
STORE = Path(os.environ["QUANTDESK_STORE"])
DRAW = REPO / "docs/research/center/departments/crypto/notes/crypto-r06_draw.csv"
TRADES = (
    Path(os.environ.get("R06_ROOT") or STORE / "ext/cr_binance_trades")
    / "reduced/data/futures/um/daily"
)
OUT = Path(os.environ.get("R06_OUT") or STORE / "nl_results/center/crypto/patient_check")

SCALE = 10**10
MAKE, TAKE, NO_HS = 2e-4, 5e-4, 20e-4
SEC, DELAY, WINDOW, FIRST_QUOTE = 1000, 1000, 250, 10_000
FIVE, HOUR, DAY = 300_000, 3_600_000, 86_400_000
MOMENTS = 276
SIZES = (1000, 5000)
INF = np.iinfo(np.int64).max // 4
# other readings, only to attribute a gap between two builds; they decide nothing
OPT = {"take_at_limit": False, "f5_move_any": False, "init_window": False, "window": WINDOW}


def units(x):
    return np.rint(np.asarray(x, float) * SCALE).astype(np.int64)


# ------------------------------------------------------------------------------ one side of one coin-day


class Side:
    """The book as one side of it sees it. own = best price of our side, oth = best of the other, both
    mirrored for a sale so that higher own = better price than a lower one; forced = trades that eat our queue."""

    def __init__(self, s, t, own, ownq, oth, tt, px, qty, forced):
        self.s, self.t, self.own, self.ownq, self.oth = s, t, own, ownq, oth
        self.tt, self.px, self.qty, self.forced = tt, px, qty, forced

    def at(self, time):
        """Row of the last quote with time <= `time` (R1, R3), or -1."""
        return int(np.searchsorted(self.t, time, "right")) - 1

    def price(self, v):
        return self.s * v / SCALE


def sides(q, tr):
    """q, tr: dicts of arrays in time order; prices already in units."""
    buy = Side(1, q["t"], q["bid"], q["bq"], q["ask"], tr["t"], tr["px"], tr["qty"], tr["bm"])
    sell = Side(-1, q["t"], -q["ask"], q["aq"], -q["bid"], tr["t"], -tr["px"], tr["qty"], ~tr["bm"])
    return buy, sell


# ------------------------------------------------------------------------------ the queue


def window_caps(v, p, t_from, t_last):
    """Largest and smallest quantity shown at p within +-WINDOW of every instant in [t_from, t_last] (R8, R9),
    as piecewise-constant series: instants, upper (inf = nothing shown), lower (-inf = nothing shown)."""
    w = OPT["window"]
    lo = max(int(np.searchsorted(v.t, t_from - w, "left")) - 1, 0)
    hi = int(np.searchsorted(v.t, t_last + w, "right"))
    ts, own = v.t[lo:hi], v.own[lo:hi]
    shown = np.where(own == p, v.ownq[lo:hi], np.where(own < p, 0.0, -1.0))  # -1 = level not shown
    start = np.ones(len(shown), bool)
    start[1:] = shown[1:] != shown[:-1]
    ts, shown = ts[start], shown[start]  # runs of the same quantity
    nxt = np.empty_like(ts)
    nxt[:-1] = ts[1:]
    nxt[-1] = v.t[hi] if hi < len(v.t) else INF
    b = np.unique(np.concatenate([[t_from], ts - w, nxt[nxt < INF] + w + 1]))
    b = b[(b >= t_from) & (b <= t_last)]
    a = np.searchsorted(nxt, b - w, "left")
    z = np.searchsorted(ts, b + w, "right")
    idx = np.column_stack([a, z]).ravel()
    big = np.maximum.reduceat(np.append(shown, -1.0), idx)[::2]
    small = np.minimum.reduceat(np.append(np.where(shown < 0, np.inf, shown), np.inf), idx)[::2]
    upper = np.where(big < 0, np.inf, big)
    lower = np.where(np.isinf(small), -np.inf, small)
    change = np.ones(len(b), bool)
    change[1:] = (upper[1:] != upper[:-1]) | (lower[1:] != lower[:-1])
    return b[change], upper[change], lower[change]


def queue(v, p, ta, t_last, most):
    """Those ahead of us after all trades at our price in (ta, t_last], not floored at zero: minus this
    number is what has reached us. Returns (cautious, proportional)."""
    j1, j2 = np.searchsorted(v.tt, [ta, t_last], "right")
    hit = (
        np.flatnonzero((v.px[j1:j2] == p) & v.forced[j1:j2]) + j1
    )  # R7: only forced by the other side
    if not len(hit):
        return np.inf, np.inf
    ia = v.at(ta)
    if v.own[ia] <= p:
        ahead = float(v.ownq[ia]) if v.own[ia] == p else 0.0
        t_from = ta
    else:  # our level is not shown on arrival (R12)
        end = v.at(t_last) + 1
        seen = np.flatnonzero(v.own[ia:end] <= p)
        if not len(seen):
            return np.inf, np.inf
        k = ia + int(seen[0])
        t_from = max(ta, int(v.t[k]))
        ahead = float(v.ownq[k]) if v.own[k] == p else 0.0
        if OPT["init_window"]:
            z = v.at(t_from + OPT["window"]) + 1
            ahead = float(np.where(v.own[k:z] == p, v.ownq[k:z], 0.0).max())
        hit = hit[v.tt[hit] > t_from]
        if not len(hit):
            return np.inf, np.inf
    times, sizes = v.tt[hit].tolist(), v.qty[hit].tolist()
    b, upper, lower = window_caps(v, p, t_from, times[-1])
    b, upper, lower = b.tolist(), upper.tolist(), lower.tolist()
    x, a, level, i, n = ahead, ahead, ahead, 0, len(b)
    for time, q in zip(times, sizes, strict=True):
        while i < n and b[i] < time:  # at equal times the trade comes first
            u, w = upper[i], lower[i]
            if u < x:
                x = u
            if u < level:  # cancellations: from before and behind in proportion (R11)
                if a > 0:
                    a *= u / level
                level = u
            if w > level:  # new orders join behind
                level = w
            i += 1
        x -= q
        a -= q
        level = max(level - q, 0.0)
        if i and lower[i - 1] > level:  # the window still shows more: they joined behind
            level = lower[i - 1]
        if x <= -most:  # the cautious queue has filled us whole, so has the kinder one
            break
    return x, min(a, x)


def rest(v, p, ta, end, ours):
    """An order at p that did not take, from its arrival ta to end. ours = list of quantities (coins).
    Returns filled quantity (cautious), filled (proportional), filled by H2 (cautious)."""
    j1, j2 = np.searchsorted(v.tt, [ta, end], "right")
    below = v.px[j1:j2] < p  # R7: any trade beyond our price
    t_beyond = int(v.tt[j1 + np.argmax(below)]) if below.any() else INF
    i1, i2 = v.at(ta) + 1, v.at(end) + 1
    met = v.oth[i1:i2] <= p  # H2 (R13)
    t_h2 = int(v.t[i1 + np.argmax(met)]) if met.any() else INF
    if t_beyond < INF and t_beyond <= t_h2:
        return list(ours), list(ours), [False] * len(ours)
    x, a = queue(v, p, ta, min(end, t_h2), max(ours))
    caut = [float(np.clip(-x, 0, o)) for o in ours]
    kind = [float(np.clip(-a, 0, o)) for o in ours]
    if t_h2 < INF:
        h2 = [c < o * (1 - 1e-12) for c, o in zip(caut, ours, strict=True)]
        return list(ours), list(ours), h2
    return caut, kind, [False] * len(ours)


def cost_of(v, price_units, mid, fee):
    return v.s * (v.price(price_units) / mid - 1) + fee


def f2(v, t0, t_eff):
    """One order left standing for the hour. Costs are fractions of the middle price at the moment."""
    i0 = v.at(t_eff)
    p = int(v.own[i0])
    mid = (v.price(int(v.own[i0])) + v.price(int(v.oth[i0]))) / 2
    ta, end = t_eff + DELAY, t0 + HOUR
    ia = v.at(ta)
    ie = v.at(end)
    last = int(v.oth[ie])
    bid_end, ask_end = v.price(int(v.own[ie])), v.price(last)
    miss = cost_of(v, last, mid, TAKE)
    out = {
        "mid": mid,
        "takes": bool(v.oth[ia] <= p),
        "miss": miss,
        "run_bp": 1e4 * v.s * ((bid_end + ask_end) / 2 / v.price(p) - 1),
        "h2": False,
    }
    out["make"] = cost_of(v, p, mid, MAKE)
    if out["takes"]:
        price = p if OPT["take_at_limit"] else int(v.oth[ia])  # R4
        c = cost_of(v, price, mid, TAKE)
        for size in SIZES:
            out[f"cost{size}"] = out[f"cost{size}k"] = c
            out[f"fill{size}"] = out[f"fill{size}k"] = 1.0
        out.update(touch=c, beyond=c, touched=False, through=False, doubt=False)
        return out
    ours = [size / v.price(p) for size in SIZES]  # R5
    caut, kind, h2 = rest(v, p, ta, end, ours)
    for size, o, c, k in zip(SIZES, ours, caut, kind, strict=True):
        for tag, got in (("", c), ("k", k)):
            f = got / o
            out[f"fill{size}{tag}"] = f
            out[f"cost{size}{tag}"] = f * out["make"] + (1 - f) * miss
    out["h2"] = h2[0]
    j1, j2 = np.searchsorted(v.tt, [ta, end], "right")
    px = v.px[j1:j2]
    out["touched"] = bool((px <= p).any())  # R16
    out["through"] = bool((px < p).any())
    out["touch"] = out["make"] if out["touched"] else miss
    out["beyond"] = out["make"] if out["through"] else miss
    out["doubt"] = out["touched"] and not out["through"]
    return out


def f5(v, t0, t_eff):
    """Looked at every five minutes, moved only if the best price is another than ours. USD 1,000, cautious."""
    i0 = v.at(t_eff)
    p = int(v.own[i0])
    mid = (v.price(p) + v.price(int(v.oth[i0]))) / 2
    total = SIZES[0] / v.price(p)
    left, cost, ta, end, moves = total, 0.0, t_eff + DELAY, t0 + HOUR, 0

    def take(p, ta):
        ia = v.at(ta)
        if v.oth[ia] <= p:
            return cost_of(v, p if OPT["take_at_limit"] else int(v.oth[ia]), mid, TAKE)
        return None

    c = take(p, ta)
    if c is not None:
        return c, 0
    for k in range(1, 12):
        look = t0 + k * FIVE
        now = int(v.own[v.at(look)])
        if not (now > p or (OPT["f5_move_any"] and now != p)):  # R15
            continue
        got = rest(v, p, ta, look + DELAY, [left])[0][0]
        cost += got / total * cost_of(v, p, mid, MAKE)
        left -= got
        if left <= total * 1e-12:
            return cost, moves
        p, ta, moves = now, look + DELAY, moves + 1
        c = take(p, ta)
        if c is not None:
            return cost + left / total * c, moves
    got = rest(v, p, ta, end, [left])[0][0]
    cost += got / total * cost_of(v, p, mid, MAKE)
    cost += (left - got) / total * cost_of(v, int(v.oth[v.at(end)]), mid, TAKE)
    return cost, moves


# ------------------------------------------------------------------------------ the bars


def bar_cost(o, h, lo, c, trades, past, side, hs, renew, change=True):
    """Step 0 on the bars from the moment on (o, h, lo, c, trades) with the 288 bars before (dict `past`).
    Returns None (order left out) or kind and strict cost, fraction of the reference."""
    traded = past["trades"] > 0
    if not traded.any():
        return None
    last_before = past["close"][traded][-1]
    live = (trades > 0) & np.isfinite(o)
    if not live[:12].any():
        return None
    first = int(np.argmax(live))
    ref = o[first]
    step = s0.tick(past["open"], past["high"], past["low"], past["close"])
    before, x = np.empty(12), last_before
    for k in range(12):
        before[k] = x
        if live[k]:
            x = c[k]
    out = {"ref": ref, "step": step}
    for reading in ("kind", "strict"):
        cost = None
        for k in range(12):
            if not live[k]:
                continue
            limit = (before[k] if renew else last_before) * (1 - side * hs)
            gap = (renew or k == first) and side * (o[k] - limit) < 0
            if gap and change:  # R18: takes at the open, half-spread, 5 bp
                cost = side * (o[k] * (1 + side * hs) / ref - 1) + TAKE
                break
            passed = side * (limit - (lo[k] if side > 0 else h[k]))
            need = 0.0 if reading == "kind" else max(step, 1e-4 * limit) * (1 - 1e-6)
            if passed >= need:
                cost = side * ((o[k] if gap else limit) / ref - 1) + MAKE
                break
        if cost is None:
            rest_ = np.flatnonzero(live[12:])
            price = o[12 + rest_[0]] if len(rest_) else c[live][-1]
            cost = side * (price * (1 + side * hs) / ref - 1) + TAKE
        out[reading] = cost
    return out


class Window:
    """The bars of one contract around one moment."""

    def __init__(self, bars, j, b0):
        self.past = bars.cut(j, b0 - 288, b0)
        span = 600
        while True:
            nxt = bars.cut(j, b0, b0 + span)
            live = (nxt["trades"] > 0) & np.isfinite(nxt["open"])
            if (len(live) > 12 and live[12:].any()) or b0 + span >= s0.NBAR:
                break
            span *= 4
        self.nxt = nxt

    def cost(self, side, hs, renew, change=True):
        n = self.nxt
        return bar_cost(
            n["open"],
            n["high"],
            n["low"],
            n["close"],
            n["trades"],
            self.past,
            side,
            hs,
            renew,
            change,
        )


def quote_volume():
    return np.load(s0.DEV / "um_5/quote.npy", mmap_mode="r")


def ranking_bars():
    """The ranking's own orders of all days with kind and strict of F2 and F5, with the change (stored)."""
    path = OUT / "ranking.parquet"
    if path.exists():
        return pd.read_parquet(path)
    days, w, t, bars, o, left, offset = s0.build()
    vol = quote_volume()
    rows = []
    for x in o.itertuples():
        day = int(offset[x.d])
        win = Window(bars, x.j5, day * 288 + 12)
        r = {
            "day": x.day,
            "size": x.size,
            "third": x.third,
            "side": x.side,
            "hs": x.h,
            "step_bp": x.step_bp,
            "turnover": float(np.nansum(vol[x.j5, day * 288 : (day + 1) * 288])),
            "coin": x.coin,
        }
        for name, renew in (("f2", False), ("f5", True)):
            for change, tag in ((True, ""), (False, " old")):
                got = win.cost(x.side, x.h, renew, change)
                for reading in ("kind", "strict"):
                    r[f"{name} {reading}{tag}"] = 1e4 * got[reading]
        rows.append(r)
    out = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path)
    return out


def check_bars():
    o = ranking_bars()
    print("orders", len(o))
    for col in (
        "f2 kind old",
        "f2 strict old",
        "f5 kind old",
        "f5 strict old",
        "f2 kind",
        "f2 strict",
        "f5 kind",
        "f5 strict",
    ):
        print(f"  {col}: {np.average(o[col], weights=o['size']):.3f}")


# ------------------------------------------------------------------------------ one coin-day


def draw():
    d = pd.read_csv(DRAW)
    return d[d.quotes.astype(str) == "True"].reset_index(drop=True)


def read_tables(symbol, day):
    def path(kind):
        return TRADES / kind / symbol / f"{symbol}-{kind}-{day}.parquet"

    def col(table, name):
        return table.column(name).to_numpy()

    a = pq.read_table(path("aggTrades"), columns=["time", "price", "quantity", "buyer_is_maker"])
    tr = {
        "t": col(a, "time"),
        "px": units(col(a, "price")),
        "qty": col(a, "quantity"),
        "bm": col(a, "buyer_is_maker").astype(bool),
    }
    del a
    b = pq.read_table(
        path("bookTicker"),
        columns=["transaction_time", "bid_price", "bid_qty", "ask_price", "ask_qty"],
    )
    q = {
        "t": col(b, "transaction_time"),
        "bid": units(col(b, "bid_price")),
        "bq": col(b, "bid_qty"),
        "ask": units(col(b, "ask_price")),
        "aq": col(b, "ask_qty"),
    }
    del b
    late = {}
    for name, x in (("trades", tr), ("quotes", q)):
        late[name] = int((np.diff(x["t"]) < 0).sum())
        if late[name]:
            order = np.argsort(x["t"], kind="stable")
            for k in x:
                x[k] = x[k][order]
    return q, tr, late


def fits(q, tr):
    """Trial (b) and (d): trades at or beyond the best price shown strictly before, with the quotes shifted."""
    out = {}
    for shift in (-250, -100, 0, 100, 250):
        at = np.searchsorted(q["t"] + shift, tr["t"], "left") - 1
        ok = at >= 0
        at = at[ok]
        sold, px, qty = tr["bm"][ok], tr["px"][ok], tr["qty"][ok]
        hit = np.where(sold, px <= q["bid"][at], px >= q["ask"][at])
        out[f"count {shift}"] = float(hit.mean())
        out[f"sellers {shift}"] = float(qty[sold & hit].sum() / qty[sold].sum())
        out[f"buyers {shift}"] = float(qty[~sold & hit].sum() / qty[~sold].sum())
    return out


class Context:
    """What the bars, the hourly table and the ranking say about a drawn coin-day."""

    def __init__(self):
        self.bars = s0.Bars()
        self.meta = json.loads((s0.DEV / "um_5/done.json").read_text())
        coins = pd.read_csv(s0.DEV / "coins.csv", dtype=str, keep_default_na=False)
        self.um = coins[coins.market == "um"].coin.to_numpy()
        self.um_row = {n: k for k, n in enumerate(self.um)}
        self.hs = np.load(s0.DEV / "um_60/hs.npy", mmap_mode="r")
        self.vol = quote_volume()
        self.days, _, self.r, self.t = s0.ranking()

    def name(self, symbol, day):
        a = pd.Timestamp(day)
        for name, first, last in self.meta["from"][symbol][1]:
            if pd.Timestamp(first) <= a + pd.Timedelta("1D") and pd.Timestamp(last) >= a:
                return name
        raise ValueError(f"no bars for {symbol} on {day}")

    def wanted(self, symbol, day):
        """+1 purchase wanted, -1 sale, 0 the ranking has no view (R22)."""
        d = self.days.get_loc(pd.Timestamp(day))
        for c in np.flatnonzero(self.t["have"][d]):
            if self.um[self.t["pick"][d, c]].split("/")[0] == symbol and np.isfinite(self.r[d, c]):
                return int(np.sign(self.r[d, c]))
        return 0


def start_of(t, t0):
    """When the order of the moment t0 is sent (R2): t0, the first quote of the day, or None (left out)."""
    if len(t) and t[0] <= t0:
        return t0
    if len(t) and t[0] <= t0 + FIRST_QUOTE:
        return int(t[0])
    return None


def attribution(v, t0, t_eff):
    """Readings 4, 9 and 15 taken the other way, one at a time; only to say what hangs on them."""

    def other(key, value, fn):
        was = OPT[key]
        OPT[key] = value
        try:
            return fn(v, t0, t_eff)
        finally:
            OPT[key] = was

    four = other("take_at_limit", True, f2)
    nine = other("window", 0, f2)
    return {
        "alt4": four["cost1000"],
        "alt9": nine["cost1000"],
        "alt9k": nine["cost1000k"],
        "alt15": other("f5_move_any", True, f5)[0],
    }


def one_day(symbol, day, third, ctx):
    q, tr, late = read_tables(symbol, day)
    name = ctx.name(symbol, day)
    j, um_row = ctx.bars.row[name], ctx.um_row[name]
    off = int((pd.Timestamp(day) - s0.ZERO) / pd.Timedelta(days=1))
    start = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)

    # (a) five-minute high and low of the trades against the store; (c) the longest hole
    k = (tr["t"] - start) // FIVE
    inside = (k >= 0) & (k < 288)
    g = pd.Series(tr["px"][inside] / SCALE).groupby(k[inside])
    mine = [g.max().reindex(range(288)).to_numpy(), g.min().reindex(range(288)).to_numpy()]
    stored = ctx.bars.cut(j, off * 288, (off + 1) * 288)
    same = np.ones(288, bool)
    for a, b in zip(mine, (stored["high"], stored["low"]), strict=True):
        same &= np.isclose(
            a.astype(np.float32), b.astype(np.float32), rtol=2e-7, atol=0, equal_nan=True
        )
    hole = int(np.diff(np.r_[start, np.clip(q["t"], start, start + DAY), start + DAY]).max()) / 1000

    buy, sell = sides(q, tr)
    rows, gone = [], {"no quote within 10 s": 0, "no bar": 0}
    for m in range(MOMENTS):
        t0 = start + m * FIVE
        t_eff = start_of(q["t"], t0)
        if t_eff is None:
            gone["no quote within 10 s"] += 1
            continue
        hs = float(ctx.hs[um_row, off * 24 + m // 12 - 2])  # R19
        hs = hs if np.isfinite(hs) else NO_HS
        win = Window(ctx.bars, j, off * 288 + m)
        for v in (buy, sell):
            bar2, bar5 = win.cost(v.s, hs, False), win.cost(v.s, hs, True)
            if bar2 is None:
                gone["no bar"] += 1
                continue
            row = {"m": m, "side": v.s, "hs": hs, "step_bp": 1e4 * bar2["step"] / bar2["ref"]}
            row.update(f2(v, t0, t_eff))
            row["f5"], row["f5 moves"] = f5(v, t0, t_eff)
            row.update(attribution(v, t0, t_eff))
            row.update(
                {
                    "kind": bar2["kind"],
                    "strict": bar2["strict"],
                    "kind5": bar5["kind"],
                    "strict5": bar5["strict"],
                }
            )
            rows.append(row)
    o = pd.DataFrame(rows)
    for col in [c for c in o.columns if c.startswith("cost")] + [
        "miss",
        "make",
        "touch",
        "beyond",
        "f5",
        "kind",
        "strict",
        "kind5",
        "strict5",
        "alt4",
        "alt9",
        "alt9k",
        "alt15",
    ]:
        o[col] = 1e4 * o[col]  # bp from here on
    o["day"], o["symbol"], o["third"] = day, symbol, third
    want = ctx.wanted(symbol, day)
    o["wanted"] = 0 if want == 0 else np.where(o.side == want, 1, -1)
    info = {
        "day": day,
        "symbol": symbol,
        "third": third,
        "bars_equal": float(same.mean()),
        "hole_s": hole,
        "late_trades": late["trades"],
        "late_quotes": late["quotes"],
        "left_out": gone,
        "turnover": float(np.nansum(ctx.vol[j, off * 288 : (off + 1) * 288])),
        "trade_rows": len(tr["t"]),
        "quote_rows": len(q["t"]),
    }
    info.update(fits(q, tr))
    return o, info


def run(part=0, of=1):
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = Context()
    x = draw()
    if os.environ.get("R06_DAYS"):  # try-out on made-up files
        x = x.head(int(os.environ["R06_DAYS"]))
    for n, r in enumerate(x.itertuples()):
        if n % of != part:
            continue
        stem = f"{r.day}_{r.symbol}"
        if (OUT / f"{stem}.json").exists():
            continue
        if not all(
            (TRADES / k / r.symbol / f"{r.symbol}-{k}-{r.day}.parquet").exists()
            for k in ("aggTrades", "bookTicker")
        ):
            print(f"{n + 1}/{len(x)} {stem}: files missing", flush=True)
            continue
        o, info = one_day(r.symbol, str(r.day), r.third, ctx)
        o.to_parquet(OUT / f"{stem}.parquet")
        (OUT / f"{stem}.json").write_text(json.dumps(info))
        print(f"{n + 1}/{len(x)} {stem}: {len(o)} orders", flush=True)  # no figure here


# ------------------------------------------------------------------------------ report


def ratio(o, col, kind="kind", strict="strict"):
    return float((o[col] - o[kind]).sum() / (o[strict] - o[kind]).sum())


def wmean(x, col):
    return float(np.average(x[col], weights=x["size"]))


def report():
    info = pd.DataFrame([json.loads(p.read_text()) for p in sorted(OUT.glob("20*.json"))])
    n_want = len(draw())
    print(f"coin-days done {len(info)} of {n_want}")
    out_a = info[~(info.bars_equal >= 0.99)]
    holes = info[info.hole_s > 600]
    fell = set(zip(out_a.day, out_a.symbol, strict=True)) | set(
        zip(holes.day, holes.symbol, strict=True)
    )
    print(
        f"(a) bars differ: {len(out_a)}; (c) hole over 10 min: {len(holes)}; fall out: {sorted(fell)}"
    )
    ok = info[[(d, s) not in fell for d, s in zip(info.day, info.symbol, strict=True)]]
    print(
        f"(b) middle coin-day, by quantity: sellers {ok['sellers 0'].median():.4f}, buyers {ok['buyers 0'].median():.4f}"
    )
    print(
        "(d) middle coin-day by shift (ms): "
        + "  ".join(
            f"{s}: count {ok[f'count {s}'].median():.4f} sellers {ok[f'sellers {s}'].median():.4f} buyers {ok[f'buyers {s}'].median():.4f}"
            for s in (-250, -100, 0, 100, 250)
        )
    )
    best = max((-250, -100, 100, 250), key=lambda s: ok[f"count {s}"].median())
    if ok["sellers 0"].median() < 0.90 or ok["buyers 0"].median() < 0.90:
        print("STOP: trial (b) fails; quotes and trades do not belong together")
        return
    if ok[f"count {best}"].median() - ok["count 0"].median() > 0.02:
        print(f"STOP: trial (d), a shift of {best} ms fits better by more than 2 points")
        return
    o = pd.concat(
        [pd.read_parquet(OUT / f"{d}_{s}.parquet") for d, s in zip(ok.day, ok.symbol, strict=True)],
        ignore_index=True,
    )
    left = {k: int(sum(x[k] for x in ok.left_out)) for k in ok.left_out.iloc[0]}
    print(
        f"orders {len(o)}; left out {left}; rows out of order: trades {ok.late_trades.sum()}, quotes {ok.late_quotes.sum()}"
    )
    print(
        f"takes {o.takes.mean():.4f}; in doubt (touched, not through) {o.doubt.mean():.4f}; "
        f"filled by H2 {o.h2.mean():.4f}; filled whole 1000 cautious {(o.fill1000 > 1 - 1e-9).mean():.4f}, "
        f"in part {((o.fill1000 > 0) & (o.fill1000 <= 1 - 1e-9)).mean():.4f}"
    )

    print(
        "\nMEANS of the calibration orders, bp: "
        + "  ".join(
            f"{c} {o[c].mean():.3f}"
            for c in (
                "kind",
                "strict",
                "cost1000",
                "cost5000",
                "cost1000k",
                "cost5000k",
                "touch",
                "beyond",
                "f5",
                "kind5",
                "strict5",
            )
        )
    )
    thetas = {c: ratio(o, f"cost{c}") for c in ("1000", "5000", "1000k", "5000k")}
    print(
        "THETA F2: "
        + "  ".join(f"{k} {v:+.4f}" for k, v in thetas.items())
        + "   (k = proportional)"
    )
    print(
        f"THETA of the trade readings: touched {ratio(o, 'touch'):+.4f}, one step beyond {ratio(o, 'beyond'):+.4f}"
    )
    print(f"THETA F5 (1000, cautious): {ratio(o, 'f5', 'kind5', 'strict5'):+.4f}")

    r = ranking_bars()
    K, S = wmean(r, "f2 kind"), wmean(r, "f2 strict")
    print(f"\nRANKING'S OWN ORDERS {len(r)}: kind {K:.3f}, strict {S:.3f}")
    head = {}
    for c, th in thetas.items():
        d = float((o[f"cost{c}"] - o.kind).mean())
        head[c] = K + th * (S - K)
        print(f"  {c}: figure {head[c]:.3f}   plain difference {K + d:.3f}")

    print("\nBY THIRD (common theta; bars large 4.1, middle 3.6, small 6.8; own theta beside)")
    bar3 = {"small": 6.8, "middle": 3.6, "large": 4.1}
    by_third = {}
    names = {0: "small", 1: "middle", 2: "large"}
    for c in ("1000", "5000"):
        met = 0
        for t, name in names.items():
            x = r[r.third == t]
            fig = wmean(x, "f2 kind") + thetas[c] * (wmean(x, "f2 strict") - wmean(x, "f2 kind"))
            met += round(fig, 1) <= bar3[name]
            by_third[c, name] = fig
            own = ratio(o[o.third == name], f"cost{c}")
            print(
                f"  {c} {name}: kind {wmean(x, 'f2 kind'):.3f} strict {wmean(x, 'f2 strict'):.3f} figure {fig:.3f} "
                f"(bar {bar3[name]})   own theta {own:+.4f}"
            )
        print(
            f"  {c}: whole {head[c]:.2f} at most 4.3: {round(head[c], 1) <= 4.3}; thirds met {met} of 3"
        )
    print(f"  strict {S:.2f} at most 8.7: {round(S, 1) <= 8.7}")

    # ---- ranges and the transfer tests
    o["n"] = 1.0
    o["qk"] = o.cost1000 - o.kind
    o["qk5"] = o.cost5000 - o.kind
    o["sk"] = o.strict - o.kind
    o["d1"] = o.doubt.astype(float)
    o["miss_d"] = np.where(o.doubt, o.miss - o.make, 0.0)
    minute = o.m * 5
    hour = (minute >= 30) & (minute <= 150)  # R21
    groups = {"hour": (hour, ~hour), "side": (o.wanted == 1, o.wanted == -1)}
    for g, (a, b) in groups.items():
        for tag, mask in (("a", a), ("b", b)):
            o[f"{g}_{tag}_n"] = (mask & o.doubt).astype(float)
            o[f"{g}_{tag}_f"] = np.where(mask & o.doubt, o.fill1000, 0.0)
    cols = ["n", "qk", "qk5", "sk", "d1", "miss_d"] + [
        f"{g}_{t}_{k}" for g in groups for t in "ab" for k in "nf"
    ]
    cd = o.groupby(["day", "symbol"])[cols].sum().reset_index()
    by_day = [np.flatnonzero(cd.day.to_numpy() == d) for d in sorted(cd.day.unique())]
    value = cd[cols].to_numpy()
    col = {c: k for k, c in enumerate(cols)}
    month = r.day.dt.to_period("M")
    mo = (
        r.assign(k=r["f2 kind"] * r["size"], s=r["f2 strict"] * r["size"])
        .groupby(month)[["k", "s", "size"]]
        .sum()
        .to_numpy()
    )
    rng = np.random.default_rng(20261230)

    def dearer(total, g):
        def get(c):
            return total[col[c]]

        share_a = get(f"{g}_a_f") / get(f"{g}_a_n")
        share_b = get(f"{g}_b_f") / get(f"{g}_b_n")
        return (
            (share_b - share_a) * get("d1") / get("n") * (get("miss_d") / get("d1")),
            share_a,
            share_b,
        )

    draws = {"theta": [], "figure": [], "theta5": [], "figure5": [], "hour": [], "side": []}
    for _ in range(5000):
        pick = np.concatenate(
            [
                rng.choice(by_day[i], len(by_day[i]))
                for i in rng.integers(0, len(by_day), len(by_day))
            ]
        )
        total = value[pick].sum(0)
        th = total[col["qk"]] / total[col["sk"]]
        m = mo[rng.integers(0, len(mo), len(mo))].sum(0)
        k_, s_ = m[0] / m[2], m[1] / m[2]
        draws["theta"].append(th)
        draws["figure"].append(k_ + th * (s_ - k_))
        th5 = total[col["qk5"]] / total[col["sk"]]
        draws["theta5"].append(th5)
        draws["figure5"].append(k_ + th5 * (s_ - k_))
        for g in groups:
            draws[g].append(dearer(total, g)[0])
    q = {k: np.nanquantile(v, [0.05, 0.95]) for k, v in draws.items()}
    print(
        f"\nRANGE 5 to 95%: theta 1000 {q['theta'][0]:+.4f} to {q['theta'][1]:+.4f}; "
        f"figure {q['figure'][0]:.3f} to {q['figure'][1]:.3f}"
    )

    print(
        f"RANGE 5 to 95%, USD 5,000: theta {q['theta5'][0]:+.4f} to {q['theta5'][1]:+.4f}; "
        f"figure {q['figure5'][0]:.3f} to {q['figure5'][1]:.3f}"
    )
    place = (o.cost1000 - o.touch).sum() / (o.beyond - o.touch).sum()
    print(f"PLACE of the queue between touched (0) and one step beyond (1), USD 1,000: {place:.4f}")
    print("\nATTRIBUTION ONLY (one reading the other way; decides nothing)")
    for c, label in (
        ("alt4", "4: taking order at our own price"),
        ("alt9", "9: H1 off"),
        ("alt9k", "9: H1 off, proportional"),
    ):
        th = ratio(o, c)
        print(f"  reading {label}: theta {th:+.4f}, figure {K + th * (S - K):.3f}")
    print(
        f"  reading 15: F5 moved at any difference: theta F5 {ratio(o, 'alt15', 'kind5', 'strict5'):+.4f}"
    )

    total = value.sum(0)
    worst, verdicts = 0.0, []
    print("\nTRANSFER (share the cautious queue fills of the orders in doubt)")
    for g, label in (
        ("hour", "00:30-02:30 against the rest"),
        ("side", "wanted side against the other"),
    ):
        diff, a, b = dearer(total, g)
        lo, hi = q[g]
        fails = diff > 0.5 and (lo > 0 or hi < 0)
        state = "FAILS" if fails else ("not shown" if diff > 0.5 else "carries over")
        worst = max(worst, diff)
        verdicts.append(state)
        print(
            f"  {label}: {a:.4f} (n {total[col[g + '_a_n']]:.0f}) against {b:.4f} (n {total[col[g + '_b_n']]:.0f}); "
            f"dearer by {diff:+.3f} bp, range {lo:+.3f} to {hi:+.3f}: {state}"
        )
    print(
        f"  the line H3: headline 1000 {head['1000']:.3f}, dearest {head['1000'] + worst:.3f}; "
        f"5000 {head['5000']:.3f}, dearest {head['5000'] + worst:.3f}"
    )
    judged = {c: head[c] + (worst if "FAILS" in verdicts else 0.0) for c in ("1000", "5000")}
    print(
        "  judged: "
        + ", ".join(
            f"{c} {v:.2f} ({'met' if round(v, 1) <= 4.3 else 'missed'})" for c, v in judged.items()
        )
        + f"; transfer: {verdicts}"
    )
    if worst > 0:
        for c in ("1000", "5000"):
            met = sum(round(by_third[c, n] + worst, 1) <= bar3[n] for n in bar3)
            print(f"  at the dearest, {c}: {head[c] + worst:.2f}, thirds met {met} of 3")

    d = o[o.doubt]
    third = pd.qcut(d.run_bp.rank(method="first"), 3, labels=["least", "middle", "most"])
    print(
        "\nRUNNING AWAY (orders in doubt): "
        + "; ".join(
            f"{k}: n {len(x)}, filled {x.fill1000.mean():.4f}, run {x.run_bp.mean():+.1f} bp"
            for k, x in d.groupby(third, observed=True)
        )
    )

    year_2024(o, r, ok)


def year_2024(o, r, ok):
    r24 = r[r.day.dt.year == 2024]
    coarse = o.step_bp > 1
    K, S = wmean(r24, "f2 kind"), wmean(r24, "f2 strict")
    total = r24["size"].sum()
    print(
        f"\n2024: ranking kind {K:.3f}, strict {S:.3f}; share of its trading with step above 1 bp "
        f"{r24[r24.step_bp > 1]['size'].sum() / total:.3f} (drawn orders {coarse.mean():.3f})"
    )
    for c in ("1000", "5000"):
        plain = ratio_fig = 0.0
        for mask_o, mask_r, label in (
            (coarse, r24.step_bp > 1, "coarse"),
            (~coarse, r24.step_bp <= 1, "fine"),
        ):
            x, y = o[mask_o], r24[mask_r]
            w = y["size"].sum() / total
            k_, s_ = wmean(y, "f2 kind"), wmean(y, "f2 strict")
            th, diff = ratio(x, f"cost{c}"), float((x[f"cost{c}"] - x.kind).mean())
            plain += w * (k_ + diff)
            ratio_fig += w * (k_ + th * (s_ - k_))
            print(f"  {c} {label}: theta {th:+.4f}, difference {diff:+.3f} bp, orders {len(x)}")
        jm = o[(o.day >= "2024-01-01") & (o.day <= "2024-03-31")]
        th = ratio(jm, f"cost{c}")
        print(
            f"  {c}: by the step mix plain {plain:.3f}, ratio {ratio_fig:.3f}; Jan-Mar 2024 theta {th:+.4f} "
            f"-> plain {K + float((jm[f'cost{c}'] - jm.kind).mean()):.3f}, ratio {K + th * (S - K):.3f}  (bar 4.5)"
        )
    per = (
        o.groupby(["day", "symbol"])
        .agg(hs=("hs", "mean"), step=("step_bp", "median"))
        .reset_index()
    )
    per = per.merge(ok[["day", "symbol", "turnover"]], on=["day", "symbol"])
    inside = np.ones(len(r24), bool)
    for mine, theirs in (("hs", "hs"), ("step", "step_bp"), ("turnover", "turnover")):
        lo, hi = np.percentile(per[mine], [5, 95])
        one = (r24[theirs] >= lo) & (r24[theirs] <= hi)
        print(f"  cover by {mine} alone: {one.mean():.3f}")
        inside &= one.to_numpy()
    print(
        f"  cover, all three: {inside.mean():.3f}"
        + ("  -> not shown for 2024" if inside.mean() < 0.8 else "")
    )


# ------------------------------------------------------------------------------ made-up books


def book(quotes, trades):
    """quotes: (ms, bid, bid_qty, ask, ask_qty); trades: (ms, price, qty, buyer_is_maker)."""
    a = np.array(quotes, float)
    b = np.array(trades, float).reshape(-1, 4)
    q = {
        "t": a[:, 0].astype(np.int64),
        "bid": units(a[:, 1]),
        "bq": a[:, 2],
        "ask": units(a[:, 3]),
        "aq": a[:, 4],
    }
    tr = {
        "t": b[:, 0].astype(np.int64),
        "px": units(b[:, 1]),
        "qty": b[:, 2],
        "bm": b[:, 3].astype(bool),
    }
    return sides(q, tr)


def shown_at(v, p, k):
    return float(v.ownq[k]) if v.own[k] == p else (0.0 if v.own[k] < p else None)


def brute_force(books=400):
    """queue() against the same rules stepped through every millisecond; returns the largest gap in what
    reaches our order. (Cuts after the last trade cannot change that and queue() does not make them.)"""
    rng = np.random.default_rng(1)
    worst, filled, apart = 0.0, 0, 0
    for _ in range(books):
        n = int(rng.integers(3, 40))
        t = np.r_[0, np.sort(rng.integers(1, 6000, n - 1))]
        bid = 100 + rng.choice([-1, 0, 0, 0, 1], n)
        bid[0] = 100 + rng.choice([-1, 0, 1])
        quotes = np.column_stack([t, bid, rng.integers(1, 60, n), np.full(n, 103), np.ones(n)])
        m = int(rng.integers(3, 25))
        trades = np.column_stack(
            [
                np.sort(rng.integers(1001, 5500, m)),
                np.full(m, 100),
                rng.integers(1, 25, m),
                np.ones(m),
            ]
        )
        v = book(quotes, trades)[0]
        p, ta, w = int(units(100)), 1000, OPT["window"]
        got = queue(v, p, ta, 5500, 1e18)

        nxt = np.r_[v.t[1:], INF]
        ahead, t_from = None, ta
        for k in range(v.at(ta), len(t)):
            if v.own[k] <= p:
                t_from = max(ta, int(v.t[k]))
                ahead = shown_at(v, p, k)
                break
        if ahead is None:
            want = (np.inf, np.inf)
        else:
            x = a = level = ahead
            todo = [(int(z[0]), float(z[2])) for z in trades if z[0] > t_from]
            for now in range(t_from, 5501):
                for time, q in todo:
                    if time == now:
                        x, a, level = x - q, a - q, max(level - q, 0.0)
                seen = [
                    shown_at(v, p, k) for k in np.flatnonzero((v.t <= now + w) & (nxt >= now - w))
                ]
                seen = [z for z in seen if z is not None]
                if seen:
                    x = min(x, max(seen))
                    if max(seen) < level:
                        a = a * max(seen) / level if a > 0 else a
                        level = max(seen)
                    level = max(level, min(seen))
            want = (x, min(a, x)) if todo else (np.inf, np.inf)
        g, h = (np.clip(-np.array(z, float), 0, None) for z in (got, want))
        worst = max(worst, float(np.abs(g - h).max()))
        filled += bool(h[0] > 0)
        apart += bool(h[1] != h[0])
    print(f"  (random books: {books}, with a fill {filled}, the two bounds apart in {apart})")
    return worst


def test():
    T0 = 10_000
    Q0 = (0, 100, 500, 101, 500)  # mid 100.5; USD 1,000 at 100 = 10 coins, USD 5,000 = 50 coins
    MK = (100 / 100.5 - 1) + 2e-4  # -47.75 bp
    failed = []

    def check(name, got, want, tol=1e-9):
        ok = bool(np.all(np.abs(np.asarray(got, float) - np.asarray(want, float)) <= tol))
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: got {got} want {want}")
        if not ok:
            failed.append(name)

    def buy(quotes, trades):
        return f2(book(quotes, trades)[0], T0, T0)

    end = (3_000_000, 101, 500, 102, 500)  # at the end the offer is 102
    MS = (102 / 100.5 - 1) + 5e-4  # +154.25 bp

    # 1. 500 ahead; 300 and 205 sold at our price: 5 of 10 coins reach us
    o = buy([Q0, (20_000, 100, 200, 101, 500), end], [(20_000, 100, 300, 1), (30_000, 100, 205, 1)])
    check("half filled", [o["fill1000"], o["fill1000k"], o["fill5000"]], [0.5, 0.5, 0.1])
    check("half filled cost", o["cost1000"], 0.5 * MK + 0.5 * MS)
    check("touched, not through", [o["touched"], o["through"], o["doubt"]], [1, 0, 1])
    check("run of the price, bp", o["run_bp"], 1e4 * (101.5 / 100 - 1), 1e-6)

    # 2. 500 ahead, 500 join, 600 are cancelled: cautious 400 ahead, proportional 500 - 600 x 500/1000 = 200
    quotes = [Q0, (15_000, 100, 1000, 101, 500), (20_000, 100, 400, 101, 500), end]
    o = buy(quotes, [(30_000, 100, 405, 1)])
    check("cancel cautious / proportional", [o["fill1000"], o["fill1000k"]], [0.5, 1.0])

    # 3. H1: the quote shows the trade of 300 100 ms before the trade file: counted once (200 left, not 0)
    quotes = [Q0, (20_000, 100, 200, 101, 500), end]
    o = buy(quotes, [(20_100, 100, 300, 1), (30_000, 100, 205, 1)])
    check("H1 quote first by 100 ms", [o["fill1000"], o["fill1000k"]], [0.5, 0.5])
    o = buy(quotes, [(20_250, 100, 300, 1), (30_000, 100, 205, 1)])
    check("H1 quote first by 250 ms (still in the window)", o["fill1000"], 0.5)
    o = buy(quotes, [(20_300, 100, 300, 1), (30_000, 100, 205, 1)])
    check("H1 quote first by 300 ms: counted twice", o["fill1000"], 1.0)
    o = buy(quotes, [(19_900, 100, 300, 1), (30_000, 100, 205, 1)])
    check("trade file first", [o["fill1000"], o["fill1000k"]], [0.5, 0.5])
    o = buy([Q0, (20_000, 100, 200, 101, 500), end], [(20_000, 100, 300, 1), (20_000, 100, 205, 1)])
    check("equal times, trade first", o["fill1000"], 0.5)

    # 4. trades beyond fill whole; a buyer-forced trade at our price does not eat the queue
    o = buy([Q0, end], [(30_000, 99, 1, 0)])
    check("beyond fills whole", [o["fill5000"], o["through"], o["doubt"]], [1, 1, 0])
    o = buy([Q0, end], [(30_000, 100, 600, 0)])
    check("buyer-forced at our price", o["fill1000"], 0.0)
    check("not filled cost", o["cost1000"], MS)

    # 5. H2: the offer comes to 100 without a trade
    o = buy([Q0, (20_000, 99, 5, 100, 5), end], [])
    check("H2", [o["fill1000"], o["fill5000"], o["h2"], o["cost1000"]], [1, 1, 1, MK])
    o = buy([Q0, (20_000, 99, 5, 100, 5), end], [(19_000, 100, 600, 1)])
    check("trades filled before the offer arrived: not by H2", [o["fill1000"], o["h2"]], [1, 0])

    # 6. takes on arrival (offer 100 half a second after the moment): 5 bp at 100; through our price: at 99.5
    o = buy([Q0, (10_500, 99, 5, 100, 5), end], [])
    check("takes at 100", [o["takes"], o["cost1000"]], [1, (100 / 100.5 - 1) + 5e-4])
    o = buy([Q0, (10_500, 99, 5, 99.5, 5), end], [])
    check("takes through, other side's price", o["cost1000"], (99.5 / 100.5 - 1) + 5e-4)
    o = buy([Q0, (11_001, 99, 5, 100, 5), end], [])
    check("offer arrives after us: not a taking order", [o["takes"], o["h2"]], [0, 1])

    # 7. level not shown on arrival (bid above us); shown again with 700; the trade before that does not count
    quotes = [Q0, (10_500, 101, 5, 102, 5), (20_000, 100, 700, 101, 5), end]
    o = buy(quotes, [(19_000, 100, 900, 1), (30_000, 100, 705, 1)])
    check("hidden on arrival", o["fill1000"], 0.5)

    # 8. alone at the best price (bid fell before we arrived): nobody ahead
    o = buy([Q0, (10_500, 99, 50, 101, 500), end], [(30_000, 100, 4, 1)])
    check("alone at the best", o["fill1000"], 0.4)

    # 9. level disappears and comes back: the smaller of held and shown
    def gone(back):
        quotes = [
            Q0,
            (20_000, 100, 400, 101, 500),
            (25_000, 101, 5, 102, 5),
            (40_000, 100, back, 101, 500),
            end,
        ]
        return buy(quotes, [(20_000, 100, 100, 1), (50_000, 100, 55, 1)])

    check("held 400 < shown 900", gone(900)["fill1000"], 0.0)
    check("shown 50 < held 400", [gone(50)["fill1000"], gone(50)["fill1000k"]], [0.5, 0.5])

    # 10. a dip of 200 ms is not seen by the window, a dip of 1 s is
    o = buy(
        [Q0, (20_000, 100, 10, 101, 500), (20_200, 100, 500, 101, 500), end], [(30_000, 100, 15, 1)]
    )
    check("dip of 200 ms", o["fill1000"], 0.0)
    o = buy(
        [Q0, (20_000, 100, 10, 101, 500), (21_000, 100, 500, 101, 500), end], [(30_000, 100, 15, 1)]
    )
    check("dip of 1 s", o["fill1000"], 0.5)

    # 11. the sale is the mirror: at 101 behind 500; 505 bought: half; offer at the end 98/99 -> take the bid 98
    v = book([Q0, (3_000_000, 98, 5, 99, 5)], [(30_000, 101, 505, 0), (31_000, 101, 900, 1)])[1]
    o = f2(v, T0, T0)
    f = 5 / (1000 / 101)  # USD 1,000 at 101 = 9.90 coins
    check("sale filled", o["fill1000"], f)
    mk, ms = -(101 / 100.5 - 1) + 2e-4, -(98 / 100.5 - 1) + 5e-4
    check("sale cost", o["cost1000"], f * mk + (1 - f) * ms)

    # 12. F5: bid runs to 101 before the look at 5 minutes: moved, back of 80 ahead, 85 sold: 5 of 10 coins
    quotes = [Q0, (100_000, 101, 80, 102, 5), (3_000_000, 102, 5, 103, 5)]
    v = book(quotes, [(400_000, 101, 85, 1)])[0]
    got, moves = f5(v, T0, T0)
    mk2, ms2 = (101 / 100.5 - 1) + 2e-4, (103 / 100.5 - 1) + 5e-4
    # the look at 50 minutes sees 102 and moves again: the other half goes to 102 and is not filled
    check("F5 moved", [got, moves], [0.5 * mk2 + 0.5 * ms2, 2])
    quotes = [Q0, (100_000, 99, 80, 101, 5), (3_000_000, 99, 5, 101.5, 5)]
    v = book(quotes, [])[0]
    got, moves = f5(v, T0, T0)
    check("F5 not moved when the bid falls", [got, moves], [(101.5 / 100.5 - 1) + 5e-4, 0])
    quotes = [
        Q0,
        (100_000, 101, 80, 102, 5),
        (310_500, 100, 5, 101, 5),
        (3_000_000, 101, 5, 104, 5),
    ]
    v = book(quotes, [])[0]
    got, moves = f5(v, T0, T0)
    check("F5 new order takes on arrival at 101", got, (101 / 100.5 - 1) + 5e-4)

    # 13. bars: limit 99.9 (h 10 bp, last close 100)
    past = {k: np.full(288, 100.0) for k in ("open", "high", "low", "close")}
    past["open"][:2], past["trades"] = 100.01, np.ones(288)

    def bars(o0, low0, later_open=100.0, renew=False):
        n = 24
        o = np.full(n, 100.0)
        o[0], o[12] = o0, later_open
        lo = np.full(n, 100.0)
        lo[0] = low0
        return bar_cost(o, o.copy() + 0.5, lo, np.full(n, 100.0), np.ones(n), past, 1, 1e-3, renew)

    g = bars(100.0, 99.9)  # step 0.01, margin max(0.01, 1 bp = 0.00999)
    check(
        "bars touch: kind fills, strict does not",
        [g["kind"], g["strict"]],
        [(99.9 / 100 - 1) + 2e-4, (100.0 * 1.001 / 100 - 1) + 5e-4],
        1e-12,
    )
    g = bars(100.0, 99.89)
    check("bars through", g["strict"], (99.9 / 100 - 1) + 2e-4, 1e-12)
    g = bars(99.8, 99.7)
    want = (99.8 * 1.001 / 99.8 - 1) + 5e-4
    check("bars open beyond takes", [g["kind"], g["strict"]], [want, want], 1e-12)
    g = bars(99.9, 99.9)
    check("bars open at the limit is a touch", g["kind"], (99.9 / 99.9 - 1) + 2e-4, 1e-12)

    # 14. trade readings, and the start of the day
    o = buy([Q0, end], [(30_000, 100, 1, 1)])
    check("touched reading fills, one step beyond does not", [o["touch"], o["beyond"]], [MK, MS])
    check("quote before the moment", start_of(np.array([5]), 10), 10)
    check("first quote 10 s after", start_of(np.array([10_010]), 10), 10_010)
    check("first quote later: left out", start_of(np.array([10_011]), 10) is None, True)

    check(
        "window logic against a millisecond by millisecond one (random books)",
        brute_force(),
        0,
        1e-6,
    )

    print("FAILED: " + ", ".join(failed) if failed else "all made-up books as worked out")
    return not failed


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "test"
    if what == "test":
        sys.exit(0 if test() else 1)
    elif what == "bars":
        check_bars()
    elif what == "run":
        run(*(int(a) for a in sys.argv[2:4]))
    elif what == "report":
        report()
    else:
        raise SystemExit(__doc__)
