# ruff: noqa: E501
"""Round masters-r13: the sums of point 4. What the joint lead must be before cost, in four ways of holding it, and how wild books of
few and of many names are. Prices are used only for books dealt by lot among all companies above the line: swings are printed, no
mean, and nothing about companies with a sign. Written and run before the lot of the halves is drawn; refuses to run after it.

    python r13_sums.py <scratch>/build
"""
from __future__ import annotations

import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_signs as S  # noqa: E402


def above(z: float) -> float:
    return .5 * (1 + erf(z / sqrt(2)))


def dealt(u: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.MultiIndex:
    return pd.MultiIndex.from_frame(pd.concat([x.sample(max(5, n), random_state=int(rng.integers(1e9)))[["cik", "m"]] for _, x in u.groupby("m")]))


def main() -> None:
    if H.LIST.exists():
        raise SystemExit("the lot is drawn: this program is not run any more")
    out = Path(sys.argv[1])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    print("A. COST. Half a spread by rank in dollars traded: 0.03, 0.05, 0.11, 0.20% (models-r05; the last step is mine). Each place is bought and sold four times a year")
    u = g[g.full]
    c, hard = {}, {}
    for k in S.GOOD + S.BAD:
        i = pd.MultiIndex.from_frame(u[["cik", "m"]]).isin(L.state(s, k, 1))
        t = {m: x.ticker.to_numpy() for m, x in u[i].groupby("m")}
        c[k], hard[k] = 100 * L.cost(g, t), 100 * L.cost(g, t, hard=True)
    print("   a year, one side, by sign:", {k: round(v, 2) for k, v in c.items()})
    side, rough = float(np.mean(list(c.values()))), float(np.mean(list(hard.values())))
    print("   hard line (0.40 under 5m dollars a day, 0.09 to 100m, 0.03 above):", {k: round(v, 2) for k, v in hard.items()})
    print(f"   used below: {side:.2f} and {rough:.2f} a year for one side")
    print("   orders: 40 places in thirds are 320 a year, at one dollar each 1.3% of 25,000 dollars and 0.3% of 100,000")

    print("\nB. HOW WILD. Books dealt by lot among the companies above the line, chosen anew each month, held three months, lead over like shares; swing a year (middle of 12 books)")
    r = H.read(out, [m for m in sorted(g.m.unique())])
    r = r.sub(r.mean(axis=1), axis=0)                                    # the market month is taken out at once; no level is left
    rng = np.random.default_rng(1313)
    wild = {}
    for n in (40, 80, 200, 400):
        a, b = [], []
        for _ in range(12):
            x, y = (L.book(L.like(g, i, i), r) for i in (dealt(u, n // 3, rng), dealt(u, n // 3, rng)))
            a.append(x.lead.std() * sqrt(12))
            b.append((x.lead - y.lead).std() * sqrt(12))
        wild[n] = (float(np.median(a)), float(np.median(b)))
        print(f"   {n:4d} companies held: one side {100 * wild[n][0]:.1f}%, as many long as short {100 * wild[n][1]:.1f}%")
    print("   so forty names swing", round(wild[40][0] / wild[400][0], 1), "times as much as four hundred; a sign's own companies share more than lots do: take 1.3 times these")

    print("\nC. THE LEAD NEEDED BEFORE COST, points a year, for 4 points after it. b = T-bills (0.5 in 2009 to 2021, about 4 in 2022 to 2026), fee = borrowing")
    print("   L = lead of the bought over like shares; LS = lead of the bought plus how far the sold fall behind theirs")
    for lab, q in (("usual cost", side), ("hard cost", rough)):
        print(f"   {lab} ({q:.2f} a side): long only, over like shares and the index L = {4 + q:.1f}; long and an index future sold (10% margin, 0.1 a year for the roll) L = {4 * 1.1 + q + .1:.1f}")
        for b in (.5, 4):
            print(f"      neutral, b = {b:.1f}:", "; ".join(f"fee {f}: ordinary account LS = {4 + 2 * q + f + b:.1f}, each place fully paid LS = {8 + 2 * q + f + b:.1f}" for f in (.5, 1.5)))
    print("   ordinary account: one dollar carries one long and one short. Fully paid: the short has its own dollar, so the gain is spread over two")
    print("   a ratio of 0.7 at 4 points allows a swing of 5.7% a year")

    print("\nD. NAMES FOR A PRIVATE ACCOUNT")
    px = u[u.m >= 2018 * 12].price.quantile([.25, .5, .75]).round(0).astype(int).tolist()
    for money in (25_000, 100_000):
        for n in (40, 100):
            st = money / n
            print(f"   {money:,} dollars in {n} places long only: {st:,.0f} each; whole shares of a middle price of {px[1]} leave at most {100 * px[1] / 2 / st:.0f}% of a place unused; neutral and fully paid: {st / 2:,.0f} a place, {n} long and {n} short")

    print("\nE. WHAT THE SAMPLE CAN SHOW. One half: 6.5 years. Chance in 100 that the lead stands two errors above zero, swing 1.3 times that of lots")
    for n, kind in ((80, 0), (200, 0), (400, 0), (200, 1), (400, 1)):
        e = 130 * wild[n][kind] / sqrt(6.5)
        print(f"   {n} held, {'long against like' if not kind else 'as many short'}: error {e:.1f} points;", ", ".join(f"true {t}: {100 * above(t / e - 2):.0f}" for t in (1, 2, 3, 4, 6)))

    print("\nF. THE JOINT BOOK BEFORE IT IS OPENED. Scores of the nine signs dealt by lot among companies of the same month and industry group; money by the size of the score")
    sc = L.scores(g, s, S.GOOD, S.BAD)
    ind = u.set_index(["cik", "m"]).industry.reindex(sc.index)
    n = {a: int(((sc == a) if abs(a) < 2 else (sc * np.sign(a) >= 2)).groupby(level="m").sum().median()) for a in (2, 1, 0, -1, -2)}
    print("   companies a month, middle:", n, "(2 and -2: and beyond)")
    for least in (1, 2):
        lost = {k: 1 - sum(len(x[0]) for x in L.joint(g, sc, d, least).values()) / (sc * d >= least).sum() for k, d in (("bought", 1), ("sold", -1))}
        rows = []
        for _ in range(12):
            z = sc.groupby([sc.index.get_level_values("m"), ind.to_numpy()]).transform(lambda x: rng.permutation(x.to_numpy()))
            a, b = (L.book(L.joint(g, z, d, least), r, hold=1).lead for d in (1, -1))
            rows.append([x.std() * sqrt(12) for x in (a, b, (a - b).dropna())])
        w = np.median(rows, axis=0)
        e = 130 * w / sqrt(6.5)
        print(f"   scores of {least} and more: without enough like shares {lost['bought']:.1%} and {lost['sold']:.1%}; swing bought {100 * w[0]:.1f}%, sold {100 * w[1]:.1f}%, both {100 * w[2]:.1f}%; error over one half {e[0]:.1f}, {e[1]:.1f}, {e[2]:.1f} points;",
              "both sides, two errors:", ", ".join(f"true {t}: {100 * above(t / e[2] - 2):.0f} in 100" for t in (2, 3, 4, 6)))


if __name__ == "__main__":
    main()
