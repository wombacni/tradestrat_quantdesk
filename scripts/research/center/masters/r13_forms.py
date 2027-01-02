# ruff: noqa: E501
"""Round masters-r13: one clean table of insiders' forms, 2006 to 2021, into the scratch folder. No price, no return.

What is kept: every transaction line of Form 4 filed by an officer or director (the file has no Form 5), first version only,
with the minute it was accepted, in New York time. What is made: one person for each line (joint filings have several owners;
the first who is an officer or director counts, so a trade is never counted twice), and flags read out of the footnote:
plan (10b5-1) with the day of adoption where the text gives it, sale for tax at vesting, gift inside the family or to charity.

Nothing accepted after 2021 is opened: later folders are not listed, and the owners' table, which is not sorted by time, is
read only for filing numbers of the lines already kept.

    python r13_forms.py <scratch>/build          writes forms.parquet there and prints the breaking question "is the file whole?"
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

RAW = Path(os.environ["QUANTDESK_STORE"]) / "ext/sec_insider_trading/raw/data"
CUT = dt.datetime(2022, 1, 1, tzinfo=dt.UTC)
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
COLS = ["accession_number", "logical_transaction_id", "form_type", "accepted_at", "issuer_cik", "insider_cik", "reporting_owner_ciks",
        "is_director", "is_officer", "is_ten_percent_owner", "officer_title", "reporting_owner_count", "transaction_date", "transaction_code",
        "acquired_disposed", "shares", "price", "shares_owned_after", "ownership_type", "indirect_ownership_nature", "is_derivative",
        "conversion_or_exercise_price", "underlying_shares", "expiration_date", "footnote_text"]


def flags(f: pd.Series) -> pd.DataFrame:
    """Words of the footnote. Also used by the examples in r13_signs.py."""
    t = f.fillna("").astype(str).str.lower()
    plan = t.str.contains("10b5", regex=False) | t.str.contains("10b-5", regex=False)
    when = t.where(plan, "").str.extract(
        rf"(?:adopted|entered into|established|dated|dated as of)[^.;]{{0,80}}?((?:{MONTHS})\s+\d{{1,2}},?\s+\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}})")[0]
    return pd.DataFrame({
        "plan": plan,
        "adopted": pd.to_datetime(when.str.replace(",", "", regex=False), errors="coerce", format="mixed"),
        "tax": t.str.contains(r"withh|tax (?:obligation|liabilit)|sell[- ]to[- ]cover|sold to cover|cover (?:the )?tax|satisfy (?:the )?tax", regex=True),
        "family": t.str.contains(r"trust|family|grat\b|estate plan|spouse|children|partnership|no consideration.{0,40}transfer", regex=True),
        "charity": t.str.contains(r"charit|foundation|donat|donor", regex=True),
    }, index=f.index)


def owners(need: set[str]) -> pd.DataFrame:
    """Role of each owner of the joint filings, asked for by filing number only."""
    src = ds.dataset([str(x) for x in (RAW / "owners").rglob("*.parquet")], format="parquet")
    o = src.to_table(columns=["accession_number", "reporting_owner_index", "reporting_owner_cik", "is_director", "is_officer", "officer_title"],
                     filter=ds.field("accession_number").isin(pa.array(sorted(need)))).to_pandas()
    o = o[(o.is_director | o.is_officer) & o.reporting_owner_cik.notna()]
    return o.sort_values("reporting_owner_index").drop_duplicates("accession_number").set_index("accession_number")


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for year in range(2006, 2022):
        files = sorted(str(x) for x in (RAW / f"transactions/knowledge_year={year}").rglob("*.parquet"))
        d = ds.dataset(files, format="parquet").to_table(columns=COLS, filter=ds.field("accepted_at") < pa.scalar(CUT, type=pa.timestamp("us", tz="UTC"))).to_pandas()
        raw = len(d)
        d = d[d.is_officer | d.is_director]
        d = pd.concat([d.drop(columns="footnote_text"), flags(d.footnote_text)], axis=1)
        d["known"] = d.accepted_at.dt.tz_convert("America/New_York").dt.tz_localize(None)
        d["when"] = pd.to_datetime(d.transaction_date, errors="coerce")
        d["expiry"] = pd.to_datetime(d.expiration_date, errors="coerce")
        parts.append(d.drop(columns=["accepted_at", "transaction_date", "expiration_date"]))
        print(year, "lines", raw, "by officers or directors", len(d), flush=True)
    d = pd.concat(parts, ignore_index=True).sort_values("known", kind="stable")
    both = d.logical_transaction_id.duplicated().mean()
    d = d.drop_duplicates("logical_transaction_id", keep="first")
    joint = d.insider_cik.isna()
    o = owners(set(d.accession_number[joint]))
    d["person"] = d.insider_cik
    for a, b in (("person", "reporting_owner_cik"), ("is_director", "is_director"), ("is_officer", "is_officer"), ("officer_title", "officer_title")):
        d.loc[joint, a] = d.accession_number[joint].map(o[b])
    lost = d.person.isna()
    d = d[~lost].copy()
    d["person"] = pd.to_numeric(d.person)
    d["cik"] = pd.to_numeric(d.issuer_cik)
    d[["is_director", "is_officer"]] = d[["is_director", "is_officer"]].astype(bool)
    bad = d.when.isna() | (d.when > d.known.dt.normalize()) | (d.when < "1995-01-01")
    d["lag"] = np.busday_count(d.when.where(~bad, d.known).dt.date.to_numpy().astype("datetime64[D]"), d.known.dt.date.to_numpy().astype("datetime64[D]"))
    d["y"] = d.known.dt.year
    print(f"\nlater versions of a line dropped {both:.3f}; joint filings {joint.mean():.3f} of lines, no officer or director found in {lost.mean():.4f}; day of trade missing, after the filing or before 1995: {bad.mean():.4f} (dropped)")
    d = d[~bad]
    w = d[~d.is_derivative]
    t = pd.DataFrame({
        "lines": d.groupby("y").size(), "persons": d.groupby("y").person.nunique(), "companies": d.groupby("y").cik.nunique(),
        "late >2 days": d.groupby("y").lag.apply(lambda x: (x > 2).mean()).round(3), "late >10": d.groupby("y").lag.apply(lambda x: (x > 10).mean()).round(3),
        "P,S no price": w[w.transaction_code.isin(["P", "S"])].groupby("y").price.apply(lambda x: (x.fillna(0) <= 0).mean()).round(3),
        "no holding left": w.groupby("y").shares_owned_after.apply(lambda x: x.isna().mean()).round(3),
        "S plan named": w[w.transaction_code == "S"].groupby("y").plan.mean().round(3), "S tax named": w[w.transaction_code == "S"].groupby("y").tax.mean().round(3),
    })
    print(t.to_string())
    m = d.groupby([d.y, d.known.dt.month]).size().unstack()
    print("\nlines by month of filing, lowest month of a year over its middle month:", (m.min(axis=1) / m.median(axis=1)).round(2).to_dict())
    days = d.groupby(d.known.dt.normalize()).size()
    wd = pd.bdate_range("2006-01-03", "2021-12-31")
    print("weekdays without any line:", int((~wd.isin(days.index)).sum()), "of", len(wd), "; US exchange holidays explain about 144")
    print("\nfiling after the trade, business days, quantiles 50 75 90 99 by code")
    print(d[d.transaction_code.isin(["P", "S", "M", "G", "F"])].groupby("transaction_code").lag.quantile([.5, .75, .9, .99]).unstack().to_string())
    code = d.groupby([d.y, "transaction_code"]).size().unstack(fill_value=0)[["P", "S", "M", "X", "F", "G", "A", "D"]]
    print("\nlines by code\n" + code.to_string())
    keep = ["accession_number", "known", "when", "lag", "cik", "person", "is_director", "is_officer", "officer_title", "transaction_code", "acquired_disposed",
            "shares", "price", "shares_owned_after", "ownership_type", "indirect_ownership_nature", "is_derivative", "conversion_or_exercise_price",
            "underlying_shares", "expiry", "plan", "adopted", "tax", "family", "charity"]
    d[keep].reset_index(drop=True).to_parquet(out / "forms.parquet")


if __name__ == "__main__":
    main()
