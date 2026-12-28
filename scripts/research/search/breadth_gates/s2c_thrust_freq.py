# ruff: noqa: E501
"""One more check on BG06 v1, fixed before looking: the 30 and 49 industry translations fired far more often than the members'
rule. Here the two thresholds are moved apart symmetrically around 0.5075 (the midpoint of 0.40 and 0.615) until the industry
rule starts as many clusters a year in 2001-2021 as the members' (22 in 20.9 years). Set from counts alone."""

import bg
import numpy as np
from s2b_thrust_checks import clusters, run

pl = bg.pl


def main():
    mk = pl.market().mkt
    for k in (49, 30):
        ind = pl.french(f"{k}_industry_portfolios_daily__vw_returns_daily")
        up, dn = (ind > 0).sum(axis=1), (ind < 0).sum(axis=1)
        z = (up / (up + dn)).ewm(span=10, adjust=False).mean()
        for w in np.arange(1.0, 3.01, 0.05):
            lo, hi = 0.5075 - 0.1075 * w, 0.5075 + 0.1075 * w
            t = (z > hi) & (z.shift(1) <= hi) & (z.rolling(10).min() < lo)
            s = t.loc["2001-02-01":"2021"]
            if len(clusters(s, s.index)) <= 22:
                break
        print(k, "width", round(float(w), 2), "from", round(float(lo), 3), "to", round(float(hi), 3))
        for a, b in (("1927-07-01", "2000-12-31"), ("1927-07-01", "1962-12-31"), ("1963-01-01", "2000-12-31"), ("2001-02-01", "2021-12-31")):
            run(f"{k} industries, same frequency ({lo:.2f} to {hi:.2f})", mk, t, a, b, bps=5)
    import s2_gates as g2
    from breadth import daily_members, panel_members

    days = bg.etf(tick=["SPY"]).loc["2017-03-01":"2021"].index
    a = g2.thrusts(daily_members("sp500"))["BG06 v1 Zweig"].reindex(days).fillna(False).astype(bool)
    b = g2.thrusts(panel_members("sp500"))["BG06 v1 Zweig"].reindex(days).fillna(False).astype(bool)
    o = dict(survivors=[str(d.date()) for d in a[a].index], all_members=[str(d.date()) for d in b[b].index])
    bg.log("BG06", "check: thrust days, survivors against all members", "2017-03..2021", o, "check")
    print(o)


if __name__ == "__main__":
    main()
