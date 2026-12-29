# ruff: noqa: E501
"""Second count for momentum-r02: the other raw ideas and the chances of the cards. Scatter only, each year's mean taken out.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/r02_count2.py
"""
from math import sqrt

import numpy as np
import pandas as pd
from r02_count import END, EXT, centred_sd, chance, line, score, weights

CLUSTER = 1.25  # measured in r02_count: sums over 3 to 5 years spread 1.3 times as wide as independent months, over one year 1.17


def fr(name):
    d = pd.read_parquet(EXT / f"french/clean/{name}.parquet").reset_index()
    return d.pivot_table(index="date", columns="series", values="value").loc[:END]


def main():
    ff = fr("f-f_research_data_factors__factors_monthly")
    mkt = ff[[c for c in ff if "Mkt" in c][0]] + ff["RF"]

    print("US eleven sectors (JKP), one country of the kind the files abroad have")
    g = pd.read_parquet(EXT / "jkp/clean/industry__usa_gics_monthly_vw_cap.parquet")
    g["date"] = pd.to_datetime(g["date"])
    g = g.pivot_table(index="date", columns="gics", values="ret").loc[:END]
    s, nx = score(g, 0), g.shift(-1)
    sd = {}
    for k in (1, 2, 3):
        x = (weights(s, k) * nx.fillna(0)).sum(axis=1).where(s.notna().sum(axis=1) >= 8) - nx.mean(axis=1)
        line(f"sectors: best {k} - all equally", x)
        sd[k] = centred_sd(x)
    years = 21.5
    print("\nAbroad, averaged over countries (own sector noise as in the US, times 1.2 for smaller markets), July 2000 to 2021")
    for n in (15, 23):
        for shared in (0.15, 0.3, 0.45):
            v = 1.2 * sd[3] * sqrt(shared + (1 - shared) / n) * CLUSTER
            se = v / sqrt(years)
            print(f"  {n} countries, shared part {shared:.0%}: sd {v:.1%}, se {se:.2%}, seen in 80 of 100 {2.487 * se:.1%}; chance at 3 / 1.5 / 1 points: {chance(.03, se):.0%} / {chance(.015, se):.0%} / {chance(.01, se):.0%}")

    print("\nWinners among mid-sized companies (fourth size fifth), published")
    p = fr("25_portfolios_me_prior_12_2__vw_returns_monthly")
    c4 = [c for c in p if c.startswith("ME4")]
    hi = [c for c in c4 if "PRIOR5" in c or "Hi" in c][0]
    line(f"{hi} - market", p[hi] - mkt)
    line(f"{hi} - all of its size", p[hi] - p[c4].mean(axis=1))
    line("BIG HiPRIOR - market", p["BIG HiPRIOR"] - mkt)

    print("\nWinners stood aside in January (95 cases)")
    d = fr("10_portfolios_prior_12_2__vw_returns_monthly")["Hi PRIOR"] - mkt
    j = d[d.index.month == 1].dropna()
    for a in ("1927", "1984", "2000"):
        q = j.loc[a:]
        dec = q.groupby(q.index.year // 10).transform("mean")
        v = (q - dec).std()
        print(f"  from {a}: {len(q)} Januaries, spread of one {v:.1%}, seen in 80 of 100 {2.487 * v / sqrt(len(q)):.2%} a year")

    print("\nA state that tells good from bad times for strong industries (best 5 - all equally): slope for one step of the state, seen in 80 of 100")
    ind = fr("49_industry_portfolios__vw_returns_monthly")
    s5 = weights(score(ind, 0), 5)
    x = (s5 * ind.shift(-1).fillna(0)).sum(axis=1) - ind.shift(-1).mean(axis=1)
    for a in ("1927-07", "2000-01"):
        y = x.loc[a:].dropna()
        print(f"  from {a}: {2.487 * centred_sd(y) / sqrt(12) / sqrt(len(y)) * 12:.1%} a year")

    print("\nThirty industries, best 6, ranked on the last month alone (horizon and breadth of the published learned rule; its scatter, not its result)")
    t = fr("30_industry_portfolios__vw_returns_monthly")
    w = weights(t.rank(axis=1), 6)
    nx = t.shift(-1)
    line("best 6 of 30 by last month - all equally", (w * nx).sum(axis=1) - nx.mean(axis=1))
    print(f"   replaced a month {(w.diff().abs().sum(axis=1) / 2).loc['1928':].mean():.0%}")

    print("\nChances of the cards (one-sided 5%, spread times 1.25)")
    for name, v, yrs, sizes in (
        ("US 49 baskets, best 5 - all equally, 1927-2021", .106, 94.5, (.04, .02)),
        ("the same, best 5 - market", .108, 94.5, (.05, .025)),
        ("the same, last month in - out", .084, 94.5, (.02, .01)),
        ("the same, best 5 - all equally, 2000-2021", .122, 22, (.04, .02)),
        ("bought: 5 x 3 companies - market, 2016-2021", .100, 5.5, (.04, .02)),
        ("bought: the same with 2022-2026", .100, 10.4, (.04, .02)),
        ("bought: funds, best 5 - SPY, 2001-2021", .092, 20, (.025, .0125)),
        ("bought: funds, best 5 - SPY, 2001-2026", .092, 25, (.025, .0125))):
        se = v * CLUSTER / sqrt(yrs)
        print(f"  {name:50s} se {se:.2%}  " + "  ".join(f"{e:.2%}: {chance(e, se):.0%}" for e in sizes))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
