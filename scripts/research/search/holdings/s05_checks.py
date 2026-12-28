# ruff: noqa: E501
"""Checks of the two figures that stood out, written before they were run (all logged).

    <python> scripts/research/search/holdings/s05_checks.py forced | flows | ideas

forced (HO11 b, stocks sold by funds with outflows, seen at +19 points on 21 months)
  1 the same cause on the 13F reports, 24 quarters: institutions whose net sales exceed 5% of their old book count as having outflows;
    share of all institutional shares that these sold (variant c, the third and last of HO11). This is the real test.
  2 control: sold by funds WITHOUT outflows.  3 against stocks of the same size half and the same fifth of 6-month return.
  4 without the first rebalance (March 2020); excess by rebalance; without the five best names.
ideas (HO01 b, best ideas few hold; HO08 a, openings at 2%)
  5 inside large and small companies.  6 same past-return match.  7 filled 27 days later.  8 control for HO01 b: fewest holders among
    stocks any C manager holds.  9 without the five best names."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from hlib import (
    book,
    columns,
    equal,
    log,
    monthly,
    quarter_of,
    run,
    screen,
    signal_rows,
    stocks,
    tstat,
)
from s03_screens import Data, top


def matched(rows, weights, elig) -> pd.Series:
    """Equal weight of eligible stocks in the same size half and fifth of 126-day return, cells weighted as in the book."""
    s, out = stocks(), []
    lr = np.log1p(np.nan_to_num(s["r"]))
    for t, w, e in zip(rows, weights, elig, strict=True):
        past = np.where(e, lr[max(t - 126, 0):t + 1].sum(axis=0), np.nan)
        o = np.zeros(len(w))
        for g in (s["big"][t], ~s["big"][t]):
            b = np.floor(pd.Series(np.where(g, past, np.nan)).rank(pct=True).to_numpy() * 4.9999)
            for k in range(5):
                o += equal((b == k).astype(float)) * w[b == k].sum()
        out.append(o)
    return run(rows, out, 0.0)["r"]


def past_match(idea, name, rows, w, elig) -> None:
    r = run(rows, w)["r"]
    d = monthly(r) - monthly(matched(rows, w, elig))
    fig = f"vs same size half and past-return fifth {d.mean() * 12:+.1%} (t {tstat(d):.1f}), {len(d)} months"
    print(idea, name, fig)
    log(idea, name, f"{r.index[0].date()} to {r.index[-1].date()}", fig)


def without_best(idea, name, rows, w, elig, n=5) -> None:
    s = stocks()
    gain = np.zeros(len(w[0]))
    for i, t in enumerate(rows):
        b = rows[i + 1] + 1 if i + 1 < len(rows) else len(s["days"]) - 1
        g = np.prod(1 + np.nan_to_num(s["r"][t + 2:b + 1]), axis=0) - 1
        gain += w[i] * g
    best = np.argsort(-gain)[:n]
    print("best names", [(str(s["names"][j]), round(float(gain[j]), 3)) for j in best], "sum of all", round(float(gain.sum()), 3))
    v = []
    for x in w:
        y = x.copy()
        y[best] = 0
        v.append(y * x.sum() / max(y.sum(), 1e-12))
    screen(idea, name, rows, v, elig)


def by_rebalance(rows, w, elig) -> None:
    s = stocks()
    a, b = run(rows, w)["r"], run(rows, [equal(e.astype(float)) for e in elig], 0.0)["r"]
    for i, t in enumerate(rows):
        u = s["days"][rows[i + 1] + 1] if i + 1 < len(rows) else s["days"][-1]
        m = (a.index > s["days"][t + 1]) & (a.index <= u)
        print("  ", s["days"][t].date(), f"book {(1 + a[m]).prod() - 1:+.1%}, equal weight {(1 + b[m]).prod() - 1:+.1%}", f"large {w[i][s['big'][t]].sum():.0%}")


def practice(name, rows, w) -> None:
    """What the owner would hold: price, dollar volume, rounding loss in whole shares, orders."""
    s = stocks()
    pr = np.concatenate([s["price"][t][x > 0] for t, x in zip(rows, w, strict=True)])
    dv = np.concatenate([s["dv"][t][x > 0] for t, x in zip(rows, w, strict=True)])
    orders = np.mean([((a > 0) != (b > 0)).sum() for a, b in zip(w[:-1], w[1:], strict=True)])
    idle = {c: round(float(np.mean([1 - (np.floor(c / 50 / p) * p) / (c / 50) for p in pr])), 3) for c in (10_000, 25_000, 50_000, 100_000)}
    print(name, "price median, 90%", np.quantile(pr, [.5, .9]).round(0), "dollar volume median, 10% (m)", (np.quantile(dv, [.5, .1]) / 1e6).round(1), "names in and out a quarter", orders.round(0), "idle money by capital", idle)


def forced_13f(d: Data) -> list[np.ndarray]:
    s, out = stocks(), []
    n = len(s["names"])
    for t in d.rows:
        q, day = quarter_of(s["days"][t]), s["days"][t]
        b, o = book(q, day), book(q - pd.offsets.QuarterEnd(1), day)
        col = columns(b, t)
        f = []
        for x in (b, o):
            x["col"] = x["sec"].map(col)
            f.append(x[~x["flag"] & x["col"].notna()].astype({"col": int}).groupby(["mgr", "col"], as_index=False)[["shares", "value"]].sum())
        x, y = f
        px = (x["value"] / x["shares"]).groupby(x["col"]).median()
        j = y[y["mgr"].isin(x["mgr"].unique())].merge(x[x["mgr"].isin(y["mgr"].unique())], on=["mgr", "col"], how="outer", suffixes=("0", "")).fillna(0)
        r = (j["shares"] / j["shares0"].replace(0, np.nan))[(j["shares"] > 0) & (j["shares0"] > 0)].groupby(j["col"]).median()
        j["s0"] = j["shares0"] * j["col"].map(r.where((r - 1).abs() > .15, 1.0)).fillna(1.0)
        net = ((j["shares"] - j["s0"]) * j["col"].map(px)).groupby(j["mgr"]).sum() / j.groupby("mgr")["value0"].sum()
        weak = j["mgr"].map(net) < -.05
        sold = (j["s0"] - j["shares"]).clip(lower=0).where(weak, 0.0)
        out.append((sold.groupby(j["col"]).sum() / j.groupby("col")["s0"].sum()).replace(np.inf, np.nan).reindex(range(n)).to_numpy())
        print(day.date(), "institutions", len(net), "with net sales over 5%", round(float((net < -.05).mean()), 2), "median share sold", round(float(np.nanmedian(out[-1])), 3), flush=True)
    return out


def forced() -> None:
    d = Data()
    w = top(forced_13f(d), d.elig)
    screen("HO11", "c sold by institutions with outflows (13F)", d.rows, w, d.elig)
    past_match("HO11", "c past-return match", d.rows, w, d.elig)
    late = [i for i, t in enumerate(d.rows) if stocks()["days"][t] >= pd.Timestamp("2020-02-01")]
    screen("HO11", "c only from February 2020 (the months of b)", [d.rows[i] for i in late], [w[i] for i in late], [d.elig[i] for i in late])


def flow_checks() -> None:
    from s04_copy_and_flows import flows
    z = flows(save=False)
    rows, elig = z["rows"], z["elig"]
    w = top(z["press"], elig, rows=rows)
    by_rebalance(rows, w, elig)
    past_match("HO11", "b past-return match", rows, w, elig)
    screen("HO11", "b control: sold by funds without outflows", rows, top(z["all_sold"], elig, rows=rows), elig)
    screen("HO11", "b without the first rebalance", rows[1:], w[1:], elig[1:])
    without_best("HO11", "b without the five best names", rows, w, elig)
    practice("HO11 b", rows, w)


def ideas() -> None:
    d = Data()
    s = stocks()
    few = [np.where(y > 0, x / np.maximum(y, 1), np.nan) for x, y in zip(d.f("best_C"), d.f("n_A"), strict=True)]
    big = [e & s["big"][t] for e, t in zip(d.elig, d.rows, strict=True)]
    small = [e & ~s["big"][t] for e, t in zip(d.elig, d.rows, strict=True)]
    held = [np.where(c >= 1, -a, np.nan) for c, a in zip(d.f("n_C"), d.f("n_A"), strict=True)]
    for idea, tag, x, floor in (("HO01", "b", few, None), ("HO08", "a", d.f("open2"), 0)):
        w = top(x, d.elig, floor=floor)
        screen(idea, f"{tag} large only", d.rows, top(x, big, floor=floor), big)
        screen(idea, f"{tag} small only", d.rows, top(x, small, floor=floor), small)
        past_match(idea, f"{tag} past-return match", d.rows, w, d.elig)
        without_best(idea, f"{tag} without the five best names", d.rows, w, d.elig)
        lag = signal_rows("later")
        el = [e & np.isfinite(s["close"][t + 1]) for e, t in zip(d.elig, lag, strict=True)]
        screen(idea, f"{tag} filled 27 days later", lag, [np.where(e, v, 0) for e, v in zip(el, w, strict=True)], el)
    practice("HO01 b", d.rows, top(few, d.elig))
    screen("HO01", "b control: fewest holders among names of C", d.rows, top(held, d.elig), d.elig)


if __name__ == "__main__":
    {"forced": forced, "flows": flow_checks, "ideas": ideas}[sys.argv[1]]()
