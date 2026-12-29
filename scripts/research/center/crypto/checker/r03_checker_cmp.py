"""Checker: the comparison, run only after the checker's figures were written down.

Rebuilds the lead's daily gap from his saved panels and sets it beside the checker's, cell by cell;
applies the part-B method to the drawn weekday of 2023-24 to compare with his look_before.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r03_checker_a as A  # noqa: E402
import r03_checker_b as B  # noqa: E402


def day(x: pd.DataFrame, how: str = "sum") -> pd.DataFrame:
    """Labelled by the day itself (payments after its 00:00 up to the next)."""
    return getattr(x.resample("1D", closed="right", label="left"), how)()


def lead(cr3: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    keys = ["hl_funding", "bn_funding", "hl_day_ntl_vlm", "bn_quote", "hl_mid_px", "bn_close"]
    P = {k: pd.read_parquet(cr3 / f"{k}.parquet") for k in keys}
    both = P["hl_mid_px"].notna() & P["bn_close"].notna()
    hours = day(both)
    late = pd.Series(hours.index >= "2024-08-01", hours.index)
    on = (hours >= 23) | (hours >= 13).mul(late, axis=0)
    thin = np.fmin(day(P["hl_day_ntl_vlm"], "last"), day(P["bn_quote"]))
    ok = on & (thin.rolling(14, min_periods=10).median() >= 0.25e6)
    hl = day(P["hl_funding"].where(both))
    short = (hours < 24).mul(pd.Series(hours.index >= "2023-06-08", hours.index), axis=0)
    hl = hl.where(~short, hl / hours * 24)
    gap = (hl - day(P["bn_funding"])).where(on) * 36500
    return gap.loc[:"2024-12-31"], ok.loc[:"2024-12-31"]


def main() -> None:
    pd.options.display.float_format = "{:.2f}".format
    scratch = Path(sys.argv[1])
    p = pd.read_parquet(scratch / "panel_a.parquet")
    _, counts, mine = A.stats(p)
    his, ok = lead(scratch.parent)
    idx = mine.index.intersection(his.index)
    cols = mine.columns.intersection(his.columns)
    a, b = mine.loc[idx, cols], his.loc[idx, cols]
    both = a.notna() & b.notna()
    d = (a - b).abs().where(both)
    print("coin-days: mine", int(mine.notna().sum().sum()), "his", int(his.notna().sum().sum()),
          "shared", int(both.sum().sum()))
    print("correlation of daily gaps", round(a.stack().corr(b.stack()), 6),
          "| differ by > 1 point:", int((d > 1).sum().sum()), "| > 10:", int((d > 10).sum().sum()))
    worst = d.stack().sort_values(ascending=False)
    worst = worst[worst > 10]
    rows = [(str(t.date()), c, a.at[t, c], b.at[t, c]) for t, c in worst.index[:12]]
    print(pd.DataFrame(rows, columns=["day", "coin", "mine", "his"]).to_string(index=False))
    print("worst by month", worst.groupby(worst.index.get_level_values(0).to_period("M"))
          .size().to_dict())

    # the 7-day figures, crossing gap (whose) and filter (whose)
    def five(gap: pd.DataFrame, flt: pd.DataFrame) -> dict:
        g = gap.rolling(7, min_periods=7).mean().where(flt.reindex_like(gap).eq(True))
        out = {}
        for k in (5, 10):
            t = g.abs().apply(lambda r, k=k: r.nlargest(k).mean() if r.count() >= k else np.nan,
                              axis=1)
            out[k] = t.groupby(A.half(t.index)).mean().round(2).to_dict()
        mid = g.abs().stack()
        out["mid"] = mid.groupby(np.asarray(A.half(mid.index.get_level_values(0)))).median()
        out["mid"] = out["mid"].round(2).to_dict()
        return out

    for name, args in [("my gap my filter", (mine, counts)), ("his gap his filter", (his, ok)),
                       ("my gap his filter", (mine, ok)), ("his gap my filter", (his, counts))]:
        print(name, five(*args))

    print("\nceiling/2, ten coins, 14-day blocks fully counted, block start 0..13")
    for name, (gap, flt) in {"mine": (mine, counts), "his": (his, ok)}.items():
        x = gap.where(flt.reindex_like(gap).eq(True))
        roll = x.rolling(14, min_periods=14).mean().shift(-13)
        res = []
        for off in range(14):
            blk = roll.iloc[off::14].dropna(how="all")
            top = blk.abs().apply(lambda r: r.nlargest(10).sum() / 10, axis=1)
            res.append(top.groupby(A.half(top.index)).mean() / 2)
        r = pd.DataFrame(res)
        print(name, pd.DataFrame({"min": r.min(), "max": r.max(), "start14": r.iloc[1]}).T
              .round(1).to_dict())

    # the drawn weekday of 2023-24, part-B method on my panel
    q = p[(p.day.dt.day_of_week == 0) & (p.day >= "2023-06-09")].copy()
    q.loc[q.hours < 13, "gap"] = np.nan
    q["hl"] = np.where(q.hours >= 13, q["sum"] * 24 / q.hours, np.nan)
    q["gap"] = (q.hl - q.bn) * 36500
    q["count"] = q.gap.notna() & (np.minimum(q.usd, q.usd_bn) >= B.FLOOR)
    t = B.figures(q)
    q["y"] = q.day.dt.year.astype(str) + np.where(q.day.dt.month <= 6, "H1", "H2")
    print("\ndrawn Mondays 2023-24, my method\n",
          t[[c for c in t.columns if "H" in c]].to_string())
    c = q[q["count"]]
    med = c.groupby(["y", "day"]).gap.apply(lambda s: s.abs().median()).groupby("y").mean()
    print("middle coin of the day, mean over days", med.round(2).to_dict())


if __name__ == "__main__":
    main()
