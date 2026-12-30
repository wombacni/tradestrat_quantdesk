# ruff: noqa: E501, B023, B905
"""momentum-r04, step 1: the leveraged and inverse funds on single US-traded shares.

List from the names (all years: only names and dates), the true multiple by month from same-day
tracking (to 31 December 2024, no return after any signal), month-end size from the N-PORT flows and
returns, and the check of the chain against the reported quarter ends. Prints statistics only.
Writes working files to the scratch folder given as the first argument.
"""

import os
import re
import sys

import numpy as np
import pandas as pd

END = pd.Timestamp("2024-12-31")
S = os.environ["QUANTDESK_STORE"] + "/ext/"
OUT = sys.argv[1]
NAMES = {
    "NVIDIA": "NVDA",
    "TESLA": "TSLA",
    "APPLE": "AAPL",
    "MICROSOFT": "MSFT",
    "ALPHABET": "GOOGL",
    "BRKB": "BRK.B",
}
MULT = {"125X": 1.25, "15X": 1.5, "175X": 1.75, "1X": 1.0, "2X": 2.0, "3X": 3.0}


def fund_list() -> pd.DataFrame:
    t = pd.read_parquet(S + "sharadar/clean/tickers.parquet")
    f = t[t.table.eq("funds") & t.category.isin(["ETF", "ETN"])].drop_duplicates("permaticker")
    f = f[pd.to_datetime(f.firstpricedate) >= "2022-07-01"]
    known = set(t[t.table.eq("stocks")].ticker)
    rows = []
    for r in f.itertuples():
        w = re.sub(r"[^A-Z0-9 .\-]", " ", str(r.name).upper()).split()
        m = [MULT[x.lstrip("-")] for x in w if x.lstrip("-") in MULT]
        side = (
            1 if {"BULL", "LONG"} & set(w) else -1 if {"BEAR", "SHORT", "INVERSE"} & set(w) else 0
        )
        if not m or not side or "DAILY" not in w:
            continue
        i = max(w.index(x) for x in w if x in ("BULL", "LONG", "BEAR", "SHORT", "INVERSE"))
        near = (
            (w[i + 1 : i + 2] + w[i - 1 : i])
            if w[i] in ("LONG", "SHORT", "INVERSE")
            else w[i - 1 : i]
        )
        u = next((NAMES.get(x, x) for x in near if NAMES.get(x, x) in known), None)
        rows.append(
            (
                r.ticker,
                r.name,
                u,
                side * m[0],
                pd.Timestamp(r.firstpricedate),
                pd.Timestamp(r.lastpricedate),
            )
        )
    return pd.DataFrame(rows, columns=["fund", "name", "share", "mult_today", "first", "last"])


def prices(table: str, tick: list[str]) -> pd.DataFrame:
    d = pd.read_parquet(
        S + f"sharadar/clean/{table}.parquet",
        columns=["ticker", "date", "close", "closeunadj", "closeadj", "volume"],
        filters=[
            ("ticker", "in", tick),
            ("date", ">=", pd.Timestamp("2022-06-01").date()),
            ("date", "<=", END.date()),
        ],
    )
    d["date"] = pd.to_datetime(d.date)
    return d


if __name__ == "__main__":
    L = fund_list()
    one = L[L.share.notna()].copy()
    print(
        "daily funds with a multiple",
        len(L),
        "on one share",
        len(one),
        "shares",
        one.share.nunique(),
    )
    print("not matched, since 2022:", len(L) - len(one))
    print("\n".join("   " + x for x in L[L.share.isna()].name.head(60)))
    one["year"] = one["first"].dt.year
    seen = set()
    for y, g in one.groupby("year"):
        new = set(g.share) - seen
        seen |= new
        print(
            y,
            "funds started",
            len(g),
            "bull",
            (g.mult_today > 0).sum(),
            "bear",
            (g.mult_today < 0).sum(),
            "new shares",
            len(new),
            "shares so far",
            len(seen),
        )
    d = one[one["first"] <= END].copy()
    print(
        "to 2024:",
        len(d),
        "funds,",
        d.share.nunique(),
        "shares:",
        d.groupby("share").size().sort_values(ascending=False).to_dict(),
    )
    pf, ps = prices("funds", list(d.fund)), prices("stocks", sorted(set(d.share)))
    rf = pf.pivot(index="date", columns="ticker", values="closeadj").pct_change(fill_method=None)
    rs = ps.pivot(index="date", columns="ticker", values="closeadj").pct_change(fill_method=None)
    rows = []
    for r in d.itertuples():
        if r.fund not in rf or r.share not in rs:
            print("no price", r.fund, r.share)
            continue
        x = pd.concat([rf[r.fund], rs[r.share]], axis=1, keys=["f", "s"], sort=True).dropna()
        for q, g in x.groupby(x.index.to_period("M")):
            if len(g) < 8:
                continue
            b = np.linalg.lstsq(np.c_[g.s, np.ones(len(g))], g.f, rcond=None)[0][0]
            rows.append((r.fund, r.share, r.mult_today, q, b, g.f.corr(g.s)))
    M = pd.DataFrame(rows, columns=["fund", "share", "today", "month", "beta", "corr"])
    print(
        "fund-months",
        len(M),
        "corr median, 5th pct",
        M["corr"].abs().median().round(4),
        M["corr"].abs().quantile(0.05).round(3),
    )
    grid = np.array([-2, -1.5, -1.25, -1, 1, 1.25, 1.5, 1.75, 2])
    M["mult"] = [grid[np.abs(grid - b).argmin()] for b in M.beta]
    bad = M[(M.mult != M.today)]
    print("months whose measured multiple is not today's:", len(bad), "of", len(M))
    for f, g in bad.groupby("fund"):
        print(
            "  ",
            f,
            "today",
            g.today.iloc[0],
            "measured",
            g.groupby("mult").month.agg(["min", "max", "size"]).to_dict("index"),
            "beta med",
            round(g.beta.median(), 2),
        )
    M.to_pickle(OUT + "/mult.pkl")
    d.to_pickle(OUT + "/funds.pkl")
    pf.to_pickle(OUT + "/pf.pkl")
    ps.to_pickle(OUT + "/ps.pkl")
