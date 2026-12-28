# ruff: noqa: E501
"""Part 1: the orders, from what is known at 9:27 of the day (steps 1 to 7 of the plan), and the evening form (lag 1, steps 1 to 4).

Input is the morning table, one row per member and day, and nothing else (:data:`MORNING`): `last` = official last close as traded, `div` = ordinary
dividend with ex-day D, `atr` = share of the last close, `turn` = median turnover, `event`, `false_window`, `early`, `rule201` = flags of the
evening, `pre_927` and `pre_920` = last price of the pre-market by that time with its age in minutes, `res_known` = results known by 9:20.
"""

import gap_common as g
import numpy as np
import pandas as pd

MORNING = ["date", "label", "grp", "ndx", "days_old", "last", "div", "atr", "turn", "event", "false_window", "early", "rule201",
           "pre_927", "age_927", "pre_920", "age_920", "res_known", "other_8k"]


def reasons(m: pd.DataFrame) -> dict[str, np.ndarray]:
    """Steps 1 and 2, in order: what takes a row out."""
    u, b = g.CFG["universe"], g.BLD["universe"]
    return {
        "no last close, range or turnover": ~((m["last"] > 0) & (m.atr > 0) & (m.turn > 0)).to_numpy(),
        "last close too old": (m.days_old > b["most_days_since_last_close"]).to_numpy(),
        "last close under 5 dollars": (m["last"] < u["least_last_close_usd"]).to_numpy(),
        "range under 1% of the last close": (m.atr < g.CFG["signal"]["least_atr"] - 1e-12).to_numpy(),
        "turnover under 5 million": (m.turn < u["least_median_turnover_usd"]).to_numpy(),
        "ex-day of a split, spin-off, special dividend or new share": m.event.to_numpy(bool),
        "false day of the panel in the window": m.false_window.to_numpy(bool),
        "early close": m.early.to_numpy(bool),
    }


def eligible(m: pd.DataFrame) -> np.ndarray:
    return ~np.logical_or.reduce(list(reasons(m).values()))


def base_price(m: pd.DataFrame) -> np.ndarray:
    """The last close from which gaps and limits are measured: less an ordinary dividend of the day."""
    return m["last"].to_numpy(float) - m["div"].fillna(0).to_numpy(float)


def too_far(m: pd.DataFrame, seen: str = "927") -> np.ndarray:
    """Over 40% away before the opening: no order, and no like stock either (point 14)."""
    with np.errstate(invalid="ignore"):
        return np.abs(m[f"pre_{seen}"].to_numpy(float) / base_price(m) - 1) > g.CFG["signal"]["largest_move_seen"] + 1e-9


def limits(base, atr, side) -> np.ndarray:
    """One column a rung; whole cents, away from the last close (down for a purchase, up for a short sale)."""
    base, atr, side = (np.atleast_1d(np.asarray(v, float))[:, None] for v in (base, atr, side))
    x = base * (1 - side * np.asarray(g.RUNGS)[None, :] * atr) * 100
    return np.where(side > 0, np.floor(x + g.EPS), np.ceil(x - g.EPS)) / 100


def with_limits(q: pd.DataFrame) -> pd.DataFrame:
    x = limits(q.base, q.atr, q.side) if len(q) else np.empty((0, len(g.RUNGS)))
    return q.assign(**{f"lim{i}": x[:, i] for i in range(len(g.RUNGS))})


def orders(m: pd.DataFrame, seen: str = "927") -> pd.DataFrame:
    """All orders wanted at 9:27, one row a stock and day: side, four limits, rank of the day and side, sent = among the first ten."""
    m = m[MORNING]
    base = base_price(m)
    move = m[f"pre_{seen}"].to_numpy(float) / base - 1
    far = move / m.atr.to_numpy(float)
    with np.errstate(invalid="ignore"):
        wanted = np.abs(far) >= g.SEEN - 1e-9
        wanted &= np.abs(move) <= g.CFG["signal"]["largest_move_seen"] + 1e-9
    wanted &= eligible(m) & ~m.res_known.to_numpy(bool)
    side = np.where(far < 0, g.LONG, g.SHORT)
    wanted &= ~((side == g.SHORT) & m.rule201.to_numpy(bool))
    q = m[wanted].assign(base=base[wanted], side=side[wanted], far=np.abs(far[wanted]), age=m[f"age_{seen}"][wanted])
    q = with_limits(q)
    # ties in the distance: alphabetical (Q14); no property of the stock decides
    r = q.assign(_l=q.label.astype(str), _f=-q.far.round(9)).sort_values(["date", "side", "_f", "_l"])
    q["rank"] = r.groupby(["date", "side"], observed=True).cumcount().add(1).reindex(q.index)
    q["sent"] = q["rank"] <= g.CFG["account"]["places_a_side"]
    return q


def evening(m: pd.DataFrame, side: int) -> pd.DataFrame:
    """Lag-1 form: every stock of the lists gets the four orders of this side, decided the evening before (steps 1 to 4)."""
    ok = eligible(m)
    if side == g.SHORT:
        ok &= ~m.rule201.to_numpy(bool)
    if not g.BLD["lead"]["evening_form_with_results"]:
        ok &= ~m.res_known.to_numpy(bool)
    q = m[MORNING][ok].assign(base=base_price(m)[ok], side=side, far=np.nan, age=np.nan, rank=0, sent=False)
    return with_limits(q)
