"""masters-r12: the workshop's bench. One row per good and weekly report, regressions, sorts, log.

Timing of a row. The count is taken at the close of Tuesday T and printed on day A, after most
goods have closed. A reader can fill at the close of E, the first trading day after A (Monday in
a normal week). ``past`` is the price move from the count before to T, ``since`` from T to A (both
known when the order is given), ``early`` from T to E (nobody with the print can have it), ``d1_5``
the five trading days after E, ``d6_10`` and ``d11_15`` the next ones. Returns are in per
cent; the ending ``_s`` means divided by the good's usual week.
"""

from __future__ import annotations

import csv
import sys
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door

TRIALS = Path(__file__).parent / "trials.csv"
AHEAD = {"d1_5": (1, 5), "d6_10": (6, 10), "d11_15": (11, 15), "d1_10": (1, 10), "d1_15": (1, 15)}
CLASSES = (("comm", "q"), ("noncomm", "q_funds"), ("nonrept", "q_small"))


def net(c: pd.DataFrame, who: str) -> pd.Series:
    return c[f"{who}_long"] - c[f"{who}_short"]


def weekly(c: pd.DataFrame) -> pd.DataFrame:
    """Positions by report: ``q`` = hedgers' net change over open interest before."""
    gap = c.index.to_series().diff().dt.days
    joined = (c.market_code == c.market_code.shift(1)) & gap.between(5, 9)
    oi = c.open_interest.where(c.open_interest > 0)
    out = pd.DataFrame({"available": c.available, "oi": oi})
    for who, name in CLASSES:
        out[name] = (net(c, who).diff() / oi.shift(1)).where(joined)
    out["hp"] = -net(c, "comm") / oi
    out["hp52"] = out.hp.rolling(52, min_periods=40).mean()
    return out


def rows(good: str, r: pd.Series, c: pd.DataFrame) -> pd.DataFrame:
    """Join reports and daily returns; a window that leaves the year or hits two gaps is empty."""
    w = weekly(c)
    w = w[w.index.year.isin(set(r.index.year))].copy()
    days, year = r.index, r.index.year.to_numpy()
    log = np.log1p(r.to_numpy())
    total = np.concatenate([[0.0], np.nancumsum(log)])
    holes = np.concatenate([[0], np.cumsum(np.isnan(log))])
    whose = w.index.year.to_numpy()

    def move(first: np.ndarray, last: np.ndarray) -> np.ndarray:
        """Sum of the daily returns on trading days first..last, all in the report's year."""
        ok = (first >= 0) & (last < len(days)) & (last >= first)
        a, b = np.where(ok, first, 0), np.where(ok, last, 0)
        ok &= (year[a] == whose) & (year[b] == whose) & (holes[b + 1] - holes[a] <= 1)
        return np.where(ok, 100 * (total[b + 1] - total[a]), np.nan)

    at = days.searchsorted(w.index, side="right") - 1  # last trading day up to the count
    before = np.concatenate([[-1], at[:-1]])
    printed = days.searchsorted(w.available, side="right") - 1
    entry = printed + 1
    w["good"] = good
    w["entry"] = [days[i] if i < len(days) else pd.NaT for i in entry]
    w["past"] = move(before + 1, at)
    w["past2"] = move(before - 4, before)
    w["since"] = np.where(printed == at, 0.0, move(at + 1, printed))
    w["early"] = move(at + 1, entry)
    for name, (a, b) in AHEAD.items():
        w[name] = move(entry + a, entry + b)
    w["scale"] = 100 * np.nanstd(log) * 5**0.5
    return w


@cache
def panel() -> pd.DataFrame:
    return pd.concat([rows(g, door.returns(g), door.positions(g)) for g in door.LEARN])


def prepared(p: pd.DataFrame, least: int = 8) -> pd.DataFrame:
    """Returns in the good's usual week; position change in its own past size."""
    p = p.copy()
    for k in ("past", "past2", "since", "early", *AHEAD):
        p[k + "_s"] = p[k] / p.scale
    usual = p.groupby("good").q.transform(lambda s: s.abs().expanding(20).mean().shift(1))
    p["q_s"] = p.q / usual
    n = p.groupby(level=0).q.transform("count")
    return p[n >= least]


def newey(x: pd.Series, lags: int = 2) -> tuple[float, float, int]:
    """Mean, t with overlapping weeks allowed for, number of weeks."""
    x = x.dropna()
    n = len(x)
    if n < 20:
        return np.nan, np.nan, n
    e = (x - x.mean()).to_numpy()
    s = e @ e
    s += 2 * sum((1 - k / (lags + 1)) * (e[k:] @ e[:-k]) for k in range(1, lags + 1))
    return float(x.mean()), float(x.mean() / (s**0.5 / n)), n


def slopes(
    p: pd.DataFrame, y: str, xs: list[str], least: int = 7, lags: int = 2, raw: bool = False
) -> pd.DataFrame:
    """Week by week across goods: y on the ranks (-1 to 1) of xs. Mean slope, t, weeks."""
    got = []
    for _, d in p[[y, *xs]].dropna().groupby(level=0):
        if len(d) < max(least, len(xs) + 3):
            continue
        z = d[xs] if raw else d[xs].rank().sub((len(d) + 1) / 2).div((len(d) - 1) / 2)
        a = np.column_stack([np.ones(len(d)), z.to_numpy()])
        got.append(np.linalg.lstsq(a, d[y].to_numpy(), rcond=None)[0][1:])
    s = pd.DataFrame(got, columns=xs)
    return pd.DataFrame({x: newey(s[x], lags) for x in xs}, index=["slope", "t", "weeks"]).T


def sorts(
    p: pd.DataFrame, by: str, ys: list[str], share: float = 0.25, lags: int = 2
) -> pd.DataFrame:
    """Top less bottom share by ``by``, each week; mean in the unit of ``ys``, t, weeks."""
    out: dict[str, dict] = {y: {} for y in ys}
    for t, d in p.dropna(subset=[by]).groupby(level=0):
        k = max(round(len(d) * share), 1)
        if len(d) < 2 * k + 1:
            continue
        o = d.sort_values(by)
        for y in ys:
            out[y][t] = o[y].iloc[-k:].mean() - o[y].iloc[:k].mean()
    table = {y: newey(pd.Series(v), lags) for y, v in out.items()}
    return pd.DataFrame(table, index=["mean", "t", "weeks"]).T


def look(idea: str, form: str, result: str, forms: int = 1, note: str = "workshop") -> None:
    """One row a look in the log of the department, with the number of forms compared in it."""
    row = [
        datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ"),
        "masters-r12",
        "lead",
        "ca_position_changes",
        f"{idea}: {form} [{forms} forms]",
        "ext/futures_proxies, 16 learning goods",
        "11 learning years 1993 to 2014",
        "workshop",
        result,
        note,
    ]
    with TRIALS.open("a", newline="") as out:
        csv.writer(out).writerow(row)
