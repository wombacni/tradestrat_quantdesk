# ruff: noqa: E501
"""events_flow-r13: how many large days, on how many dates, how often each trace, how the traces hang together. No move after a day is read.

    python r13_counts.py <folder of r13_days.py table>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r13_days import GROUP, LEFT_OUT, TRACES, learning, moves  # noqa: E402


def dates(t: pd.DataFrame) -> int:
    return t.day.nunique()


def main() -> None:
    t = pd.read_parquet(Path(sys.argv[1]) / "large_days.parquet")
    market = learning()
    usable = {n: int(moves(market[n]).dropna(subset=["usual", "move"]).index.nunique()) for n in GROUP}
    print("LEARNING HALF. Large = more than twice the market's own usual day of the last 60; evening 15:40 New York\n")
    print("days that can be judged, large days, share:", {n: (usable[n], int((t.name == n).sum()), round((t.name == n).sum() / usable[n], 2)) for n in GROUP})
    y = t.assign(year=t.day.dt.year)
    a = y.pivot_table(index="year", columns="group", values="day", aggfunc=["size", "nunique"]).fillna(0).astype(int)
    a.columns = [f"{g}, {'cases' if k == 'size' else 'dates'}" for k, g in a.columns]
    a["dates in all"] = y.groupby("year").day.nunique()
    print("\n" + a.to_string())
    print("\nmarkets that are large on the same date (share of dates):", (t.groupby("day").size().clip(upper=4).value_counts(normalize=True).sort_index().round(2)).to_dict())
    print("size of a large day in bp, 25, 50, 75, 95 of 100:", {g: (1e4 * x.move.abs().quantile([.25, .5, .75, .95])).round(0).astype(int).tolist() for g, x in t.groupby("group")})
    print("rises among them:", t.groupby("group").sign.apply(lambda s: round((s > 0).mean(), 2)).to_dict())
    n = t.sort_values(["name", "day"]).groupby("name").day.diff().dt.days
    print("large days with another of the same market in the three days before:", round((n <= 3).mean(), 2))

    print("\nHOW OFTEN each trace says COMES BACK, nothing, GOES ON (in 100)")
    for g, x in [("all", t), *t.groupby("group")]:
        print(f"  {g:11s}", "; ".join(f"{k} {100 * (x[k] > 0).mean():.0f}, {100 * (x[k] == 0).mean():.0f}, {100 * (x[k] < 0).mean():.0f}" for k in TRACES))
    print("dates on which a trace says comes back / goes on:", {k: (dates(t[t[k] > 0]), dates(t[t[k] < 0])) for k in TRACES})
    print("raw values, 10, 50, 90 of 100:", {k: t[k].quantile([.1, .5, .9]).round(2).tolist() for k in ("best", "told", "late_share", "near", "past")})
    print("release days among large days:", round((t.told != 0).mean(), 2))

    print("\nHOW THEY HANG TOGETHER (link of the two words, cases)")
    print(t[TRACES + LEFT_OUT].corr().round(2).to_string())
    print("with size, rise, usual day:", t[TRACES].corrwith(t["size"]).round(2).to_dict(), t[TRACES].corrwith(t.sign).round(2).to_dict())
    c = t.groupby("day")[TRACES].mean()
    print("link between two markets on the same date:", {k: round(np.corrcoef(*pairs(t, k))[0, 1], 2) for k in TRACES})
    print("share of a trace's swing that lies between years:", {k: round(c.groupby(c.index.year)[k].mean().var() / c[k].var(), 2) for k in TRACES})

    s = t[TRACES].sum(axis=1)
    print("\nSUM of the six, cases in 100:", (100 * s.value_counts(normalize=True).sort_index()).round(0).astype(int).to_dict())
    for cut in (1, 2, 3):
        print(f"  +{cut} and more: {(s >= cut).sum()} cases on {dates(t[s >= cut])} dates; -{cut} and less: {(s <= -cut).sum()} on {dates(t[s <= -cut])}")
    print("  by group, mean sum:", s.groupby(t.group).mean().round(2).to_dict())

    print("\nFAULTS")
    b = t[t.group == "oil"]
    print("  oil, half or more of the day made over a hole in trading:", round(hole(b, market).mean(), 2), "; indices:", round(hole(t[t.group == "indices"], market).mean(), 2), "; currencies:", round(hole(t[t.group == "currencies"], market).mean(), 2))
    print("  days longer than three calendar days:", int(((t.day.dt.day_of_week != 0) & (t.best.isna())).sum()))


def pairs(t: pd.DataFrame, k: str) -> tuple[list, list]:
    a, b = [], []
    for _, x in t.groupby("day"):
        v = x[k].to_numpy()
        for i in range(len(v)):
            for j in range(len(v)):
                if i != j:
                    a.append(v[i])
                    b.append(v[j])
    return a, b


def hole(t: pd.DataFrame, market: dict) -> pd.Series:
    """Is half or more of the day's move a single step over a stretch without trading (half an hour or longer)?"""
    from r13_days import EVENING, NY, utc
    out = []
    for r in t.itertuples():
        b = utc(pd.DatetimeIndex([r.day]), EVENING, NY)[0]
        c = market[r.name][b - pd.Timedelta("4D"): b].dropna()
        c = c[-400:]
        gap = c.index.to_series().diff() > pd.Timedelta("30min")
        out.append(float((c.diff()[gap] * r.sign).iloc[-1]) / abs(r.move) >= .5 if gap.any() and gap[gap].index[-1] > b - pd.Timedelta("1D") else False)
    return pd.Series(out)


if __name__ == "__main__":
    main()
