# ruff: noqa: E501
"""Count for momentum-r02: scatter, turnover and which picks can be bought. No mean return of any rule is computed or printed.

Every difference series is centred within each calendar year before its spread is taken.
    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/momentum/r02_count.py
"""
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
END = "2021-12-31"
ERAS = {"1927-1999": ("1927-07", "1999-12"), "1927-2021": ("1927-07", "2021-12"), "2000-2021": ("2000-01", "2021-12"), "2007-2021": ("2007-01", "2021-12")}
LOOKS = (1, 3, 6, 9, 12)
# French industry -> one plain US fund still listed today (survivors only), chosen by name, not by return
FUND = dict(Agric="MOO", Food="XLP", Hshld="XLP", Hlth="IHF", MedEq="IHI", Drugs="IHE", Chems="XLB", BldMt="PKB", Cnstr="ITB", Steel="SLX", Mach="XLI", Aero="ITA", Guns="ITA", Gold="GDX", Mines="XME", Coal="XME", Oil="XLE",
            Util="XLU", Telcm="IYZ", Hardw="IYW", Softw="IGV", Chips="SOXX", Trans="IYT", Rtail="XRT", Meals="PEJ", Fun="PEJ", Banks="KBE", Insur="KIE", RlEst="IYR", Fin="IAI", Clths="XRT", Whlsl="XLI", ElcEq="XLI", BusSv="IGV", Paper="XLB")


def centred_sd(x):
    """Yearly spread of a monthly series with each calendar year's own mean taken out."""
    x = x.dropna()
    y = x - x.groupby(x.index.year).transform("mean")
    n = x.groupby(x.index.year).transform("size")
    return float(np.sqrt((y**2).sum() / (1 - 1 / n).sum() * 12))


def score(r, skip):
    """Mean rank over all look-backs; skip=0 keeps the last month, skip=1 leaves it out."""
    lr = np.log1p(r)
    parts = []
    for n in LOOKS:
        m = max(n, 2) if skip else n
        parts.append(lr.shift(skip).rolling(m - skip).sum().rank(axis=1, pct=True))
    s = sum(parts) / len(parts)
    return s.where(r.notna() & r.shift(11).notna())


def weights(s, k):
    top = s.rank(axis=1, ascending=False, method="first") <= k
    return top.div(top.sum(axis=1), axis=0)


def chance(effect, se):
    """One-sided 5%."""
    return 0.5 * (1 + erf((effect / se - 1.645) / sqrt(2)))


def line(name, d, inflate=1.0):
    out = []
    for era, (a, b) in ERAS.items():
        x = d.loc[a:b].dropna()
        if len(x) < 60:
            out.append(f"{era}: -")
            continue
        v, yrs = centred_sd(x) * inflate, len(x) / 12
        se = v / sqrt(yrs)
        out.append(f"{era}: sd {v:5.1%} se {se:4.2%} seen80 {2.487 * se:4.1%}")
    print(f"{name:44s}", " | ".join(out))


