# ruff: noqa: E501
"""crypto-r06, step 1: orders of USD 1,000 and 5,000 that rest one hour at the best price of a Binance perpetual, with a place in the queue.

    python r06_queue.py ranking          kind and strict cost of the ranking's own orders from the bars (no quote, no trade)
    python r06_queue.py replay [i n]     every coin-day of the draw that passed the check, one file each; can be stopped; part i of n
    python r06_queue.py figures          theta, the figure, transfer, 2024, the gate, the book

The plan is the section "Plan of step 1, version 2" of rounds/crypto-r06.md; my readings of it are in notes/crypto-r06_queue_build.md,
whose numbers stand in brackets here. The settings are the plan's own and none is to be tried.
Results: <store>/nl_results/center/crypto/patient/. A sale is replayed as a purchase in the mirror (all prices negative).
"""
import os
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r06_step0 as p  # noqa: E402

ROOT = HERE.parents[3]
BP, MAKER, TAKER = 1e-4, 2e-4, 5e-4
USD = (1000.0, 5000.0)
BOUNDS = ("cautious", "kinder")
FORMS = ("F2", "F5")
DAY_MS, MOMENTS, BAR_MS = 86_400_000, 276, 300_000
TAKE, BEYOND, CROSSED, OPEN = 0, 1, 2, 3                          # how one stretch of an order's life ends


class Rules(NamedTuple):
    """Milliseconds. Tests on small books use a shorter hour, nothing else does."""
    delay: int = 1000
    wait: int = 3_600_000
    look: int = 300_000
    near: int = 250
    first: int = 10_000


RULES = Rules()


# --------------------------------------------------------------------------------------------------- the replay
class Side:
    """One side of one coin-day as a purchaser sees it: t, b, q, a = time, best bid, its quantity, best offer; tt, tp, tv, hit = trades,
    hit where a seller forced it. Of several quotes in one millisecond the last counts (1)."""

    def __init__(self, t, b, q, a, tt, tp, tv, hit, near):
        self.t, self.b, self.q, self.a, self.tt, self.tp, self.tv, self.hit = t, b, q, a, tt, tp, tv, hit

        def upto(x, d):
            return (np.searchsorted(x, t + d, "right")).astype(np.int32)
        self.back, self.at, self.at2 = upto(t, -near) - 1, upto(t, near) - 1, upto(t, 2 * near) - 1     # row shown at t - near, t + near, t + 2 near
        self.k0, self.k1 = upto(tt, 0), upto(tt, near)                                                    # trades up to t, up to t + near


def sides(quotes, trades, near=RULES.near):
    """quotes: time, bid, bid quantity, offer, offer quantity; trades: time, price, quantity, buyer is maker. Published order.
    First the purchaser's side, then the seller's in the mirror; one at a time, for the memory."""
    t, b, bq, a, aq = (np.asarray(v) for v in quotes)
    if (np.diff(t) < 0).any():
        o = np.argsort(t, kind="stable")
        t, b, bq, a, aq = t[o], b[o], bq[o], a[o], aq[o]
    last = np.append(t[1:] != t[:-1], True)
    t, b, bq, a, aq = t[last], np.round(b[last], 10), bq[last], np.round(a[last], 10), aq[last]
    tt, tp, tv, sold = (np.asarray(v) for v in trades)
    if (np.diff(tt) < 0).any():
        o = np.argsort(tt, kind="stable")
        tt, tp, tv, sold = tt[o], tp[o], tv[o], sold[o]
    tp = np.round(tp, 10)
    yield Side(t, b, bq, a, tt, tp, tv, sold, near)
    yield Side(t, -a, aq, -b, tt, -tp, tv, ~sold, near)


def first(x, at_most, lo, hi, below=False):
    """First place in x[lo:hi] with a value at (or only below) the given one, hi if there is none."""
    n = 2048
    while lo < hi:
        m = min(lo + n, hi)
        k = x[lo:m] < at_most if below else x[lo:m] <= at_most
        i = int(k.argmax())
        if k[i]:
            return lo + i
        lo, n = m, n * 4
    return hi


def range_max(y, lo, hi):
    """Largest of y[lo..hi], both ends in, for arrays of ends."""
    size = hi - lo + 1
    level = np.frexp(size.astype(float))[1] - 1
    out, top = np.empty(len(lo)), y
    for v in range(int(level.max()) + 1 if len(level) else 0):
        if v:
            h = 1 << (v - 1)
            top = np.maximum(top[:-h], top[h:])
        k = level == v
        if k.any():
            out[k] = np.maximum(top[lo[k]], top[hi[k] - (1 << v) + 1])
    return out


