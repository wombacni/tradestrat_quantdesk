# ruff: noqa: E501
"""How much of an industry's lead passes to things one can buy: its most traded companies (2016 to 2021), and funds (2007 to 2021).

Count for momentum-r02. Every series is less the market and centred within each calendar year; no mean return is computed or printed.
Industry codes: ranges of the 49 French industries from memory, main ranges only; checked by how closely the companies follow the published industry.
    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/r02_step.py
"""
import os
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from r02_count import EXT, FUND, centred_sd, score, weights

SIC = {
    "Agric": "100-299 700-799 910-919 2048-2048", "Food": "2000-2046 2050-2063 2070-2079 2090-2092 2095-2095 2098-2099", "Soda": "2064-2068 2086-2087 2096-2097", "Beer": "2080-2085", "Smoke": "2100-2199",
    "Toys": "920-999 3650-3652 3732-3732 3930-3931 3940-3949", "Fun": "7800-7841 7900-7999", "Books": "2700-2749 2770-2799", "Hshld": "2047-2047 2391-2392 2510-2519 2590-2599 2840-2844 3160-3199 3229-3231 3260-3263 3630-3639 3750-3751 3800-3800 3860-3873 3910-3915 3960-3962 3991-3995",
    "Clths": "2300-2390 3020-3021 3100-3151 3963-3965", "Hlth": "8000-8099", "MedEq": "3693-3693 3840-3851", "Drugs": "2830-2836", "Chems": "2800-2829 2850-2899", "Rubbr": "3031-3031 3041-3041 3050-3099", "Txtls": "2200-2295 2297-2299 2393-2395 2397-2399",
    "BldMt": "800-899 2400-2439 2450-2459 2490-2499 2660-2661 2950-2952 3200-3219 3240-3259 3261-3261 3264-3264 3270-3299 3420-3442 3446-3452 3490-3499 3996-3996", "Cnstr": "1500-1799", "Steel": "3300-3399", "FabPr": "3400-3400 3443-3444 3460-3479",
    "Mach": "3510-3536 3538-3569 3580-3599", "ElcEq": "3600-3621 3623-3629 3640-3646 3648-3649 3660-3660 3690-3692 3699-3699", "Autos": "2296-2296 2396-2396 3010-3011 3537-3537 3647-3647 3694-3694 3700-3716 3790-3794 3799-3799", "Aero": "3720-3729", "Ships": "3730-3731 3740-3743",
    "Guns": "3480-3489 3760-3769 3795-3795", "Gold": "1040-1049", "Mines": "1000-1039 1050-1119 1400-1499", "Coal": "1200-1299", "Oil": "1300-1389 2900-2912 2990-2999", "Util": "4900-4942", "Telcm": "4800-4899", "PerSv": "7020-7021 7030-7033 7200-7212 7214-7217 7219-7299 7500-7699 8100-8499 8600-8699 8800-8899",
    "BusSv": "2750-2759 7218-7218 7300-7369 7374-7374 7376-7399 8700-8748 8900-8999 4220-4229", "Hardw": "3570-3579 3680-3689 3695-3695", "Softw": "7370-7373 7375-7375", "Chips": "3622-3622 3661-3679 3810-3810 3812-3812", "LabEq": "3811-3811 3820-3839",
    "Paper": "2520-2549 2600-2639 2670-2699 2760-2761 3950-3955", "Boxes": "2440-2449 2640-2659 3220-3221 3410-3412", "Trans": "4000-4219 4230-4789", "Whlsl": "5000-5199", "Rtail": "5200-5799 5900-5999", "Meals": "5800-5899 7000-7019 7040-7049 7213-7213",
    "Banks": "6000-6199", "Insur": "6300-6411", "RlEst": "6500-6611", "Fin": "6200-6299 6700-6799"}


def industry_of(sic):
    for name, ranges in SIC.items():
        for r in ranges.split():
            a, b = map(int, r.split("-"))
            if a <= sic <= b:
                return name
    return "Other"


def follow(a, b):
    """Slope and share explained of b on a, both centred within the year; spread of the rest, a year."""
    j = pd.concat([a, b], axis=1).dropna()
    j = j - j.groupby(j.index.year).transform("mean")
    s = j.cov().iloc[0, 1] / j.var().iloc[0]
    rest = j.iloc[:, 1] - s * j.iloc[:, 0]
    return s, j.corr().iloc[0, 1] ** 2, float(rest.std() * sqrt(12)), len(j)


