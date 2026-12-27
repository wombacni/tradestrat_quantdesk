# ruff: noqa: E501
"""Unemployment vintages of the Dallas Fed's real-time OECD database (store: ext/macro_vintages/dallas_fed), read into one table.

Each file: rows = quarters (columns Q and Y), columns = vintages, named by the month in which the OECD's Main Economic Indicators
issue came out (the middle month of a quarter). Values are quarterly. For every quarter the FIRST vintage that shows it gives the
first print. Only the vintage month is known, so a value counts from the last day of the FOLLOWING month (rule fixed by the lead).
A quarter that is already history in the first vintage on file carries that vintage's date: later than its true release, never earlier.
No value is printed; `python vint_data.py` writes the clean table to the store and prints counts only."""

import lib
import numpy as np
import pandas as pd
import vint_xls

SRC = lib.STORE / "ext/macro_vintages/dallas_fed"
FILES = {"Australia": "aul", "Austria": "aus", "Belgium": "bel", "Canada": "can", "France": "fra", "Germany": "ger", "Italy": "ita", "Japan": "jap", "South Korea": "kor",
         "Mexico": "mex", "Netherlands": "net", "New Zealand": "new", "Norway": "nor", "Spain": "spa", "Sweden": "swe", "Switzerland": "swi", "Turkey": "tur", "Britain": "uk"}


def sheet(code):
    (s,) = [x for x in vint_xls.read(SRC / f"raw/{code}unemp.xls").values() if x]
    return s


def vintages(country):
    """Long table: quarter, vintage month, value."""
    s = sheet(FILES[country])
    cols = {c: pd.Timestamp("1899-12-30") + pd.Timedelta(days=v) for (r, c), v in s.items() if r == 3 and isinstance(v, float)}
    rows = {r: pd.Period(year=int(s[r, 2]), quarter=int(s[r, 1]), freq="Q") for (r, c) in s if c == 2 and r > 3 and isinstance(s[r, 2], float)}
    out = [(rows[r], cols[c], v) for (r, c), v in s.items() if r in rows and c in cols and isinstance(v, float)]
    d = pd.DataFrame(out, columns=["quarter", "vintage", "value"]).sort_values(["vintage", "quarter"]).reset_index(drop=True)
    d["quarter"] = pd.PeriodIndex(d.quarter, freq="Q")
    return d


def usable(vintage):
    return vintage + pd.offsets.MonthEnd(2)  # Feb issue -> 31 March


def first_prints(d):
    f = d.drop_duplicates("quarter", keep="first").sort_values("quarter").reset_index(drop=True)
    return f.assign(available=usable(pd.DatetimeIndex(f.vintage)))


def main():
    rows, tab = [], []
    for c in FILES:
        d = vintages(c)
        assert (d.quarter.dt.start_time <= d.vintage).all(), c  # no quarter later than its issue
        f = first_prints(d)
        lag = (f.vintage - f.quarter.dt.end_time).dt.days
        issues = pd.DatetimeIndex(sorted(d.vintage.unique()))
        gap = pd.Series(np.diff(issues.to_period("Q").asi8))
        # revisions: next issue's value for the same quarter against the first print
        n = d.merge(f[["quarter", "vintage", "value"]], on="quarter", suffixes=("", "_first"))
        nx = n[n.vintage > n.vintage_first].drop_duplicates("quarter")
        rows.append({"country": c, "first issue": str(issues[0].date())[:7], "last issue": str(issues[-1].date())[:7], "issues": len(issues), "missing issues": int((gap - 1).sum()), "quarters": len(f),
                     "first quarter": str(f.quarter.iloc[0]), "last quarter": str(f.quarter.iloc[-1]), "missing quarters": int((f.quarter.iloc[-1] - f.quarter.iloc[0]).n + 1 - len(f)),
                     "first prints dated to history": int((lag > 270).sum()), "median lag days": lag[lag <= 270].median(), "revised in next issue": round(float((nx.value != nx.value_first).mean()), 2),
                     "revised by 0.5 or more": int(((nx.value - nx.value_first).abs() >= .5).sum())})
        tab.append(f.assign(country=c, quarter=f.quarter.astype(str)))
        s = sheet(FILES[c])
        notes = [(str(pd.Timestamp("1899-12-30") + pd.Timedelta(days=s[3, k[1]]))[:7] if isinstance(s.get((3, k[1])), float) else "", v.strip()) for k, v in sorted(s.items()) if k[0] in (1, 2) and k[1] > 2 and isinstance(v, str) and v.strip()]
        print(c, "| notes:", notes)
    (SRC / "clean").mkdir(exist_ok=True)
    pd.concat(tab)[["country", "quarter", "vintage", "available", "value"]].to_parquet(SRC / "clean/first_prints.parquet", index=False)
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    pd.set_option("display.width", 320)
    main()
