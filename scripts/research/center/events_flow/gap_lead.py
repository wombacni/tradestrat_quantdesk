# ruff: noqa: E501
"""Part 4: the like stocks of the day and the lead over them (section 5 of the plan)."""

import gap_common as g
import numpy as np
import pandas as pd

N = 4                                    # width of a key: day * N + list


def key(di, grp):
    return np.asarray(di, int) * N + np.asarray(grp, int)


def prepare(x: pd.DataFrame) -> pd.DataFrame:
    """Adds day number, gap in ATR and the moves of the day in ATR. x must hold eligible stocks only."""
    g.guard(x.label)
    o, a = x.open.to_numpy(float), x.atr.to_numpy(float)
    codes, days = pd.factorize(x.date, sort=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = x.assign(di=codes, gap=(o / x.base.to_numpy(float) - 1) / a, ru=(x.close.to_numpy(float) / o - 1) / a, rf=(x.second.to_numpy(float) / o - 1) / a)
    x.attrs["days"] = [str(d.date()) for d in pd.DatetimeIndex(days)]        # plain text: attrs are compared by pandas
    return x


def mean_by(k, v, size, need=None):
    ok = np.isfinite(v) if need is None else np.isfinite(v) & need
    n = np.bincount(k[ok], minlength=size)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.bincount(k[ok], v[ok], minlength=size) / n, n


def yardstick(x: pd.DataFrame, wanted: np.ndarray, ok: np.ndarray | None = None) -> dict:
    """Mean move of the like stocks in units of their own ATR, per day and list: whole day and first part.

    Like: same list and day, no order wanted (before the cut to ten), no results since the last close, opening within half an ATR of the last
    close. Fewer than 20: all stocks of the list without an order and without results."""
    size = len(x.attrs["days"]) * N
    k = key(x.di, x.grp)
    free = ~wanted & ~x.res_known.to_numpy(bool) & (np.ones(len(x), bool) if ok is None else ok)
    with np.errstate(invalid="ignore"):
        near = free & (np.abs(x.gap.to_numpy(float)) <= g.CFG["yardstick"]["no_order_and_gap_under_atr"] + 1e-9)
    out = {}
    for c in ("ru", "rf"):
        v = x[c].to_numpy(float)
        a, n = mean_by(k, v, size, near)
        b, _ = mean_by(k, v, size, free)
        few = n < g.CFG["yardstick"]["least_stocks"]
        out[c] = np.where(few, b, a)
        out[c + "_few"] = few
    return out


def list_gap(x: pd.DataFrame, column: str = "gap") -> np.ndarray:
    """Median opening gap of the list in ATR, per day and list (all stocks of steps 1 and 2 with an opening)."""
    v = x[column].to_numpy(float)
    ok = np.isfinite(v)
    k = key(x.di, x.grp)[ok]
    v = v[ok]
    order = np.lexsort((v, k))
    k, v = k[order], v[order]
    r = np.full(len(x.attrs["days"]) * N, np.nan)
    u, a, n = np.unique(k, return_index=True, return_counts=True)
    r[u] = (v[a + (n - 1) // 2] + v[a + n // 2]) / 2
    return r


def lead(c: pd.DataFrame, yard: dict, gaps: np.ndarray) -> pd.DataFrame:
    """Adds, in bp: lead (before cost), net, first and rest (parts of the lead), like, and `whole` = the list gaps in the direction of the order."""
    k = key(c.di, c.grp)
    s, a = c.side.to_numpy(float), c.atr.to_numpy(float)
    like, like1 = s * yard["ru"][k] * a * g.BP, s * yard["rf"][k] * a * g.BP
    ret = c.ret.to_numpy(float) * g.BP
    first = c["first"].to_numpy(float) * g.BP - like1
    with np.errstate(invalid="ignore"):
        whole = -s * gaps[k] > g.CFG["test"]["list_gap_atr"]
    q = c.assign(raw=ret, like=like, lead=ret - like, net=ret - like - c.cost.to_numpy(float), first_part=first, rest=ret - like - first, whole=whole)
    if g.BLD["condition3_unit"] == "day":
        q["whole"] = q.groupby("di").whole.transform("any")
    return q
