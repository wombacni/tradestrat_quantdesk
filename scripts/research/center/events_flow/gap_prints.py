# ruff: noqa: E501
"""Part 2: the official print of the listing exchange, soundness, the four repairs, the exit where a closing auction is missing.

Raw prints as auctions_pull.py stores them: label, date, side (o, c), t (time), x (exchange), p, s, c (condition). `min` = minute of the day, New York.
"""

import gap_common as g
import numpy as np
import pandas as pd

P = g.BLD["prints"]


def official(prints: pd.DataFrame, side: str, listed: pd.DataFrame) -> pd.DataFrame:
    """One row per label and date: the official print of the listing exchange.

    listed: label, date, master (exchange in the security master, or 'unknown'). The listing exchange of the day is the one that sent the
    official opening (Q); where none or several sent it, the security master; where that does not know, the exchange of the last day before
    with one official opening. Its Q print counts, else its O print; of two of a kind the larger. A column `lex` in `listed` settles the
    exchange beforehand (the closing side takes it from the opening of the day)."""
    codes = g.CFG["false_prices"]["official_condition"] if side == "o" else P["closing_condition"]
    first = g.CFG["false_prices"]["official_condition"][0]
    x = prints.assign(ex=prints.x.map(P["exchange_of_code"]).fillna(prints.x))
    lead = x[(x.side == "o") & (x.c == first) & (x.p > 0)][["label", "date", "ex"]].drop_duplicates()
    n = lead.groupby(["label", "date"]).ex.agg(["size", "first"]).reset_index()
    d = listed.merge(n, on=["label", "date"], how="left").sort_values(["label", "date"], ignore_index=True)
    single = d["first"].where(d["size"] == 1)
    before = single.groupby(d.label).ffill()
    master = d.master.where(d.master.isin(set(P["exchange_of_code"].values())))          # the master knows today's listing: OTC or TXSE says nothing for 2017
    if "lex" not in d:
        d["lex"] = single.fillna(master).fillna(before).fillna(d["first"])
    q = x[(x.side == side) & x.c.isin(codes) & (x.p > 0)].merge(d[["label", "date", "lex"]], on=["label", "date"])
    q = q[q.ex == q.lex]
    q = q.assign(order=q.c.map({c: i for i, c in enumerate(codes)})).sort_values(["label", "date", "order", "s", "min"], ascending=[True, True, True, False, True])
    q = q.drop_duplicates(["label", "date"])[["label", "date", "p", "s", "min", "c"]]
    n = {"p": "open", "s": "o_size", "min": "o_min", "c": "o_code"} if side == "o" else {"p": "close", "s": "c_size", "min": "c_min", "c": "c_code"}
    r = d[["label", "date", "lex"]].merge(q.rename(columns=n), on=["label", "date"], how="left")
    r["lex"] = r.lex.fillna("unknown")
    return r


def sound(x: pd.DataFrame, rule: str | None = None) -> np.ndarray:
    """Is the opening print an auction? At least half of its own minute's volume, or a quarter of the largest minute from 9:30 to 9:44.
    A print whose own minute has no bar cannot be shown to be sound."""
    s, rule = g.CFG["false_prices"]["sound"], rule or P["sound_rule"]
    size = x.o_size.to_numpy(float)
    with np.errstate(invalid="ignore"):
        own = size >= s["share_of_own_minute"] * x.own_vol.to_numpy(float)
        big = size >= s["share_of_largest_minute"] * x.big_vol.to_numpy(float)
    return {"or": own | big, "and": own & big, "largest": big}[rule] & (x.own_vol > 0).to_numpy()


def firmest(x: pd.DataFrame) -> np.ndarray:
    """The official print is itself the largest of the first 15 minutes: its minute is the largest one and it holds at least half of it."""
    return (x.big_own.to_numpy(bool)) & (x.o_size >= g.CFG["false_prices"]["sound"]["share_of_own_minute"] * x.own_vol).to_numpy()


def repairs(x: pd.DataFrame, rule: str | None = None) -> dict[str, np.ndarray]:
    """The four repairs of section 4 in their order. A comparison with a missing value takes nothing out."""
    f = g.CFG["false_prices"]
    tol = f["outside_minute_range_bp"] / g.BP
    o = x.open.to_numpy(float)
    there = np.isfinite(o)
    with np.errstate(invalid="ignore"):
        outside = (o < x.lo3.to_numpy(float) * (1 - tol)) | (o > x.hi3.to_numpy(float) * (1 + tol))
        step = np.abs(x.raw_open.to_numpy(float) / x.base.to_numpy(float) - 1 - x.p_gap.to_numpy(float)) > f["overnight_step_points"] / 100
        apart = np.abs(x.close.to_numpy(float) / x.raw_close.to_numpy(float) - 1) > f["close_apart"]
        if "D-1" in P["close_apart_days"]:
            apart |= x.apart_before.to_numpy(float) > f["close_apart"]
    return {"unsound print": there & ~sound(x, rule), "outside the range of its minutes": there & outside,
            "raw step and panel step apart": there & step, "official close and daily close apart": there & apart}


def exits(x: pd.DataFrame, opens: pd.DataFrame, closes: pd.DataFrame, level: pd.DataFrame, last_pay: pd.DataFrame) -> pd.DataFrame:
    """Step 10: exit = official close of the day; else the next official auction, else the last payment of the panel. Adds exit, exit_late.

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
