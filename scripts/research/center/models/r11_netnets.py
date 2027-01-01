"""models-r11, wall F: companies cheaper than their cash and stock less all debts. Counts only.

On the last session of each quarter, 2011 to September 2021: a US common share (one line a company, no blank cheque, no REIT, no financial company),
price from 1 dollar, middle dollars a day of 63 sessions from 50,000. Accounts: the newest balance sheet accepted at least two days before, at most 200 days
old by its end. NCAV = current assets - all liabilities - preferred and minority parts. Market value = shares on the cover (newest filing) x price, splits since counted.
Every monthly return gets one random sign for the whole list before anything is printed: the swing is real, the mean is destroyed.
"""
# ruff: noqa: E501 (long report strings)
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
F = S / "sec_fundamentals/raw"
DRUGS = {"2834", "2835", "2836", "8731"}


def accounts() -> pd.DataFrame:
    w = ds.dataset(F / "ZipLime__company-fundamentals/data/fundamentals_wide", partitioning="hive")
    cols = ["cik", "form", "period_end", "accepted_at", "current_assets", "total_liabilities", "total_assets", "total_equity", "temporary_equity", "noncontrolling_interest", "cash_and_equivalents", "short_term_investments"]
    x = w.to_table(columns=cols, filter=ds.field("form").isin(["10-K", "10-Q", "10-K/A", "10-Q/A"])).to_pandas()
    x = x.dropna(subset=["current_assets"])
    x["cik"] = x.cik.astype(int)
    x["period_end"] = pd.to_datetime(x.period_end).astype("datetime64[ns]")
    x["known"] = pd.to_datetime(x.accepted_at, utc=True).dt.tz_localize(None).astype("datetime64[ns]")
    for c in cols[4:]:
        x[c] = x[c].astype(float)
    debts = x.total_liabilities.fillna(x.total_assets - x.total_equity)
    x["ncav"] = x.current_assets - debts - x.temporary_equity.fillna(0) - x.noncontrolling_interest.fillna(0).clip(lower=0)
    x["cash"] = x.cash_and_equivalents.fillna(0) + x.short_term_investments.fillna(0)
    return x.dropna(subset=["ncav"]).sort_values(["known", "period_end"])


def shares() -> pd.DataFrame:
    c = pd.read_parquet(F / "DenyTranDFW__edgar_xbrl_companyfacts/EntityCommonStockSharesOutstanding.parquet", columns=["end", "filed", "val_text", "source_folder", "accn"])
    c["cik"] = c.source_folder.str.extract(r"CIK(\d+)", expand=False).astype(int)
    c["n"] = pd.to_numeric(c.val_text, errors="coerce")
    for k in ("end", "filed"):
        c[k] = pd.to_datetime(c[k]).astype("datetime64[ns]")
    c = c[c.n > 1e5]
    return c.groupby(["cik", "filed", "end"], as_index=False).n.sum().sort_values(["filed", "end"])