def through_queue(S, T, k0, k2, r0, P, end, near):
    """Quantity that sellers at our price force beyond those ahead of us, between the arrival T and trade k2: cautious and kinder.
    r0 is the quote shown on arrival; end = the end of the hour, beyond which no quote is used."""
    ours = S.hit[k0:k2] & (S.tp[k0:k2] == P)
    if not ours.any():
        return 0.0, 0.0
    v = np.where(ours, S.tv[k0:k2], 0.0)
    V, n = np.concatenate([[0.0], np.cumsum(v)]), k2 - k0
    kk = np.flatnonzero(ours)
    tl = S.tt[k0 + kk[-1]]                                                    # the last trade that can matter
    hi = int(np.searchsorted(S.t, tl, "left"))                                # quotes before it
    u = r0 if S.b[r0] <= P else first(S.b, P, r0 + 1, hi)                     # our price is the best (8, 10)
    if u >= max(hi, r0 + 1):
        return 0.0, 0.0
    top = int(S.at2[hi - 1]) + 1                                              # the last window any cut can need
    b = S.b[u:top]
    y = np.where(b == P, S.q[u:top], np.where(b < P, 0.0, -1.0))              # shown at our price, -1 hidden
    ahead, m = y[0], hi - u
    row = np.arange(u, hi)

    def eaten(k):                                                             # traded at our price among the first k trades of the file
        return V[np.clip(k - k0, 0, n)]
    k_row = eaten(S.k0[u:hi])
    begin = k_row[0] if u > r0 else 0.0
    # cautious: a cut to the largest shown in the half second around s, at the times s where that largest can be new (9)
    t = S.t[u:hi]
    j = row[1:][(t[1:] + near < tl) & (t[1:] + 2 * near <= end)]
    j = j[y[S.at[j] - u] >= 0]                                                # s = t + near, the quote before has just left
    back = np.flatnonzero((y[1:m] >= 0) & (y[:m - 1] < 0)) + 1                # s = t, shown again
    again = u + back[t[back] + near <= end]
    least = ahead + begin
    if len(j) + len(again):
        lo = np.concatenate([j, np.maximum(S.back[again], u)]) - u
        up = np.concatenate([S.at2[j], S.at[again]]) - u
        cut = range_max(y, lo, up) + np.concatenate([eaten(S.k1[j]), eaten(S.k0[again])])
        least = min(least, cut.min())
    cautious = max(0.0, V[-1] - least)
    # kinder: those ahead shrink in proportion to what is shown (11). Written in units that grow as they shrink (1 / F)
    x = y[:m]
    at = np.searchsorted(t, S.tt[k0 + kk], "left") - 1                        # the quote before each trade
    use = at >= 0                                                             # none before our price was the best (10)
    at, w = at[use], v[kk][use]
    empty = np.flatnonzero(x == 0)
    empty = empty[0] if len(empty) else len(x)                                # nobody left: all later sellers meet us
    F, B = np.ones(len(x)), np.full(len(x), np.inf)
    if len(x) > 1:
        left = x[:-1] - np.diff(k_row)
        seen = (x[1:] >= 0) & (x[:-1] >= 0) & (left > 0)
        f = np.ones(len(x) - 1)
        np.divide(x[1:], left, out=f, where=seen)
        F[1:] = np.maximum(np.cumprod(np.minimum(f, 1.0)), 1e-250)
        F = np.maximum(F, 1e-250)
    W = np.cumsum(w / F[at])
    if len(back):                                                             # shown again: the smaller of the held and the shown
        before = np.searchsorted(at, back, "left")                            # trades before that quote
        B[back] = x[back] / F[back] + np.where(before > 0, W[np.maximum(before - 1, 0)], 0.0)
    held = np.minimum(np.minimum.accumulate(B)[at], ahead) - W
    crossed = np.flatnonzero((held < 0) & (at < empty))
    if len(crossed):
        i = crossed[0]
        kinder = -held[i] * F[at[i]] + w[i + 1:].sum()
    else:
        kinder = w[at >= empty].sum()
    return cautious, float(kinder)


def stretch(S, T, last, P, end, near):
    """Our order at P from its arrival T to the millisecond `last`: how it ends, the price if it takes, quantity through the queue."""
    r0 = int(np.searchsorted(S.t, T, "right")) - 1
    if S.a[r0] <= P:
        return TAKE, S.a[r0], (0.0, 0.0)                                      # (5)
    k0, k1 = (int(v) for v in np.searchsorted(S.tt, [T, last], "right"))
    kb = first(S.tp, P, k0, k1, below=True)
    before = S.tt[kb] - 1 if kb < k1 else last                                # at equal times the trade comes first
    r1 = int(np.searchsorted(S.t, before, "right"))
    rc = first(S.a, P, r0 + 1, r1)
    if rc < r1:
        return CROSSED, P, through_queue(S, T, k0, int(S.k0[rc]), r0, P, end, near)      # H2 (12)
    if kb < k1:
        return BEYOND, P, (0.0, 0.0)
    return OPEN, P, through_queue(S, T, k0, k1, r0, P, end, near)


def order(S, moment, form, rules=RULES):
    """One order of each size and bound. None if the moment is left out (3). Costs are shares of the middle price at the moment, signed
    so that dear is positive for a purchase (the caller turns the sale)."""
    r = int(np.searchsorted(S.t, moment, "right")) - 1
    sent = moment
    if r < 0:
        if not len(S.t) or S.t[0] > moment + rules.first:
            return None
        r, sent = 0, int(S.t[0])
    end = moment + rules.wait
    P0, mid = S.b[r], (S.b[r] + S.a[r]) / 2
    size = np.array(USD)[:, None] / abs(P0) * np.ones((1, 2))
    rest, paid, took, cross = size.copy(), np.zeros((2, 2)), np.zeros((2, 2)), np.zeros((2, 2))
    P, T, looks = P0, sent + rules.delay, []
    if form == "F5":
        looks = list(range(moment + rules.look, end, rules.look))
    while True:
        last, new = end - 1, None
        while looks and new is None:                                         # the next look at which the best price is another (13)
            at = looks.pop(0)
            b = S.b[int(np.searchsorted(S.t, at, "right")) - 1]
            if b != P:
                last, new = min(at + rules.delay, end - 1), b
        how, price, through = stretch(S, T, last, P, end, rules.near)
        if how == TAKE:
            paid += rest * price
            took += rest
            rest = np.zeros((2, 2))
        else:
            got = np.minimum(rest, np.array(through)[None, :])
            got = np.where(rest - got <= 1e-9 * size, rest, got)
            if how == CROSSED:
                cross += rest - got
            if how in (CROSSED, BEYOND):
                got = rest
            paid += got * P
            rest = rest - got
        if new is None or not rest.any():
            break
        P, T = new, last
    e = int(np.searchsorted(S.t, end, "right")) - 1
    paid += rest * S.a[e]
    taker = (took + rest) / size
    return {"price": P0, "mid": mid, "end": (S.b[e] + S.a[e]) / 2, "last_offer": S.a[e], "sent": sent, "move": paid / size / mid - 1,
            "taker": taker, "took": took / size, "crossed": cross / size}