def main():
    f = pd.read_parquet(EXT / "french/clean/49_industry_portfolios__vw_returns_monthly.parquet").reset_index()
    ind = f.pivot_table(index="date", columns="series", values="value").loc["2005":"2021"]
    ff = pd.read_parquet(EXT / "french/clean/f-f_research_data_factors__factors_monthly.parquet").reset_index()
    ff = ff.pivot_table(index="date", columns="series", values="value").loc["2005":"2021"]
    mkt = ff[[c for c in ff if "Mkt" in c][0]] + ff["RF"]
    s_in = score(ind, 0).shift(1)  # known at the end of the month before

    # companies
    p = EXT / "us_panel"
    close = pd.read_parquet(p / "close.parquet").loc[:"2021-12-31"]
    price = pd.read_parquet(p / "price.parquet").loc[:"2021-12-31"]
    vol = pd.read_parquet(p / "volume.parquet").loc[:"2021-12-31"]
    dv = (price * vol).rolling(126, min_periods=60).median().resample("ME").last()
    m = close.resample("ME").last()
    ret = m.pct_change(fill_method=None)
    ret = ret.where(ret.abs() < 5)
    t = pd.read_parquet(EXT / "sec_fundamentals/raw/ZipLime__industry-classification/data/by_ticker/part-00000.parquet")
    t = t[t.sic.notna() & t.ticker.isin(close.columns) & (pd.to_datetime(t.valid_to) >= "2016-01-01")]
    t = t.sort_values("valid_to").drop_duplicates("ticker", keep="last")
    code = {k: industry_of(int(v)) for k, v in zip(t.ticker, t.sic, strict=True)}
    names = [c for c in close.columns if c in code]
    dv, ret = dv[names], ret[names]
    who = pd.Series(code)[names]
    print("companies with a code and a price:", len(names), "| industries:", who.nunique())
    held = {}
    for n in (3, 5):
        base = {}
        for i in ind.columns:
            cols = who.index[who == i]
            if len(cols):
                w = weights(dv[cols].shift(1), n)
                base[i] = (w * ret[cols].fillna(0)).sum(axis=1).where(w.sum(axis=1) > 0)
        held[n] = pd.DataFrame(base).reindex(columns=ind.columns).loc["2016-07":"2021"]
    rows = {i: (*follow(ind[i] - mkt, held[3][i] - mkt)[:3], *follow(ind[i] - mkt, held[5][i] - mkt)[:3], int((who == i).sum())) for i in ind.columns}
    print("\nIndustry by industry, July 2016 to 2021: the 3 and the 5 most traded companies, equal parts, against the published industry (slope, explained, rest)")
    print(pd.DataFrame(rows, index=["slope3", "expl3", "rest3", "slope5", "expl5", "rest5", "names"]).T.round(2).to_string())

    print("\nThe whole book: best k published industries by strength, last month in, against the same picks bought")
    month = pd.PeriodIndex(ind.index, freq="M")
    for k in (3, 5, 8):
        w = weights(s_in, k)
        paper = (w * ind.fillna(0)).sum(axis=1).where(w.sum(axis=1) > 0) - mkt
        for n in (3, 5):
            h = held[n].reindex(ind.index)
            got = (w * h.fillna(0)).sum(axis=1) + (w * h.isna()).sum(axis=1) * mkt - mkt
            print(f"  best {k}, {n} companies each ({k * n} names): slope {{:.2f}}, explained {{:.2f}}, rest {{:.1%}}, months {{}}".format(*follow(paper.loc["2016-07":], got.loc["2016-07":])), f"| spread against the market {centred_sd(got.loc['2016-07':]):.1%}")
    d = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"]).reset_index()
    d["ticker"] = d["ticker"].astype(str)
    fr = d[d.ticker.isin(set(FUND.values()) | {"SPY"})].pivot_table(index="date", columns="ticker", values="adj_close").resample("ME").last().pct_change(fill_method=None)
    fr.index = pd.PeriodIndex(fr.index, freq="M")
    fr = fr.reindex(month).set_axis(ind.index)
    fund = pd.DataFrame({i: fr[t_] for i, t_ in FUND.items()}).reindex(columns=ind.columns)
    for k in (3, 5, 8):
        w = weights(s_in, k)
        paper = (w * ind.fillna(0)).sum(axis=1) - mkt
        a = (w * fund.fillna(0)).sum(axis=1) + (w * fund.isna()).sum(axis=1) * fr["SPY"] - fr["SPY"]
        w2 = weights(s_in.where(fund.notna()), k)  # the best k among those that have a fund
        b = (w2 * fund.fillna(0)).sum(axis=1) - fr["SPY"]
        print(f"  best {k} by funds, 2007-2021, index where none: slope {{:.2f}}, explained {{:.2f}}, rest {{:.1%}}, months {{}}".format(*follow(paper.loc["2007":], a.loc["2007":])),
              "| best with a fund: slope {:.2f}, explained {:.2f}, rest {:.1%}, months {}".format(*follow(paper.loc["2007":], b.loc["2007":])))


if __name__ == "__main__":
    np.seterr(all="ignore")
    assert Path(os.environ["QUANTDESK_STORE"]).exists()
    main()