def main() -> None:
    L = pd.read_parquet(S / "sharadar/panel/lines.parquet")
    L = L[L.common & ~L.reit & ~L.blank_cheque & ~L.unit & L.company.str.startswith("c")]
    L = L[~L.sic.astype(str).str.zfill(4).str.startswith("6")]
    L["cik"] = L.company.str[1:].astype(int)
    T = pd.read_parquet(S / "sharadar/clean/tickers.parquet", columns=["permaticker", "location"]).drop_duplicates("permaticker").set_index("permaticker").location
    L["abroad"] = L.sec.map(T).fillna("").str.contains("China|Hong Kong|Taiwan|Cayman|Israel|Singapore|Greece|Bermuda|Virgin Islands; British")
    A = accounts()
    C = shares()
    sp = pd.read_parquet(S / "sharadar/clean/actions.parquet")
    sp = sp[sp.action == "split"].assign(date=lambda d: pd.to_datetime(d.date).astype("datetime64[ns]"))
    sp["sec"] = sp.ticker.map(L.drop_duplicates("symbol").set_index("symbol").sec)
    days = pd.concat([pq.read_table(S / f"sharadar/panel/days/{y}.parquet", columns=["date", "sec", "ret", "price", "usd", "primary"]).to_pandas() for y in range(2011, 2022)])
    days["date"] = pd.to_datetime(days.date).astype("datetime64[ns]")
    days = days[days.sec.isin(set(L.sec)) & days.primary]
    price, usd, ret = (days.pivot(index="date", columns="sec", values=k).sort_index() for k in ("price", "usd", "ret"))
    usd63 = usd.rolling(63, min_periods=40).median()
    ends = [d for d in price.index.to_series().groupby(price.index.to_period("Q")).max() if pd.Timestamp("2011-09-01") < d < pd.Timestamp("2021-10-05")]
    out = []
    for d in ends:
        a = A[A.known < d - pd.Timedelta("1D")]
        a = a[a.period_end > d - pd.Timedelta("200D")].sort_values(["period_end", "known"]).groupby("cik").tail(1).set_index("cik")
        c = C[(C.filed < d - pd.Timedelta("1D")) & (C.filed > d - pd.Timedelta("200D"))].groupby("cik").tail(1).set_index("cik")
        q = L.assign(price=L.sec.map(price.loc[d]), usd=L.sec.map(usd63.loc[d])).dropna(subset=["price", "usd"])
        q = q.join(a[["ncav", "cash"]], on="cik").join(c[["n", "end"]], on="cik").dropna(subset=["ncav", "n"])
        s = sp[(sp.date <= d)].merge(q[["sec", "end"]], on="sec")
        f = s[s.date > s.end].groupby("sec").value.prod()
        q["value"] = q.n * q.sec.map(f).fillna(1) * q.price
        out.append(q.assign(day=d))
    q = pd.concat(out)
    print("companies with accounts and price a quarter, by year:", (q.groupby("day").size().groupby(lambda d: d.year).mean().round(0)).to_dict())
    q = q[(q.price >= 1) & (q.usd >= 5e4) & (q.value > 1e6)]
    q["drug"] = q.sic.astype(str).str.zfill(4).isin(DRUGS)
    q["ratio"] = q.value / q.ncav
    for name, m in {"under NCAV": (q.ncav > 0) & (q.ratio < 1), "under two thirds of it": (q.ncav > 0) & (q.ratio < 2 / 3)}.items():
        z = q[m]
        g = z.groupby("day")
        y = g.size().groupby(lambda d: d.year)
        print(f"\n{name}: names a quarter by year", y.mean().round(0).to_dict())
        print("  companies in all", z.cik.nunique(), "| company-years", z.assign(y=z.day.dt.year).drop_duplicates(["cik", "y"]).shape[0],
              "| share drug research", round(z.drug.mean(), 2), "| abroad", round(z.abroad.mean(), 2), "| neither, a quarter", (z[~z.drug & ~z.abroad].groupby("day").size().groupby(lambda d: d.year).mean().round(0)).to_dict())
        print("  market value, million, quarters:", (z.value.quantile([.25, .5, .75]) / 1e6).round(0).tolist(), "| dollars a day, thousand:", (z.usd.quantile([.25, .5, .75]) / 1e3).round(0).tolist(), "| price:", z.price.quantile([.25, .5, .75]).round(1).tolist())
        for lab, zz in {"all": z, "without drugs and abroad": z[~z.drug & ~z.abroad]}.items():
            rng = np.random.default_rng(20270101)
            act = []
            for d, n in zip(ends, ends[1:] + [pd.Timestamp("2021-12-31")], strict=True):
                ids = [s for s in zz[zz.day == d].sec if s in ret.columns]
                allq = [s for s in q[(q.day == d) & (q.usd < 2e6)].sec]
                r = ret.loc[(ret.index > d) & (ret.index <= n)]
                mth = lambda ii: (1 + r[ii].fillna(0).clip(upper=3)).groupby(r.index.to_period("M")).prod().mean(axis=1) - 1  # noqa: E731, B023
                if len(ids) >= 5:
                    act.append(mth(ids) - mth(allq))
            if not act:
                continue
            s = pd.concat(act)
            s = s * rng.choice([-1, 1], len(s))
            sd = np.sqrt((s**2).mean()) * np.sqrt(12) * 100
            print(f"  swing a year against all thin shares, {lab}: {sd:.1f}% over {len(s)} months; error of the mean {sd / np.sqrt(len(s) / 12):.1f} points a year")


if __name__ == "__main__":
    main()