def replay(quotes, trades, start, moments=MOMENTS, step=BAR_MS, rules=RULES):
    """All orders of a coin-day: arrays moments x sides (purchase, sale) x forms x sizes x bounds, and the two readings beside it."""
    shape = (moments, 2, 2, 2, 2)
    out = {k: np.full(shape, np.nan) for k in ("cost", "filled", "took", "crossed")}
    out |= {k: np.full((moments, 2), np.nan) for k in ("cost_touched", "cost_beyond", "ran", "mid", "price")}
    out |= {k: np.zeros((moments, 2), bool) for k in ("ok", "touched", "beyond", "takes")}
    S, both = None, sides(quotes, trades, rules.near)
    for i in range(2):
        del S
        S = next(both)
        s = 1 - 2 * i
        for m in range(moments):
            at = start + m * step
            for f, form in enumerate(FORMS):
                x = order(S, at, form, rules)
                if x is None:
                    break
                out["cost"][m, i, f] = s * x["move"] + MAKER + (TAKER - MAKER) * x["taker"]
                out["filled"][m, i, f], out["took"][m, i, f], out["crossed"][m, i, f] = 1 - x["taker"], x["took"], x["crossed"]
                if form != "F2":
                    continue
                P, mid = x["price"], x["mid"]
                out["ok"][m, i], out["mid"][m, i], out["price"][m, i], out["ran"][m, i] = True, abs(mid), abs(P), s * (x["end"] / mid - 1)
                if x["took"][0, 0] > 0:                                       # on arrival the whole order takes or none of it
                    out["takes"][m, i], out["cost_touched"][m, i], out["cost_beyond"][m, i] = True, out["cost"][m, i, 0, 0, 0], out["cost"][m, i, 0, 0, 0]
                    continue
                a, b = np.searchsorted(S.tt, [x["sent"] + rules.delay, at + rules.wait - 1], "right")
                low = S.tp[a:b].min() if b > a else np.inf
                rests, late = s * (P / mid - 1) + MAKER, s * (x["last_offer"] / mid - 1) + TAKER
                out["touched"][m, i], out["beyond"][m, i] = low <= P, low < P
                out["cost_touched"][m, i], out["cost_beyond"][m, i] = rests if low <= P else late, rests if low < P else late
    return out


# --------------------------------------------------------------------------------------------------- the same orders from the bars
def bar_cost(sign, last, h, step, o, hi, lo, c, renewed, strict):
    """As r06_step0.rest and costs, with the head's change: an order whose bar opens beyond its limit takes (16). Arrays as there.
    Gives cost, kept waiting to the end (True), price paid."""
    wait = p.FORMS["F2 best price, 1 h"][1]
    n = np.arange(len(sign))
    before = p.carry(c, last)
    limit = (before[:, :wait] if renewed else np.repeat(last[:, None], wait, 1)) * (1 - sign * h)[:, None]
    s, reach, op = sign[:, None], np.where(sign[:, None] > 0, lo[:, :wait], hi[:, :wait]), o[:, :wait]
    ref, first_bar = p.reference(o)
    with np.errstate(invalid="ignore"):
        takes = np.isfinite(op) & (s * (op - limit) < 0)
        if not renewed:
            takes &= np.arange(wait) == first_bar[:, None]
        gap = -np.maximum(step[:, None], BP * limit) + 2e-7 * limit if strict else 0.0
        meets = takes | (s * (reach - limit) <= gap)
    done, at = meets.any(1), np.argmax(meets, 1)
    late = o[:, wait:wait + p.LATEST]
    k = np.isfinite(late)
    end = np.where(k.any(1), late[n, np.argmax(k, 1)], before[:, wait])
    crossing = ~done | takes[n, at]
    price = np.where(done, np.where(takes[n, at], op[n, at], limit[n, at]), end)
    return sign * (price / ref - 1) + np.where(crossing, TAKER + h, MAKER), ~done, price


class Bars:
    """The five-minute bars of all contracts, to 31 December 2024."""

    def __init__(self, store):
        sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT)]
        from crypto_base.costs import price_step
        self.step, self.raw = price_step, {k: np.load(Path(store) / f"nl_results/crypto_base/dev/um_5/{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close", "quote")}
        self.grid = pd.date_range(end="2025-01-01", periods=self.raw["open"].shape[1], freq="5min")
        assert self.grid[0] == pd.Timestamp("2020-01-01 00:05")

    def meet(self, row, moments, sign, h):
        """Orders on one contract at the given moments (start of a bar): state as in step 0 (0 = good), and what the bars say."""
        o, hi, lo, c, usd = (np.array(self.raw[k][row], float) for k in ("open", "high", "low", "close", "quote"))
        at = self.grid.get_indexer(moments)
        past = at[:, None] + np.arange(1 - p.BEFORE, 1)
        k = at[:, None] + np.arange(1, p.AFTER + 1)
        op, high, low, cl = (np.where(k < len(o), v[np.minimum(k, len(o) - 1)], np.nan) for v in (o, hi, lo, c))
        last = p.carry(c[past], np.full(len(at), np.nan))[:, -1]
        ref, _ = p.reference(op)
        state = np.where(~np.isfinite(last), 2, np.where(~np.isfinite(ref), 3, 0))
        known = {int(a): self.step(np.concatenate([v[a - p.BEFORE + 1:a + 1] for v in (o, hi, lo, c)])) for a in np.unique(at)}
        step = np.array([known[int(a)] for a in at])
        out = {"state": state, "ref": ref, "last": last, "step": step, "traded": np.nansum(np.where(k[:, :12] < len(o), usd[np.minimum(k[:, :12], len(o) - 1)], 0.0), 1),
               "close": p.carry(cl[:, :12], last)[:, -1]}
        for form in FORMS:
            for name in ("kind", "strict"):
                cost, waits, price = bar_cost(sign, last, h, step, op, high, low, cl, form == "F5", name == "strict")
                out |= {f"{form} {name}": np.where(state == 0, cost, np.nan), f"{form} {name} open": waits & (state == 0), f"{form} {name} price": price}
        return out


