# ruff: noqa: E501
"""Noise of baskets drawn at random, for the power lines of the momentum-r01 idea cards.

Ranks nothing on past returns and prints no return of any rule: only volatilities and counts.
    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/power_r01.py
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
DEV = "usa can gbr deu fra ita esp prt nld bel che aut swe nor dnk fin irl grc aus nzl jpn hkg sgp isr".split()
Z_POWER = 1.645 + 0.842  # one-sided 5%, power 80%


def tracking_error(panel, k, per, share, rng, draws=150):
    """Median yearly volatility of k random names against all names (share=None) or against a random `share` holding them."""
    out = []
    for _ in range(draws):
        parts = []
        for s in range(0, len(panel), per):  # a new basket every year
            block = panel.iloc[s:s + per]
            ok = block.columns[block.notna().all()]
            if len(ok) < 8:
                continue
            pick = rng.permutation(ok)
            m = max(k + 1, round(len(ok) * share)) if share else len(ok)
            parts.append(block[pick[:k]].mean(axis=1) - block[pick[:m]].mean(axis=1))
        out.append(pd.concat(parts).std())
    return float(np.median(out) * np.sqrt(12 if per > 1 else 1))


def panels():
    d = pd.read_parquet(EXT / "jkp/clean/all_countries_mkt_monthly_vw_cap.parquet").reset_index(drop=True)
    d["date"] = pd.to_datetime(d["date"])
    jkp = d[d.n_stocks >= 30].pivot_table(index="date", columns="location", values="ret")[DEV].loc["1987":"2021"]
    j = pd.read_parquet(EXT / "long_history/clean/jst_annual.parquet").reset_index(drop=True).sort_values(["iso", "year"])
    j["usd"] = (1 + j.eq_tr) / (j.xrusd / j.groupby("iso").xrusd.shift(1)) - 1
    j.loc[j.eq_tr_interp == 1, "usd"] = np.nan  # exchange closed, value interpolated
    jst = j.pivot_table(index="year", columns="iso", values="usd").clip(upper=1.5)
    f = pd.read_parquet(EXT / "french/clean/49_industry_portfolios__vw_returns_monthly.parquet").reset_index()
    us = f.pivot_table(index="date", columns="series", values="value").loc["1927":"2014"]
    return {"countries yearly 1872-1986": (jst.loc[1872:1986], 1), "countries yearly 1872-2020": (jst.loc[1872:2020], 1),
            "developed countries 1987-2021": (jkp, 12), "US industries 1927-2014": (us, 12)}


def main():
    rng = np.random.default_rng(1)
    se = {}
    for name, (p, per) in panels().items():
        years = len(p) / (12 if per > 1 else 1)
        for k, share in ((3, 1 / 3), (3, None), (5, None)):
            te = tracking_error(p, k, per, share, rng)
            s = te / np.sqrt(years)
            if share:
                se[name] = s
            print(f"{name:32s} {k} against {'a third' if share else 'all':8s} noise {te:.3f} a year, {years:.0f} years, "
                  f"smallest effect {Z_POWER * s:.4f}, with noise x1.4 {1.4 * Z_POWER * s:.4f}")
    use = ["countries yearly 1872-1986", "developed countries 1987-2021", "US industries 1927-2014"]
    for names in (use[:2], use):
        pooled = sum(1 / se[n] ** 2 for n in names) ** -0.5
        print("pooled, 3 against a third,", len(names), "panels:", *(f"noise x{z}: {Z_POWER * z * pooled:.4f}" for z in (1.0, 1.2, 1.4)))
    m = pd.read_parquet(EXT / "french/clean/10_portfolios_prior_12_2__vw_returns_monthly.parquet").reset_index()
    m = m.pivot_table(index="date", columns="series", values="value")["Hi PRIOR"]
    ff = pd.read_parquet(EXT / "french/clean/f-f_research_data_factors__factors_monthly.parquet").reset_index()
    ff = ff.pivot_table(index="date", columns="series", values="value")
    market = ff[[c for c in ff if "Mkt" in c][0]] + ff["RF"]
    for a, b in (("1927", "2012"), ("2013", "2021")):
        x = (m - market).loc[a:b].dropna()
        print(f"winner tenth less market {a}-{b}: noise {x.std():.4f} a month, smallest slope for one s.d. of a signal {Z_POWER * x.std() / np.sqrt(len(x)):.4f} a month")


if __name__ == "__main__":
    main()
