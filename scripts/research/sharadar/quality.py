# ruff: noqa: E501
"""Are Sharadar's prices good enough, above all of small and of vanished companies? Three witnesses: our own
panel (2016 to 2021), the prices themselves (1998 to 2015), and the published averages of CRSP (French).
No rule is computed, no price of a company is printed.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/sharadar/quality.py
"""
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk import us_panel

S = Path(os.environ["QUANTDESK_STORE"])
D = S / "ext/sharadar/clean"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    t = pd.read_parquet(D / "tickers.parquet")
    t = t[(t.table == "stocks") & t.category.str.contains("Domestic Common", na=False)].set_index("ticker")
    for c in ("firstpricedate", "lastpricedate"):
        t[c] = pd.to_datetime(t[c])
    x = pq.read_table(D / "stocks.parquet", columns=["ticker", "date", "close", "closeadj", "closeunadj", "volume"],
                      filters=[("ticker", "in", list(t.index)), ("date", "<=", pd.Timestamp("2021-12-31").date())]).to_pandas()
    x["ticker"] = x.ticker.astype("category")
    x["date"] = pd.to_datetime(x.date)
    x = x.sort_values(["ticker", "date"], ignore_index=True)
    new = x.ticker.cat.codes.diff().ne(0).to_numpy()
    cal = pd.DatetimeIndex(np.sort(x.date.unique()))
    x["at"] = cal.searchsorted(x.date).astype(np.int32)
    for k in ("ret", "gap"):
        x[k] = np.float32(np.nan)
    x["ret"] = (x.closeadj / x.closeadj.shift() - 1).where(~new)
    x["gap"] = (x["at"].diff() - 1).where(~new)
    x["usd"] = x.close * x.volume
    return x, t


def inner(x: pd.DataFrame) -> None:
    print("A. THE PRICES THEMSELVES, US common shares, by year")
    back = x.ret.shift(-1).where(x.ticker.cat.codes.eq(x.ticker.cat.codes.shift(-1)))
    x["spike"] = ((x.ret > 1) & (back < -.45)) | ((x.ret < -.5) & (back > .9))
    x["huge"] = x.ret > 3
    y = x.date.dt.year
    r = pd.DataFrame({"companies": x.groupby(y).ticker.nunique(),
                      "price 0 or less": (x.closeunadj <= 0).groupby(y).sum(),
                      "missing days %": 100 * x.gap.clip(lower=0).groupby(y).sum() / x.groupby(y).size(),
                      "no volume %": 100 * (x.volume <= 0).groupby(y).mean(),
                      "there and back": x.spike.groupby(y).sum(),
                      "of these over 1 million USD": (x.spike & (x.usd > 1e6)).groupby(y).sum(),
                      "up over 300%": x.huge.groupby(y).sum(),
                      "of these over 1 million": (x.huge & (x.usd > 1e6)).groupby(y).sum()})
    print(r.round(3).to_string())


def ours(x: pd.DataFrame, t: pd.DataFrame) -> None:
    p = us_panel.load(["r1000", "r2000", "sp400", "sp600"], start="2016-02-01", end="2021-12-31", lookback=2)
    names = [str(c) for c in p.close.columns]
    sym = {c: c.split("/")[0].split("~")[0].split("@")[0] for c in names}
    last = p.close.apply(pd.Series.last_valid_index)
    a = p.close.pct_change(fill_method=None).stack().rename("ours")
    a.index.names = ["date", "label"]
    a = a.reset_index()
    a["ticker"] = a.label.astype(str).map(sym)
    m = a.merge(x[x.date >= "2016-02-01"][["ticker", "date", "ret", "gap", "usd"]].astype({"ticker": str}), on=["ticker", "date"])
    sus = p.suspect.stack().rename("suspect")
    sus.index.names = ["date", "label"]
    m = m.merge(sus.reset_index(), on=["date", "label"], how="left")
    m = m[(m.gap == 0) & ~m.suspect.fillna(False).astype(bool)]
    m["d"] = (m.ret - m.ours).abs()
    # a symbol that belonged to another company then: most of its days disagree
    wrong = m.groupby("label", observed=True).d.apply(lambda s: (s > .001).mean()) > .5
    m = m[~m.label.map(wrong).astype(bool)]
    m["size"] = pd.cut(m.usd, [-1, 1e6, 5e6, 2e7, 1e15], labels=["under 1m", "1 to 5m", "5 to 20m", "over 20m"])
    ended = {k for k in names if last[k] < pd.Timestamp("2021-12-20")}
    m["ended"] = m.label.astype(str).isin(ended)
    print(f"\nB. AGAINST OUR PANEL, February 2016 to 2021: {m.label.nunique()} of {len(names)} companies matched by symbol "
          f"({int(wrong.sum())} symbols of another company left out), {len(m):,} days")
    f = {"days": ("d", "size"), "over 0.1%": ("d", lambda s: 100 * (s > .001).mean()), "over 1%": ("d", lambda s: 100 * (s > .01).mean()),
         "over 10%": ("d", lambda s: 100 * (s > .1).mean())}
    print(m.groupby("size", observed=True).agg(**f).round(4).to_string())
    print(m.groupby("ended").agg(**f).rename(index={False: "still there", True: "vanished by 2021"}).round(4).to_string())
    big = m[m.d > .1]
    third = []
    for tick, g in big.groupby("ticker"):
        f = S / "daily" / f"{tick}.parquet"
        if f.exists():
            y = pd.read_parquet(f)
            c = y[[k for k in ("adj_close", "close") if k in y.columns][0]]
            c.index = pd.to_datetime(c.index if isinstance(c.index, pd.DatetimeIndex) else y["date"])
            g = g.assign(third=g.date.map(c.pct_change(fill_method=None)))
            third.append(g[["d", "ret", "ours", "third"]].dropna())
    if third:
        q = pd.concat(third)
        q = q[(q.ret - q.third).abs().sub((q.ours - q.third).abs()).abs() > .05]
        print(f"   days off by more than 10%: {len(big)} in {big.label.nunique()} companies; {len(q)} of them have a third source, "
              f"which sides with Sharadar on {int(((q.ret - q.third).abs() < (q.ours - q.third).abs()).sum())}")
    act = pd.read_parquet(D / "actions.parquet")
    act = act[~act.action.isin(["dividend", "relation"])].assign(date=pd.to_datetime(act.date))[["ticker", "date", "action"]].drop_duplicates(["ticker", "date"])
    k = big.merge(act, on=["ticker", "date"], how="left").action.fillna("nothing").value_counts()
    print("   what their list of events says on these days:", dict(k.head(6)))
    span = m.groupby(["label", "ended"], observed=True).apply(lambda g: np.log1p(g.ret.clip(lower=-.99)).sum() - np.log1p(g.ours.clip(lower=-.99)).sum(), include_groups=False)
    print("   whole span of a company, share off by more than 2%, 10%:", *(f"{(span.abs() > k).mean():.1%}" for k in (.02, .1)))