class Desk:
    """What the ranking says of a contract on a day: coin, its row in the bars, half-spread by the hour, turnover, side wanted."""

    def __init__(self):
        import json
        self.S, self.days, self.have, _, self.pick, self.volu, _, self.rank = p.ranking()
        B = self.S / "crypto_base/dev"
        um = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
        um = um[um.market == "um"].reset_index(drop=True)
        fine = {n: q for q, n in enumerate(json.load(open(B / "um_5/done.json"))["names"])}
        self.symbol, self.row5 = um.symbol.to_numpy(), np.array([fine.get(n, -1) for n in um.coin])
        self.H = np.load(B / "um_60/hs.npy", mmap_mode="r")

    def half_spread(self, contract, moments):
        """The hourly table one full hour before the hour of the moment (17); missing = 20 bp."""
        hour = (moments.floor("h") - pd.Timedelta("1h") - (pd.Timestamp("2025-01-01") - pd.Timedelta(hours=self.H.shape[1]))) // pd.Timedelta("1h")
        return np.nan_to_num(np.asarray(self.H[contract, hour.to_numpy() - 1], float), nan=p.NO_SPREAD)

    def find(self, symbol, day):
        t = self.days.get_loc(pd.Timestamp(day))
        j = np.flatnonzero(self.have[t] & (self.symbol[np.where(self.have[t], self.pick[t], 0)] == symbol))
        assert len(j) >= 1, f"{symbol} is not in the ranking's table on {day}"
        return t, j[0]


def out_dir(store):
    d = Path(store) / "nl_results/center/crypto/patient"
    d.mkdir(parents=True, exist_ok=True)
    return d


def calibration_bars(desk, bars, symbol, day, moments=MOMENTS):
    t, j = desk.find(symbol, day)
    c = desk.pick[t, j]
    m = pd.date_range(day, periods=moments, freq="5min")
    h = desk.half_spread(c, m)
    r = desk.rank[t, j]
    x = {"h": h, "h_day": desk.half_spread(c, pd.DatetimeIndex([pd.Timestamp(day) + pd.Timedelta("1h")])), "volu": np.array([desk.volu[t, j]]),
         "wanted": np.array([np.sign(r) if np.isfinite(r) else 0.0])}
    for s in (1.0, -1.0):
        for k, v in bars.meet(desk.row5[c], m, np.full(moments, s), h).items():
            x.setdefault(k, []).append(v)
    return {k: np.stack(v, 1) if isinstance(v, list) else v for k, v in x.items()}


def read_day(root, symbol, day):
    """The two reduced files of a coin-day, as `replay` wants them."""
    import pyarrow.parquet as pq
    import r06_load as load

    def cols(kind, names, take=slice(None)):
        f = load.reduced_path(root, load.key_of(symbol, kind, day))
        for n in names:                                                       # one column at a time, for the memory
            yield pq.read_table(f, columns=[n]).column(0).to_numpy()[take]
    t = next(cols("bookTicker", ["transaction_time"]))
    o = np.argsort(t, kind="stable") if (np.diff(t) < 0).any() else np.arange(len(t))
    t = t[o]
    o = o[np.append(t[1:] != t[:-1], True)]                                   # last quote of each millisecond, as `sides` would do (1)
    del t
    return (list(cols("bookTicker", ["transaction_time", "bid_price", "bid_qty", "ask_price", "ask_qty"], o)),
            list(cols("aggTrades", ["time", "price", "quantity", "buyer_is_maker"])))


def draw(fallen=()):
    x = pd.read_csv(HERE.parents[3] / "docs/research/center/departments/crypto/notes/crypto-r06_draw.csv")
    x = x[x.quotes.astype(str) == "True"].reset_index(drop=True)
    x["name"] = x.day + "_" + x.symbol
    return x[~(x.day + " " + x.symbol).isin(fallen)].reset_index(drop=True)


def fallen(store):
    """Coin-days that fall out by limit (a) or a hole (c), from the loader's check over all 126 (18)."""
    import json
    c = json.loads((Path(store) / "ext/cr_binance_trades/check.json").read_text())
    if c["not_loaded"] or not all(c[a].get(f"passed_{b}") for a in ("trial", "all") for b in "bcd"):
        raise SystemExit("the files are not complete, or limit (b), (c) or (d) is not passed: stopped")
    return c["all"]["fall_out"]


