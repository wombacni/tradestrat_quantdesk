"""models-r11, walls I and J. Counts only, nothing after 2021.

I  two funds on one index: minutes in which the whole bar of the smaller fund lies more than `gap` bp away from the larger one's bar. Usual ratio = middle ratio of the last 60 common minutes.
J  49 US industries (published portfolios, 1926 to 2021): separate falls of 60% and more from the last peak, and how many different waves they belong to.
"""
# ruff: noqa: E501 (long report strings)
import os
from pathlib import Path

import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"


def bars(t: str) -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(f, columns=["ts", "high", "low", "close", "volume"]) for f in sorted((S / "alpaca_minutes/bars" / t).glob("*.parquet")) if int(f.stem) <= 2021])
    d = d.set_index("ts")
    m = d.index.hour * 60 + d.index.minute
    return d[(m >= 575) & (m < 955)]                     # 9:35 to 15:55


if __name__ == "__main__":
    print("I  pair | days | common minutes a day | minutes a year with a gap above 5, 10, 20 bp | days a year with one above 10 bp | dollars in the smaller fund's bar, middle, above 10 bp")
    for a, b in (("VTWO", "IWM"), ("IAU", "GLD"), ("GLDM", "GLD"), ("IVV", "SPY"), ("VOO", "SPY"), ("QQQM", "QQQ")):
        x = bars(a).join(bars(b), suffixes=("", "_b"), how="inner")
        ratio = (x.close / x.close_b).rolling(60, min_periods=30).median().groupby(x.index.date).shift(1)    # the first half hour has no usual ratio
        up = (x.low / (x.high_b * ratio) - 1) * 1e4       # all of the bar above
        dn = (1 - x.high / (x.low_b * ratio)) * 1e4       # all of the bar below
        g = pd.concat([up, dn], axis=1).max(axis=1).dropna()
        days = pd.Series(g.index.date).nunique()
        y = days / 252
        big = g[g > 10]
        print(f"{a}/{b} | {days} | {len(x) / days:.0f} | {(g > 5).sum() / y:.0f}, {(g > 10).sum() / y:.0f}, {(g > 20).sum() / y:.0f} | {pd.Series(big.index.date).nunique() / y:.0f} | {(x.volume * x.close).reindex(big.index).median():.0f}")
    f = pd.read_parquet(S / "french/clean/49_industry_portfolios__vw_returns_monthly.parquet")
    r = f[f.index <= "2021-12-31"].pivot_table(index=f[f.index <= "2021-12-31"].index, columns="series", values="value")
    r = r.where(r > -99)
    r = r / 100 if r.stack().abs().median() > 0.5 else r
    w = (1 + r).cumprod()
    fall = w / w.cummax() - 1
    first = []
    for c in fall:
        s = fall[c].dropna()
        inside = False
        for d, v in s.items():
            if not inside and v <= -0.6:
                first.append((d, c))
                inside = True
            elif inside and v >= 0:
                inside = False
    e = pd.Series([c for _, c in first], index=pd.to_datetime([str(d)[:10] for d, _ in first])).sort_index()
    print("J  falls of 60% and more:", len(e), "| by decade:", e.groupby(e.index.year // 10 * 10).size().to_dict(), "| years in which they began:", sorted(set(e.index.year)))
