# ruff: noqa: E501
"""Part 3: which limits the opening auction fills, at what price, and what the day returns. Steps 9 and 10 of the plan.

Refuses real stocks before the freeze (gap_common.guard): here the auction meets later prices for the first time.
"""

import gap_common as g
import numpy as np
import pandas as pd

AFTER = ["open", "o_min", "o_size", "lex", "own_vol", "big_vol", "big_own", "usual", "lo2", "hi2", "vwap", "second", "close", "exit", "exit_late",
         "raw_open", "raw_close", "p_gap", "apart_before", "cross", "ok", "res_late", "end_left", "end_reason"]


def filled(limit, side, price):
    """Better than the limit by at least a cent. A print at the limit is no fill."""
    with np.errstate(invalid="ignore"):
        return np.asarray(side) * (np.asarray(limit, float) - np.asarray(price, float)) >= g.CFG["fill"]["better_than_limit_by_usd"] - g.EPS


def cases(o: pd.DataFrame, x: pd.DataFrame, price: str = "open", place_usd: float | None = None, keep_unfilled: bool = False,
          pessimistic: bool = False) -> pd.DataFrame:
    """One row a limit order. o: orders; x: market table (one row a label and day); price: 'open' (official) or 'cross'.

    ret = signed return from the opening to the exit; cost in bp for the place of the claim."""
    g.guard(o.label)
    g.guard(x.label)
    if len(o) and "xi" not in o:
        o = o.merge(x[["date", "label"]].assign(xi=np.arange(len(x))), on=["date", "label"], how="left")
    o = o[o.xi.notna()]
    i = o.xi.to_numpy(int)
    y = {c: x[c].to_numpy()[i] for c in [*AFTER, "di"]}
    s, p = o.side.to_numpy(float), y[price].astype(float)
    if pessimistic:                                # both prices better than the limit, at the worse of the two
        v = y["vwap"].astype(float)
        p = np.where(np.isfinite(v), np.where(s > 0, np.maximum(p, v), np.minimum(p, v)), np.nan)
    p = np.where(y["o_min"] <= g.minute(g.CFG["fill"]["latest_opening"]), p, np.nan)
    turn = o.turn.to_numpy(float)
    c = g.cost_bp(place_usd or g.CFG["costs"]["place_usd_of_the_claim"], turn)
    keep = ["date", "label", "grp", "ndx", "side", "rank", "sent", "atr", "turn", "base", "far", "age", "other_8k"]
    parts = []
    for k in range(len(g.RUNGS)):
        lim = o[f"lim{k}"].to_numpy(float)
        hit = filled(lim, s, p)
        take = np.isfinite(p) if keep_unfilled else hit
        j = np.flatnonzero(take)
        q = {n: o[n].to_numpy()[j] for n in keep}
        q |= {n: y[n][j] for n in y if n not in ("open", "cross")}
        q |= {"rung": k, "limit": lim[j], "hit": hit[j], "px": p[j], "cost": c[j], "xi": i[j]}
        q["ret"] = s[j] * (y["exit"][j].astype(float) / p[j] - 1)
        q["first"] = s[j] * (y["second"][j].astype(float) / p[j] - 1)          # to the second minute bar after the auction
        parts.append(pd.DataFrame(q))
    c = pd.concat(parts, ignore_index=True)
    lost = c.hit & c.ret.isna()
    c.attrs["no_exit"] = int(lost.sum())
    return c[~(c.hit & c.ret.isna())].reset_index(drop=True)


def index_orders(o: pd.DataFrame, x: pd.DataFrame) -> pd.DataFrame:
    """Adds the row number of the market table once, so that several runs on the same orders need no further join."""
    k = x[["date", "label"]].assign(xi=np.arange(len(x)))
    return o.merge(k, on=["date", "label"], how="left")