def run_replay(store, part=0, parts=1):
    root, folder = Path(store) / "ext/cr_binance_trades", out_dir(store)
    x, desk, bars = draw(fallen(store)), Desk(), Bars(store)
    for i, r in enumerate(x.itertuples()):
        f = folder / f"{r.name}.npz"
        if i % parts != part or f.exists():
            continue
        q, t = read_day(root, r.symbol, r.day)
        start = int(pd.Timestamp(r.day, tz="UTC").timestamp() * 1000)
        a = replay(q, t, start) | {f"bar {k}": v for k, v in calibration_bars(desk, bars, r.symbol, r.day).items()}
        tmp = folder / f"{r.name}.part.npz"
        np.savez_compressed(tmp, **a)
        tmp.replace(f)
        print(f"{i + 1}/{len(x)} {r.name}", flush=True)


# --------------------------------------------------------------------------------------------------- the ranking's own orders
def run_ranking(store):
    """Kind and strict of all orders of step 0 with the head's change, checked against step 0 where the change says nothing."""
    S, days, have, pick, w, row5, x = p.orders()
    state, ref, move, got = p.follow(S, days, have, pick, row5, x, True)
    bars, volu = Bars(store), np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True)["volu"]
    at = days + pd.Timedelta(hours=1)
    keep = {}
    for q, k in x.groupby("row5").groups.items():
        k = k.to_numpy()
        if q < 0:
            continue
        for name, v in bars.meet(q, at[x.t.to_numpy()[k]], x.sign.to_numpy()[k], x.h.to_numpy()[k]).items():
            keep.setdefault(name, np.full(len(x), np.nan))[k] = v
    ok = state == 0
    assert (keep["state"][ok] == 0).all() and (np.nan_to_num(keep["state"][~ok], nan=1) > 0).all() and np.array_equal(keep["ref"][ok], ref[ok])
    fi, pr, _ = got["F2 best price, 1 h", True]                                # strict of step 0: always at the limit
    old = sum(p.costs(x.sign, ref, x.h, fi, pr).values())
    same = np.isclose(old, keep["F2 strict"], rtol=0, atol=1e-12)
    takes = np.isclose(keep["F2 strict"], x.h + TAKER, rtol=0, atol=1e-12)
    assert (same | takes)[ok].all()
    t, j = x.t.to_numpy(), x.j.to_numpy()
    here = have[t, j]
    y = x.assign(**(keep | {"state": state}), volu=np.where(here, volu[t, j], volu[t - 1, j]), now=w[t, j], old=w[t - 1, j])
    y["month"], y["year"] = (days.year[t] - 2022) * 12 + days.month[t] - 1, days.year[t]
    y.to_pickle(out_dir(store) / "ranking.pkl")
    coin = np.array([np.nanmean(v) if np.isfinite(v).any() else np.nan for v in move])
    np.savez(out_dir(store) / "ranking_days.npz", net=w.sum(1), coin=coin)
    y, z = y[ok], y[ok]["size"]
    print(f"{len(y)} orders; bp a trade with the change: " + ", ".join(f"{f} {k} {1e4 * p.mean(y[f'{f} {k}'], z):.2f}" for f in FORMS for k in ("kind", "strict")))


# --------------------------------------------------------------------------------------------------- the figures
KEYS = [(f, u, b) for f in range(2) for u in range(2) for b in range(2)]


def label(f, u, b):
    return f"{FORMS[f]} {USD[u]:.0f} {BOUNDS[b]}"


def collect(store):
    """All calibration orders, one row each (purchase and sale), of the coin-days that did not fall out."""
    x, folder, rows = draw(fallen(store)), out_dir(store), []
    missing = [n for n in x.name if not (folder / f"{n}.npz").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} coin-days are not replayed yet: stopped")
    for cd, r in enumerate(x.itertuples()):
        rows.append(table(np.load(folder / f"{r.name}.npz"), cd, r.day, r.third))
    return pd.concat(rows, ignore_index=True)


def table(z, cd, day, third):
    n = len(z["ok"])
    f = {"cd": cd, "day": day, "third": p.THIRDS.index(third), "moment": np.repeat(np.arange(n), 2), "sign": np.tile([1, -1], n)}
    for k in ("cost", "filled", "took", "crossed"):
        f |= {f"{k} {label(*key)}": z[k][(slice(None), slice(None)) + key].ravel() for key in KEYS}
    f |= {k: z[k].ravel() for k in ("ok", "touched", "beyond", "takes", "cost_touched", "cost_beyond", "ran")}
    f |= {k: z[f"bar {k}"].ravel() for k in ("F2 kind", "F2 strict", "F5 kind", "F5 strict", "state")}
    f |= {"fine": (z["bar step"] / z["bar last"] < BP).ravel(), "wanted": z["bar wanted"][0], "h_day": z["bar h_day"][0], "volu": z["bar volu"][0],
          "step_day": (z["bar step"] / z["bar last"])[min(12, n - 1), 0]}
    y = pd.DataFrame(f)
    return y[y.ok & (y.state == 0)]


