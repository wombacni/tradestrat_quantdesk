# ruff: noqa: E501
"""Round masters-r13: the breaking questions as counts. No return after a sign. Numbers under five are not printed.

1 Is the file whole for these companies? 2 How many companies carry each sign? 3 How do the signs go together?
4 Is a sign only the price, the size or the industry in another coat? For that a machine that knows nothing but place in size,
past year, last month, half year, swing and the industry tries to name the companies with the sign, learned on other years.
0.50 is a coin, 1.00 says the sign holds nothing of its own.

    python r13_counts.py <scratch>/build
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import r13_forms as F  # noqa: E402
import r13_signs as S  # noqa: E402

TRAITS = ["p_dollars", "p_year", "p_month", "p_half", "p_swing"]
ORDER = S.GOOD + S.BAD + S.OUT + ["habit_sale"]


def few(x: float) -> str:
    return "under 5" if 0 < x < 5 else f"{x:.0f}"


def two_numbers(companies: set[int]) -> None:
    """Same company, same name, two person numbers: the names stay in memory."""
    files = [str(x) for y in range(2009, 2022) for x in (F.RAW / f"transactions/knowledge_year={y}").rglob("*.parquet")]
    t = ds.dataset(files, format="parquet").to_table(columns=["issuer_cik", "insider_cik", "insider_name"], filter=ds.field("accepted_at") < pa.scalar(F.CUT, type=pa.timestamp("us", tz="UTC"))).to_pandas().dropna().drop_duplicates()
    t = t[pd.to_numeric(t.issuer_cik).isin(companies)]
    t["n"] = t.insider_name.str.lower().str.replace(r"[^a-z ]", " ", regex=True).str.split().map(lambda w: " ".join(sorted(x for x in w if len(x) > 1 and x not in ("jr", "sr", "ii", "iii", "iv", "mr", "dr"))))
    k = t.groupby(["issuer_cik", "n"]).insider_cik.nunique()
    print(f"   one name, two person numbers at the same company: {(k > 1).mean():.4f} of {len(k)} pairs")


def main() -> None:
    out = Path(sys.argv[1])
    f, g, s = (pd.read_parquet(out / f"{x}.parquet") for x in ("forms", "ground", "signs"))
    u = g[g.full].copy()
    u["y"] = u.m // 12
    print("1. IS THE FILE WHOLE")
    f["fy"] = f.known.dt.year
    have = set(zip(f.cik, f.fy, strict=True))
    c = u[["cik", "y"]].drop_duplicates()
    c["form"] = [(a, b) in have for a, b in zip(c.cik, c.y, strict=True)]
    print("   liquid companies with at least one form of an officer or director in the year:", c.groupby("y").form.mean().round(3).to_dict())
    print("   companies with forms that find no share in the price file at all:", round(1 - f.cik.drop_duplicates().isin(g.cik).mean(), 3))
    two_numbers(set(u.cik))
    o = f[f.cik.isin(u.cik) & ~f.is_derivative]
    for code, lim in (("P", S.LATE), ("S", S.LATE), ("G", S.LATE_GIFT)):
        x = o[o.transaction_code == code]
        print(f"   code {code}: lines filed too late to count ({lim} business days): {(x.lag > lim).mean():.3f}")
    x = f[f.is_derivative & f.transaction_code.isin(["M", "X"]) & f.cik.isin(u.cik)]
    opt = x[x.conversion_or_exercise_price.fillna(0) > 0]
    print(f"   exercises: {1 - len(opt) / len(x):.2f} of the lines have no strike (vesting shares, out); of the rest {opt.expiry.isna().mean():.3f} without an end date, {((opt.expiry - opt.when).dt.days > 365).mean():.2f} with more than a year to run")
    x = o[(o.transaction_code == "S") & o.plan]
    print(f"   sales under a named plan: the footnote gives the day of adoption in {x.adopted.notna().mean():.2f}; of these {((x.when - x.adopted).dt.days.between(0, 59)).sum() / x.adopted.notna().sum():.2f} within 60 days")

    print("\n2. COMPANIES WITH THE SIGN, above the line (1m dollars a day, 5 dollars, a year of prices)")
    key = pd.MultiIndex.from_frame(u[["cik", "m"]])
    now, three, rows = {}, {}, {}
    months = sorted(u.m.unique())
    for k in ORDER:
        x = s[s.sign == k]
        i = pd.MultiIndex.from_frame(x[["cik", "m"]].drop_duplicates())
        now[k] = key.isin(i)
        base = x[["cik", "m"]].drop_duplicates()
        h = pd.MultiIndex.from_frame(pd.concat([base.assign(m=base.m + j) for j in range(3)]).drop_duplicates())
        three[k] = key.isin(h)
        y = u[now[k]]
        held = u[three[k]].groupby("m").size().reindex(months, fill_value=0)
        year = y.groupby("y").size().reindex(range(2009, 2022), fill_value=0)
        last = pd.Series([len(set(y.cik[y.m.between(m - 2, m)])) for m in months[2:]])
        rows[k] = {"share of all its company-months above the line": round(now[k].sum() / len(base), 2), "a year, middle": few(year.median()), "fewest": few(year.min()), "2009-12": few(year.loc[2009:2012].mean()), "2018-21": few(year.loc[2018:2021].mean()),
                   "held at once (3 months), middle": few(held.median()), "lowest month": few(held.min()), "companies": few(y.cik.nunique()), "_": last.median()}
    t = pd.DataFrame(rows).T.drop(columns="_")
    print(t.to_string())
    a_year = pd.DataFrame({k: u[now[k]].groupby("y").size() for k in ORDER}).fillna(0).astype(int)
    print("\n   company-months by year\n" + a_year.map(few).to_string())

    print("\n3. HOW THE SIGNS GO TOGETHER (state of three months; how many times more often than chance)")
    z = pd.DataFrame(three)
    share = z.mean()
    lift = pd.DataFrame({a: {b: np.nan if a == b else (z[a] & z[b]).mean() / (share[a] * share[b]) for b in ORDER} for a in ORDER})
    print(lift.round(1).to_string())
    print("   links (correlation) above 0.10 in size:", {f"{a}~{b}": round(v, 2) for (a, b), v in z.astype(float).corr().stack().items() if a < b and abs(v) > .10})
    some = z[S.GOOD + S.BAD].sum(axis=1)
    print("   share of company-months with 0, 1, 2, 3 or more signs at once:", [(some == i).mean().round(3) for i in range(3)] + [(some >= 3).mean().round(3)])
    sc = z[S.GOOD].sum(axis=1) - z[S.BAD].sum(axis=1)
    per = pd.DataFrame({"2+": sc.ge(2).groupby(u.m.to_numpy()).sum(), "1": sc.eq(1).groupby(u.m.to_numpy()).sum(), "-1": sc.eq(-1).groupby(u.m.to_numpy()).sum(), "-2-": sc.le(-2).groupby(u.m.to_numpy()).sum()})
    print("   the nine signs of the page; companies a month by good less bad signs, middle month:", per.median().astype(int).to_dict(), "lowest:", per.min().astype(int).to_dict())
    p = s[s.sign.isin(S.GOOD + S.BAD) & (s.sign != "quiet")]
    n = p.groupby(["cik", "m"]).person.nunique().rename("n").reset_index().merge(u[["cik", "m"]])
    print("   persons with a sign in the same company and month: 1, 2, 3 or more:", [(n.n == 1).mean().round(3), (n.n == 2).mean().round(3), (n.n >= 3).mean().round(3)])
    same = p.groupby(["person", "cik", "m"]).sign.nunique()
    print("   persons with two or more signs in one month:", round((same > 1).mean(), 3))

    print("\n4. ONLY THE PRICE IN ANOTHER COAT? (place among the liquid: 0 lowest, 1 highest; middle company 0.50)")
    X = u[TRAITS].assign(ind=u.industry.astype("category").cat.codes)
    base = u.industry.value_counts(normalize=True)
    res = {}
    for k in ORDER:
        y = pd.Series(now[k], index=u.index)
        v = u[y]
        pred = pd.Series(np.nan, index=u.index)
        for part in range(3):  # learned on other years
            te = u.y % 3 == part
            tr = (~te) & ((np.random.default_rng(part).random(len(u)) < .35) | y)
            w = np.where(y[tr], 1., 1 / .35)
            pred[te] = HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=15, categorical_features=[5], random_state=0).fit(X[tr], y[tr], sample_weight=w).predict_proba(X[te])[:, 1]
        tilt = (v.industry.value_counts(normalize=True) / base).sort_values()
        res[k] = {"size": v.p_dollars.mean(), "past year": v.p_year.mean(), "last month": v.p_month.mean(), "swing": v.p_swing.mean(), "weakest third": (v.p_year < 1 / 3).mean(), "strongest third": (v.p_year > 2 / 3).mean(),
                  "named by price, size, industry": roc_auc_score(y, pred), "most over its share": f"{tilt.index[-1]} x{tilt.iloc[-1]:.1f}"}
    print(pd.DataFrame(res).T.to_string(float_format=lambda x: f"{x:.2f}"))

    print("\n5. WHO STANDS BEHIND SOME SIGNS")
    ob = s[s.sign == "other_buy"].merge(u[["cik", "m"]])
    own = f[f.person.isin(ob.person)]
    print("   other_buy: persons", ob.person.nunique(), "; share of person-months by the ten busiest persons:", round(ob.person.value_counts().head(10).sum() / len(ob), 2), "; seats of a middle person:", int(own.groupby("person").cik.nunique().median()))
    q = u[now["quiet"]]
    print("   quiet: companies", q.cik.nunique(), "; share of months quiet for a company that is ever quiet:", round(len(q) / u.cik.isin(q.cik).sum(), 2))


if __name__ == "__main__":
    main()
