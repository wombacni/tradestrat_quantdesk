# ruff: noqa: E501
"""models-r07, step 3: what timing could earn a year, by arithmetic, and how much the difference would swing.

    python r07_ceiling.py <scratch folder>        (after r07_tables.py)

ARITHMETIC. The gain is never read from prices: every four hours a position that differs from the week book's is credited with
what the published spreads say its coin earns in the next four hours, given both ranks. Published (models.csv, on perpetuals,
yearly fits): trees 24 h 28.2 bp, mix 25.3, by year in the proportion of the spot spreads; week 88 bp in seven days.
Prices enter once, for the swing of waits drawn by lot; of those only standard deviations are printed.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from r07_links import YEARS, link, table, trades

FIRST4 = 0.231            # share of a 24-hour spread earned in its first 4 hours, if a day-old forecast keeps 43% (exponential)
DAY = {"trees, 24 h, yearly": (28.2, {2022: 36.7, 2023: 45.2, 2024: 23.5}, 35.1),
       "mix, 24 h, yearly": (25.3, {2022: 38.6, 2023: 34.7, 2024: 16.3}, 29.9),
       "trees, 24 h, monthly": (30.0, {2022: 39.4, 2023: 47.9, 2024: 25.8}, 37.7)}
WEEK = (88.0, {2022: 108.2, 2023: 95.4, 2024: 75.5}, 93.1)
COST = 6.6e-4


def slopes(t: dict, k: str, week_first: float, share: float = 1.0) -> dict:
    """year -> (a, b): return of the next 4 hours for a rank of 1 in the day and in the week ranking, taken together.
    ``share``: what is left of the day ranking's spread."""
    year, out = t["times"].year.to_numpy(), {}
    span = 1.6                                               # distance of the mean ranks of best and worst fifth
    s, by, whole = DAY[k]
    r = link(t["week"], t[k])
    for y in YEARS:
        rho = np.nanmean(r[year == y])
        sd = share * s * by[y] / whole * FIRST4 / span / 1e4
        sw = WEEK[0] * WEEK[1][y] / WEEK[2] * week_first / span / 1e4
        out[y] = ((sd - rho * sw) / (1 - rho ** 2), (sw - rho * sd) / (1 - rho ** 2))
    return out


def timed(t: dict, against, longest: int) -> np.ndarray:
    """Units of a book in which a change of the week book waits while ``against(i, sign of the change)`` says so, at most
    ``longest`` steps of four hours. A change of zero units has nothing to wait for."""
    want, have = t["units"], np.zeros(t["units"].shape[1])
    age, sign = np.zeros(len(have), int), np.zeros(len(have))
    out = np.empty_like(want)
    for i in range(len(want)):
        gap = want[i] - have
        gap = np.where(np.abs(gap) < 1e-9 * np.maximum(np.abs(want[i]), np.abs(have)), 0.0, gap)
        now = np.sign(gap)
        age = np.where((now != 0) & (now == sign), age + 1, 0)
        stay = (now != 0) & against(i, now) & (age < longest)
        have = np.where(stay, have, want[i])
        sign = np.where(stay, now, 0)
        out[i] = have
    return out


def implied(t: dict, h: np.ndarray, r: np.ndarray, keep: np.ndarray) -> dict:
    """Arithmetic gain by year (points a year), without cost; cost saved; money away from the week book."""
    off = (h - t["units"]) * np.nan_to_num(t["price"]) / t["equity"][:, None]
    g = (off * r).sum(1)
    year = t["times"].year.to_numpy()
    out = {y: g[keep & (year == y)].mean() * 6 * 365 * 100 for y in YEARS}
    x, y0 = (np.abs(trades(t | {"units": u}))[keep].sum() / keep.sum() * 6 for u in (h, t["units"]))
    return out | {"all": g[keep].mean() * 6 * 365 * 100, "traded a day": x, "cost saved": (y0 - x) * COST * 365 * 100,
                  "away": np.abs(off[keep]).sum(1).mean(), "net away sd": off[keep].sum(1).std()}