class Draws:
    """Days drawn again and within them coin-days; calendar months for the ranking's own orders. The same draws for every line (19)."""

    def __init__(self, y, months, n=5000, seed=20261230):
        g = np.random.default_rng(seed)
        self.cds, self.code = np.unique(y.cd, return_inverse=True)
        day = pd.factorize(y.groupby("cd").day.first().loc[self.cds])[0]
        of = [np.flatnonzero(day == d) for d in range(day.max() + 1)]
        self.C = np.zeros((n, len(self.cds)), np.int16)
        row = np.arange(n)
        for _ in of:
            d = g.integers(0, len(of), n)
            for j in range(max(map(len, of))):
                k = np.array([len(v) for v in of])[d] > j
                pick = np.array([of[a][int(b * len(of[a]))] for a, b in zip(d[k], g.random(int(k.sum())), strict=True)])
                np.add.at(self.C, (row[k], pick), 1)
        self.M = g.multinomial(months, np.full(months, 1 / months), n)
        self.months = months

    def days(self, v):
        """Sum of v over the orders: as it is (first), then in each draw."""
        s = np.bincount(self.code, np.asarray(v, float), len(self.cds))
        return np.concatenate([[s.sum()], self.C @ s])

    def mean(self, v, size, month):
        a, b = (np.bincount(month, x, self.months) for x in (np.asarray(v, float) * size, np.asarray(size, float)))
        with np.errstate(invalid="ignore"):
            return np.concatenate([[a.sum() / b.sum()], (self.M @ a) / (self.M @ b)])


def span(v, unit=1.0, digits=2):
    a, b = np.nanquantile(v[1:], [.05, .95]) * unit
    return f"{v[0] * unit:.{digits}f} ({a:.{digits}f} to {b:.{digits}f})"


def ratio(a, b):
    with np.errstate(invalid="ignore", divide="ignore"):
        return a / b


def theta(D, y, cost, form, k=None):
    """(queue - kind) / (strict - kind) over the orders in k, and the plain difference per order; first the figure, then the draws."""
    k = np.ones(len(y)) if k is None else np.asarray(k, float)
    kind, strict = y[f"{form} kind"].to_numpy(), y[f"{form} strict"].to_numpy()
    a, b, n = D.days((cost - kind) * k), D.days((strict - kind) * k), D.days(k)
    return ratio(a, b), ratio(a, n), ratio(b, n)


def transfer(D, y, scale):
    """The two tests of H3 (20, 21). Gives for each: share filled in the group and in the others, difference, its bp."""
    doubt = (y.touched & ~y.beyond & ~y.takes).to_numpy()
    part = y[f"filled {label(0, 0, 0)}"].to_numpy()
    missed = ratio(D.days(y.cost_beyond - y.cost_touched), D.days(np.ones(len(y)))) * scale
    hour = y.moment.between(6, 30).to_numpy()
    groups = {"hour 00:30 to 02:30": (hour, ~hour), "side the ranking wants": ((y.wanted * y.sign > 0).to_numpy(), (y.wanted * y.sign < 0).to_numpy())}
    out = {}
    for name, (a, b) in groups.items():
        sa, sb = (ratio(D.days(part * (doubt & k)), D.days(doubt & k)) for k in (a, b))
        al = ratio(D.days(part * (doubt & (a | b))), D.days(doubt & (a | b)))
        out[name] = {"orders in doubt": int((doubt & a).sum()), "group": sa, "others": sb, "difference": sb - sa, "bp": (sb - sa) * missed, "bp against all": (al - sa) * missed}
    return out, missed


def judge(headline, tests):
    """The line H3: which figure is judged, and what stands beside it."""
    fails = [n for n, t in tests.items() if t["bp"][0] > 0.5 * BP and np.nanquantile(t["difference"][1:], .05) > 0]
    unclear = [n for n, t in tests.items() if not t["bp"][0] <= 0.5 * BP and n not in fails]     # also when nothing could be compared
    extra = max(0.0, *(t["bp"][0] for t in tests.values()))
    return {"dearest": headline + extra, "extra": extra, "judged": headline + extra if fails else headline, "fails": fails, "unclear": unclear}


def bars_of_thirds():
    """Large, middle, small: half the edge a trade of 2024 times the third's published spread over that of all coins (25)."""
    from r06_chances import inputs
    sp, mo, _ = inputs()
    half = sp["edge 2024"].iloc[0] / 2 / sp["traded a day"].iloc[0]
    limits = [float(round(half * mo[f"spread_{n}"] / mo["spread_estimate"], 1)) for n in p.THIRDS]
    assert limits == [4.1, 3.6, 6.8]                                          # as the plan writes them
    return limits


def money(R):
    """Condition 3 (26): share of the orders that are at most 1% of what trades during the wait."""
    lots = R["size"] / np.maximum(R.now.abs(), R.old.abs())
    return {u: float((u * lots <= 0.01 * R.traded).mean()) for u in USD}, lots


def uneven(R, days):
    """Condition 4 (27), strict reading of F2, share of the capital of the fully paid book."""
    open_ = R["F2 strict open"].astype(bool)
    single = R["size"] / 2 * np.where(open_, R.sign * (R["F2 strict price"] / R.ref - 1), R.sign * (R["F2 strict price"] - R.close) / R.ref)
    n = len(days["net"])
    left = np.bincount(R.t[open_], (R.sign * R["size"])[open_], n)
    net = (days["net"] - left) / 2 * np.nan_to_num(days["coin"])
    missed = np.bincount(R.t[open_], (R["size"] / 2 * R.sign * (R["F2 strict price"] / R.ref - 1))[open_], n)
    return {"single": float(single.max()), "single at": int(single.idxmax()), "single, not filled": float(max(0, single[open_].max())), "wait by the mean coin": float(max(0, -net[1:].min())), "wait by the missed orders": float(max(0, missed.max()))}


