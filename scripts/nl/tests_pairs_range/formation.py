"""Which pairs are watched: formation at the close of day f on the last ``window`` sessions.

The economic tie decides who may be a pair (``candidates``); the statistic only filters and ranks
inside (``measure``, ``select``). Families: ``industry`` (same narrow industry, similar size),
``classes`` (two share classes of one company), ``peers`` (a stock against the equal weight of its
narrow industry, traded against a fund), ``statistical`` (the control: same sector, another
industry, so no tie but the parent's kind of test).

Spread s = log A - beta log B on total-return levels; beta from orthogonal regression, so that the
order of the two names does not matter. Everything of a formation is fixed until the next one, and
for an open trade until its exit.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import Panel
from .settings import CONFIG

F, IND = CONFIG["formation"], CONFIG["industry"]
FAMILIES = ("industry", "classes", "peers", "statistical")


@dataclass
class Formation:
    """Watched pairs of one formation, best rank first. ``x``, ``y``: columns that are traded;
    ``b``: log level of what the spread is measured against, day x pair, rows from ``row0`` on (of
    the peers' index for family peers, else of y). ``gross``: share of the NAV. ``group``: narrow
    industry of the pair, -1 for none."""

    row: int
    x: np.ndarray
    y: np.ndarray
    beta: np.ndarray
    mean: np.ndarray
    sd: np.ndarray
    gross: np.ndarray
    group: np.ndarray
    half_life: np.ndarray
    stat: np.ndarray
    row0: int = 0
    b: np.ndarray | None = None
    counts: dict | None = None


def formation_rows(days: pd.DatetimeIndex, every: int) -> np.ndarray:
    """Last sessions of the months whose number is a multiple of ``every`` (so 12 is December),
    from the last month end before the first signal on. A month end is known on the day itself
    from the exchange calendar; the unfinished last month of the data is left out."""
    month = days.year.to_numpy() * 12 + days.month.to_numpy()
    last = np.flatnonzero(month[1:] != month[:-1])
    before = last[last < int(days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))]
    if not len(before) or before[-1] + 1 < max(CONFIG["grid"]["window"]):
        raise ValueError("too few sessions before the first signal")
    return last[(last >= before[-1]) & (month[last] % every == 0)]


def cost_bps(dv: np.ndarray, table: str = "headline") -> np.ndarray:
    """Basis points a side by median dollar volume; an unknown volume pays the highest."""
    t = CONFIG["costs"][table]
    out = np.full(np.shape(dv), float(t["bps"][-1]))
    for low, bps in zip(reversed(t["above"]), reversed(t["bps"]), strict=True):
        out = np.where(np.nan_to_num(dv) >= low, float(bps), out)
    return out


def usable(panel: Panel, f: int, window: int, classes: bool = False) -> np.ndarray:
    """Stocks that may be a leg at the close of f: on a list, above the floors, not pinned, every
    close of the window there; of two share classes only the more traded one unless asked."""
    n = panel.n
    member = panel.member[f] if classes else _single(panel)[f]
    whole = np.isfinite(panel.close[f - window + 1: f + 1, :n]).all(axis=0)
    return member & panel.tradable[f, :n] & ~panel.pinned[f, :n] & whole


def _single(panel: Panel) -> np.ndarray:
    if "single" not in panel.notes:
        from .data import one_class

        panel.notes["single"] = one_class(panel.member, panel.dv, panel.classes)
    return panel.notes["single"]


def candidates(panel: Panel, f: int, window: int, family: str) -> tuple[np.ndarray, np.ndarray]:
    """(first columns, second columns) of all pairs with the tie, before any statistic."""
    ok = usable(panel, f, window, family == "classes")
    if family == "classes":
        both = [(a, b) for a, b in panel.classes if ok[a] and ok[b]]
        return (np.array([p[k] for p in both], dtype=int) for k in (0, 1))
    fine, dv = panel.fine[f], panel.dv[f]
    if family == "peers":
        cols = np.flatnonzero(ok & (fine >= 0) & (panel.fund[f] >= 0))
        size = pd.Series(fine[cols]).map(pd.Series(fine[ok & (fine >= 0)]).value_counts())
        cols = cols[size.to_numpy() > IND["peers_least"]]
        return cols, panel.fund[f, cols]
    if family == "industry":
        key, cols = fine, np.flatnonzero(ok & (fine >= 0))
    elif family == "statistical":
        key, cols = panel.sector[f], np.flatnonzero(ok & (panel.sector[f] >= 0) & (fine >= 0))
    else:
        raise ValueError(f"unknown family {family!r}")
    left, right = [], []
    for code in np.unique(key[cols]):
        own = cols[key[cols] == code]
        i, j = np.triu_indices(len(own), 1)
        left.append(own[i])
        right.append(own[j])
    if not left:
        return np.zeros(0, dtype=int), np.zeros(0, dtype=int)
    a, b = np.concatenate(left), np.concatenate(right)
    ratio = np.maximum(dv[a], dv[b]) / np.minimum(dv[a], dv[b])
    company = panel.company[f]
    keep = (ratio <= F["size_ratio"]) & ((company[a] != company[b]) | (company[a] < 0))
    if family == "statistical":                              # no tie: three digits already differ
        keep &= fine[a] // 10 != fine[b] // 10
    return a[keep], b[keep]


def peers_level(panel: Panel, f: int, window: int, cols: np.ndarray, stop: int) -> np.ndarray:
    """Log level of the equal weight of the other usable stocks of each stock's industry, for rows
    f - window + 1 .. stop - 1. Who belongs to it is fixed at f; a series that ends drops out."""
    ok, fine = usable(panel, f, window), panel.fine[f]
    lo = f - window + 1
    level = panel.close[lo:stop, : panel.n]
    out = np.zeros((stop - lo, len(cols)))
    for code in np.unique(fine[cols]):
        own = np.flatnonzero(ok & (fine == code))
        step = level[1:, own] / level[:-1, own] - 1
        total, count = np.nansum(step, axis=1), np.isfinite(step).sum(axis=1)
        for k in np.flatnonzero(fine[cols] == code):
            mine = step[:, np.flatnonzero(own == cols[k])[0]]
            here = np.isfinite(mine)
            rest = (total - np.where(here, mine, 0.0)) / np.maximum(count - here, 1)
            out[1:, k] = np.cumsum(np.log1p(rest))
    return out


def measure(a: np.ndarray, b: np.ndarray) -> dict:
    """Statistics of the pairs from log levels (window x pair): beta (orthogonal regression), mean
    and deviation of the spread, the Dickey-Fuller t with one lagged difference, its half-life."""
    da, db = a - a.mean(axis=0), b - b.mean(axis=0)
    saa, sbb, sab = (da * da).sum(axis=0), (db * db).sum(axis=0), (da * db).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        beta = (saa - sbb + np.sqrt((saa - sbb) ** 2 + 4 * sab**2)) / (2 * sab)
        beta = np.where(sab > 0, beta, np.nan)
        s = a - beta * b
        d = np.diff(s, axis=0)
        y, x1, x2 = d[1:], s[1:-1], d[:-1]
        y, x1, x2 = (v - v.mean(axis=0) for v in (y, x1, x2))
        s11, s22, s12 = (x1 * x1).sum(0), (x2 * x2).sum(0), (x1 * x2).sum(0)
        c1, c2 = (x1 * y).sum(0), (x2 * y).sum(0)
        det = s11 * s22 - s12**2
        rho, phi = (s22 * c1 - s12 * c2) / det, (s11 * c2 - s12 * c1) / det
        left = ((y - rho * x1 - phi * x2) ** 2).sum(0) / (len(y) - 3)
        stat = rho / np.sqrt(left * s22 / det)
        half = np.where((rho < 0) & (rho > -1), np.log(2) / -np.log1p(rho), np.nan)
    return {"beta": beta, "mean": s.mean(axis=0), "sd": s.std(axis=0, ddof=1), "stat": stat,
            "half_life": half}


def pair_vol(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Yearly volatility of one dollar of gross, half long, half short."""
    step = 0.5 * (np.diff(a, axis=0) - np.diff(b, axis=0))
    return step.std(axis=0, ddof=1) * np.sqrt(252)


def select(stat: np.ndarray, passed: np.ndarray, x: np.ndarray, y: np.ndarray,
           shared: bool) -> np.ndarray:
    """Positions of the watched pairs, most negative statistic first; each stock at most
    ``list_per_stock`` times (``shared``: the second leg is a fund and does not count)."""
    order = np.flatnonzero(passed)
    order = order[np.lexsort((y[order], x[order], stat[order]))]
    used: dict = {}
    out = []
    for k in order:
        legs = (x[k],) if shared else (x[k], y[k])
        if any(used.get(j, 0) >= F["list_per_stock"] for j in legs):
            continue
        for j in legs:
            used[j] = used.get(j, 0) + 1
        out.append(k)
        if len(out) == F["list"]:
            break
    return np.array(out, dtype=int)


def form(panel: Panel, f: int, window: int, family: str, stop: int | None = None) -> Formation:
    """The formation at the close of row f. ``stop``: rows of the peers' index to prepare."""
    x, y = candidates(panel, f, window, family)
    lo = f - window + 1
    counts = {"candidates": len(x)}
    index = None
    if family == "peers":
        index = peers_level(panel, f, window, x, stop or len(panel.days))
    logs = np.log(panel.close[lo: f + 1])
    parts = []
    for i in range(0, max(len(x), 1), F["control_chunk"]):
        k = slice(i, i + F["control_chunk"])
        a = logs[:, x[k]]
        b = logs[:, y[k]] if index is None else index[:window, k]
        got = measure(a, b)
        got["vol"] = pair_vol(a, b)
        parts.append(got)
    m = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    bps = cost_bps(panel.dv[f])
    second = np.full(len(y), float(CONFIG["costs"]["fund"])) if family == "peers" else bps[y]
    trip = (bps[x] + second) / 1e4                         # there and back, per dollar of gross
    least = min(CONFIG["grid"]["entry"])
    with np.errstate(invalid="ignore"):
        tests = {"beta": (m["beta"] >= F["beta"][0]) & (m["beta"] <= F["beta"][1]),
                 "half_life": (m["half_life"] >= F["half_life"][0])
                 & (m["half_life"] <= F["half_life"][1]),
                 "pays_costs": 0.5 * least * m["sd"] >= F["cost_multiple"] * trip}
    passed = np.ones(len(x), dtype=bool)
    for name, ok in tests.items():
        passed &= ok
        counts[name] = int(passed.sum())
    k = select(m["stat"], passed, x, y, family == "peers")
    counts["watched"] = len(k)
    size = CONFIG["size"]
    return Formation(
        row=f, x=x[k], y=y[k], beta=m["beta"][k], mean=m["mean"][k], sd=m["sd"][k],
        gross=np.minimum(size["cap"], size["pair_vol"] / m["vol"][k]),
        group=panel.fine[f, x[k]] if family != "classes" else np.full(len(k), -1),
        half_life=m["half_life"][k], stat=m["stat"][k], row0=lo,
        b=None if index is None else index[:, k], counts=counts)


def all_formations(panel: Panel, window: int, family: str, every: int) -> list[Formation]:
    rows = formation_rows(panel.days, every)
    return [form(panel, int(f), window, family) for f in rows]
