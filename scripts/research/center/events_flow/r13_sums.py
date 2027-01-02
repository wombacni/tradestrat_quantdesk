# ruff: noqa: E501
"""events_flow-r13: what would have to come back, and what can the looks see? No return after a large day is read: the swings come from
ORDINARY days of the learning half (no large day of that market on the day or in the three before), and only their spread is printed.

    python r13_sums.py <folder of r13_days.py table>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_days as D  # noqa: E402
import r13_looks as L  # noqa: E402

WORLDS = 400
NAMES = [n for g in D.SET["names"].values() for n in g]


def ordinary(market: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Spread of the next moves in usual days, by market and exit; links between markets for the headline exit."""
    frames = {}
    for n in NAMES:
        t = D.moves(market[n])
        big = (t.move.abs() > D.LARGE * t.usual)
        near = big.rolling(4, min_periods=1).max() > 0
        t = t[~near & t.usual.notna() & t.move.notna()]
        x = pd.DataFrame({"day": t.index, "name": n, "usual": t.usual.to_numpy()})
        frames[n] = L.after(x, market).div(x.usual, axis=0).set_index(pd.DatetimeIndex(x.day))
    sd = pd.DataFrame({n: f.std() for n, f in frames.items()}).T
    return sd, pd.DataFrame({n: f[D.SET["headline"]] for n, f in frames.items()}).corr()


def worlds(t: pd.DataFrame, sd: pd.Series, link: pd.DataFrame, wild: float, rng: np.random.Generator):
    """Invented next moves (log, up for the foreign side) on the true large days: linked as the markets are, fat tails, `wild` times the ordinary swing."""
    chol = np.linalg.cholesky(link.loc[NAMES, NAMES].fillna(0).to_numpy() + 1e-9 * np.eye(len(NAMES)))
    date, dates = pd.factorize(t.day)
    col = t.name.map({n: i for i, n in enumerate(NAMES)}).to_numpy()
    scale = (t.usual * t.name.map(sd) * wild).to_numpy()
    while True:
        z = rng.normal(size=(len(dates), len(NAMES))) @ chol.T * np.sqrt(3 / rng.chisquare(5, (len(dates), 1)))
        yield z[date, col] * scale


def point8(t: pd.DataFrame, x: pd.Series, pos: pd.Series, m: tuple) -> bool:
    """4 points a year after cost, a ratio of 0.7, two of the three groups above zero after cost."""
    years = (t.groupby(t.day.dt.year).size() >= 20).sum()
    ratio = m[0] / m[1] / np.sqrt(years)
    right = sum(L.money(t, x, pos.where(t.group == g, 0), D.SET["cost"]["after_wild_day"])[0] > 0 for g in D.SET["names"])
    return m[3] >= 4 and ratio >= .7 and right >= 2


