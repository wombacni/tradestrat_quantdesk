# ruff: noqa: E501
"""crypto-r06 step 0, recomputed by the checker from the plan alone (own code, nothing imported).

The ranking's orders on Binance perpetuals, 2022 to 2024, resting first, on 5-minute bars. Readings of the
open sentences: notes/crypto-r06_checker.md. Development tables only; nothing dated 2025 is opened.

Run: python scripts/research_center.py run -- python scripts/research/center/crypto/r06_check.py [--follow] [--other]
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
DEV = S / "crypto_base/dev"
ZERO = pd.Timestamp("2020-01-01")
NBAR = 526_176
TAKE, MAKE, NO_HS = 5e-4, 2e-4, 20e-4
FORMS = {"F1": (6, False, True), "F2": (12, False, True), "F3": (24, False, True),
         "F4": (48, False, True), "F5": (12, True, True), "F6": (24, False, False)}
READINGS = ("kind", "strict")


def rank_scale(x):
    """Ranks of each row on the scale -1 to 1; missing stays missing."""
    n = np.isfinite(x).sum(1, keepdims=True)
    return 2 * (pd.DataFrame(x).rank(axis=1).to_numpy() - 1) / np.maximum(n - 1, 1) - 1


def ranking():
    """Weights (days x coins), the score, and the tables behind them."""
    t = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
    t = {k: t[k] for k in t.files}
    f = np.load(S / "crypto_models/run/forecasts.npz")
    days, times = pd.DatetimeIndex(t["days"]), pd.DatetimeIndex(f["times"])
    row = np.full(len(times), -1)
    row[times.get_indexer(days)] = np.arange(len(days))
    m, i = f["m"], f["i"]
    keep = row[m] >= 0
    z = np.full(t["have"].shape, np.nan)
    z[row[m][keep], i[keep]] = f["monthly M1"][keep, 1]
    z[~t["have"]] = np.nan
    y = rank_scale(z)
    there = np.isfinite(z)
    v = np.nan_to_num(rank_scale(np.where(there, t["vol"], np.nan)))
    b = np.nan_to_num(rank_scale(np.where(there, t["beta"], np.nan)))
    score = np.full(z.shape, np.nan)
    for d in range(len(days)):
        k = there[d]
        if k.sum() >= 20:
            x = np.column_stack([np.ones(k.sum()), v[d, k], v[d, k] ** 2, b[d, k]])
            score[d, k] = y[d, k] - x @ np.linalg.lstsq(x, y[d, k], rcond=None)[0]
    r = rank_scale(score)
    best, worst = np.nan_to_num(r) > 0.6, np.nan_to_num(r) < -0.6
    w = best / np.maximum(best.sum(1, keepdims=True), 1) - worst / np.maximum(worst.sum(1, keepdims=True), 1)
    return days, w, r, t


class Bars:
    def __init__(self):
        self.t = {q: np.load(DEV / f"um_5/{q}.npy", mmap_mode="r")
                  for q in ("open", "high", "low", "close", "trades")}
        assert self.t["open"].shape[1] == NBAR
        names = json.loads((DEV / "um_5/done.json").read_text())["names"]
        self.row = {n: k for k, n in enumerate(names)}

    def cut(self, j, a, b):
        return {q: np.array(x[j, a:min(b, NBAR)], dtype=float) for q, x in self.t.items()}


def tick(o, h, lo, c):
    """Smallest step between the prices of the bars, float32 noise removed."""
    x = np.concatenate([o, h, lo, c])
    x = x[np.isfinite(x) & (x > 0)]
    scale = 10.0 ** (6 - np.floor(np.log10(x)))
    u = np.unique(np.round(x * scale) / scale)
    d = np.diff(u)
    d = d[d > 3e-7 * u[1:]]
    return float(d.min()) if len(d) else 0.0


def one_order(bars, j, day, side, h, gap_fills_at_open=False):
    """Everything about one order, or the reason it is left out."""
    b0 = day * 288 + 12                       # the bar that starts 01:00 and ends 01:05
    past = bars.cut(j, b0 - 288, b0)
    traded = past["trades"] > 0
    if not traded.any():
        return "no trade in 24 hours"
    last_before = past["close"][traded][-1]
    span = 600
    while True:
        nxt = bars.cut(j, b0, b0 + span)
        live = (nxt["trades"] > 0) & np.isfinite(nxt["open"])
        if (len(live) > 48 and live[48:].any()) or b0 + span >= NBAR:
            break
        span *= 4
    if not live[:12].any():
        return "no open within the hour"
    first = int(np.argmax(live))
    ref = nxt["open"][first]
    step = tick(past["open"], past["high"], past["low"], past["close"])
    # last traded close before each bar of the first hour
    before, c = np.empty(12), last_before
    for k in range(12):
        before[k] = c
        if live[k]:
            c = nxt["close"][k]
    out = {"ref": ref, "first": first, "step": step, "before": last_before, "cost": {}, "fill": {}, "late": {}}
    for name, (wait, renew, off) in FORMS.items():
        for reading in READINGS:
            got = None
            for k in range(wait):
                if not live[k]:
                    continue
                base = before[k] if renew else last_before
                limit = base * (1 - side * h) if off else base
                opens_beyond = (renew or gap_fills_at_open or k == first) and side * (nxt["open"][k] - limit) < 0
                best = nxt["low"][k] if side > 0 else nxt["high"][k]
                passed = side * (limit - best)                 # how far the bar went beyond the limit
                need = 0.0 if reading == "kind" else max(step, 1e-4 * limit) * (1 - 1e-6)
                if passed >= need:
                    price = nxt["open"][k] if opens_beyond else limit
                    got = (k, price, opens_beyond)
                    break
            if got:
                cost = side * (got[1] / ref - 1) + MAKE
            else:
                rest = np.flatnonzero(live[wait:])
                if len(rest):
                    price, lag = nxt["open"][wait + rest[0]], int(rest[0])
                else:
                    price, lag = nxt["close"][live][-1], -1
                out["late"][name] = lag
                cost = side * (price * (1 + side * h) / ref - 1) + TAKE
            out["cost"][name, reading] = cost
            out["fill"][name, reading] = got
    return out


def build(left_h_published=False, gap_fills_at_open=False):
    days, w, r, t = ranking()
    bars = Bars()
    coins = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)
    um = coins[coins.market == "um"].coin.to_numpy()
    hs_hour = np.load(DEV / "um_60/hs.npy", mmap_mode="r")
    offset = ((days - ZERO) / pd.Timedelta(days=1)).astype(int).to_numpy()
    vr = pd.DataFrame(np.where(t["have"], t["volu"], np.nan)).rank(axis=1, pct=True).to_numpy()
    rows, left = [], []
    for d in range(1, len(days)):
        for c in np.flatnonzero(w[d] != w[d - 1]):
            was, now = w[d - 1, c], w[d, c]
            e = d if t["have"][d, c] else d - 1
            um_row = int(t["pick"][e, c])
            assert um_row >= 0
            h = float(hs_hour[um_row, offset[d] * 24 - 1])
            h = h if np.isfinite(h) else NO_HS
            pub = t["hs"][d, c]
            if left_h_published and not t["have"][d, c]:
                h = NO_HS
            rec = {"d": d, "c": c, "day": days[d], "was": was, "now": now, "size": abs(now - was),
                   "side": 1 if now > was else -1, "h": h, "h_pub": pub if np.isfinite(pub) else NO_HS,
                   "left_rank": not t["have"][d, c], "third": int(min(2, np.ceil(vr[e, c] * 3) - 1)),
                   "um_row": um_row, "coin": um[um_row]}
            if was * now < 0:
                g = "strong"
            elif was == 0:
                g = "strong" if abs(r[d, c]) > 0.8 else "weak openings"
            elif now == 0:
                g = "closings"
            elif rec["size"] < 0.2 * max(abs(was), abs(now)):
                g = "small adjustments"
            else:
                g = "larger same-side change"
            rec["group"] = g
            j = bars.row.get(um[um_row])
            res = "no 5-minute bars of the contract" if j is None else one_order(
                bars, j, int(offset[d]), rec["side"], h, gap_fills_at_open)
            if isinstance(res, str):
                left.append(rec | {"why": res})
                continue
            rec |= {"j5": j, "ref": res["ref"], "first": res["first"], "step_bp": 1e4 * res["step"] / res["ref"]}
            for (name, reading), v in res["cost"].items():
                got = res["fill"][name, reading]
                rec[f"{name} {reading}"] = 1e4 * v
                rec[f"{name} {reading} filled"] = got is not None
                rec[f"{name} {reading} at open"] = bool(got and got[2])
            rec["late_max"] = max(res["late"].values(), default=0)
            rec["no_trade_after"] = -1 in res["late"].values()
            rows.append(rec)
    o = pd.DataFrame(rows)
    o["hurried"] = 1e4 * (o.h + TAKE)
    return days, w, t, bars, o, pd.DataFrame(left), offset


def mean(x, col, weight="size"):
    return float(np.average(x[col], weights=x[weight]))


def report():
    days, w, t, bars, o, left, offset = build()
    n_days = len(days) - 1
    every = pd.concat([o, left])
    print(f"orders {len(every)}, kept {len(o)}, left out {len(left)}")
    if len(left):
        print(left.why.value_counts().to_string())
        print("left out: share of the trading", round(left["size"].sum() / every["size"].sum(), 5),
              "of them left the ranking", int(left.left_rank.sum()))
    print("orders a day by year", every.groupby(every.day.dt.year).size().div(
        pd.Series(days[1:].year).value_counts().sort_index()).round(1).to_dict())
    print("\nCHECK: all orders at the market")
    traded = every["size"].sum() / n_days
    for lab, col in (("h as published (left coin 20 bp)", "h_pub"), ("h of the hourly table", "h")):
        a = 1e4 * (every["size"] * (every[col] + TAKE)).sum()
        print(f"  {lab}: traded {traded:.4f} a day, {a / n_days:.3f} bp a day, {a / every['size'].sum():.3f} bp a trade")
    print("  orders of coins that left the ranking", int(every.left_rank.sum()), "share of trading",
          round(every[every.left_rank]["size"].sum() / every["size"].sum(), 4))
    print("\nSIX FORMS, bp a trade (weighted by size), kept orders; hurried", round(mean(o, "hurried"), 3))
    for f in FORMS:
        line = [f]
        for rd in READINGS:
            col = f"{f} {rd}"
            line.append(f"{rd} {mean(o, col):.3f} (filled {100 * mean(o, col + ' filled'):.2f}% by size, "
                        f"{100 * o[col + ' filled'].mean():.2f}% by number, at open {100 * mean(o, col + ' at open'):.1f}%)")
        print("  ".join(line))
    print("\nGROUPS, kind reading")
    order = ["strong", "weak openings", "closings", "small adjustments", "larger same-side change"]
    total = o["size"].sum()
    best = 0.0
    for g in order:
        x = o[o.group == g]
        if not len(x):
            print(f"  {g}: none")
            continue
        vals = {"hurried": mean(x, "hurried")} | {f: mean(x, f"{f} kind") for f in FORMS}
        cheap = min(vals, key=vals.get)
        best += vals[cheap] * x["size"].sum() / total
        print(f"  {g}: n {len(x)}, share {100 * x['size'].sum() / total:.2f}%  "
              + "  ".join(f"{k} {v:.2f}" for k, v in vals.items()) + f"  cheapest {cheap}")
    print(f"  best split with hindsight {best:.3f}")
    print("\nBY YEAR AND THIRD (0 = smallest), kind / strict")
    for key in ("year", "third"):
        by = o.day.dt.year if key == "year" else o.third
        for val, x in o.groupby(by):
            print(f"  {key} {val}: hurried {mean(x, 'hurried'):.2f}  " + "  ".join(
                f"{f} {mean(x, f + ' kind'):.2f}/{mean(x, f + ' strict'):.2f}" for f in FORMS))
    net_position(days, t, bars, o, offset)
    print("\nDIAGNOSTICS")
    print("  reference bar later than 01:00:", int((o['first'] > 0).sum()),
          "| remainder bar later than an hour after the wait:", int((o.late_max > 12).sum()),
          "| no trade after the wait:", int(o.no_trade_after.sum()))
    print("  price step bp of reference: median", round(o.step_bp.median(), 3), "share above 1 bp",
          round((o.step_bp > 1).mean(), 3))
    print("  half-spread bp: mean", round(1e4 * mean(o, "h"), 3), "share of orders at the 20 bp fill-in",
          round((o.h == NO_HS).mean(), 5))
    months = o.day.dt.to_period("M")
    g = o.assign(**{f: o[f"{f} kind"] * o["size"] for f in FORMS}).groupby(months)[list(FORMS) + ["size"]].sum()
    rng = np.random.default_rng(1)
    pick = rng.integers(0, len(g), (10000, len(g)))
    for f in FORMS:
        v = g[f].to_numpy()[pick].sum(1) / g["size"].to_numpy()[pick].sum(1)
        print(f"  {f} 90% of months drawn again: {np.quantile(v, .05):.2f} to {np.quantile(v, .95):.2f}")
    return o, left


def net_position(days, t, bars, o, offset):
    move = np.full(len(days), np.nan)
    pick = t["pick"]
    um_names = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False).query("market == 'um'").coin.to_numpy()
    for d in range(1, len(days)):
        got = []
        b0 = int(offset[d]) * 288 + 12
        for c in np.flatnonzero(t["have"][d]):
            j = bars.row.get(um_names[pick[d, c]])
            if j is None:
                continue
            x = bars.cut(j, b0, b0 + 12)
            live = x["trades"] > 0
            if live.any():
                got.append(x["close"][live][-1] / x["open"][live][0] - 1)
        move[d] = np.mean(got)
    signed = o["size"] * o.side * o["F2 kind filled"]
    net = signed.groupby(o.d).sum().reindex(range(1, len(days)), fill_value=0.0) / 2
    top = pd.Series(np.abs(move[1:]), index=range(1, len(days))).nlargest(10).index
    print("\nNET POSITION F2 kind, share of capital (sum of weights held / 2)")
    print("  ten days of largest mean move 01:00-02:00:")
    for d in top:
        print(f"    {days[d].date()}  mean move {100 * move[d]:+.2f}%  net {100 * net[d]:+.2f}%")
    print(f"  mean of the ten: size {100 * net[top].abs().mean():.2f}%, signed against the move "
          f"{100 * (-np.sign(move[top]) * net[top]).mean():+.2f}%")
    worst = net.abs().idxmax()
    print(f"  largest of all days: {100 * net[worst]:+.2f}% on {days[worst].date()} "
          f"(mean move {100 * move[worst]:+.2f}%); all days mean size {100 * net.abs().mean():.2f}%")


def other_readings():
    """Two open sentences read the other way; only to attribute a gap between two builds."""
    print("\nOTHER READINGS, bp a trade, kind / strict")
    for lab, kw in (("left coin at 20 bp", {"left_h_published": True}),
                    ("every gap through a standing order fills at the open", {"gap_fills_at_open": True})):
        o = build(**kw)[4]
        print(f"  {lab}: hurried {mean(o, 'hurried'):.3f}  " + "  ".join(
            f"{f} {mean(o, f + ' kind'):.3f}/{mean(o, f + ' strict'):.3f}" for f in FORMS))


def follow(o, bars, n=5, seed=20261230):
    """Five orders at random, bar by bar, in bp from the reference (no names, no prices)."""
    pick = np.random.default_rng(seed).choice(len(o), n, replace=False)
    for a, k in enumerate(sorted(pick)):
        x = o.iloc[k]
        b0 = int((x.day - ZERO) / pd.Timedelta(days=1)) * 288 + 12
        past = bars.cut(x.j5, b0 - 288, b0)
        before = past["close"][past["trades"] > 0][-1]
        b = bars.cut(x.j5, b0, b0 + 49)

        def bp(p, ref=x.ref):
            return 1e4 * (p / ref - 1)

        side = "buy" if x.side > 0 else "sell"
        print(f"\nORDER {a + 1}: {side}, h {1e4 * x.h:.2f} bp, step {x.step_bp:.2f} bp, last close {bp(before):+.2f}, "
              f"limit {bp(before * (1 - x.side * x.h)):+.2f}, hurried {x.hurried:.2f}")
        for i in range(49):
            if i < 13 or i in (23, 24, 47, 48):
                renewed = before if i == 0 else b["close"][i - 1]
                print(f"  bar {i:2d}: open {bp(b['open'][i]):+8.2f} high {bp(b['high'][i]):+8.2f} low "
                      f"{bp(b['low'][i]):+8.2f} close {bp(b['close'][i]):+8.2f}  renewed limit "
                      f"{bp(renewed * (1 - x.side * x.h)):+8.2f}")
        ext = b["low"] if x.side > 0 else b["high"]
        for w_ in (6, 12, 24, 48):
            e = ext[:w_].min() if x.side > 0 else ext[:w_].max()
            print(f"  furthest price our way in {w_} bars: {bp(e):+.2f}")
        for f in FORMS:
            print(f"  {f}: kind {x[f + ' kind']:+.2f} filled {x[f + ' kind filled']}   strict "
                  f"{x[f + ' strict']:+.2f} filled {x[f + ' strict filled']}")


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    orders, left_out = report()
    keep_in = os.environ.get("R06_CHECK_OUT")
    if keep_in:
        orders.to_pickle(Path(keep_in) / "orders.pkl")
        left_out.to_pickle(Path(keep_in) / "left.pkl")
    if "--follow" in sys.argv:
        follow(orders, Bars())
    if "--other" in sys.argv:
        other_readings()
