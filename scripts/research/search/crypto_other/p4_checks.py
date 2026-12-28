# ruff: noqa: E501
"""Fourth pass: what holds of the trees' gain over the large-coin basket, and ten later starts against Bitcoin. Appends to trials.csv with --log."""
import sys

import numpy as np
import p4_large as g
import pandas as pd
from base import log, nw

Z1 = g.FORECAST["M1"]
SHOW = [("best", 20, "all"), ("avoid", 20, "all"), ("avoid", 10, "all"), ("swap", 10, "swap all")]


def main():
    seen = []

    def say(name, what, text):
        seen.append((name, what, text))
        print(f"{name:10} {what:34} {text}")

    hold = g.book("hold", Z1, 1)["r"]
    for rule, n, control in SHOW:
        name = f"{rule} {n}"
        b, c = g.book(rule, Z1, n), g.book(control, Z1, n)
        d = (b["r"] - c["r"])
        i = g.interval(d.to_numpy(), d.index)
        a, t = nw(b["r"].to_numpy(), c["r"].to_numpy())
        say(name, "as tested", f"{i['mean'] * 1e4:.1f} bp ({i['low'] * 1e4:.1f} to {i['high'] * 1e4:.1f}); alpha on its basket {a[0] * 1e4:.1f} bp t {t[0]:.1f}, beta {a[1]:.2f}")
        m = d.groupby(d.index.to_period("M"))
        say(name, "without the best month; months up", f"{(d.sum() - m.sum().max()) / (len(d) - m.size()[m.sum().idxmax()]) * 1e4:.1f} bp; {(m.sum() > 0).mean():.0%}")
        for late in (5, 25):
            e = g.book(rule, Z1, n, late=late)["r"] - g.book(control, Z1, n, late=late)["r"]
            i = g.interval(e.to_numpy(), e.index)
            say(name, f"traded {late} hours after the decision", f"{i['mean'] * 1e4:.1f} bp p {i['p']:.3f}")
        fee, g.FEE = g.FEE, 25e-4
        x, y = g.book(rule, Z1, n), g.book(control, Z1, n)
        g.FEE = fee
        i = g.interval((x["r"] - y["r"]).to_numpy(), d.index)
        say(name, "25 bp a side", f"{i['mean'] * 1e4:.1f} bp p {i['p']:.3f}; return {g.figures(x['r'])[0]:.1%}")
        ok = []
        for s in pd.date_range("2022-01-01", periods=10, freq="3MS"):
            (ra, da), (rb, db) = g.figures(b["r"][s:]), g.figures(hold[s:])
            ok.append((ra >= rb, da >= db * 2 / 3))
        ok = np.array(ok)
        say(name, "ten starts, 2022-01 to 2024-04", f"return at least Bitcoin's in {ok[:, 0].sum()}, loss at most two thirds in {ok[:, 1].sum()}, both in {ok.all(axis=1).sum()}")
        if rule in ("best", "avoid") and n == 20:                        # the same forecasts moved in time, eligibility kept
            rng, got = np.random.default_rng(9), []
            for k in rng.integers(180, len(Z1) - 180, 100):
                q = np.where(g.USE, np.roll(Z1, k // 6 * 6, axis=0), np.nan)
                got.append((g.book(rule, q, n)["r"] - c["r"]).mean() * 1e4)
            got = np.array(got)
            say(name, "forecasts moved in time, 100 trials", f"mean {got.mean():.1f} bp, best {got.max():.1f}, as good in {(got >= d.mean() * 1e4).mean():.0%}")
    if "--log" in sys.argv:
        for n, w, t in seen:
            log("p4-check", f"M1 {n}: {w}", "2022..2024", t)


if __name__ == "__main__":
    main()