def figures(y, R, days, say=print, draws=5000):
    """Everything the plan names, from the calibration orders y and the ranking's own orders R."""
    R = R[R.state == 0].reset_index(drop=True)
    D = Draws(y, 36, draws)
    size, month = R["size"].to_numpy(), R.month.to_numpy().astype(int)

    def own(form, k=None):
        z = size if k is None else size * k
        a, b = (D.mean(R[f"{form} {n}"], z, month) for n in ("kind", "strict"))
        return a, b
    K, G = {}, {}
    for form in FORMS:
        a, b = own(form)
        K[form], G[form] = a, b - a
    say(f"{len(y)} calibration orders, {y.cd.nunique()} coin-days, {y.day.nunique()} days; {len(R)} orders of the ranking. Ranges: 5 to 95%, {draws} draws.")
    say("Kind and strict from bars, bp: " + "; ".join(f"{f} calibration {1e4 * y[f'{f} kind'].mean():.2f}, {1e4 * y[f'{f} strict'].mean():.2f}, ranking {1e4 * K[f][0]:.2f}, {1e4 * (K[f] + G[f])[0]:.2f}" for f in FORMS))
    out, rows = {}, []
    lines = {label(*k): (FORMS[k[0]], y[f"cost {label(*k)}"].to_numpy()) for k in KEYS}
    lines |= {"F2 touched, true best price": ("F2", y.cost_touched.to_numpy()), "F2 one step beyond, true best price": ("F2", y.cost_beyond.to_numpy())}
    for name, (form, cost) in lines.items():
        th, diff, _ = theta(D, y, cost, form)
        fig = K[form] + th * G[form]
        out[name] = {"theta": th, "figure": fig, "by difference": K[form] + diff}
        r = {"": name, "cost on the drawn days": f"{1e4 * cost.mean():.2f}", "theta": span(th), "FIGURE bp": span(fig, 1e4), "by difference": span(K[form] + diff, 1e4)}
        if f"filled {name}" in y:
            r |= {n: f"{100 * y[f'{c} {name}'].mean():.1f}" for n, c in (("resting %", "filled"), ("took on arrival %", "took"), ("by a quote (H2) %", "crossed"))}
        rows.append(r)
    say("\nTHETA AND THE FIGURE (headline: F2 1000 cautious)\n" + pd.DataFrame(rows).fillna("").to_string(index=False))
    head = out[label(0, 0, 0)]
    a, b = (out[f"F2 {n}, true best price"]["figure"][0] for n in ("touched", "one step beyond"))
    say(f"Place of the headline between touched (0) and one step beyond (1): {(head['figure'][0] - a) / (b - a):.2f}")
    # without one day or coin-day
    c = lines[label(0, 0, 0)][1]
    for name, key in (("day", y.day), ("coin-day", y.cd)):
        n, d = ((v - y["F2 kind"]).groupby(key).sum() for v in (c, y["F2 strict"]))
        v = 1e4 * (K["F2"][0] + (n.sum() - n) / (d.sum() - d) * G["F2"][0])
        say(f"Headline without any one {name}: {v.min():.2f} to {v.max():.2f}")
    # transfer
    _, _, gap = theta(D, y, c, "F2")
    tests, missed = transfer(D, y, G["F2"][0] / gap[0])
    say(f"\nTRANSFER, share filled of the orders in doubt; all of them missed or none: {1e4 * missed[0]:.2f} bp")
    for name, t in tests.items():
        say(f"  {name}: {t['orders in doubt']} orders in doubt; {span(t['group'], 100, 0)} % against {span(t['others'], 100, 0)} %; makes the figure dearer by {span(t['bp'], 1e4)} bp (against all orders {1e4 * t['bp against all'][0]:.2f})")
    for name, k in (("hour", y.moment.between(6, 30)), ("side", y.wanted * y.sign > 0)):
        th, diff, _ = theta(D, y, c, "F2", k)
        say(f"  {name} alone, for the eye: figure by difference {span(K['F2'] + diff, 1e4)}, by theta {span(K['F2'] + th * G['F2'], 1e4)}")
    j = judge(head["figure"][0], tests)
    out["judge"] = j
    say(f"  dearest {1e4 * j['dearest']:.2f} bp; transfer fails: {j['fails'] or 'no'}; not shown: {j['unclear'] or 'no'}")
    # running away
    d = y[y.touched & ~y.beyond & ~y.takes]
    say("\nRUNNING AWAY, orders in doubt in three equal groups by the move to the end of the hour")
    d = d.sort_values("ran", kind="stable")
    for part in (d.iloc[k] for k in np.array_split(np.arange(len(d)), 3) if len(k)):
        say(f"  {len(part)} orders, moved {1e4 * part.ran.mean():.0f} bp: filled {100 * part[f'filled {label(0, 0, 0)}'].mean():.0f}%")
    # 2024
    now, fine = (R.year == 2024).to_numpy(), (R.step / R["last"] < BP).to_numpy()
    say("\n2024 (bar 4.5, shown only)")
    mix, plain = 0.0, 0.0
    for name, a, b in (("step 1 bp or more", ~y.fine, now & ~fine), ("finer", y.fine, now & fine)):
        th, diff, _ = theta(D, y, c, "F2", a)
        k, s = own("F2", b)
        w = size[b].sum() / size[now].sum()
        plain, mix = plain + w * (k + diff), mix + w * (k + th * (s - k))
        say(f"  {name}: {100 * w:.0f}% of the trading; kind {1e4 * k[0]:.2f}, strict {1e4 * s[0]:.2f}; plain difference {span(diff, 1e4)}, theta {span(th)}")
    k, s = own("F2", now)
    th, diff, _ = theta(D, y, c, "F2", y.day >= "2024-01-01")
    out["2024"] = {"mix": mix, "plain": plain}
    say(f"  Put together in the mix of 2024: by difference {span(plain, 1e4)}, by theta {span(mix, 1e4)}")
    say(f"  January to March 2024 alone: by difference {span(k + diff, 1e4)}, theta {span(th)}, figure {span(k + th * (s - k), 1e4)}")
    q = y.groupby("cd")[["h_day", "step_day", "volu"]].first().quantile([.05, .95])
    inside = np.logical_and.reduce([v.between(*q[n]) for n, v in (("h_day", R.h), ("step_day", R.step / R["last"]), ("volu", R.volu))])
    out["cover"] = float(size[now & inside].sum() / size[now].sum())
    say(f"  Cover {100 * out['cover']:.0f} of 100" + ("" if out["cover"] >= .8 else ": NOT SHOWN FOR 2024"))
    # the gate
    limits = bars_of_thirds()
    say("\nTHE GATE, F2, cautious")
    good = {}
    for tag, extra in (("headline", 0.0), ("dearest", j["extra"] / G["F2"][0])):
        good[tag] = True
        for u in range(2):
            t = out[label(0, u, 0)]["theta"]
            whole = K["F2"] + (t + extra) * G["F2"]
            by = []
            for q3 in range(3):
                a, b = own("F2", (R.third == q3).to_numpy())
                by.append(a + (t + extra) * (b - a))
            hit = [round(1e4 * v[0], 1) <= m for v, m in zip(by, limits, strict=True)]
            fine_ = round(1e4 * whole[0], 1) <= 4.3 and sum(hit) >= 2
            good[tag] &= fine_
            say(f"  1. {tag}, USD {USD[u]:.0f}: {span(whole, 1e4)} against 4.3; " + ", ".join(f"{n} {span(v, 1e4)} against {m}" for n, v, m in zip(p.THIRDS, by, limits, strict=True)) + f": {'met' if fine_ else 'NOT met'}")
    say("     thetas by third, USD 1000: " + ", ".join(f"{n} {span(theta(D, y, c, 'F2', y.third == q3)[0])}" for q3, n in enumerate(p.THIRDS)))
    strict = round(1e4 * (K["F2"] + G["F2"])[0], 1)
    say(f"  2. strict {strict} against 8.7: {'met' if strict <= 8.7 else 'NOT met'}")
    share, _ = money(R)
    three = all(v >= .9 for v in share.values())
    say("  3. at most 1% of what trades: " + ", ".join(f"USD {u:.0f} {100 * v:.1f} of 100" for u, v in share.items()) + f" against 90: {'met' if three else 'NOT met'}")
    e = uneven(R, days)
    four = e["single"] <= .01 and max(e["wait by the mean coin"], e["wait by the missed orders"]) <= .05
    say(f"  4. largest single loss {100 * e['single']:.2f}% against 1 (of orders not filled {100 * e['single, not filled']:.2f}%); one wait {100 * e['wait by the mean coin']:.2f}% (mean coin), {100 * e['wait by the missed orders']:.2f}% (missed orders) against 5: {'met' if four else 'NOT met'}")
    say("     Word of the head, AFTER both figures were known: an order rests until it is filled, so the figure of orders not filled counts and the condition is met. The program judges by its own reading, written before.")
    first_ = good["dearest"] if j["fails"] else good["headline"]
    met = first_ and strict <= 8.7 and three and four
    word = "NOT MET" if not met else "MET, TRANSFER NOT SHOWN" if j["unclear"] and not good["dearest"] else "MET" + (", at the dearest figure too" if good["dearest"] else "")
    out["gate"] = word
    say(f"  Conditions one by one: 1 {'met' if first_ else 'NOT met'}, 2 {'met' if strict <= 8.7 else 'NOT met'}, 3 {'met' if three else 'NOT met'}, 4 {'met' if four else 'NOT met'} (by the word of the head {'met' if e['single, not filled'] <= .01 and max(e['wait by the mean coin'], e['wait by the missed orders']) <= .05 else 'NOT met'})")
    say(f"  Judged: {'dearest' if j['fails'] else 'headline'}. {word}. Dearest figure {1e4 * j['dearest']:.2f} bp" + (", transfer to 01:00 not shown" if j["unclear"] else ""))
    lo, hi = np.nanquantile(head["figure"][1:], [.05, .95])
    say("\nTHE BOOK, fully paid, whole way, no leverage; arithmetic, no return was looked at\n" + the_book({"headline": head["figure"][0], "dearest": j["dearest"], "low end": lo, "high end": hi}).to_string(index=False))
    return out