def french(block: str) -> pd.DataFrame:
    """The ten size groups of one block of French's file, by month."""
    with zipfile.ZipFile(S / "ext/french/raw/Portfolios_Formed_on_ME_CSV.zip") as z:
        lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
    a = next(k for k, v in enumerate(lines) if v.strip().startswith(block)) + 2
    b = next(k for k in range(a, len(lines)) if not lines[k][:6].strip().isdigit())
    f = pd.DataFrame([[float(v) for v in k.split(",")] for k in lines[a:b]]).set_index(0).iloc[:, -10:]
    f.index = pd.PeriodIndex([f"{int(k)}"[:4] + "-" + f"{int(k)}"[4:] for k in f.index], freq="M")
    return f.where(f > -99)


def crsp(x: pd.DataFrame, t: pd.DataFrame) -> None:
    theirs, n = french("Average Equal Weighted Returns -- Monthly") / 100, french("Number of Firms in Portfolios")
    theirs, n = (theirs * n).sum(axis=1) / n.sum(axis=1), n.sum(axis=1)
    main = t.index[t.exchange.isin(["NYSE", "NASDAQ", "NYSEMKT"])]
    z = x[x.ticker.isin(main)]
    m = z.groupby(["ticker", z.date.dt.to_period("M")], observed=True).agg(px=("closeadj", "last"), raw=("closeunadj", "last"))
    r = m.px.groupby(level=0, observed=True).pct_change()
    before = m.raw.groupby(level=0, observed=True).shift()
    out = {}
    for lab, keep in (("all", before > 0), ("from 1 dollar", before >= 1)):
        out[lab] = r[keep & r.notna()].clip(upper=10).groupby(level=1).mean()
    o = pd.DataFrame(out)
    o["crsp"], o["firms crsp"] = theirs, n
    o["firms here"] = r.groupby(level=1).count()
    o = o.loc["1998-02":"2021-12"]
    print(f"\nC. AGAINST CRSP (French, portfolios formed on size): mean return of all shares with equal weight, a month")
    for a, b in (("1998", "2002"), ("2003", "2008"), ("2009", "2015"), ("2016", "2021")):
        q = o.loc[a:b]
        print(f"   {a} to {b}: correlation {q['all'].corr(q.crsp):.4f} (from 1 dollar {q['from 1 dollar'].corr(q.crsp):.4f}); mean gap a month "
              f"{100 * (q['all'] - q.crsp).mean():+.2f} points; largest {100 * (q['all'] - q.crsp).abs().max():.1f}; companies {q['firms here'].mean():,.0f} against {q['firms crsp'].mean():,.0f}")
    print(o.groupby(o.index.year)[["firms here", "firms crsp"]].mean().round(0).astype(int).T.to_string())


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    data, names = load()
    print(f"{len(data):,} days of {data.ticker.nunique():,} companies to 2021\n")
    inner(data)
    ours(data, names)
    crsp(data, names)
