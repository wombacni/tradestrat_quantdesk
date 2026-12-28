# ruff: noqa: E501
"""Part 5: the daily series, Newey-West, the five conditions and the verdict in the order of the plan."""

from math import erfc, sqrt

import gap_common as g
import numpy as np
import pandas as pd


def days_of(c: pd.DataFrame, value: str | np.ndarray, size: int, mask=None) -> dict[int, np.ndarray]:
    """Per leg the mean over all filled orders of the day (NaN without a fill); 0 = both legs: mean of the legs that had a fill."""
    v = c[value].to_numpy(float) if isinstance(value, str) else np.asarray(value, float)
    ok = np.isfinite(v) if mask is None else np.isfinite(v) & np.asarray(mask, bool)
    di, s = c.di.to_numpy(int), c.side.to_numpy(int)
    r = {}
    for leg in (g.LONG, g.SHORT):
        j = ok & (s == leg)
        n = np.bincount(di[j], minlength=size)
        t = np.bincount(di[j], v[j], minlength=size)
        r[leg] = np.divide(t, n, out=np.full(size, np.nan), where=n > 0)
    m = np.stack([r[g.LONG], r[g.SHORT]])
    n = np.isfinite(m).sum(0)
    r[0] = np.divide(np.nansum(m, 0), n, out=np.full(size, np.nan), where=n > 0)
    if g.BLD["lead"]["days_without_fill"] == "zero":
        r = {k: np.nan_to_num(a) for k, a in r.items()}
    return r


def newey_west(v, lag: int | None = None) -> float:
    """Error of the mean with Bartlett weights; the days are those with a fill, in their order."""
    v = np.asarray(v, float)
    lag = g.CFG["test"]["newey_west_lag"] if lag is None else lag
    n = len(v)
    if n < 3:
        return np.nan
    e = v - v.mean()
    s = e @ e
    for j in range(1, min(lag, n - 1) + 1):
        s += 2 * (1 - j / (lag + 1)) * (e[j:] @ e[:-j])
    return float(sqrt(max(s, 0)) / n)


def figure(v) -> dict:
    """Mean of the days with its error, t, one-sided p and 95% interval."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if not len(v):
        return {"days": 0, "mean": np.nan, "error": np.nan, "t": np.nan, "p": np.nan, "low": np.nan, "high": np.nan}
    m, e = float(v.mean()), newey_west(v)
    t = m / e if e and np.isfinite(e) and e > 0 else np.nan
    return {"days": len(v), "mean": m, "error": e, "t": t, "p": 0.5 * erfc(t / sqrt(2)) if np.isfinite(t) else np.nan, "low": m - 1.96 * e, "high": m + 1.96 * e}


def mean(c, value, size, mask=None, leg: int = 0) -> float:
    v = days_of(c, value, size, mask)[leg]
    return float(np.nanmean(v)) if np.isfinite(v).any() else np.nan


def best_days(c, size) -> np.ndarray:
    """The ten days with the highest net lead of both legs."""
    v = days_of(c, "net", size)[0]
    n = g.CFG["test"]["best_days_out"]
    j = np.flatnonzero(np.isfinite(v))
    return j[np.argsort(-v[j], kind="stable")[:n]]


def conditions(c: pd.DataFrame, days: pd.DatetimeIndex, account_gain: float) -> dict:
    """The five conditions for asking for the read; c = repaired, filled cases with their lead."""
    n = len(days)
    main = figure(days_of(c, "net", n)[0])
    year = days.year.to_numpy()[c.di.to_numpy(int)]
    best = np.isin(c.di.to_numpy(int), best_days(c, n))
    lex = c.lex.astype(str).to_numpy()
    f = {"net lead, both legs": main["mean"], "p one-sided": main["p"], "without 2020": mean(c, "net", n, year != 2020), "without the ten best days": mean(c, "net", n, ~best),
         "without days on which the list gaps": mean(c, "net", n, ~c.whole.to_numpy(bool)), "NYSE before cost": mean(c, "lead", n, lex == "NYSE"),
         "Nasdaq before cost": mean(c, "lead", n, lex == "NASDAQ"), "account of 25,000 dollars": account_gain}
    ok = {"1": bool(main["mean"] > 0 and main["p"] <= g.CFG["test"]["p_one_sided"]), "2": bool(f["without 2020"] > 0 and f["without the ten best days"] > 0),
          "3": bool(f["without days on which the list gaps"] > 0), "4": bool(f["NYSE before cost"] > 0 and f["Nasdaq before cost"] > 0), "5": bool(account_gain > 0)}
    return {"figures": f, "met": ok, "all": all(ok.values())}


def verdict(net: float, false_price: list[str], cond: dict) -> str:
    """First that applies: FALSE PRICE / AGAINST / STOP / WORTH A READ."""
    if false_price:
        return "FALSE PRICE (" + "; ".join(false_price) + ")"
    if not net > 0:
        return "AGAINST"
    return "WORTH A READ" if cond["all"] else "STOP (missed: " + ", ".join(k for k, v in cond["met"].items() if not v) + ")"


def leg_word(f: dict) -> str:
    if not f["mean"] > 0:
        return "zero or below"
    return "above zero" if f["p"] <= g.CFG["test"]["p_one_sided"] else "not shown"