def main() -> None:
    t = pd.read_parquet(Path(sys.argv[1]) / "large_days.parquet")
    market = D.learning()
    sd, link = ordinary(market)
    print("SWING OF THE NEXT MOVE ON ORDINARY DAYS, in usual days (spread only)\n" + sd.round(2).to_string())
    print("links between markets, next evening:", {f"{a[:3]}-{b[:3]}" if a[:3] != "USD" else f"{a[3:]}-{b[:3]}": round(link.loc[a, b], 2) for a, b in (("EURUSD", "USDCHF"), ("EURUSD", "AUDUSD"), ("AUDUSD", "USDCAD"), ("JPXJPY", "AUXAUD"), ("JPXJPY", "ETXEUR"), ("USDCAD", "BCOUSD"), ("AUDUSD", "AUXAUD"))})
    exits = L.after(t, market).notna()
    print("large days with a price at the exit, in 100:", (100 * exits.mean()).round(0).astype(int).to_dict())

    y = t[t.day.dt.year >= 2013]
    years = y.day.dt.year.nunique()
    cost = {k: L.costs(t, D.SET["cost"][k]) for k in ("after_wild_day", "hard")}
    print("\nWHAT MUST COME BACK (or go on), per case, for 4 points a year above bills, fully paid; learning years from 2013 on")
    print(" cost of a case and a night in bp, and as a share of the middle large day:", {g: (round(cost["after_wild_day"][x.index].mean(), 1), round(cost["hard"][x.index].mean(), 1), f"{100 * cost['after_wild_day'][x.index].mean() / (1e4 * x.move.abs().median()):.1f}%") for g, x in t.groupby("group")})
    side = L.side(y)
    for name, k in (("every large day", pd.Series(True, index=y.index)), ("only days the joint rule trades", side != 0)):
        x = y[k]
        cases, dates, mid = len(x) / years, x.day.nunique() / years, 1e4 * x.move.abs().median()
        c = cost["after_wild_day"][x.index].mean()
        size = (1e4 * x.move.abs()).groupby(x.day).mean().mean()
        print(f" {name}: {cases:.0f} cases on {dates:.0f} dates a year, middle move {mid:.0f} bp")
        for how, turns in (("whole account on each date", dates), ("two fixed places of a half", cases / 2), ("four fixed places of a quarter", cases / 4), ("eight places, one for each market", cases / 8)):
            need = 400 / turns
            m = size if turns == dates else 1e4 * x.move.abs().mean()
            print(f"   {how}: {need:.1f} bp net, {need + c:.1f} before cost = {100 * (need + c) / m:.1f}% of the move")
    at = y[side != 0].groupby("day").size()
    print(f" places needed at once by the joint rule on a date: {at.value_counts(normalize=True).sort_index().round(2).to_dict()}")

    rng = np.random.default_rng(2)
    h = D.SET["headline"]
    q = t[D.TRACES].sum(axis=1)
    q = (q - q.mean()) / q.std()
    pos = L.side(t)
    print(f"\nWHAT THE LOOKS CAN SEE in the learning half, {WORLDS} invented worlds each ({t.day.nunique()} dates). `wild`: swing after a large day over that of ordinary days")
    for wild in (1.0, 1.5):
        gen = worlds(t, sd[h], link, wild, rng)
        x = np.array([next(gen) for _ in range(WORLDS)])
        err = [L.by_date(L.back(t, pd.Series(v)), t.day)[1] for v in x[:50]]
        size = (t.move.abs() / t.usual).groupby(t.day).mean().mean()
        print(f" wild {wild}: look 1, error {np.mean(err):.3f} usual days = {100 * np.mean(err) / size:.1f}% of the move")
        for b in (0., .025, .05, .10):
            r = [L.by_date(L.back(t, pd.Series(v - b * t.move)), t.day) for v in x]
            print(f"   {100 * b:4.1f}% of every move comes back: two errors above zero in {100 * np.mean([m / e > 2 for m, e, _ in r]):.0f} of 100")
        print("   looks 3 and 4, `planted`: what a case one spread higher in the sum (or each of the named words, from GOES ON to COMES BACK) gives back more of its move")
        truths = [("the sum", s, q) for s in (0., .025, .05, .10)]
        truths += [(" and ".join(k), .10, sum(t[w] - t[w].mean() for w in k) / 2) for k in (["burst"], ["burst", "late"], ["burst", "late", "alone"])]
        for name, s, w in truths:
            place, m4, hard, all8 = [], [], [], []
            for v in x[:200]:
                z = pd.Series(v - s * w * t.move)
                place.append(L.traces(t, L.back(t, z), 300, int(rng.integers(1e9)))["place"])
                m4.append(L.money(t, z, pos, D.SET["cost"]["after_wild_day"]))
                hard.append(L.money(t, z, pos, D.SET["cost"]["hard"])[3] > 0)
                all8.append(point8(t, z, pos, m4[-1]))
            net, place, all8 = np.array(m4), np.array(place), np.array(all8)
            four = (net[:, 3] >= D.SET["lines"]["a_year"]) & np.array(hard) & (net[:, 0] / net[:, 1] / np.sqrt(9) >= D.SET["lines"]["ratio"])
            one, two = (place >= D.SET["lines"]["hint"]) & four, all8 & (place >= D.SET["lines"]["set"])
            print(f"   {name}, {100 * s:.1f}%: set above 95 of 100 in {100 * np.mean(place >= .95):.0f}, above 90 in {100 * np.mean(place >= .9):.0f}; joint rule {net[:, 3].mean():+.1f}% a year, error {net[:, 3].std():.1f}, ratio {np.mean(net[:, 0] / net[:, 1]) / 3:+.2f}; "
                  f"point 8 in {100 * all8.mean():.0f}; looks 3 and 4 passed in {100 * one.mean():.0f}; and the check too in {100 * one.mean() * two.mean():.1f}")


if __name__ == "__main__":
    main()
