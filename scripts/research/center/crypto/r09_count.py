# ruff: noqa: E501, B905
"""crypto-r09: count of funding stamps by size. No price is read, only dollars traded (to 2024).

    python r09_count.py     -> notes/crypto-r09_count.txt, <store>/nl_results/center/crypto/r09/stamps.parquet
"""
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
RAW = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"
DEV = STORE / "nl_results/crypto_base/dev"
OUT = STORE / "nl_results/center/crypto/r09"
NOTE = ROOT / "docs/research/center/departments/crypto/notes/crypto-r09_count.txt"
SIZES = (0.001, 0.002, 0.003, 0.005, 0.01)


def stamps() -> pd.DataFrame:
    parts = []
    for d in sorted(RAW.iterdir()):
        for f in sorted(d.glob("*.zip")):
            with zipfile.ZipFile(f) as z:
                t = pd.read_csv(z.open(z.namelist()[0]))
            t.columns = ["ms", "hours", "rate"]
            parts.append(t.assign(symbol=d.name))
    t = pd.concat(parts, ignore_index=True)
    at = pd.to_datetime(t.ms, unit="ms")
    t["stamp"] = at.dt.round("1h")
    t["late_s"] = (at - t.stamp).dt.total_seconds()
    raw_rows = len(t)
    t["plain"] = t.symbol.str.replace(r"(SETTLED\d*)+$", "", regex=True)
    t["copy"] = t.symbol != t.plain
    t = t.sort_values(["plain", "stamp", "copy", "ms"]).drop_duplicates(["plain", "stamp"])
    t.attrs["raw"] = raw_rows
    return t.reset_index(drop=True)


def dollars(t: pd.DataFrame) -> pd.DataFrame:
    """quote volume of the five minutes before and after and of the 24 hours before, to 2024."""
    names = json.loads((DEV / "um_5/done.json").read_text())["names"]
    q = np.load(DEV / "um_5/quote.npy", mmap_mode="r")
    n = q.shape[1]
    start = pd.Timestamp("2020-01-01")
    assert len(names) == q.shape[0], (len(names), q.shape)
    t["before5"] = t["after5"] = t["day"] = np.nan
    pos = ((t.stamp - start) / pd.Timedelta("5min")).to_numpy()
    big = (t.rate.abs() >= 0.001) & (t.stamp < "2025-01-01") & (pos > 288) & (pos < n - 1)
    by = t[big].groupby("plain").groups
    for i, name in enumerate(names):
        s = name.split("/")[0]
        rows = by.get(s)
        if rows is None:
            continue
        x = np.nan_to_num(np.asarray(q[i], dtype=np.float64))
        c = np.r_[0.0, x.cumsum()]
        p = pos[rows].astype(int)
        day = c[p] - c[p - 288]
        ok = day > np.nan_to_num(t.loc[rows, "day"].to_numpy(), nan=-1)
        r = rows[ok]
        t.loc[r, "day"], t.loc[r, "before5"], t.loc[r, "after5"] = day[ok], x[p - 1][ok], x[p][ok]
    return t


def table(x: pd.DataFrame, s: int) -> pd.DataFrame:
    def cell(g: pd.DataFrame) -> str:
        return f"{len(g)}/{g.date.nunique()}/{g.plain.nunique()}"
    return pd.DataFrame({f"{z:.1%}": {y: cell(g[s * g.rate >= z]) for y, g in x.groupby("year")} for z in SIZES})


def main() -> None:
    t = stamps()
    raw = t.attrs["raw"]
    t["prev"] = t.groupby("plain").rate.shift()
    t = dollars(t)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_parquet(OUT / "stamps.parquet", index=False)
    t["year"], t["date"] = t.stamp.dt.year, t.stamp.dt.date
    t["can"] = (t.day >= 1e6) & (t.before5 >= 1e5)
    lines = []

    def say(*a):
        lines.append(" ".join(str(x) for x in a))

    say("crypto-r09, funding stamps, all USDT perpetuals of the archive. No price read.")
    say(f"rows {raw}, without copies {len(t)}, contracts {t.plain.nunique()}, first {t.stamp.min()}, last {t.stamp.max()}")
    say("seconds after the full hour, quantiles 50, 99, 99.9, max:", t.late_s.quantile([.5, .99, .999, 1]).round(3).tolist(), "min", t.late_s.min())
    say("rows by year and interval in hours\n" + pd.crosstab(t.year, t.hours).to_string())
    for lab, part in (("2021 to 2024", t[t.year.between(2021, 2024)]), ("2025 and 2026, counted only", t[t.year >= 2025])):
        say(f"\n== {lab}")
        for z in SIZES:
            for sign, m in (("all", part.rate.abs() >= z), ("negative", part.rate <= -z), ("positive", part.rate >= z)):
                x = part[m]
                if x.empty:
                    continue
                again = ((x.prev.abs() >= z) & (np.sign(x.prev) == np.sign(x.rate))).mean()
                say(f"|rate| >= {z:.1%} {sign:9s} stamps {len(x):6d} days {x.date.nunique():4d} contracts {x.plain.nunique():4d}"
                    f"  top10 contracts {x.plain.value_counts().head(10).sum() / len(x):.0%} top10 days {x.date.value_counts().head(10).sum() / len(x):.0%}"
                    f"  same at the stamp before {again:.0%}  mean |rate| {x.rate.abs().mean():.2%} median {x.rate.abs().median():.2%}")
        for sign, s in (("negative", -1), ("positive", 1)):
            g = table(part, s)
            say(f"{sign}: stamps/days/contracts by year\n" + g.to_string())
            g = pd.DataFrame({f"{z:.1%}": part[s * part.rate >= z].groupby("hours").size() for z in SIZES}).fillna(0).astype(int)
            say(f"{sign}: by interval\n" + g.to_string())
    d = t[t.year.between(2021, 2024)]
    say("\n== 2021 to 2024, dollars traded")
    for z in SIZES:
        for sign, m in (("all", d.rate.abs() >= z), ("negative", d.rate <= -z), ("positive", d.rate >= z)):
            x = d[m]
            y = x[x.can]
            say(f"|rate| >= {z:.1%} {sign:9s} with bars {x.day.notna().mean():.0%}, can be traded: stamps {len(y):5d} days {y.date.nunique():4d} contracts {y.plain.nunique():4d}"
                f" | five minutes before, thousand USD, 10/50/90%: {(y.before5.quantile([.1, .5, .9]) / 1e3).round().tolist()} after: {(y.after5.quantile([.1, .5, .9]) / 1e3).round().tolist()}")
    y = d[d.can]
    say("tradable, by year: stamps/days/contracts")
    for sign, s in (("negative", -1), ("positive", 1)):
        g = table(y, s)
        say(sign + "\n" + g.to_string())
    NOTE.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
