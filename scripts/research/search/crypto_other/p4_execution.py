# ruff: noqa: E501
"""Fourth pass, question 2: waiting orders against taking at once. Variants: p4_variants.yaml.

    python p4_execution.py [--log]      writes p4_orders.csv (per order) and p4_execution.csv (the books)
    python p4_execution.py --touch      optimistic bound: a trade AT the limit fills; writes *_touch.csv
    python p4_execution.py --skip       the first form: the shared layer's rule that the first bar never fills; writes *_skip.csv

Prices relative to ``ref``, the first trade after the order's moment. A cost is what a trade of one dollar pays more than ``ref``.
"""
import sys

import numpy as np
import p4_large as g
import pandas as pd
from base import log, tables

LIMITS = {"A bid, 30 min": (1.0, 6), "B bid, 2 h": (1.0, 24), "C close, 2 h": (0.0, 24)}
SKIP = "s" if "--skip" in sys.argv else ""                             # first form: the first bar never fills (see the area file)
TOUCH = "--touch" in sys.argv                                          # optimistic bound: a trade at the limit already fills the order
FEES = {"archive 10/10": (10e-4, 10e-4), "Alpaca 15/25": (15e-4, 25e-4)}


class Orders:
    """What orders at the moments of one table would have paid. side 0: buy, 1: sell; day x coin."""

    def __init__(self, tag: str, names: list):
        z = np.load(g.SCRATCH / f"p4_{tag}.npz")
        at = {str(n): j for j, n in enumerate(z["names"])}
        col = np.array([at.get(n, -1) for n in names])

        def cut(k):
            x = z[k][:, np.maximum(col, 0)].copy()
            x[:, col < 0] = np.nan
            return x
        self.when, self.missing = pd.DatetimeIndex(z["when"]), col < 0
        close, ref, step = cut("close"), cut("ref"), cut("step")
        self.known = np.isfinite(ref) & np.isfinite(close)
        self.ref = np.where(self.known, ref, np.nan)
        self.hs = np.nan_to_num(cut("hs"), nan=30e-4)
        self.fill, self.at_limit, self.at_end = {}, {}, {}
        for n, (off, w) in LIMITS.items():
            end = np.where(np.isfinite(cut(f"end{w}")), cut(f"end{w}"), ref)
            for side, sign in ((0, 1), (1, -1)):
                limit = close * (1 - sign * off * self.hs)
                need = 0.0 if TOUCH else np.maximum(step, 1e-4 * limit)
                with np.errstate(invalid="ignore"):
                    self.fill[n, side] = (cut(f"low{w}{SKIP}") <= limit - need) if side == 0 else (cut(f"high{w}{SKIP}") >= limit + need)
                    self.at_limit[n, side] = sign * (limit / ref - 1)       # paid beyond ref, negative = better
                    self.at_end[n, side] = sign * (end / ref - 1)
                self.fill[n, side] &= self.known


def simulate(o: Orders, w: np.ndarray, px: np.ndarray, gone: np.ndarray, mode: str, end: str, fees: tuple, e: np.ndarray | None = None, keep: bool = False) -> dict:
    """Daily book. ``w``: weights wanted at each order moment; ``px``: price there (last known for a silent coin); ``gone``: ended.
    ``e``: next day's return against the coin's class; ``mode`` 'taker' or a limit, ``end`` 'taker' or 'dropped'."""
    maker, taker = fees
    n = len(w)
    units, cash = np.zeros(w.shape[1]), 1.0
    value, over, expo, paid, turn, trips, orders = np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), 0, []
    for t in range(n):
        v = cash + units @ px[t]
        now = units * px[t] / v
        d = w[t] - now
        d[np.abs(d) < 1e-7] = 0
        buy = d > 0
        now_cost = np.where(gone[t], 3 * (taker + o.hs[t]), taker + o.hs[t])
        if mode == "taker":
            cost = now_cost
        else:
            f = np.where(buy, o.fill[mode, 0][t], o.fill[mode, 1][t])
            good = np.where(buy, o.at_limit[mode, 0][t], o.at_limit[mode, 1][t]) + maker
            late = np.where(buy, o.at_end[mode, 0][t], o.at_end[mode, 1][t]) + taker + o.hs[t]
            forced = gone[t] | ~o.known[t]
            cost = np.where(forced, now_cost, np.where(f, good, late))
            if end == "dropped":
                d = np.where(f | forced, d, 0.0)
                have = max(1 - now.sum() - np.minimum(d, 0).sum(), 0)
                up = np.maximum(d, 0)
                if up.sum() > have:
                    d = np.where(d > 0, d * have / up.sum(), d)
        if keep:
            k = np.flatnonzero(np.abs(d) > 0)
            orders.append(pd.DataFrame({"t": t, "j": k, "size": np.abs(d[k]), "side": np.where(d[k] > 0, 0, 1), "whole": (now[k] <= 1e-9) | (w[t][k] <= 1e-9)}))
        pay = np.abs(d) @ np.nan_to_num(cost)
        new = now + d
        trips += int(((new <= 1e-9) & (now > 1e-9)).sum())
        turn[t], paid[t], expo[t], value[t] = np.abs(d).sum(), pay, new.sum(), v
        if e is not None:
            over[t] = new @ np.nan_to_num(e[t]) - pay
        units = np.divide(new * v, px[t], out=np.zeros(len(new)), where=px[t] > 0)
        cash = v * (1 - new.sum() - pay)
    r = value[1:] / value[:-1] - 1
    return {"r": r, "over": over, "expo": expo.mean(), "paid": paid, "turn": turn.mean(), "trips": trips / n * 365.25, "orders": pd.concat(orders) if keep else None}


