# ruff: noqa: E501
"""Round crypto-r02, third count: buying climax on perpetuals (definition of crypto_map B3, buying side). Days to 30 December 2024.

How many cases, how bunched, how far do they scatter, what do they cost? Outcomes are centred within their year at once; no mean is printed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "src")]
from crypto_base import tables  # noqa: E402
from crypto_base.world import day_of, universe  # noqa: E402


def chance(effect: float, error: float) -> float:
    return 100 * norm.cdf(effect / error - 1.645)


def main() -> None:
    w = tables.load(pd.Timestamp("2024-12-31"), fine=False)
    u, b = universe(w)["um"], w.um
    t = pd.DatetimeIndex(b.times)
    rows = np.arange(len(t))
    d = day_of(rows, 60)
    good = d >= 0
    sel = lambda x: np.where(good[:, None], x[np.clip(d, 0, len(x) - 1)], np.nan)  # noqa: E731
    ok = sel(u.eligible.astype(float)) == 1
    usual, median, beta = sel(u.usual_hour), sel(u.median_hour), sel(u.beta)
    c = b.close.astype(float)
    r = np.full_like(c, np.nan)
    r[1:] = c[1:] / c[:-1] - 1
    with np.errstate(all="ignore"):
        share = b.buy / b.quote
        hit = {"map": ok & (r >= 4 * usual) & (b.quote >= 5 * median) & (share >= 0.55),
               "strong": ok & (r >= 6 * usual) & (b.quote >= 10 * median) & (share >= 0.55),
               "same move without volume or buyers": ok & (r >= 4 * usual) & ~((b.quote >= 5 * median) & (share >= 0.55))}
    print("stamps", t[0], t[-1], "| eligible a day by year", pd.Series(ok.sum(axis=1), t).groupby(t.year).mean().round(0).to_dict())
    m = np.nanmean(np.where(ok, r, np.nan), axis=1)
    m = np.nan_to_num(m)
    level = np.cumprod(1 + m)
    fund = np.nan_to_num(b.funding.astype(float))
    for nm, h in hit.items():
        for gap in (24, 72):
            cases = []
            for j in range(h.shape[1]):
                last = -10**9
                for i in np.flatnonzero(h[:, j]):
                    if i - last >= gap and t[i] >= pd.Timestamp("2021-01-01"):
                        cases.append((i, j))
                        last = i
            cases.sort()
            i, j = np.array(cases).T
            y = t[i].year
            days = t[i].normalize()
            per = pd.Series(1, days).groupby(level=0).sum()
            print(f"\n{nm}, one a coin in {gap} hours: {len(i)}, by year {pd.Series(y).value_counts().sort_index().to_dict()}, coins {len(set(j))}, days with a case {len(per)}, most on a day {per.max()}, share on the 5% busiest days {per.nlargest(max(len(per) // 20, 1)).sum() / len(i):.0%}")
            if gap == 24:
                continue
            hs = b.hs[i, j]
            print(f"  half-spread at the case: median {np.nanmedian(hs) * 1e4:.1f} bp, mean {np.nanmean(hs) * 1e4:.1f}, 95 of 100 {np.nanquantile(hs, .95) * 1e4:.1f}; move of the hour median {np.median(r[i, j]):.1%}; "
                  f"share with buyers paying funding in the day before {np.mean([fund[a - 23: a + 1, k].sum() > 0 for a, k in cases]):.0%}")
            for hold in (24, 72, 168):
                keep = i + 1 + hold < len(t)
                a, k = i[keep], j[keep]
                p0 = c[a + 1, k]
                rel = pd.DataFrame(np.stack([c[a + 1 + q, k] for q in range(hold + 1)], 1)).ffill(axis=1).to_numpy() / p0[:, None] - 1
                for stop in (9.0, 0.25):
                    over = rel > stop
                    end = np.where(over.any(axis=1), over.argmax(axis=1), hold)
                    x = -rel[np.arange(len(a)), end] + np.nan_to_num(beta[a, k], nan=1.0) * (level[a + 1 + end] / level[a + 1] - 1)
                    x = pd.Series(x, t[a]).dropna()
                    x = x - x.groupby(x.index.year).transform("mean")
                    e = {"alone": x.std() / len(x)**.5}
                    for f in ("D", "W"):
                        e[f] = float((x.groupby(x.index.to_period(f)).sum() ** 2).sum() ** 0.5 / len(x))
                    er = max(e.values())
                    # one unit split over the cases of a day: every day counts the same
                    dd = x.groupby(x.index.normalize()).mean()
                    print(f"  held {hold} h{'' if stop > 1 else ', stop 25%'}: n {len(x)}, deviation {x.std():.1%}, worst 1% of shorts {x.quantile(.01):.0%}, error {er * 1e4:.0f} bp (alone {e['alone'] * 1e4:.0f}, by day {e['D'] * 1e4:.0f}, by week {e['W'] * 1e4:.0f}), seen {2.49 * er * 1e4:.0f} bp; "
                          "chance for 20, 30, 40, 60 bp: " + ", ".join(f"{chance(s / 1e4, er):.0f}" for s in (20, 30, 40, 60)) + f"; days as units: error {dd.std() / len(dd)**.5 * 1e4:.0f} bp; stopped {over.any(axis=1).mean():.1%}")
                    if hold == 72:
                        for yy, g in x.groupby(x.index.year):
                            print(f"     {yy}: n {len(g)}, deviation {g.std():.1%}")
                on = np.zeros(len(t))
                for q in a:
                    on[q + 1: q + 1 + hold] += 1
                on = on[t >= pd.Timestamp("2021-01-01")]
                print(f"     open at once: mean {on.mean():.1f}, median {np.median(on):.0f}, 95 of 100 {np.quantile(on, .95):.0f}, most {on.max():.0f}")
            # the account: stakes of 5% of the money, at most 20 at once, centred cases, so only the swing is real


if __name__ == "__main__":
    main()
