# ruff: noqa: E501
"""Books around US23 c on the second agent's panel (signals only; no return is read here)."""

import numpy as np
from v2_core import NOT, pick


def scores(p, t, rd=True):
    """Eligible companies (one share class) with sector ranks 0 to 1: ``v`` volatility, ``q`` cash profit."""
    x = p.at(t).sort_values("adv", ascending=False).drop_duplicates("cik").copy()
    x["v"] = x.groupby("sector")["vol"].rank(pct=True)
    s = (
        x["operating_cash_flow"]
        + (x["research_and_development"].fillna(0) if rd else 0)
        + x["interest_expense"].fillna(0)
    ) / x["total_assets"]
    s = s.replace([np.inf, -np.inf], np.nan).where(~x["sector"].isin(NOT))
    n = s.groupby(x["sector"]).transform("count")
    x["cash"] = s
    x["q"] = ((s.groupby(x["sector"]).rank() - 0.5) / n).where(n >= 8)
    return x


def his(
    p,
    n=40,
    half=0.5,
    rd=True,
    neutral=False,
    pool=False,
    offset=0,
    every=1,
    first=0,
    vol=None,
    keep=None,
):
    out, held = {}, set()
    for i, t0 in enumerate(p.signals):
        t = t0 + offset
        if i < first or (i - first) % every or t >= len(p.days) - 2:
            continue
        x = scores(p, t, rd)
        if vol is not None:
            x["v"] = vol[t][x.index]
            x["v"] = x.groupby("sector")["v"].rank(pct=True)
        y = x[(x["v"] <= half) & x["q"].notna()]
        if pool:
            out[t] = {j: 1 / len(y) for j in y.index}
            continue
        if neutral:  # each sector at its weight in the eligible non-financial list
            all_ = x[~x["sector"].isin(NOT) & x["q"].notna()]["sector"].value_counts(normalize=True)
            b = {}
            h = []
            for k, share in all_.items():
                z = y[y["sector"] == k]["q"]
                m = max(1, round(n * share))
                g = pick(z, held, m, 2 * m)
                h += g
                b.update({j: share / len(g) for j in g})
            held, out[t] = set(h), b
            continue
        h = pick(y["q"], held, n, keep or 2 * n)
        held = set(h)
        out[t] = {j: 1 / n for j in h}
    return out


def _single(p, col, up, fin):
    out, held = {}, set()
    for t in p.signals:
        x = scores(p, t)
        if not fin:
            x = x[~x["sector"].isin(NOT)]
        s = (x[col] if up else -x[col]).dropna()
        h = pick(s, held)
        held = set(h)
        out[t] = {j: 1 / 40 for j in h}
    return out


def calm_only(p):
    return _single(p, "v", False, False)


def prof_only(p):
    return _single(p, "q", True, False)


def ew_books(p, fin):
    out = {}
    for t in p.signals:
        x = scores(p, t)
        if not fin:
            x = x[~x["sector"].isin(NOT)]
        out[t] = {j: 1 / len(x) for j in x.index}
    return out