def main():
    f = pd.read_parquet(EXT / "french/clean/49_industry_portfolios__vw_returns_monthly.parquet").reset_index()
    ind = f.pivot_table(index="date", columns="series", values="value").loc[:END]
    ff = pd.read_parquet(EXT / "french/clean/f-f_research_data_factors__factors_monthly.parquet").reset_index()
    ff = ff.pivot_table(index="date", columns="series", values="value").loc[:END]
    mkt = ff[[c for c in ff if "Mkt" in c][0]] + ff["RF"]
    nxt = ind.shift(-1)
    even = nxt.mean(axis=1)
    fwd_m = mkt.shift(-1).reindex(ind.index)
    s_in, s_out = score(ind, 0), score(ind, 1)

    print("Industries with a score by year:", {y: int(s_in.loc[str(y)].notna().sum(axis=1).iloc[-1]) for y in (1928, 1950, 1970, 2000, 2021)})
    print("\nSpread of difference series (centred within the year) and the lead a year that 80 of 100 samples show")
    line("all industries equally - market", even - fwd_m)
    for k in (1, 3, 5, 8, 16):
        w = weights(s_in, k)
        x = (w * nxt.fillna(0)).sum(axis=1).where(w.sum(axis=1) > 0)
        z = (weights(s_out, k) * nxt.fillna(0)).sum(axis=1).where(w.sum(axis=1) > 0)
        line(f"best {k} - all equally", x - even)
        line(f"best {k} - market", x - fwd_m)
        line(f"best {k}, last month in - last month out", x - z)
        turn = w.diff().abs().sum(axis=1).loc["1928":] / 2
        print(f"   replaced a month: {turn.mean():.0%} (1928-2021), {turn.loc['2000':].mean():.0%} (2000-2021); same picks as without the last month {(w.gt(0) & weights(s_out, k).gt(0)).sum(axis=1).loc['2000':].mean() / k:.0%}")

    # correlation of the lead from one month to the next, to see whether yearly centring hides clustering (sign only of the scatter, no mean)
    w = weights(s_in, 5)
    d = ((w * nxt.fillna(0)).sum(axis=1) - even).loc["1928":]
    for n in (12, 36, 60):
        c = d - d.mean()
        ratio = c.rolling(n).sum().iloc[n::n].std() / (c.std() * sqrt(n))
        print(f"   spread of {n}-month sums over the spread if months were independent, best 5: {ratio:.2f}")

    print("\nWhich picks have a fund")
    p = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"]).reset_index()
    p["date"] = pd.to_datetime(p["date"])
    px = p[p.ticker.isin(set(FUND.values()) | {"SPY"})].astype({"ticker": str}).pivot_table(index="date", columns="ticker", values="adj_close").loc[:END]
    m = px.resample("ME").last()
    fr = m.pct_change(fill_method=None)
    alive = pd.DataFrame({i: fr[t].notna() if t in fr else False for i, t in FUND.items()}).reindex(ind.index).fillna(False)
    alive = alive.reindex(columns=ind.columns, fill_value=False).astype(bool)
    for a, b in (("2001", "2006"), ("2007", "2011"), ("2012", "2021")):
        got = {k: float((weights(s_in, k) * alive).sum(axis=1).loc[a:b].mean()) for k in (3, 5, 8)}
        print(f"  {a}-{b}: industries with a fund {alive.loc[a:b].sum(axis=1).mean():.0f} of 49; share of the best 3 / 5 / 8 with a fund:", " / ".join(f"{v:.0%}" for v in got.values()))
    nof = (weights(s_in, 5).gt(0) & ~alive).loc["2007":"2021"].sum().sort_values(ascending=False)
    print("  picks of the best 5 without a fund, 2007-2021, months:", nof.head(12).to_dict())

    print("\nHow closely the fund follows its industry, both less the market, 2007-2021, each year's mean out: slope of fund on industry, share explained, spread of the rest")
    rows = []
    for i, t in FUND.items():
        a, b = (ind[i] - mkt).loc["2007":], (fr[t] - fr["SPY"]).reindex(ind.index).loc["2007":]
        j = pd.concat([a, b], axis=1).dropna()
        j = j - j.groupby(j.index.year).transform("mean")
        s = j.cov().iloc[0, 1] / j.var().iloc[0]
        rows.append((i, t, len(j), s, j.corr().iloc[0, 1] ** 2, (j.iloc[:, 1] - s * j.iloc[:, 0]).std() * sqrt(12)))
    t = pd.DataFrame(rows, columns=["industry", "fund", "months", "slope", "explained", "rest"]).set_index("industry")
    print(t.round(2).to_string())
    wt = weights(s_in, 5).loc["2007":"2021", t.index].sum()
    print("  weighted by how often picked: slope {:.2f}, explained {:.2f}, rest {:.1%}".format(*(np.average(t[c], weights=wt) for c in ("slope", "explained", "rest"))))

    print("\nA universe of funds alone (one fund an industry), ranked on their own prices")
    u = fr[sorted(set(FUND.values()))]
    su = score(u, 0)
    print("  funds with a score at year end:", {y: int(su.loc[str(y)].notna().sum(axis=1).iloc[-1]) for y in range(2001, 2022, 2)})
    for k in (1, 3, 5):
        w = weights(su, k)
        ok = su.notna().sum(axis=1) >= 10
        x = (w * u.shift(-1).fillna(0)).sum(axis=1).where(ok)
        line(f"funds: best {k} - all funds equally", x - u.shift(-1).mean(axis=1))
        line(f"funds: best {k} - SPY", x - fr["SPY"].shift(-1))
        print(f"   replaced a month {(w.diff().abs().sum(axis=1) / 2).loc['2007':].mean():.0%}")


if __name__ == "__main__":
    main()
