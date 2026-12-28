# ruff: noqa: E501
"""Part 2: the official print of the day, its usual size, the four repairs, the exit where a closing auction is missing.

Raw prints as auctions_pull.py stores them: label, date, side (o, c), t (time), x (exchange), p, s, c (condition). `min` = minute of the day, New York.
"""

import gap_common as g
import numpy as np
import pandas as pd

P = g.BLD["prints"]


def official(prints: pd.DataFrame, side: str, listed: pd.DataFrame) -> pd.DataFrame:
    """One row per label and date of `listed`: the official print of the day (points 9 and 10).

    The largest print of any exchange with the first code (O; for the close 6); only if there is none, with the second (Q; M). Equal sizes: the
    earlier. For the opening `lex` = the exchange that sent it, the listing exchange of the day; it sorts cases, no order depends on it. If that
    print came after 15:30 there is no opening."""
    f = g.CFG["false_prices"]
    codes = [str(c) for c in (f["official_opening"] if side == "o" else f["official_close"])]
    q = prints[(prints.side == side) & prints.c.isin(codes) & (prints.p > 0)]
    q = q.assign(order=q.c.map({c: i for i, c in enumerate(codes)}), lex=q.x.map(P["exchange_of_code"]).fillna(q.x))
    q = q.sort_values(["label", "date", "order", "s", "min"], ascending=[True, True, True, False, True]).drop_duplicates(["label", "date"])
    if side == "o":
        q = q[q["min"] <= g.minute(g.CFG["fill"]["latest_opening"])]
    n = {"p": "open", "s": "o_size", "min": "o_min", "c": "o_code", "lex": "lex"} if side == "o" else {"p": "close", "s": "c_size", "min": "c_min", "c": "c_code"}
    r = listed[["label", "date"]].merge(q[["label", "date", *n]].rename(columns=n), on=["label", "date"], how="left")
    return r.assign(lex=r.lex.fillna("none")) if side == "o" else r


def usual_size(opens: pd.DataFrame, splits: pd.DataFrame) -> pd.DataFrame:
    """Adds `usual`: median size of the stock's last 20 official opening prints before the day (at least 10), in shares of the day.

    opens: one row a label and day with an official opening (label, date, o_size), all days of the prints, not only those of the test.
    splits: label, date, factor = new shares for one old; a print before a split counts factor times."""
    u = g.CFG["false_prices"]["usual_print"]
    o = opens[opens.o_size.notna()].sort_values(["label", "date"], ignore_index=True)
    cum = np.ones(len(o))
    where = o.groupby("label").indices
    for lab, q in splits.groupby("label"):
        i = where.get(lab)
        if i is not None:
            days = o.date.to_numpy()[i]
            for d, f in zip(q.date.to_numpy(), q.factor.to_numpy(float), strict=True):
                cum[i] *= np.where(days >= d, f, 1.)
    v = pd.Series(o.o_size.to_numpy(float) / cum).groupby(o.label)
    before = v.transform(lambda z: z.rolling(u["last"], min_periods=u["least"]).median().shift(1))
    return o[["label", "date"]].assign(usual=before.to_numpy() * cum)


def small(x: pd.DataFrame) -> np.ndarray:
    """Repair (i): the opening print is under a quarter of the stock's usual one. Known at the auction. Fewer than ten earlier prints: not applied."""
    with np.errstate(invalid="ignore"):
        return x.o_size.to_numpy(float) < g.CFG["false_prices"]["least_share_of_usual_print"] * x.usual.to_numpy(float)


def later_volume(x: pd.DataFrame) -> np.ndarray:
    """A description, never a repair: a later minute up to 9:44 is the largest and the print is under a quarter of it. It looks past the entry."""
    with np.errstate(invalid="ignore"):
        return ~x.big_own.to_numpy(bool) & (x.o_size.to_numpy(float) < g.CFG["false_prices"]["shown_later_volume"]["share_of_largest_minute"] * x.big_vol.to_numpy(float))


def repairs(x: pd.DataFrame) -> dict[str, np.ndarray]:
    """Days without auction data (point 11), then the four repairs of section 4 in their order. A comparison with a missing value takes nothing out."""
    f = g.CFG["false_prices"]
    tol = f["outside_minute_range_bp"] / g.BP
    o = x.open.to_numpy(float)
    there = np.isfinite(o)
    with np.errstate(invalid="ignore"):
        outside = (o < x.lo2.to_numpy(float) * (1 - tol)) | (o > x.hi2.to_numpy(float) * (1 + tol))
        before = np.where(np.isfinite(x.raw_before.to_numpy(float)), x.raw_before.to_numpy(float) - x["div"].to_numpy(float), x.base.to_numpy(float))
        step = np.abs(x.raw_open.to_numpy(float) / before - 1 - x.p_gap.to_numpy(float)) > f["overnight_step_points"] / 100
        apart = np.abs(x.close.to_numpy(float) / x.raw_close.to_numpy(float) - 1) > f["close_apart"]
        if "D-1" in P["close_apart_days"]:
            apart |= x.apart_before.to_numpy(float) > f["close_apart"]
    return {"no auction data": x.no_data.to_numpy(bool), "print under a quarter of the usual one": there & small(x), "outside the range of its minute and the one before": there & outside,
            "raw step and panel step apart": there & step, "official close and daily close apart": there & apart}


def exits(x: pd.DataFrame, opens: pd.DataFrame, closes: pd.DataFrame, level: pd.DataFrame, last_pay: pd.DataFrame) -> pd.DataFrame:
    """Step 10: exit = close of the day (M, else 6, else the raw daily close: already in `close`); without any trading the next official auction of
    either kind, else the last payment of the panel. Adds exit, exit_late.

    level: label, date, f = panel level over traded price (holds splits and dividends of the night); last_pay: label, last (date), price, paid."""
    x = x.assign(exit=x.close, exit_late=False)
    miss = x.index[x.close.isna() & x.open.notna()]
    if not len(miss):
        return x
    names = set(x.label[miss])
    seq = pd.concat([opens[opens.label.isin(names)].assign(part=0, px=lambda v: v.open), closes[closes.label.isin(names)].assign(part=1, px=lambda v: v.close)])
    seq = seq.dropna(subset=["px"]).sort_values(["label", "date", "part"])
    f = level[level.label.isin(names)].set_index(["label", "date"]).f
    pay = last_pay.set_index("label")
    for i in miss:
        lab, day = x.label[i], x.date[i]
        n = seq[(seq.label == lab) & (seq.date > day)]
        f0 = f.get((lab, day), 1.0)
        if len(n):
            r = n.iloc[0]
            x.loc[i, "exit"] = r.px * f.get((lab, r.date), f0) / f0
        elif lab in pay.index and pay["last"][lab] >= day:
            x.loc[i, "exit"] = pay.price[lab] * (1 + np.nan_to_num(pay.paid[lab])) * f.get((lab, pay["last"][lab]), f0) / f0
        x.loc[i, "exit_late"] = True
    return x
