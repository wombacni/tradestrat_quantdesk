# ruff: noqa: E501
"""Third count for momentum-r02: how many countries can fill eight of eleven sectors with ten companies, and the chances that follow.

Company counts only. A country's companies are spread over sectors as in the US of the same month (an assumption: files abroad are not in the store).
"""
from math import sqrt

import pandas as pd
from r02_count import END, EXT, chance

DEV = "gbr deu fra ita esp prt nld bel che aut swe nor dnk fin irl grc aus nzl jpn hkg sgp isr can".split()
EM = "kor twn ind bra zaf mex mys tha idn phl pol tur chn".split()


def main():
    g = pd.read_parquet(EXT / "jkp/clean/industry__usa_gics_monthly_vw_cap.parquet")
    g["date"] = pd.to_datetime(g["date"])
    n = g.pivot_table(index="date", columns="gics", values="n").loc["2000":END]
    share = n.div(n.sum(axis=1), axis=0)
    m = pd.read_parquet(EXT / "jkp/clean/all_countries_mkt_monthly_vw_cap.parquet").reset_index(drop=True)
    m["date"] = pd.to_datetime(m["date"])
    c = m.pivot_table(index="date", columns="location", values="n_stocks").reindex(share.index)
    full = pd.DataFrame({k: (share.mul(c[k], axis=0) >= 10).sum(axis=1) for k in DEV + EM if k in c})
    print("Sectors with ten companies, year ends\n", full[full.index.month == 12].iloc[[0, 5, 10, 15, 21]].T.to_string())
    use = {k: float((full[k] >= 8).mean() * 21) for k in full}
    good = [k for k, v in use.items() if v >= 15]
    print("countries with eight sectors in at least 15 of 21 years:", good)
    for name, group in (("developed", DEV), ("emerging", EM), ("both", DEV + EM)):
        k = sum(x in good for x in group)
        for shared in (0.15, 0.30):
            se = 1.2 * 0.082 * 1.25 * sqrt(shared + (1 - shared) / k) / sqrt(21)
            print(f"  {name:10s} {k:2d} countries, shared {shared:.0%}: se {se:.2%}, seen in 80 of 100 {2.487 * se:.1%}; chance at 3 / 1.5 / 1 / 0.5 points: " + " / ".join(f"{chance(e, se):.0%}" for e in (.03, .015, .01, .005)))


if __name__ == "__main__":
    main()
