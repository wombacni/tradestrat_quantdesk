# ruff: noqa: E501
"""Round masters-r13, the last looks, ordered by the head after the word had fallen. They finish the question, not the account, and
open nothing of the half left alone.

A  OLD FACTORS IN ANOTHER COAT? The monthly leads already taken (joint.parquet, looks3to10.parquet) set against six published US factors
   of Kenneth French over the same holding windows: market, size, value, profit, investment, past year's strength. A factor's month is
   the sum of its days after the close of one month's fourth session to the close of the next one's. Headline: what is left of both
   sides, raw (the constant), error as before, widened because six shares were fitted.
   LINE: 2 points a year and two errors left = NOT EXPLAINED BY OLD FACTORS; else MOSTLY OLD FACTORS OR NOT TO BE TOLD.
   Beside it, as description: bought, sold, and `quiet` alone, each with its shares.
B  THE JOINT BOOK WITHOUT THE BEST SINGLE SIGN. Best = most lead for each point of swing in looks 1 to 10 = `free_sale` (0.96; `quiet`
   0.88). The sign is taken out of the score, and companies that showed it in the three months are out of everything, also of the like
   shares, so that it cannot help from the other side.
C  THE JOINT BOOK WITHOUT `buy`, the same way.
   LINE for "more together than the best alone": B stands two errors above zero on both sides together, raw, and the full book has more
   lead for each point of swing than the best sign.

    python r13_last.py count <scratch>/build          cases of B and C; how much six factors widen the error; accounts on file
    python r13_last.py trial <scratch>/build          invented leads and returns
    python r13_last.py run <scratch>/build <commit>   once
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_joint as J  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402
import r13_looks3to10 as E  # noqa: E402
import r13_signs as S  # noqa: E402

BEST = "free_sale"
SIX = {"mkt_rf": "market", "smb": "size", "hml": "value", "rmw": "profit", "cma": "investment", "mom": "past year"}
FILES = [*J.FILES, "r13_looks3to10.py", "r13_last.py"]
EXT = H.G.SHARES.parents[1]


def factors(out: Path, months: list[int]) -> pd.DataFrame:
    """Six factors by holding month. Only days inside learning months are read."""
    c, d = pd.read_parquet(out / "days.parquet").set_index("m").fill, H.G.days()
    day = {x: m for m in months for x in d[(d > c[m]) & (d <= c[m + 1])]}
    src = ds.dataset(str(EXT / "french/daily.parquet"))
    typ = src.schema.field("date").type
    f = src.to_table(columns=["date", *SIX], filter=ds.field("date").isin(pa.array([x.to_pydatetime() for x in day]).cast(typ))).to_pandas()
    f = f.set_index("date") if "date" in f else f
    f.index = pd.to_datetime(f.index)
    if len(f) != len(day) or f.isna().any().any():
        raise SystemExit(f"{len(day)} days wanted, {len(f)} found")
    return f.groupby(f.index.map(day)).sum().rename(columns=SIX).loc[months]


def widen(f: pd.DataFrame) -> float:
    z = f.mean().to_numpy()
    return float(np.sqrt((1 + z @ np.linalg.solve(np.cov(f.to_numpy().T), z)) * len(f) / (len(f) - f.shape[1] - 1)))


def left(x: pd.Series, f: pd.DataFrame) -> tuple[float, float, pd.Series, pd.Series, float]:
    """Points a year left, its error, shares in the factors, their errors (plain), part of the swing explained."""
    f = f.loc[x.index]
    A = np.column_stack([np.ones(len(f)), f])
    b = np.linalg.lstsq(A, x.to_numpy(), rcond=None)[0]
    y = x - f.to_numpy() @ b[1:]
    r = x - A @ b
    se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * (r ** 2).sum() / (len(f) - A.shape[1]))
    return 1200 * y.mean(), 1200 * L.error(y) * widen(f), pd.Series(b[1:], f.columns), pd.Series(se[1:], f.columns), 1 - (r ** 2).sum() / ((x - x.mean()) ** 2).sum()


def without(g: pd.DataFrame, s: pd.DataFrame, sign: str) -> dict[int, dict]:
    """Both sides of the joint book where this sign plays no part anywhere."""
    i = pd.MultiIndex.from_frame(g[["cik", "m"]])
    h = g.assign(full=g.full & ~i.isin(L.state(s, sign)))
    return J.sides(h, L.scores(h, s, [k for k in S.GOOD if k != sign], [k for k in S.BAD if k != sign]))


def taken(out: Path) -> dict[str, pd.Series]:
    j = pd.read_parquet(out / "joint.parquet")
    return {"both sides": j.both, "bought": j.bought, "sold": j.sold, "quiet": pd.read_parquet(out / "looks3to10.parquet").lead.loc["quiet"] * E.WAY["quiet"]}


def accounts(g: pd.DataFrame) -> None:
    """How many companies above the line had book value, profit and shares outstanding on file on t, from a report of at most 18 months."""
    src = EXT / "sec_fundamentals/raw/ZipLime__company-fundamentals/data/fundamentals_wide"
    files = [str(f) for f in src.rglob("*.parquet") if int(f.parts[-2].split("=")[1]) <= 2021]
    cols = ["cik", "form", "quarters", "accepted_at", "common_equity", "total_equity", "total_assets", "gross_profit", "operating_income", "net_income", "shares_outstanding"]
    cut = ds.field("accepted_at") < pa.scalar(pd.Timestamp("2022-01-01", tz="UTC").to_pydatetime())
    a = ds.dataset(files, format="parquet").to_table(columns=cols, filter=cut).to_pandas()
    a["cik"] = pd.to_numeric(a.cik)
    a["at"] = pd.to_datetime(a.accepted_at, utc=True).dt.tz_localize(None).astype("datetime64[us]")
    a["book"] = a.common_equity.fillna(a.total_equity)
    a["profit"] = a.operating_income.fillna(a.net_income)
    u = g[g.full][["cik", "t"]].assign(t=lambda x: x.t.astype("datetime64[us]")).sort_values("t")
    got = {}
    for k, v in {"book value": a[a.book.notna()], "profit of a full year": a[a.profit.notna() & (a.quarters == 4)], "shares outstanding": a[a.shares_outstanding.notna()]}.items():
        m = pd.merge_asof(u, v[["cik", "at"]].sort_values("at").assign(seen=lambda x: x["at"]), left_on="t", right_on="at", by="cik", tolerance=pd.Timedelta(days=550))
        got[k] = m.seen.notna()
    y = u.t.dt.year.to_numpy()
    allof = pd.concat(got, axis=1).all(axis=1)
    print("accounts on file on the evening of t, share of company-months above the line:", {k: round(v.mean(), 2) for k, v in got.items()}, "; all three", round(allof.mean(), 2), "; by year", {int(k): round(float(v), 2) for k, v in allof.groupby(y).mean().items()})


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    if K.stamp(out) != K.TABLES:
        raise SystemExit("the tables are not those of the plan")
    months = H.months("learning")
    here, done = Path(__file__).resolve().parent, out / "last.parquet"
    if what == "run":
        if len(sys.argv) < 4 or not all(H.committed(sys.argv[3], here / f) for f in FILES):
            raise SystemExit("run <build> <commit that holds all programs and the lot>")
        if done.exists():
            raise SystemExit("the last looks have been taken")
    elif what not in ("count", "trial"):
        raise SystemExit("count, trial or run")
    f = factors(out, months)
    books = {k: without(g, s, k) for k in (BEST, "buy")}
    if what == "count":
        print(f"six factors over {len(f)} learning months; fitting them widens the error of the mean {widen(f):.2f} times, before what they explain makes it smaller")
        print("largest link between two factors:", round(float(f.corr().where(~np.eye(6, dtype=bool)).abs().max().max()), 2))
        for k, p in books.items():
            n = {d: pd.Series({m: len(x[0]) for m, x in p[d].items()}).reindex(months) for d in (1, -1)}
            print(f"without {k}: bought {n[1].median():.0f} (fewest {n[1].min():.0f}), sold {n[-1].median():.0f} (fewest {n[-1].min():.0f}) in the middle learning month")
        accounts(g)
        return
    if what == "trial":
        rng = np.random.default_rng(77)
        mu = f.mean().to_numpy()
        rows = []
        for old, own in ((0, 0), (0, 2), (0, 3.6), (3.6, 0), (1.8, 1.8)):
            share = np.zeros(6)
            share[3] = old / 1200 / mu[3]                 # the old part lies in the profit factor
            for _ in range(2000):
                x = pd.Series(own / 1200 + f.to_numpy() @ share + rng.normal(0, .023 / np.sqrt(12), len(f)), index=f.index)
                a, e, *_ = left(x, f)
                rows.append((old, own, a, e, a >= 2 and a >= 2 * e))
        d = pd.DataFrame(rows, columns=["from the profit factor", "of its own", "found left", "error named", "not explained"])
        t = d.groupby(["from the profit factor", "of its own"]).agg(found=("found left", "mean"), scatter=("found left", "std"), error=("error named", "mean"), line=("not explained", "mean"))
        print("A. 2,000 invented leads each, swing 2.3% a year, on the true factors of the learning months\n" + t.round(2).to_string())
        tick = np.array(sorted(g.ticker.unique()))
        ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
        rows = []
        for _ in range(100):
            r = rng.normal(0, .09, (len(months), len(tick))) + rng.normal(0, .03, (len(months), 12))[:, ind] + rng.normal(.01, .05, (len(months), 1))
            ret = pd.DataFrame(r, index=months, columns=tick)
            both = [J.leads(p, ret).both for p in books.values()]
            rows.append([v for x in both for v in (1200 * x.mean(), 1200 * L.error(x))])
        d = pd.DataFrame(rows, columns=["B", "error B", "C", "error C"])
        print("\nB and C. 100 invented worlds without a lead: mean", d.mean().round(2).to_dict(), "scatter", d.std().round(2).to_dict())
        for a in (0, 1, 2, 3):
            print(f"   true {a}: two errors above zero, B in {100 * (d.B + a >= 2 * d['error B']).mean():.0f}, C in {100 * (d.C + a >= 2 * d['error C']).mean():.0f} of 100; at the error of the full book (0.9) {100 * (rng.normal(a, .9, 100000) >= 1.8).mean():.0f}")
        return
    ret = H.returns(out, "learning")
    print("THE LAST LOOKS. Learning half, before cost; programs of commit", sys.argv[3])
    print("A. Against six published factors over the same windows, points a year")
    for k, x in taken(out).items():
        a, e, b, se, r2 = left(x, f)
        print(f"   {k:10s} raw {1200 * x.mean():+.1f} (error {1200 * L.error(x):.1f}); left {a:+.1f} (error {e:.1f}); explained of the swing {r2:.0%}; shares (error): " + ", ".join(f"{n} {b[n]:+.3f} ({se[n]:.3f})" for n in b.index)
              + ("" if k != "both sides" else f"\n              LINE: {'NOT EXPLAINED BY OLD FACTORS' if a >= 2 and a >= 2 * e else 'MOSTLY OLD FACTORS OR NOT TO BE TOLD'}"))
    print("   what the factors themselves made in these months, points a year:", (1200 * f.mean()).round(1).to_dict())
    keep = {}
    for n, k in (("B", BEST), ("C", "buy")):
        x = J.leads(books[k], ret)
        keep[n] = x
        v = x.both
        print(f"{n}. Without {k}: both sides {1200 * v.mean():+.1f} (error {1200 * L.error(v):.1f}), bought {1200 * x.bought.mean():+.1f} ({1200 * L.error(x.bought):.1f}), sold {1200 * x.sold.mean():+.1f} ({1200 * L.error(x.sold):.1f}); lead for each point of swing {12 * v.mean() / (v.std() * np.sqrt(12)):.2f}")
    v, w = keep["B"].both, taken(out)["both sides"]
    y = pd.read_parquet(out / "looks3to10.parquet").lead.loc[BEST] * E.WAY[BEST]
    full, one = (12 * z.mean() / (z.std() * np.sqrt(12)) for z in (w, y))
    print(f"LINE, more together than the best alone: {'YES' if v.mean() >= 2 * L.error(v) and full > one else 'NOT SHOWN'} (full book {full:.2f}, {BEST} {one:.2f})")
    pd.concat(keep).to_parquet(done)


if __name__ == "__main__":
    main()
