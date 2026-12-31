# ruff: noqa: E501, B023, B905
"""cross_asset-r08: sales that pay the tax on vested shares. Counts, volume and scrambled scatter; no signed mean."""
import glob
import sys

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
SCR = sys.argv[1]
END = pd.Timestamp("2021-12-31")
STC = r"sell[- ]to[- ]cover"
TAX = r"\btax|withholding"
VEST = r"vest|restricted (?:stock|share) unit|\brsu"
rng = np.random.default_rng(20261231)


def filings():
    d = ds.dataset(sorted(glob.glob(STORE + "sec_insider_trading/raw/data/transactions/**/*.parquet", recursive=True)))
    cols = ["issuer_cik", "transaction_date", "transaction_code", "shares", "footnote_text", "knowledge_date", "is_derivative"]
    t = d.to_table(columns=cols, filter=ds.field("transaction_code").isin(["F", "S"])).to_pandas()
    d0 = pd.to_datetime(t.transaction_date, errors="coerce")
    t["date"] = d0.where((d0 >= "2000-01-01") & (d0 <= "2027-01-01")).astype("datetime64[ns]")
    t["known"] = pd.to_datetime(t.knowledge_date, utc=True).dt.tz_localize(None).astype("datetime64[ns]")
    t = t[t.date.notna() & (t.date <= t.known) & (t.date >= "2006-01-01") & ~t.is_derivative.fillna(False).astype(bool)]
    n = t.footnote_text.fillna("").str.lower()
    t["tax"] = n.str.contains(STC) | (n.str.contains(TAX) & n.str.contains(VEST))
    t["cik"] = pd.to_numeric(t.issuer_cik, errors="coerce")
    g = lambda x: x.groupby(["cik", "date"]).agg(known=("known", "min"), shares=("shares", "sum")).reset_index()  # noqa: E731
    return g(t[(t.transaction_code == "S") & t.tax]), g(t[t.transaction_code == "F"])


def panel():
    tk = pd.read_parquet(STORE + "sharadar/clean/tickers.parquet")
    tk = tk[tk.table == "stocks"].copy()
    tk["cik"] = pd.to_numeric(tk.secfilings.str.extract(r"CIK=(\d+)")[0], errors="coerce")
    m = tk[["permaticker", "cik"]].dropna().astype("int64").drop_duplicates("permaticker").set_index("permaticker").cik
    li = pd.read_parquet(STORE + "sharadar/panel/lines.parquet")
    ok = li[li.common & ~li.blank_cheque & ~li.unit].sec
    f = [f"{STORE}sharadar/panel/days/{y}.parquet" for y in range(2008, 2022)]
    p = pd.concat([pd.read_parquet(x, columns=["date", "sec", "ret", "price", "usd", "primary"]) for x in f])
    p = p[p.sec.isin(ok) & p.primary]
    p["cik"] = p.sec.map(m)
    return p.dropna(subset=["cik"]).sort_values(["sec", "date"])