def models() -> tuple:
    """The 24-hour book of the trees as run: 00 UTC, in at the best fifth, stays in the best two fifths."""
    o = Orders("t01", g.NAMES)
    rows = np.flatnonzero((g.TIME.hour == 0) & (g.TIME + pd.Timedelta(hours=1) <= o.when[-1]))
    row_of = dict(zip(g.TIME[rows] + pd.Timedelta(hours=1), rows, strict=True))
    fifth = np.floor(g.share(np.where(g.USE, g.FORECAST["M1"], np.nan)) * 5)
    held, w, e = np.zeros(len(g.NAMES), bool), np.zeros(o.ref.shape), np.zeros(o.ref.shape)
    market = g.average(g.F, g.USE)
    for t, day in enumerate(o.when):
        q = row_of.get(day)
        if q is not None:                                                # no decision in a standstill: hold on
            with np.errstate(invalid="ignore"):
                held = (fifth[q] == 4) | (held & (fifth[q] >= 3))
            e[t] = g.F[q] - g.BETA[q] * market[q]
            for c in range(3):
                k = g.USE[q] & (g.Z["cls"][q] == c) & np.isfinite(g.F[q])
                if k.sum() > 1:
                    e[t, k] = g.F[q, k] - (g.F[q, k].sum() - g.F[q, k]) / (k.sum() - 1)
        w[t] = held / max(held.sum(), 1)
    i = g.HOUR.get_indexer(o.when)
    return o, w, g.P[i], i[:, None] > g.LAST[None, :], e


def trend() -> tuple:
    """T1 of the map: every eligible coin but Bitcoin and Ether above its price of 28 days ago, 1/N times min(1, 60%/volatility)."""
    import p3_lib as p
    o = Orders("t00", p.NAMES)
    dec = p.T.get_indexer(o.when - pd.Timedelta(days=1))
    now = p.T.get_indexer(o.when)
    past, vol = p.past(28)[dec], p.vol(30)[dec]
    ok = p.ELIG[dec] & np.isfinite(past) & np.isfinite(vol) & (dec >= 0)[:, None]
    ok[:, [p.BTC, p.ETH]] = False
    with np.errstate(all="ignore"):
        w = np.where(ok & (past > 0), np.minimum(1, 0.6 / vol), 0.0) / np.maximum(ok.sum(axis=1), 1)[:, None]
    first = int(np.flatnonzero(o.when == pd.Timestamp("2018-01-03"))[0])
    w[:first] = 0
    return o, w, np.nan_to_num(np.where(o.known, o.ref, p.P[now])), p.DEAD[now], None


