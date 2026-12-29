"""The rules of sections 2 and 3 a second time, account by account and bar by bar, written from the
plan's text and slow on purpose. Used by the tests against `follow` and `book`."""

from __future__ import annotations

import math

import numpy as np
from load import Changes, Market
from rules import CFG, DAY, STEP, ZERO


def fill_bar(t: int, wait: int) -> int:
    k = 0 if t < ZERO else (t - ZERO) // STEP
    while ZERO + k * STEP < t + wait:
        k += 1
    return k


def follower(ch: Changes, i: int, coin_of, mk: Market, wait: int = 60) -> list[dict]:
    """Every trade a follower of account i would make with places without limit."""
    mine = np.flatnonzero((ch.account == i) & (ch.market < len(coin_of)))
    blocks: dict = {}
    for r in mine:
        blocks.setdefault((int(ch.block[r]), int(ch.market[r]), bool(ch.long[r])), []).append(r)
    state: dict = {}
    out = []
    for (block, market, long), rows in sorted(blocks.items()):
        s = state.setdefault((market, long), {"size": 0.0, "top": 0.0, "trade": None})
        before, sold = s["size"], False
        for r in sorted(rows, key=lambda r: not ch.up[r]):
            if ch.up[r]:
                s["size"] += ch.usd[r]
            else:
                s["size"], sold = max(0.0, s["size"] - ch.usd[r]), True
        t = int(ch.time[rows[0]])
        s["top"] = max(s["top"], s["size"])
        if sold and (s["size"] < 1 or s["size"] < 0.01 * s["top"]):
            s["size"] = 0.0
        if before == 0 and s["size"] > 0:
            s["trade"] = {
                "market": market, "coin": int(coin_of[market]), "side": 1 if long else -1,
                "block": block, "time": t, "entry": fill_bar(t, wait), "out": None,
            }  # fmt: skip
            out.append(s["trade"])
        elif s["trade"] and s["trade"]["out"] is None and s["size"] < s["top"] / 2:
            s["trade"]["out"] = fill_bar(t, wait)
        if s["size"] == 0:
            s["top"], s["trade"] = 0.0, None
    done = []
    for x in out:
        a, c = x["entry"], x["coin"]
        if a > mk.last or not mk.bar[a, c] or x["out"] == a:
            continue
        x["price"], x["exit"], k = mk.close[a, c], None, a
        while x["exit"] is None and k < mk.last:
            k += 1
            due = x["out"] is not None and k >= x["out"]
            stop = x["side"] < 0 and mk.close[k, c] >= 1.9 * x["price"]
            if due or stop or k - a >= 30 * DAY or k == mk.ends[c]:
                x["exit"] = k
        done.append(x)
    return sorted(done, key=lambda x: (x["entry"], x["block"], x["market"], x["side"]))


def month_edge(mk: Market, m: int) -> int:
    return mk.cal.first_day(m) * DAY


def list_of(tr: list[dict], mk: Market) -> list[dict]:
    """The one list of an account with places by month of entry."""

    def is_open(x, k):
        return x["entry"] <= k and (x["exit"] is None or x["exit"] > k)

    held, out = [], []
    together = [sum(is_open(y, z["entry"]) for y in tr) for z in tr]
    for x in tr:
        m = 0
        while ZERO + month_edge(mk, m + 1) * STEP <= x["time"]:
            m += 1
        x["month"], end = m, month_edge(mk, m)
        seen = [n for n, z in zip(together, tr, strict=True) if end - 183 * DAY < z["entry"] <= end]
        places = max(1, math.ceil(np.median(seen))) if seen else 1
        held = [y for y in held if is_open(y, x["entry"])]
        if len(held) < places and sum(y["share"] for y in held) + 1 / places <= 1 + 1e-9:
            x["share"] = 1 / places
            held.append(x)
            out.append(x)
    return out


def replay(followed: list[dict], mk: Market, stake: float, capital: float, least: float, end: bool):
    """Bar by bar: net result and lead a day, as a share of `capital`. Positions carry `share`."""
    days, coins = mk.cal.days, len(mk.names)
    rate = [
        5e-4 + CFG["costs"]["half_spread_bp"].get(n, CFG["costs"]["half_spread_bp"]["other"]) / 1e4
        for n in mk.names
    ]
    used, open_, held = 0.0, [], np.zeros(coins)
    net, weight = np.zeros(days), np.zeros((days, coins))
    left = 0
    by_bar: dict = {}
    for x in followed:
        by_bar.setdefault(x["entry"], []).append(x)
    for k in range(mk.last + 1):
        if k:
            d = (k - 1) // DAY
            for c in np.flatnonzero(held):
                fee = mk.paid[k, c] - mk.paid[k - 1, c]
                net[d] += held[c] * (mk.close[k, c] - mk.close[k - 1, c] - fee)
        gone = [x for x in open_ if x["exit"] == k or (end and k == mk.last)]
        new = []
        for x in gone:
            open_.remove(x)
            used -= x["share"] * stake
        for x in by_bar.get(k, []):
            if used + x["share"] * stake > capital + 1e-6:
                left += 1
                continue
            used += x["share"] * stake
            new.append(x)
        open_ += new
        if gone or new:
            for c in range(coins):
                mine = [x for x in open_ if x["coin"] == c]
                want = sum(x["side"] * x["share"] * stake / x["price"] for x in mine)
                usd = abs(want - held[c]) * np.nan_to_num(mk.close[k, c])
                if usd > 1e-9 and (usd >= least or not mine):
                    net[max(k - 1, 0) // DAY] -= usd * rate[c]
                    held[c] = want
                elif not mine:
                    held[c] = 0.0
        if k < mk.last:
            for c in np.flatnonzero(held):
                weight[k // DAY, c] += held[c] * mk.close[k, c] / DAY
    lead = net.copy()
    for d in range(days):
        w = weight[max(0, d - 28) : d].sum(axis=0) / 28
        for c in np.flatnonzero(w):
            a, b = d * DAY, (d + 1) * DAY
            p = mk.close[a, c]
            lead[d] -= w[c] * (mk.close[b, c] - p - mk.paid[b, c] + mk.paid[a, c]) / p
    return net / capital, lead / capital, left
