# ruff: noqa: E501
"""Builds the real morning table (known by 9:27, nothing later) and counts the orders. Allowed before the freeze: no auction, no later price.

`python gap_morning.py` builds and counts; `python gap_morning.py probe` rebuilds single days from data cut at 9:27 and compares the orders."""

import sys
import time

import gap_common as g
import gap_load as gl
import gap_orders as od
import pandas as pd

PROBE = ["2017-03-15", "2018-02-06", "2018-12-24", "2019-08-05", "2020-03-09", "2020-11-09", "2021-07-19", "2021-12-31"]


def build(fresh: bool = True) -> pd.DataFrame:
    """A minute. The run itself always builds it anew, so that no table of older settings is used."""
    f = g.out() / "morning.parquet"
    if fresh:
        (g.out() / "pre.parquet").unlink(missing_ok=True)
    if fresh or not f.exists():
        gl.morning().to_parquet(f, compression="zstd", index=False)
    m = pd.read_parquet(f)
    g.before_end(m.date)
    return m


def counts(m: pd.DataFrame) -> list[str]:
    """Orders a day and what the steps take out. Nothing of the opening is used."""
    out, left = [f"member days {len(m)}, {m.date.nunique()} sessions"], pd.Series(True, m.index)
    for k, b in od.reasons(m).items():
        out.append(f"out, {k}: {int((left & b).sum())}")
        left &= ~b
    out.append(f"left {int(left.sum())}; of them results known by 9:20 {int((left & m.res_known).sum())}, Rule 201 {int((left & m.rule201).sum())}, dividend of the day {int((left & (m['div'] > 0)).sum())}, "
               f"price before 9:27 {(left & m.pre_927.notna()).sum() / left.sum():.0%}")
    t = gl.tied(sorted(m.label.unique()))
    out.append(f"stock-days that no filing and no calendar row can reach: {(left & ~m.label.isin(t)).sum() / left.sum():.2%}")
    days = pd.DatetimeIndex(sorted(m.date[~m.early].unique()))
    yrs = len(days) / 252
    for seen in ("927", "920"):
        o = od.orders(m, seen)
        for s, name in ((g.LONG, "buy"), (g.SHORT, "short sale")):
            q = o[o.side == s]
            n = q.groupby("date").size().reindex(days, fill_value=0)
            out.append(f"seen by {seen[0]}:{seen[1:]}, {name}: orders a year {len(q) / yrs:.0f}, median a day {n.median():.0f}, p90 {n.quantile(.9):.0f}, most {n.max()}, days without {int((n == 0).sum())}, "
                       f"sent (ten a side) {q.sent.sum() / yrs:.0f}, by list {q.grp.value_counts(normalize=True).sort_index().round(2).to_dict()}, by year {q.groupby(q.date.dt.year).size().to_dict()}")
    return out


def probe(m: pd.DataFrame) -> list[str]:
    out = []
    full = od.orders(m).assign(label=lambda x: x.label.astype(str))
    show = ["label", "side", "rank", "sent", "base", "atr", "turn", "far", *[f"lim{k}" for k in range(len(g.RUNGS))]]
    for d in pd.to_datetime(PROBE):
        c = gl.morning(cut=d + pd.Timedelta(hours=9, minutes=27), only=pd.DatetimeIndex([d]))
        a = od.orders(c)[show].sort_values(["side", "label"], ignore_index=True)
        b = full[full.date == d][show].sort_values(["side", "label"], ignore_index=True)
        same = len(a) == len(b)
        if same and len(a):
            pd.testing.assert_frame_equal(a, b, check_dtype=False, rtol=1e-12)
        out.append(f"{d.date()}: {len(a)} orders from data cut at 9:27, {len(b)} in the full table, equal {same}")
    return out


if __name__ == "__main__":
    t = time.time()
    m = build(len(sys.argv) < 2)
    print("\n".join(counts(m) if len(sys.argv) < 2 else probe(m)))
    print("seconds", round(time.time() - t))
