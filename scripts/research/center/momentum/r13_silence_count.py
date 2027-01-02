# ruff: noqa: E501, UP031
"""momentum-r13: counts for the idea "the insider who did not sell this year". No return after a signal.

What is counted: cases by year, companies, dollars traded, who leaves for good, and what the share had
done BEFORE the signal (a trait of the case). The swing is taken from books of companies dealt by lot,
never from the signal's own companies.

Habit: sold on the open market (code S) in the same calendar month of the two (or three) years before.
Known on the third business day after the month's end: a Form 4 is due two business days after a sale.
Only what was accepted before 1 January 2022 is opened.
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
CUT = dt.datetime(2022, 1, 1, tzinfo=dt.UTC)
FIRST, LAST = 2009, 2021


def trades() -> pd.DataFrame:
    root = STORE / "sec_insider_trading/raw/data/transactions"
    files = [str(f) for f in root.rglob("*.parquet") if f.parts[-3].split("=")[1] < "2022"]
    cols = [
        "logical_transaction_id",
        "transaction_code",
        "is_derivative",
        "insider_cik",
        "issuer_cik",
        "is_officer",
        "is_director",
        "accepted_at",
        "transaction_date",
        "shares",
        "shares_owned_after",
        "ownership_type",
        "footnote_text",
        "form_type",
        "filing_aff10b5_one",
    ]
    d = (
        ds.dataset(files, format="parquet")
        .to_table(
            columns=cols,
            filter=ds.field("accepted_at") < pa.scalar(CUT, type=pa.timestamp("us", tz="UTC")),
        )
        .to_pandas()
    )
    d = d[d.form_type.isin(["4", "4/A", "5", "5/A"]) & (d.is_officer | d.is_director)]
    d = d.sort_values("accepted_at").drop_duplicates("logical_transaction_id", keep="first")
    d["when"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d = d[d.when.between("2005-06-01", "2021-12-31")]
    d["known"] = d.accepted_at.dt.tz_localize(None)
    d["month"] = d.when.dt.year * 12 + d.when.dt.month - 1
    return d


def cases(d: pd.DataFrame, years: int) -> pd.DataFrame:
    """One row a person, company and month in which the habit was due."""
    s = d[(d.transaction_code == "S") & ~d.is_derivative.astype(bool)].copy()
    s["plan"] = s.footnote_text.fillna("").astype(str).str.contains("10b5", case=False)
    key = ["insider_cik", "issuer_cik"]
    sold = (
        s.groupby(key + ["month"])
        .agg(known=("known", "min"), left=("shares_owned_after", "last"), plan=("plan", "max"))
        .reset_index()
    )
    due = sold.copy()
    due["month"] += 12
    for back in range(2, years + 1):
        older = sold[key + ["month"]].copy()
        older["month"] += 12 * back
        due = due.merge(older, on=key + ["month"])
    due = due[(due.month >= FIRST * 12) & (due.month < (LAST + 1) * 12)]
    again = sold[key + ["month", "known"]].rename(columns={"known": "now"})
    due = due.drop(columns="known").merge(again, on=key + ["month"], how="left")
    end = pd.to_datetime(
        dict(year=due.month // 12, month=due.month % 12 + 1, day=1)
    ) + pd.offsets.MonthEnd(0)
    due["day"] = end + pd.offsets.BDay(3)
    due["sold"] = due.now.notna() & (due.now < due.day)
    # still there: any form accepted in the 200 days before the signal day
    seen = d[key + ["known"]].sort_values("known").rename(columns={"known": "last"})
    due = pd.merge_asof(due.sort_values("day"), seen, left_on="day", right_on="last", by=key)
    due["there"] = (due.day - due["last"]).dt.days <= 200
    # any sale in the last ten months (sold early this year: then silence is no silence)
    last = (
        sold[key + ["known", "month"]]
        .sort_values("known")
        .rename(columns={"known": "k", "month": "m_last"})
    )
    due = pd.merge_asof(due, last, left_on="day", right_on="k", by=key)
    due["early"] = ~due.sold & (due.month - due.m_last).between(1, 10)
    due["year"] = due.month // 12
    return due


def prices() -> tuple[pd.DataFrame, pd.DataFrame]:
    tk = pd.read_parquet(
        STORE / "sharadar/clean/tickers.parquet",
        columns=["table", "ticker", "permaticker", "category", "secfilings", "famaindustry"],
    )
    tk = tk[
        (tk["table"] == "stocks")
        & tk.category.str.contains("Common Stock", na=False)
        & tk.category.str.startswith("Domestic")
    ]
    tk["cik"] = pd.to_numeric(tk.secfilings.str.extract(r"CIK=(\d+)")[0])
    src = ds.dataset(str(STORE / "sharadar/clean/stocks.parquet"))
    typ = src.schema.field("date").type
    lo, hi = pd.Timestamp("2007-12-01"), pd.Timestamp("2022-01-01")
    lim = [
        pa.scalar(x.to_pydatetime() if pa.types.is_timestamp(typ) else x.date(), type=typ)
        for x in (lo, hi)
    ]
    p = src.to_table(
        columns=["ticker", "date", "closeadj", "closeunadj", "close", "volume"],
        filter=(ds.field("date") >= lim[0])
        & (ds.field("date") < lim[1])
        & ds.field("ticker").isin(tk.ticker.unique().tolist()),
    ).to_pandas()
    p["date"] = pd.to_datetime(p.date)
    p["dollars"] = p.close * p.volume
    p["m"] = p.date.dt.year * 12 + p.date.dt.month - 1
    g = p.sort_values(["ticker", "date"]).groupby(["ticker", "m"])
    month = g.agg(
        adj=("closeadj", "last"),
        raw=("closeunadj", "last"),
        dollars=("dollars", "median"),
        n=("dollars", "size"),
    ).reset_index()
    month = month.merge(tk[["ticker", "cik", "famaindustry"]], on="ticker")
    month = month.sort_values("dollars", ascending=False).drop_duplicates(["cik", "m"])
    return month, tk


def describe(name: str, c: pd.DataFrame, month: pd.DataFrame) -> pd.DataFrame:
    print(f"\n== {name}")
    silent = c[~c.sold & c.there & ~c.early]
    t = pd.DataFrame(
        {
            "due": c.groupby("year").size(),
            "sold again": c[c.sold].groupby("year").size(),
            "silent": silent.groupby("year").size(),
            "gone or unseen": c[~c.sold & ~c.there].groupby("year").size(),
            "sold early": c[c.early].groupby("year").size(),
            "silent company-months": silent.drop_duplicates(["issuer_cik", "month"])
            .groupby("year")
            .size(),
            "silent companies": silent.groupby("year").issuer_cik.nunique(),
        }
    )
    print(t.fillna(0).astype(int).to_string())
    print(
        f"plan named in an older sale: silent {silent.plan.mean():.2f}, sold again {c[c.sold].plan.mean():.2f}"
    )
    print(f"nothing left by the last form: silent {(silent.left.fillna(1) <= 0).mean():.3f}")
    print("silent by calendar month", silent.groupby(silent.month % 12 + 1).size().to_dict())
    return silent


def traits(c: pd.DataFrame, silent: pd.DataFrame, month: pd.DataFrame) -> pd.DataFrame:
    w = month.pivot_table(index="m", columns="cik", values="adj")
    raw = month.set_index(["cik", "m"])[["raw", "dollars", "famaindustry"]]
    past12 = w / w.shift(12) - 1
    past1 = w / w.shift(1) - 1
    liquid = month[(month.dollars > 1e6) & (month.raw >= 5)][["cik", "m"]]
    ok = pd.Series(True, index=pd.MultiIndex.from_frame(liquid))
    rank12 = past12.stack().rename("v")
    rank12 = rank12[rank12.index.isin(ok.index.swaplevel())].groupby(level=0).rank(pct=True)
    rank1 = past1.stack()
    rank1 = rank1[rank1.index.isin(ok.index.swaplevel())].groupby(level=0).rank(pct=True)

    def fill(x: pd.DataFrame) -> pd.DataFrame:
        x = x.assign(cik=pd.to_numeric(x.issuer_cik)).drop_duplicates(["cik", "month"])
        x = x.join(raw, on=["cik", "month"])
        idx = pd.MultiIndex.from_arrays([x.month, x.cik])
        return x.assign(r12=rank12.reindex(idx).to_numpy(), r1=rank1.reindex(idx).to_numpy())

    a, b = fill(silent), fill(c[c.sold])
    both = set(zip(b.cik, b.month, strict=False))
    a["alone"] = [k not in both for k in zip(a.cik, a.month, strict=False)]
    print(
        f"company-months with a price {a.raw.notna().mean():.2f}; over 1m dollars a day and 5 dollars {((a.dollars > 1e6) & (a.raw >= 5)).mean():.2f}; over 10m {(a.dollars > 1e7).mean():.2f}; over 50m {(a.dollars > 5e7).mean():.2f}"
    )
    print(f"silent, and nobody else with the habit sold that month: {a.alone.mean():.2f}")
    for lab, x in (("silent", a), ("silent alone", a[a.alone]), ("sold again", b)):
        print(
            f"{lab:13s} place among liquid shares BEFORE the signal: 12 months {x.r12.mean():.2f}, last month {x.r1.mean():.2f};"
            f" in the weakest third of 12 months {(x.r12 < 1 / 3).mean():.2f}, strongest {(x.r12 > 2 / 3).mean():.2f}"
        )
    fit = a[a.alone & (a.dollars > 1e6) & (a.raw >= 5)]
    held = pd.Series(
        {
            m: fit[fit.month.between(m - 2, m)].cik.nunique()
            for m in range(FIRST * 12 + 2, (LAST + 1) * 12)
        }
    )
    print(
        "companies held at once (three months each): low %d, middle %d, high %d"
        % (held.min(), held.median(), held.max())
    )
    print(
        f"largest share of one industry in all cases {fit.famaindustry.value_counts(normalize=True).iloc[0]:.2f}"
    )
    return fit


def swing(fit: pd.DataFrame, month: pd.DataFrame, draws: int = 40) -> None:
    """Books of OTHER companies dealt by lot: same months, same tenth of dollars traded, same industry group."""
    rng = np.random.default_rng(13)
    w = month.pivot_table(index="m", columns="cik", values="adj")
    ret = (w / w.shift(1) - 1).clip(-0.9, 2.0)
    u = month[(month.dollars > 1e6) & (month.raw >= 5)].copy()
    u["tenth"] = u.groupby("m").dollars.rank(pct=True).mul(10).clip(upper=9.999).astype(int)
    u["next"] = ret.shift(-1).stack().reindex(pd.MultiIndex.from_arrays([u.m, u.cik])).to_numpy()
    like = u.groupby(["m", "tenth"]).next.mean()
    signal = set(zip(fit.cik, fit.month, strict=False))
    pool = {
        k: g.cik.to_numpy()
        for k, g in u[[k not in signal for k in zip(u.cik, u.m, strict=False)]].groupby(
            ["m", "tenth"]
        )
    }
    place = u.set_index(["cik", "m"]).tenth
    f = fit.join(place, on=["cik", "month"]).dropna(subset=["tenth"])
    nxt = u.set_index(["m", "cik"]).next
    tenth = u.set_index(["m", "cik"]).tenth
    out = []
    for _ in range(draws):
        pick = [
            (m, rng.choice(pool[(m, t)]))
            for m, t in zip(f.month, f.tenth, strict=False)
            if (m, t) in pool
        ]
        rows = pd.DataFrame(
            [(m + h, c) for m, c in pick for h in range(3)], columns=["m", "cik"]
        ).drop_duplicates()
        i = pd.MultiIndex.from_frame(rows)
        rows["r"] = nxt.reindex(i).to_numpy()
        rows["l"] = like.reindex(
            pd.MultiIndex.from_arrays([rows.m, tenth.reindex(i).to_numpy()])
        ).to_numpy()
        lead = (rows.r - rows.l).groupby(rows.m).mean().dropna()
        out.append(lead.std() * np.sqrt(12))
    s = float(np.median(out))
    yrs = LAST - FIRST + 1
    print(
        f"\n== swing of a book dealt by lot against like shares: {100 * s:.1f}% a year (middle of {draws} books)"
    )
    from math import erf

    for factor in (1.0, 1.5):
        err = factor * s / np.sqrt(yrs)
        for size in (0.052, 0.026, 0.013):
            net = size - 0.006
            p = 0.5 * (1 + erf((net / err - 1.96) / np.sqrt(2)))
            print(
                f"swing times {factor}: error {100 * err:.1f} points; before cost {100 * size:.1f}, after 0.6 cost {100 * net:.1f}:"
                f" seen at two errors in {100 * p:.0f} of 100; ratio of the lead {net / (factor * s):.2f}"
            )


def source_rule(c: pd.DataFrame, month: pd.DataFrame) -> None:
    """Hong and Li count everybody as silent who does not sell in the month, also who sold earlier or left.

    Added after the outside reader had shown that the strict count keeps a sixth of the source's cases.
    """
    print(
        "\n== the source's own rule (habit of two years, no sale in the month, nothing else asked)"
    )
    wide = c[~c.sold].assign(cik=lambda x: pd.to_numeric(x.issuer_cik))
    wide = wide.drop_duplicates(["cik", "month"])
    raw = month.set_index(["cik", "m"])[["raw", "dollars"]]
    wide = wide.join(raw, on=["cik", "month"])
    fit = wide[(wide.dollars > 1e6) & (wide.raw >= 5)]
    held = pd.Series(
        {
            m: fit[fit.month.between(m - 2, m)].cik.nunique()
            for m in range(FIRST * 12 + 2, (LAST + 1) * 12)
        }
    )
    print(f"person-months {(~c.sold).sum()}, company-months {len(wide)}, liquid {len(fit)}")
    print(
        f"companies held at once: low {held.min()}, middle {held.median():.0f}, high {held.max()}"
    )
    swing(fit, month, draws=8)


def main() -> None:
    d = trades()
    print("forms opened up to", d.known.max().date())
    month, _ = prices()
    fits = {}
    for years in (2, 3):
        c = cases(d, years)
        silent = describe(f"habit of {years} years", c, month)
        fits[years] = traits(c, silent, month)
    swing(fits[2], month)
    source_rule(cases(d, 2), month)


if __name__ == "__main__":
    main()
