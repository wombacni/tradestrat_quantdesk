# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (b), continued: at WHICH of the known days does a given new paper get its index
buyers, how large is their purchase, and can one tell beforehand which papers they take? Shares traded and holdings only.

    python r12_dates.py <scratch folder>      (after r12_lines.py and r12_funds.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25 & t.new].copy()
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "volume", "close"])
    s = pd.DatetimeIndex(np.sort(d.date.unique()))
    d = d[d.ticker.isin(t.ticker)].sort_values(["ticker", "date"])
    pos = pd.Series(range(len(s)), index=s)
    vol = d.pivot(index="date", columns="ticker", values="volume").reindex(s)

    def burst(k: str, day: pd.Timestamp) -> float:
        """shares of the day over the middle of sessions 2 to 6 before and after (only sessions since the first price)"""
        i = pos[day]
        v = vol[k].to_numpy()
        w = np.r_[v[max(i - 6, 0):max(i - 1, 0)], v[i + 2:i + 7]]
        w = w[~np.isnan(w)]
        return v[i] / np.median(w) if len(w) >= 5 and np.median(w) > 0 else np.nan

    last = pd.Series(s, index=s).groupby([s.year, s.month]).max().tolist()
    third = [x for x in s if x.weekday() == 4 and 15 <= x.day <= 21 and x.month in (1, 4, 7, 10)]
    # S&P reference day: five sessions before the first Friday of the month (sheet of the scout)
    ref = {}
    for x in third:
        ff = pd.Timestamp(x.year, x.month, 1)
        ff += pd.Timedelta(days=(4 - ff.weekday()) % 7)
        ref[x] = s[s.searchsorted(ff) - 5]

    rows = []
    for _, r in t.iterrows():
        k, f = r.ticker, r["first"]
        if pd.Timestamp("2019-11-01") <= f and f <= pd.Timestamp("2021-12-20"):
            for j, x in enumerate([x for x in last if x >= f][:5]):
                if not (pd.notna(r.end) and r.end < x) and pos[x] + 3 < len(s):
                    rows.append(("ICE", k, r.kind, j, pos[x] - pos[f], burst(k, x), np.nan))
        if pd.Timestamp("2019-02-01") <= f <= pd.Timestamp("2019-09-20"):
            for j, x in enumerate([x for x in last if x >= f][:3]):
                if not (pd.notna(r.end) and r.end < x):
                    rows.append(("moving", k, r.kind, j, pos[x] - pos[f], burst(k, x), np.nan))
        if f <= pd.Timestamp("2019-01-18"):
            for j, x in enumerate([x for x in third if x >= f and x <= pd.Timestamp("2019-01-20")][:4]):
                if not (pd.notna(r.end) and r.end < x):
                    rows.append(("S&P", k, r.kind, j, pos[x] - pos[f], burst(k, x), pos[ref[x]] - pos[f]))
    b = pd.DataFrame(rows, columns=["era", "ticker", "kind", "j", "age", "x", "before_ref"])
    b["hit"] = np.where(b.x.notna(), b.x > 3, np.nan)
    ice = b[b.era == "ICE"]
    print("ICE years. Month ends after the first price: middle burst, % of papers above three times, cases")
    print(ice.groupby("j").agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    j0 = ice[ice.j == 0]
    print("first month end, by sessions since the first price\n" + j0.groupby(pd.cut(j0.age, [-1, 1, 3, 6, 10, 15, 23])).agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    j1 = ice[ice.j == 1].merge(j0[["ticker", "age"]].rename(columns={"age": "age0"}), on="ticker")
    print("second month end, by sessions between the first price and the FIRST month end\n" + j1.groupby(pd.cut(j1.age0, [-1, 1, 3, 6, 10, 15, 23])).agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    mv = b[b.era == "moving"]
    print("\nmoving months (listed February to September 2019). Month ends after the first price\n" + mv.groupby("j").agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    sp = b[b.era == "S&P"]
    print("\nS&P years. Third Fridays after the first price\n" + sp.groupby("j").agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    z = sp[sp.j == 0]
    print("first third Friday, by sessions between first price and the reference day (negative: listed after it)\n" + z.groupby(pd.cut(z.before_ref, [-30, -11, -6, -1, 4, 9, 19, 29, 60])).agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())
    z1 = sp[sp.j == 1].merge(z[["ticker", "before_ref"]].rename(columns={"before_ref": "b0"}), on="ticker")
    print("second third Friday, same columns\n" + z1.groupby(pd.cut(z1.b0, [-30, -11, -6, -1, 4, 9, 19, 29, 60])).agg(burst=("x", "median"), above3=("hit", "mean"), n=("x", "count")).round(2).to_string())

    # size of the purchase, and who is taken: PFF's first holding of a paper
    h = pd.read_parquet(out / "fund_holdings.parquet")
    h = h[h.fund == "PFF"]
    key = t.assign(cusip=t.cusips.str.split()).explode("cusip")[["ticker", "cusip", "first", "kind", "end"]]
    p = h.merge(key, on="cusip").sort_values("report_date")
    one = p[(p["first"] >= "2019-11-01")].groupby("ticker").first()
    usual = d.assign(k=d.groupby("ticker").cumcount())
    usual = usual[usual.k.between(20, 62)].groupby("ticker").volume.median()
    days = one.balance / usual.reindex(one.index)
    print("\nPFF's first seen holding of papers listed from November 2019: papers", len(one), "| million dollars, quarters", (one.value_usd / 1e6).quantile([.25, .5, .75]).round(1).tolist(), "| in usual days of trade", days.quantile([.25, .5, .75]).round(1).tolist())
    c = d.assign(k=d.groupby("ticker").cumcount(), usd=d.close * d.volume)
    five = c[c.k < 5].groupby("ticker").usd.sum()
    el = t[(t["first"] >= "2019-11-01") & (t["first"] <= "2021-10-31")].set_index("ticker")
    el["got"] = el.index.isin(one.index)
    el["five"] = five.reindex(el.index)
    el = el[el.five.notna()]
    print("papers listed November 2019 to October 2021:", len(el), "| taken by PFF:", f"{el.got.mean():.0%}")
    qq = pd.qcut(el.five, 5)
    print("taken, by dollars traded in the first five sessions (fifths, million):\n" + el.groupby(qq, observed=True).got.agg(["mean", "size"]).round(2).rename(index=lambda i: f"{i.left / 1e6:.0f} to {i.right / 1e6:.0f}").to_string())
    a, c0 = el.five[el.got], el.five[~el.got]
    auc = (a.rank().sum() * 0 + sum((a > v).mean() + .5 * (a == v).mean() for v in c0) / len(c0))
    print("chance that a taken paper traded more than one not taken:", round(float(auc), 2))
    b.to_parquet(out / "bursts.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