def the_book(costs):
    """The formulas of r06_chances.py at the measured costs (28)."""
    from r06_chances import book, inputs
    sp, _, sd = inputs()
    way, gross, turn, edge = sp[["way", "gross exposure", "traded a day", "edge 2024"]].iloc[0]
    rng, rows = np.random.default_rng(1), []
    for part, e in (("2024", edge), ("half", edge / 2)):
        for name, c in costs.items():
            b = book(way, gross, turn, e, 1e4 * c, sd, rng)
            rows.append({"edge": part, "cost": name} | {k: b[k] for k in ("bp a trade", "edge/cost", "% a year", "swing")} | {"ratio": b["% a year"] / b["swing"]} | {k: b[k] for k in ("loss, middle", "loss, 1 in 10", "seen 23 months")})
    return pd.DataFrame(rows).round(2)


def main(argv):
    pd.set_option("display.width", 260, "display.max_columns", 40)
    store = Path(os.environ["QUANTDESK_STORE"])
    if argv[:1] == ["ranking"]:
        run_ranking(store)
    elif argv[:1] == ["replay"]:
        run_replay(store, *map(int, argv[1:3]))
    elif argv[:1] == ["figures"]:
        figures(collect(store), pd.read_pickle(out_dir(store) / "ranking.pkl"), np.load(out_dir(store) / "ranking_days.npz"))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
