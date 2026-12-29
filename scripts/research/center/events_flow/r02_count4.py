# ruff: noqa: E501
"""Fourth count for events_flow-r02: the 5-dollar line without March 2020, spreads there, and the yearly swing of small accounts. No mean return is printed."""
import numpy as np
import pandas as pd
from r02_count import Windows, chance, error
from r02_count2 import spread_ar

from quantdesk import us_panel


def main():
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2017-01-04", end="2021-12-31", fields=["high", "low"])
    r = p.close.pct_change(fill_method=None).clip(-0.5, 1.0).where(p.member)
    w = Windows(p, (1 + r.mean(axis=1).fillna(0)).cumprod())
    px, cal = p.price, p.close.index
    dv = p.dollar_volume.rolling(20, min_periods=10).median()
    for lim in (5, 6, 7.5, 9):
        on = (px.shift(1).rolling(120, min_periods=120).min() >= lim) & (px < lim) & (dv >= 3e6) & p.member
        ij = np.argwhere(on.to_numpy())
        if lim == 5:
            s = spread_ar(p.more["high"], p.more["low"], p.close).to_numpy()
            q = pd.Series([s[max(i - 1, 0), j] for i, j in ij])
            v = pd.Series([dv.iat[i, j] / 1e6 for i, j in ij])
            m = pd.Series([cal[i] for i, _ in ij]).dt.strftime("%Y-%m").value_counts()
            print("line 5: cases", len(ij), "companies", len({j for _, j in ij}), "months", len(m), "five fullest months", m.head(5).to_dict())
            print("  spread a round trip, median and mean", round(q.median(), 4), round(q.mean(), 4), "| dollars a day, median, million", round(v.median(), 1))
            continue
        for tag, keep in (("all", lambda d: True), ("without February to April 2020", lambda d: not (d.year == 2020 and 2 <= d.month <= 4))):
            rows = [(px.columns[j], i) for i, j in ij if keep(cal[i])]
            for h in (20, 60):
                e = w.run(rows, 1, 1 + h)
                se, sd, n, c = error(e, "month")
                up = (e.x < -0.3).mean()
                print(f"  stand-in line {lim}, {tag}, {h} sessions: cases {n}, months {c}, scatter {sd:.0%}, error {se:.2%}, chance at 3%: {chance(.03, se):.0f}, at 1.5%: {chance(.015, se):.0f}; fell 30% or more against the index: {up:.0%}")


if __name__ == "__main__":
    main()