def lot(t: dict, k: str, rng) -> np.ndarray:
    """Ranks drawn by lot with the same link to the week ranking and the same persistence from step to step as ranking k."""
    w, d = t["week"], t[k]
    on = np.isfinite(w) & np.isfinite(d)
    rho = pd.Series(link(w, d)).rolling(180, min_periods=1, center=True).mean().to_numpy()
    rest = np.where(on, d - rho[:, None] * w, np.nan)
    phi = np.nanmean(link(rest[:-1], rest[1:]))
    x, out = rng.standard_normal(w.shape[1]), np.full(w.shape, np.nan)
    for i in range(len(w)):
        x = phi * x + np.sqrt(1 - phi ** 2) * rng.standard_normal(len(x))
        j = np.flatnonzero(on[i])
        v = rho[i] * w[i, j] * np.sqrt(3) + np.sqrt(max(1 - rho[i] ** 2, 0)) * x[j]
        out[i, j] = np.argsort(np.argsort(v)) / max(len(j) - 1, 1) * 2 - 1
    return out


def by_rank(d: np.ndarray, line: float):
    return lambda i, s: np.nan_to_num(s * d[i]) < -line


def difference(t: dict, h: np.ndarray, days: pd.DatetimeIndex) -> pd.Series:
    """Daily difference to the week book: prices, funding, cost of trading. ONLY FOR WAITS DRAWN BY LOT."""
    off, p = h - t["units"], np.nan_to_num(t["price"])
    move = np.zeros_like(off)
    move[:-1] = np.where((p[1:] > 0) & (p[:-1] > 0), p[1:] - p[:-1], 0.0) - np.nan_to_num(np.diff(t["paid"], axis=0))
    g = (off * move).sum(1) / t["equity"]
    rate = 5e-4 + np.where(np.isfinite(t["hs"]), t["hs"], 20e-4)
    g -= ((np.abs(trades(t | {"units": h})) - np.abs(trades(t))) * rate).sum(1)
    return pd.Series(g, days).groupby(level=0).sum()


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year = t["times"].year.to_numpy()
    steps = {"4 h": 1, "12 h": 3, "1 day": 6, "2 days": 12, "3 days": 18, "7 days": 42}
    print("## ceiling, points a year for the fully paid book, before costs; the published spread of each year\n"
          "week = what the forgone week forecast earns in 4 hours: even (1/42) or front-loaded (0.037)")
    rows = []
    for k in DAY:
        for first, name in ((1 / 42, "even"), (0.037, "front")):
            ab = slopes(t, k, first)
            a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
            r = np.nan_to_num(a * t[k] + b * t["week"])
            cd = slopes(t, k, first, .5)                             # the day ranking's spread halved, solved again
            half = np.nan_to_num(sum(np.array([cd[y][i] for y in YEARS])[year - 2022][:, None] * x for i, x in enumerate((t[k], t["week"]))))
            if first == 1 / 42:
                print(k, "a, b in bp per 4 h by year", {y: tuple(np.round(np.array(v) * 1e4, 2)) for y, v in ab.items()})
            for w, n in steps.items():
                rules = {f"rank < -{q}": by_rank(t[k], q) for q in (0, .2, .4, .6)}
                rules["best: both ranks known"] = lambda i, s, r=r: s * r[i] < 0
                for rule, f in rules.items():
                    h = timed(t, f, n)
                    x = implied(t, h, r, keep)
                    rows.append({"fast": k, "week": name, "wait": w, "rule": rule, **x, "2024, day halved": implied(t, h, half, keep)[2024]})
    out = pd.DataFrame(rows)
    out.to_csv(sys.argv[1] + "/ceiling.csv", index=False)
    print(out[(out["week"] == "even")].round(3).to_string(index=False))
    print(out[(out["week"] == "front") & (out["fast"] == "trees, 24 h, yearly")].round(3).to_string(index=False))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
