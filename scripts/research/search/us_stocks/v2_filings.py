# ruff: noqa: E501
"""Second agent's own reading of the filings, written without the first agent's code.

One row per company and filing day: what a reader knew after that filing. Twelve-month sums are the last
fiscal year, or year to date + last fiscal year - year to date a year ago, each value in the latest version
filed by then. Only filings ACCEPTED before 2022 are read (locked period), whatever period they cover.
"""

import glob
import os
from bisect import bisect_left, insort
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks/v2")
WIDE = STORE / "sec_fundamentals/raw/ZipLime__company-fundamentals/data/fundamentals_wide"
LAST = pd.Timestamp("2022-01-01", tz="UTC")  # locked from here on
FLOW = [
    "revenue",
    "cost_of_revenue",
    "gross_profit",
    "research_and_development",
    "operating_income",
    "interest_expense",
    "net_income",
    "depreciation_amortization",
    "operating_cash_flow",
    "capital_expenditure",
    "dividends_paid",
    "share_repurchase",
    "stock_issued",
    "debt_issued",
    "debt_repaid",
    "share_based_compensation",
]
STOCK = [
    "total_assets",
    "total_equity",
    "total_liabilities",
    "current_assets",
    "current_liabilities",
    "cash_and_equivalents",
    "accounts_receivable",
    "inventory",
    "goodwill",
    "long_term_debt",
    "short_term_debt",
]
QUARTER = ["revenue", "operating_income", "net_income", "gross_profit"]
NEAR = 12  # days: fiscal quarters of 52/53-week years


def one(g: pd.DataFrame) -> list[dict]:
    """All states of one company. ``g`` is sorted by acceptance."""
    flow = {c: {} for c in FLOW}  # concept -> {(period, quarters): value}
    bal = {c: {} for c in STOCK}
    shares = {}
    ends: list[int] = []
    years: list[int] = []

    def near(day, among):
        i = bisect_left(among, day)
        best = [d for d in among[max(0, i - 1) : i + 1] if abs(d - day) <= NEAR]
        return min(best, key=lambda d: abs(d - day)) if best else None

    def ttm(c, p):
        d = flow[c]
        if (p, 4) in d:
            return d[p, 4]
        fy = [y for y in years if y < p and p - y < 366 - 60]
        if not fy:
            return np.nan
        y, ago = fy[-1], near(p - 365, ends)
        q = round((p - y) / 91.3)
        if ago is None or q not in (1, 2, 3):
            return np.nan
        try:
            return d[p, q] + d[y, 4] - d[ago, q]
        except KeyError:
            return np.nan

    def quarter(c, p):
        d = flow[c]
        if (p, 1) in d:
            return d[p, 1]
        for q in (4, 3, 2):  # year or year to date less the stretch before
            if (p, q) in d:
                b = near(p - 91, ends)
                if b is not None and (b, q - 1) in d:
                    return d[p, q] - d[b, q - 1]
        return np.nan

    out = []
    cols = {c: g[c].to_numpy() for c in [*FLOW, *STOCK, "shares_diluted_weighted"]}
    per, qs = g["p"].to_numpy(), g["quarters"].to_numpy()
    acc = g["accepted_at"].to_numpy()
    n = len(g)
    i = 0
    while i < n:
        j = i
        while j < n and acc[j] == acc[i]:
            p, q = int(per[j]), int(qs[j])
            k = near(p, ends)
            if k is None:
                insort(ends, p)
            else:
                p = k
            for c in FLOW:
                v = cols[c][j]
                if q >= 1 and v == v:
                    flow[c][p, q] = v
                    if q == 4 and p not in years:
                        insort(years, p)
            for c in STOCK:
                v = cols[c][j]
                if v == v:
                    bal[c][p] = v
            v = cols["shares_diluted_weighted"][j]
            if v == v and v > 0 and q >= 1 and (p not in shares or q <= shares[p][0]):
                shares[p] = (q, v)
            j += 1
        known = [p for p in ends if p in bal["total_assets"]]
        if known:
            p = known[-1]
            r = {"accepted": acc[i], "period": p}
            ago = near(p - 365, ends)
            for c in FLOW:
                r[c] = ttm(c, p)
                r[c + "_ago"] = ttm(c, ago) if ago is not None else np.nan
            for c in STOCK:
                r[c] = bal[c].get(p, np.nan)
                r[c + "_ago"] = bal[c].get(ago, np.nan) if ago is not None else np.nan
            r["shares"] = shares.get(p, (0, np.nan))[1]
            r["shares_ago"] = shares.get(ago, (0, np.nan))[1] if ago is not None else np.nan
            back = [near(p - round(91.3 * m), ends) for m in range(13)]
            for c in QUARTER:
                for m, b in enumerate(back):
                    r[f"{c}_q{m}"] = quarter(c, b) if b is not None else np.nan
            if not years or years[-1] < p - 460:
                pass
            last_fy = [y for y in years if y <= p and p - y < 380]
            r["ocf_fy"] = (
                flow["operating_cash_flow"].get((last_fy[-1], 4), np.nan) if last_fy else np.nan
            )
            out.append(r)
        i = j
    return out


def main():
    m = pd.read_parquet(
        STORE / "us_smid_universe/clean/membership.parquet",
        columns=["cik", "date"],
        filters=[("date", "<=", pd.Timestamp("2021-12-31"))],
    )
    ciks = {str(int(c)).zfill(10) for c in m["cik"].dropna().unique()}
    old = np.unique(
        np.load(OUT.parent / "panel_L.npz")["cik"]
    )  # S&P 500 members since 2005 (first agent)
    ciks |= {str(int(c)).zfill(10) for c in old[np.isfinite(old)]}
    cols = [
        "cik",
        "period_end",
        "quarters",
        "accepted_at",
        "currency",
        *FLOW,
        *STOCK,
        "shares_diluted_weighted",
    ]
    parts = []
    for y in range(2007, 2022):
        for f in glob.glob(str(WIDE / f"period_year={y}/*.parquet")):
            d = pd.read_parquet(f, columns=cols, filters=[("accepted_at", "<", LAST)])
            parts.append(d[d["cik"].isin(ciks)])
    x = pd.concat(parts, ignore_index=True)
    assert x["accepted_at"].max() < LAST
    x["p"] = (pd.to_datetime(x["period_end"]) - pd.Timestamp("1970-01-01")).dt.days
    x = x[x["quarters"] <= 4].sort_values(["cik", "accepted_at", "p", "quarters"], kind="stable")
    print(
        len(x),
        "rows,",
        x["cik"].nunique(),
        "companies; currency",
        x["currency"].value_counts().head(3).to_dict(),
    )
    rows = []
    for cik, g in x.groupby("cik", sort=False):
        for r in one(g):
            r["cik"] = int(cik)
            rows.append(r)
    f = pd.DataFrame(rows)
    f["period"] = pd.Timestamp("1970-01-01") + pd.to_timedelta(f["period"], unit="D")
    f["accepted"] = pd.to_datetime(f["accepted"], utc=True)
    f = f.sort_values(["accepted", "cik"]).reset_index(drop=True)
    f.to_parquet(OUT / "filings.parquet")
    lag = (f["accepted"].dt.tz_localize(None) - f["period"]).dt.days
    print(
        f.shape,
        "days from period end to acceptance, quantiles",
        lag.quantile([0.01, 0.1, 0.5, 0.9, 0.99]).tolist(),
    )


if __name__ == "__main__":
    main()
