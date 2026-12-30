# ruff: noqa: E501
"""Skeptic of models-r07: a second way to the ceiling, forms left out, concentration, and whether the lots wait like the ranking.

    python r07_ceiling_second_way.py <folder with tables.npz>

ARITHMETIC ONLY: positions times published spreads by rank. No price after a decision is read; no return of any book is formed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r07_ceiling as rc  # noqa: E402
from r07_links import YEARS, link, table, trades  # noqa: E402

K, K4 = "trees, 24 h, yearly", "trees, 4 h, yearly"
C = 6.6


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year = t["times"].year.to_numpy()
    f, w = t[K], t["week"]
    scale = np.nan_to_num(t["price"]) / t["equity"][:, None]
    W = np.nan_to_num(t["units"] * scale)

    def rate(share=1.0, k=K):
        ab = rc.slopes(t, k, 1 / 42, share)
        a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
        return np.nan_to_num(a * t[k] + b * w), a, b

    r, a, b = rate()
    half = rate(.5)[0]

    def show(name, h, extra=""):
        x, z = rc.implied(t, h, r, keep), rc.implied(t, h, half, keep)
        c66, c45 = x["cost saved"], x["cost saved"] * 4.5 / 6.6
        print(f"{name:58s} 2022 {x[2022]:5.2f} 2023 {x[2023]:5.2f} 2024 {x[2024]:5.2f} | half {z[2024]:5.2f} | traded {x['traded a day']:.3f} "
              f"saved {c66:5.2f} | 2024 net at 6.6 {x[2024] + c66:5.2f}, at 4.5 {x[2024] + c45:5.2f}; half net 6.6 {z[2024] + c66:5.2f} | away {x['away']:.3f} {extra}")
        return x

    print("## A second way: money away x days x worth of a day, 2024")
    m24 = keep & (year == 2024)
    for n in (6, 18, 42):
        h = rc.timed(t, rc.by_rank(f, 0), n)
        off = np.nan_to_num((h - t["units"]) * scale)
        s = -np.sign(off)                                             # direction of the trade that waits
        g = np.abs(off)[m24]
        rank_against = np.nansum(g * np.nan_to_num(-s * f)[m24]) / g.sum()
        away = g.sum() / m24.sum()
        for day, what in ((18.9, "18.9 bp a day, perpetuals by share"), (23.5, "23.5, spot of 2024"), (18.9 * 6 * .231, "18.9 renewed each 4 h")):
            print(f"wait {n:3d} steps: away {away:.4f}, mean rank against {rank_against:.2f}, {what}: {away * 365 * rank_against * day / 1.6 / 100:.2f} points")

    print("\n## B the page's own forms, and longer or laxer waits")
    for n, name in ((18, "3 days"), (42, "7 days"), (10 ** 6, "no limit")):
        for q in (.2, 0, -.2, -.4):
            show(f"wait {name}, unless rank toward trade above {-q:+.1f}", rc.timed(t, rc.by_rank(f, q), n))

    print("\n## C shape: fifths as published (best +15.1, worst -24.2 of 39.3) instead of a straight line; and small coins 1.5 times")
    step = np.select([f < -.6, f < -.2, f < .2, f < .6, f >= .6], [-24.2, 0, 3, 6.1, 15.1], np.nan) / 39.3 * 1.6
    hs = pd.DataFrame(np.where(np.isfinite(f), t["hs"], np.nan)).rank(axis=1, pct=True).to_numpy()
    size = np.select([hs > 2 / 3, hs > 1 / 3, hs <= 1 / 3], [53.7, 33.9, 31.5], 39.7) / 39.7
    for n, name in ((6, "1 day"), (18, "3 days"), (42, "7 days")):
        for q in (0, .4, .6):
            h = rc.timed(t, rc.by_rank(f, q), n)
            off = np.nan_to_num((h - t["units"]) * scale)
            out = {}
            for what, x in (("line", r), ("fifths", np.nan_to_num(a * step + b * w)), ("line, by size", np.nan_to_num(a * f * size + b * w)),
                            ("fifths, by size", np.nan_to_num(a * step * size + b * w))):
                out[what] = round((off * x).sum(1)[m24].mean() * 6 * 365 * 100, 2)
            g = np.abs(off)[m24]
            print(name, q, out, "share of waiting money in the third with the widest spread", round(g[hs[m24] > 2 / 3].sum() / g.sum(), 2),
                  "; buys that wait", round(np.abs(off[m24][off[m24] < 0]).sum() / g.sum(), 2),
                  "; all trades in that third", round(np.abs(trades(t))[m24][hs[m24] > 2 / 3].sum() / np.abs(trades(t))[m24].sum(), 2))

    print("\n## D the 4-hour trees beside the 24-hour trees: three slopes solved together")
    r3 = np.zeros_like(r)
    for y in YEARS:
        on = year == y
        L = np.eye(3)
        for i, j, p, q in ((0, 1, f, t[K4]), (0, 2, f, w), (1, 2, t[K4], w)):
            L[i, j] = L[j, i] = np.nanmean(link(p, q)[on])
        s4 = 6.1 * {2022: 13.9, 2023: 8.8, 2024: 4.3}[y] / 9.0
        rhs = np.array([28.2 * rc.DAY[K][1][y] / 35.1 * rc.FIRST4, s4, 88 * rc.WEEK[1][y] / 93.1 / 42]) / 1.6 / 1e4
        c = np.linalg.solve(L, rhs)
        print(y, "first 4 h: day ranking", round(rhs[0] * 1.6e4, 1), "bp, 4-hour ranking", round(rhs[1] * 1.6e4, 1), "bp; link of the two", round(L[0, 1], 2), "slopes", np.round(c * 1e4, 2))
        r3[on] = np.nan_to_num(c[0] * f + c[1] * t[K4] + c[2] * w)[on]
    for n, name in ((6, "1 day"), (18, "3 days"), (42, "7 days")):
        h = rc.timed(t, lambda i, s: s * r3[i] < 0, n)
        x = rc.implied(t, h, r3, keep)
        print("wait while all three say so", name, {y: round(x[y], 2) for y in YEARS}, "saved", round(x["cost saved"], 2))

    print("\n## E a band round the week book: trade only when the day ranking pays for it; cap in % of the account a coin")
    eq = t["equity"]
    for cap in (.0025, .005, .01, .02):
        for M in (2, 4.3, 7):
            for only_less in (True, False):
                h, out = np.zeros(W.shape[1]), np.empty_like(t["units"])
                for i in range(len(W)):
                    with np.errstate(all="ignore"):
                        room = np.nan_to_num(cap * eq[i] / t["price"][i], posinf=0)
                    u = t["units"][i]
                    lo, hi = u - room, u + room
                    if only_less:                                     # never beyond the week position nor through zero, unless left over
                        lo, hi = np.where(u > 0, np.maximum(lo, 0), lo), np.where(u < 0, np.minimum(hi, 0), hi)
                    v = r[i] * 1e4 * M
                    h = np.clip(h, lo, hi)
                    h = np.where(v > C, hi, np.where(v < -C, lo, h))
                    out[i] = h
                gross = np.abs(np.nan_to_num(out * scale))[keep].sum(1).mean() / np.abs(W)[keep].sum(1).mean()
                show(f"band {cap:.2%}, edge counts {M} steps, {'inside' if only_less else 'both ways'}", out, f"gross {gross:.2f}")

    print("\n## F the same trades chosen with both ranks: a week book of fifths by week rank + g x day rank, held 42 steps (weights, not units)")

    def book(score):
        n = np.isfinite(score).sum(1)[:, None]
        o = np.argsort(np.argsort(np.where(np.isfinite(score), score, np.inf), axis=1), axis=1)
        k = np.maximum((n * .2).astype(int), 1)
        side = np.where(np.isfinite(score), (o >= n - k).astype(float) - (o < k), 0) / (2 * k) / 42
        c = np.cumsum(side, axis=0)
        c[42:] = c[42:] - np.cumsum(side, axis=0)[:-42]
        return c

    base = book(np.where(np.isfinite(f), w, np.nan))
    tr = lambda p: np.abs(np.diff(p, axis=0))[keep[1:]].sum(1).mean() * 6  # noqa: E731
    for g in (0, .25, .5, 1, 2):
        p = book(w + g * f)
        d = (p - base)
        print(f"g {g}: gain", {y: round((d * r).sum(1)[keep & (year == y)].mean() * 2190 * 100, 2) for y in YEARS}, "half 2024", round((d * half).sum(1)[m24].mean() * 219000, 2),
              "traded", round(tr(p), 3), "against", round(tr(base), 3), "cost difference", round((tr(base) - tr(p)) * C / 1e4 * 36500, 2))

    print("\n## G do the lots wait like the ranking? (no return)")
    rng = np.random.default_rng(7)
    d = rc.lot(t, K, rng)
    for n in (6, 12, 18):
        for q in (0, .4):
            for name, x in (("ranking", f), ("lot", d)):
                z = rc.implied(t, rc.timed(t, rc.by_rank(x, q), n), r, keep)
                print(n, q, name, "traded", round(z["traded a day"], 4), "saved", round(z["cost saved"], 3), "away", round(z["away"], 4), "net away sd", round(z["net away sd"], 4))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
