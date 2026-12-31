# ruff: noqa: E501
"""models-r08: how alike the funds are, by year end, from the 104 weeks before. Correlations and swings only, no mean of anything.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_ways.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from r08_set import FLOOR, load, weekly
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

BROAD = ["SPY", "EFA", "EEM", "IEF"]              # US shares, developed abroad, emerging, Treasuries
WEEKS, LEAST, TWIN, OWN = 104, 26, 0.98, 0.05     # weeks looked back; fewest weeks; one index; own swing a year


def ways(c: np.ndarray) -> float:
    """Participation ratio of the eigenvalues: the number of equal, unrelated bets with the same concentration."""
    w = np.clip(np.linalg.eigvalsh(c), 0, None)
    return float(w.sum() ** 2 / (w ** 2).sum())


def corr(r: pd.DataFrame) -> pd.DataFrame:
    """Pairwise, pairs with under LEAST common weeks count as unrelated; made a proper matrix by clipping."""
    c = r.corr(min_periods=LEAST).fillna(0).to_numpy().copy()
    np.fill_diagonal(c, 1)
    w, v = np.linalg.eigh(c)
    c = (v * np.clip(w, 1e-6, None)) @ v.T
    d = np.sqrt(np.diag(c))
    return pd.DataFrame(c / np.outer(d, d), r.columns, r.columns)


def rest(r: pd.DataFrame, b: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """What the broad funds leave of each fund's weeks, and the slopes; each on its own weeks."""
    out, slope = {}, {}
    for t in r.columns:
        y = r[t].dropna()
        x = b.loc[y.index]
        a = np.column_stack([np.ones(len(y)), x])
        k = np.linalg.lstsq(a, y, rcond=None)[0]
        out[t], slope[t] = y - a @ k, k[1:]
    return pd.DataFrame(out).reindex(r.index), pd.DataFrame(slope, index=b.columns).T


def one_a_twin(r: pd.DataFrame, usd: pd.Series) -> list[str]:
    """Funds of one index: groups by complete linkage at TWIN, the one with most trading stays."""
    c = corr(r)
    z = linkage(squareform(np.clip(1 - c.to_numpy(), 0, 2), checks=False), "complete")
    g = pd.Series(fcluster(z, 1 - TWIN, "distance"), c.index)
    return list(usd[c.index].groupby(g).idxmax())


def at(day, x, w, floor=FLOOR):
    """The set on a day: name rule and volume floor, enough weeks, twins out, own swing; all from the past."""
    e = x[(x.date == day) & (x.med >= floor) & x.ok]
    r = w.loc[:day].iloc[-WEEKS:]
    r = r[[t for t in e.ticker if r[t].count() >= LEAST]]
    usd = e.set_index("ticker").med
    kept = one_a_twin(r, usd)
    o, s = rest(r[kept], w.loc[r.index, BROAD])
    own = o.std() * np.sqrt(52)
    return e, kept, o, own, r, s, usd


if __name__ == "__main__":
    li, x = load()
    x["ok"] = x.ticker.map(li.set_index("ticker").kind).eq("in").to_numpy()
    w = np.log(weekly(x[x.ok])).diff()
    ends = x.groupby(x.date.dt.year).date.max()
    rows = []
    for y in range(2006, 2022):
        for floor in (5e6, 2e7):
            e, kept, o, own, r, s, usd = at(ends[y], x, w, floor)
            big = list(own[own >= OWN].index)
            c = corr(o[big])
            z = linkage(squareform(np.clip(1 - c.to_numpy(), 0, 2), checks=False), "average")
            groups = len(set(fcluster(z, 0.5, "distance")))
            rows.append(dict(year=y, floor=int(floor / 1e6), above=len(e), weeks26=r.shape[1], no_twins=len(kept), own_move=len(big),
                             raw_ways=round(ways(corr(r[kept]).to_numpy()), 1), ways=round(ways(c.to_numpy()), 1), groups=groups, own_mid=round(float(own[big].median()), 3)))
    t = pd.DataFrame(rows)
    print(t.pivot(index="year", columns="floor").swaplevel(axis=1).sort_index(axis=1).to_string())
