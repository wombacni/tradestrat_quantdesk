# ruff: noqa: E501
"""Round masters-r13: like shares, and the book of a sign against them. Holds no door: returns are handed in.

LIKE SHARES of a company on decision day t: the twenty nearest companies of the same of twelve industry groups, above the line (1m
dollars a day, 5 dollars, a year of prices), that do not carry the sign themselves (now or in the two months before). Near = smallest
sum of squared differences in place (0 to 1 among all companies above the line that evening) in five things: dollars traded, past
year without the last month, half a year, last month, daily swing; the difference in dollars counts double. Chosen on t, the same twenty to the end of the holding time.

THE BOOK. Cases of decision m are bought at the close of the session after t and held for three holding months (m, m+1, m+2), a third
of the money each month. In a holding month the lead of a tranche is the mean of its companies less their like shares, each company
alike; the month counts the mean of the three tranches. A share that ends is booked by its reason and is out from then on, so are
like shares. No cost in the lead; cost is taken off by `cost`.

THE JOINT BOOK. Score of a company on t = good signs less bad signs, each of the nine signs counted once if anybody showed it now or
in the two months before. Every company with a score above zero is bought, every one below zero sold, the money in proportion to the
size of the score; renewed each month and held one holding month (the three months are in the score). Like shares are companies with a
score of zero. A narrow book takes only scores of two and more. Where an account must choose among equal scores, more persons come
first, then a lot with a fixed seed, never the alphabet.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TRAITS = ["p_dollars", "p_year", "p_half", "p_month", "p_swing"]
WEIGHT = np.array([2., 1., 1., 1., 1.])
NEAR, HOLD = 20, 3
HALF_SPREAD = [(500, .0003), (1000, .0005), (2000, .0011), (9999, .0020)]   # by rank in dollars traded; models-r05, last step mine
HARD = [(5e6, .0040), (1e8, .0009), (1e18, .0003)]                          # by dollars traded; the desk's own estimates (ma_insider_small), the hard line


def state(signs: pd.DataFrame, name: str | list[str], months: int = HOLD) -> pd.MultiIndex:
    x = signs[signs.sign.isin([name] if isinstance(name, str) else name)][["cik", "m"]].drop_duplicates()
    return pd.MultiIndex.from_frame(pd.concat([x.assign(m=x.m + j) for j in range(months)]).drop_duplicates())


def like(ground: pd.DataFrame, cases: pd.MultiIndex, carry: pd.MultiIndex, near: int = NEAR) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """For each decision month: tickers of the cases, and a matrix of their like shares' tickers."""
    u = ground[ground.full]
    i = pd.MultiIndex.from_frame(u[["cik", "m"]])
    u = u.assign(case=i.isin(cases), carry=i.isin(carry))
    out = {}
    for m, g in u.groupby("m"):
        a, b = [], []
        for _, h in g[g.case].groupby("industry"):
            pool = g[(g.industry == h.industry.iloc[0]) & ~g.carry]
            if len(pool) < near:
                continue
            d = (((h[TRAITS].to_numpy()[:, None, :] - pool[TRAITS].to_numpy()[None, :, :]) * WEIGHT) ** 2).sum(-1)
            k = np.argpartition(d, near - 1, axis=1)[:, :near]
            a.append(h.ticker.to_numpy())
            b.append(pool.ticker.to_numpy()[k])
        if a:
            out[m] = (np.concatenate(a), np.concatenate(b))
    return out


def scores(ground: pd.DataFrame, signs: pd.DataFrame, good: list[str], bad: list[str]) -> pd.Series:
    """Good less bad signs of each company above the line, by (cik, m)."""
    i = pd.MultiIndex.from_frame(ground[ground.full][["cik", "m"]])
    return pd.Series(sum(i.isin(state(signs, k)).astype(int) for k in good) - sum(i.isin(state(signs, k)).astype(int) for k in bad), index=i)


def joint(ground: pd.DataFrame, score: pd.Series, side: int, least: int = 1) -> dict:
    """Pairs of one side of the joint book, with the weights: the size of the score."""
    v = score * side
    p = like(ground, v[v >= least].index, score[score != 0].index)
    at = ground[ground.full].set_index(["ticker", "m"]).cik
    return {m: (a, b, v.reindex(pd.MultiIndex.from_arrays([at.reindex(pd.MultiIndex.from_product([a, [m]])).to_numpy(), np.full(len(a), m)])).to_numpy(dtype=float)) for m, (a, b) in p.items()}


def book(pairs: dict, ret: pd.DataFrame, hold: int = HOLD, fewest: int = 5) -> pd.DataFrame:
    """One row a holding month: lead, own return, like shares' return, companies held. Months with a tranche under `fewest` cases drop it."""
    rows = []
    col = {t: i for i, t in enumerate(ret.columns)}
    for r in ret.index:
        x = np.append(ret.loc[r].to_numpy(dtype=float), np.nan)
        tr = []
        for m in range(r - hold + 1, r + 1):
            if m not in pairs:
                continue
            a, b, *w = pairs[m]
            own = x[[col.get(t, -1) for t in a]]
            with np.errstate(all="ignore"):
                peers = np.nanmean(x[np.vectorize(lambda t: col.get(t, -1))(b)], axis=1)
            ok = ~np.isnan(own) & ~np.isnan(peers)
            if ok.sum() >= fewest:
                w = w[0][ok] if w else np.ones(ok.sum())
                tr.append((np.average(own[ok] - peers[ok], weights=w), np.average(own[ok], weights=w), np.average(peers[ok], weights=w), ok.sum()))
        if tr:
            t = np.array(tr)
            rows.append((r, *t[:, :3].mean(0), t[:, 3].sum(), len(tr)))
    return pd.DataFrame(rows, columns=["r", "lead", "own", "peers", "cases", "tranches"]).set_index("r")


def error(x: pd.Series) -> float:
    """Error of the mean month, with what neighbouring months share (two lags, weights 2/3 and 1/3) and no bridge over the gaps."""
    e = x - x.mean()
    v = (e ** 2).sum()
    for lag, w in ((1, 2 / 3), (2, 1 / 3)):
        o = e.copy()
        o.index = o.index + lag
        v += 2 * w * (e * o.reindex(e.index)).sum()
    return float(np.sqrt(max(v, (e ** 2).sum() / 2)) / len(x))


def cost(ground: pd.DataFrame, tickers: dict[int, np.ndarray], hold: int = HOLD, hard: bool = False) -> float:
    """Trading cost a year of one side as a share of the money at work: each place bought and sold once every `hold` months."""
    u = ground[ground.full].set_index(["ticker", "m"])["dollars" if hard else "place"]
    table = HARD if hard else HALF_SPREAD
    h = []
    for m, t in tickers.items():
        pl = u.reindex(pd.MultiIndex.from_product([t, [m]])).to_numpy()
        h.append(np.select([pl <= a for a, _ in table], [b for _, b in table], .002).mean())
    return float(np.mean(h) * 2 * 12 / hold)