def per_order(name: str, o: Orders, px: np.ndarray, x: pd.DataFrame) -> list[dict]:
    """Costs and what happened next, orders weighted by size, whole entries and exits and the small ones."""
    t, j, side, size = (x[k].to_numpy() for k in ("t", "j", "side", "size"))
    ok = o.known[t, j] & (t + 1 < len(px))
    t, j, side, size = t[ok], j[ok], side[ok], size[ok]
    sign, rows, day = np.where(side == 0, 1, -1), [], o.when[t]
    nxt = sign * (px[t + 1, j] / px[t, j] - 1)
    m, at = g.month_draws(day)
    of = lambda k: np.where(side == 0, k[0][t, j], k[1][t, j])  # noqa: E731
    for n in LIMITS:
        f, lim, end = (of([d[n, 0], d[n, 1]]) for d in (o.fill, o.at_limit, o.at_end))
        after = sign * (px[t + 1, j] / (px[t, j] * (1 + sign * end)) - 1)

        def mean(v, k, w=size):
            return float((v[k] * w[k]).sum() / w[k].sum())

        def gap(v, f=f):
            a, b = (np.stack([np.bincount(m[k], (v * size)[k], m.max() + 1), np.bincount(m[k], size[k], m.max() + 1)]) for k in (f, ~f))
            z = a[0][at].sum(axis=1) / a[1][at].sum(axis=1) - b[0][at].sum(axis=1) / b[1][at].sum(axis=1)
            return np.quantile(z, [.025, .975]) * 1e4
        for who, k in (("all", np.ones(len(t), bool)), ("buys", side == 0), ("sales", side == 1)):
            p, hs = mean(f * 1.0, k), mean(o.hs[t, j], k)
            row = {"book": name, "limit": n, "orders": who, "count": int(k.sum()), "fill": p, "half-spread": hs,
                   "spread saved": mean(o.hs[t, j] * f, k), "better price of filled": -mean(lim * f, k), "price run away, unfilled": mean(end * ~f, k)}
            row["saved a side"] = row["spread saved"] + row["better price of filled"] - row["price run away, unfilled"]
            row |= {"next day, filled": mean(nxt, k & f), "next day, unfilled": mean(nxt, k & ~f), "after the wait, filled": mean(after, k & f), "after the wait, unfilled": mean(after, k & ~f),
                    "in the wait, filled from limit": mean(end - lim, k & f)}
            if who == "all":
                a, b = gap(nxt), gap(after)
                row |= {"gap low": a[0], "gap high": a[1], "gap after low": b[0], "gap after high": b[1]}
            rows.append({q: v * 1e4 if isinstance(v, float) and q not in ("fill", "gap low", "gap high", "gap after low", "gap after high") else v for q, v in row.items()})
    return rows


def main():
    out, orders = [], []
    for name, make in (("trees 24 h", models), ("trend 28 days", trend)):
        o, w, px, gone, e = make()
        px = np.nan_to_num(px)
        lost = np.abs(w[:, o.missing]).sum() / np.abs(w).sum()
        base = simulate(o, w, px, gone, "taker", "taker", FEES["archive 10/10"], e, keep=True)
        orders += per_order(name, o, px, base["orders"])
        for fn, fee in FEES.items():
            first = None
            for mode, end in [("taker", "taker")] + [(n, x) for n in LIMITS for x in ("taker", "dropped")]:
                b = simulate(o, w, px, gone, mode, end, fee, e)
                a = int(np.argmax(w.sum(axis=1) > 0))
                r, idx = b["r"][a:], o.when[a:-1]
                ret, dd = g.figures(r)
                row = {"book": name, "fees": fn, "order": mode, "unfilled": end, "ret": ret, "dd": dd, "invested": b["expo"], "trips": b["trips"], "turn a day": b["turn"],
                       "cost a round trip": 2e4 * b["paid"].sum() / (b["turn"] * len(b["paid"]))}
                first = r if first is None else first
                i = g.interval(r - first, idx)
                row |= {"against taker": i["mean"] * 1e4, "low": i["low"] * 1e4, "high": i["high"] * 1e4}
                if e is not None:
                    i = g.interval(b["over"][a:-1], idx)
                    row |= {"over class": i["mean"] * 1e4, "over low": i["low"] * 1e4, "over high": i["high"] * 1e4, "over p": i["p"]}
                    row |= {f"over {y}": b["over"][a:-1][idx.year == y].mean() * 1e4 for y in (2022, 2023, 2024)}
                out.append(row)
        print(name, "weight without 5-minute bars", round(float(lost), 4), "orders", len(base["orders"]), "whole", round(float((base["orders"]["size"] * base["orders"]["whole"]).sum() / base["orders"]["size"].sum()), 2))
    here, tail = tables.Path(__file__).parent, "_skip" if SKIP else "_touch" if TOUCH else ""
    f, q = pd.DataFrame(out), pd.DataFrame(orders)
    f.round(4).to_csv(here / f"p4_execution{tail}.csv", index=False)
    q.round(3).to_csv(here / f"p4_orders{tail}.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(q.round(2).T.to_string())
    print(f.round(3).to_string())
    if "--log" in sys.argv:
        for r in q.to_dict("records"):
            log("p4-q2" + tail, f"{r['book']}, limit {r['limit']}, {r['orders']}", "to 2024-12-31", f"filled {r['fill']:.0%}, saved a side {r['saved a side']:.1f} bp, next day filled {r['next day, filled']:.0f} unfilled {r['next day, unfilled']:.0f}")
        for r in f.to_dict("records"):
            log("p4-q2" + tail, f"{r['book']}, {r['order']}, unfilled {r['unfilled']}, fees {r['fees']}", "to 2024-12-31", f"net {r['ret']:.1%} dd {r['dd']:.0%}, against taker {r['against taker']:.1f} bp a day" + ("" if pd.isna(r.get("over class", np.nan)) else f", over class {r['over class']:.1f} p {r['over p']:.3f}"))


if __name__ == "__main__":
    main()