def main():
    s, f = filings()
    s.to_parquet(SCR + "/stc.parquet")
    print("company-days of a sale for tax, all companies:\n", s.groupby(s.date.dt.year).agg(n=("cik", "size"), companies=("cik", "nunique"), days=("date", "nunique")).to_string())
    p = panel()
    p["adv"] = p.groupby("sec").usd.transform(lambda x: x.rolling(20, min_periods=15).mean().shift(2))
    p["pp"] = p.groupby("sec").price.shift(1)
    p["vol"] = p.usd / p.price
    p["ok"] = (p.adv >= 5e6) & (p.pp >= 5)
    g = p.groupby("sec")
    p["base"] = g.vol.transform(lambda x: x.rolling(15, min_periods=12).mean().shift(6))
    for k in range(-1, 4):
        p[f"v{k}"] = g.vol.shift(-k) / p.base
    p["r1"] = p.ret
    p["r3"] = (1 + p.ret) * (1 + g.ret.shift(-1)) * (1 + g.ret.shift(-2)) - 1
    m = p[p.ok].groupby("date")[["r1", "r3"]].mean()
    p["x1"], p["x3"] = p.r1 - p.date.map(m.r1), p.r3 - p.date.map(m.r3)
    ses = pd.DatetimeIndex(np.sort(p.date.unique())).astype("datetime64[ns]")
    q = p[p.ok].drop_duplicates(["cik", "date"])
    q = q.assign(date=q.date.astype("datetime64[ns]"), cik=q.cik.astype("int64"))
    nxt = lambda d: ses[np.minimum(np.searchsorted(ses, d), len(ses) - 1)]  # noqa: E731

    def cases(e):
        e = e[(e.date >= "2009-01-01") & (e.date <= END)].copy()
        e["date"] = nxt(e.date.to_numpy())
        return e.assign(cik=e.cik.astype("int64")).drop_duplicates(["cik", "date"]).merge(q, on=["cik", "date"])

    # expected days
    ex = []
    for mo in (3, 12):
        e = s[["cik", "date", "known"]].copy()
        e["src"] = e.date
        e["date"] = e.date + pd.DateOffset(months=mo)
        e["mo"] = mo
        ex.append(e[e.known < e.date])
    ex = pd.concat(ex)
    ex = ex[ex.date <= END]
    ex["date"] = nxt(ex.date.to_numpy())
    ex = ex.groupby(["cik", "date"]).agg(mo=("mo", "nunique"), src=("mo", "max")).reset_index()
    real = {}
    for c, d in zip(s.cik, s.date, strict=True):
        real.setdefault(c, []).append(d)
    pos = np.searchsorted(ses, ex.date.to_numpy())
    last = ses[np.minimum(pos + 2, len(ses) - 1)]
    ex["hit"] = [any(a <= d <= b for d in real[c]) for c, a, b in zip(ex.cik, ex.date, last, strict=True)]
    # companies that keep shares
    keep = []
    for c, d in zip(f.cik, f.date, strict=True):
        keep.append(not any(abs((d - x).days) <= 400 for x in real.get(c, [])))
    kf = f[np.array(keep)]
    print("\nshares sold by insiders for tax, median:", s.shares.median())
    for name, e in (("sale happened", cases(s)), ("expected before", cases(ex)), ("company keeps shares", cases(kf))):
        y = e.groupby(e.date.dt.year)
        t = pd.DataFrame({"cases": y.size(), "companies": y.cik.nunique(), "days": y.date.nunique(), "adv_mn": y.adv.median() / 1e6})
        if "hit" in e:
            t["hit"] = y.hit.mean()
        print(f"\n== {name}: {len(e)} cases\n", t.round(2).to_string())
        v = e[e.date >= "2016-01-01"]
        print("volume against days -20 to -6, median; share of cases above 1.5:")
        print(pd.DataFrame({k: [v[f"v{k}"].median(), (v[f"v{k}"] > 1.5).mean()] for k in range(-1, 4)}).round(3).to_string())
        if "hit" in e:
            for h in (True, False):
                w = v[v.hit == h]
                print("  hit" if h else "  no hit", len(w), [round(w[f"v{k}"].median(), 3) for k in range(-1, 4)])
        for a, b in ((2009, 2021), (2016, 2021)):
            z = e[(e.date.dt.year >= a) & (e.date.dt.year <= b)]
            for c in ("x1", "x3"):
                w = z.dropna(subset=[c])
                sg = pd.Series(rng.choice([-1, 1], w.date.nunique()), index=np.sort(w.date.unique()))
                r = w[c].clip(-0.9, 0.9) * w.date.map(sg)
                se = np.sqrt((r.groupby(w.date).sum() ** 2).sum()) / len(r)
                print(f"  scatter {a}-{b} {c}: n {len(r)}, days {w.date.nunique()}, sd {r.std():.4f}, error of mean {se * 1e4:.1f} bp, 1st pct {r.quantile(0.01):.3f}")
        e.to_parquet(f"{SCR}/cases_{name.split()[0]}.parquet")


main()
