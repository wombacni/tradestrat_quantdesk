"""Zenodo record 7789601 (index changes, provenance unstated): tidy tables and the cross-check.

The set is **cross-check only, not to be used as a source**. The comparison is with the desk's own
membership files in ``<store>/meta`` (intervals ``ticker, start, end``, end exclusive).
"""

from __future__ import annotations

import json
import re

import common
import openpyxl
import pandas as pd

DS = "index_changes_zenodo"
NDX = "NASDAQ 100 Component Changes 1995 - 2023.xlsx"
SPX = "S&P 500 Composition Changes 1970 - 2023.xlsx"
MIN_PAIR_DAYS = 60


def norm(ticker) -> str | None:
    """Upper case, ``.`` as ``-``; their labels such as ``FOXA (OLD)`` are dropped."""
    if ticker is None:
        return None
    t = re.sub(r"\s*\(.*\)", "", str(ticker)).strip().upper().replace(".", "-")
    return None if t in ("", "-") else t


def _sheet(file: str, sheet: str) -> list[tuple]:
    wb = openpyxl.load_workbook(common.dataset_dir(DS) / "raw" / file, read_only=True,
                                data_only=True)
    return list(wb[sheet].iter_rows(values_only=True))


def parse_changes(rows: list[tuple]) -> pd.DataFrame:
    """Change list with two ``Ticker`` columns (added, removed) and one date column."""
    head = None
    for r in rows[:10]:
        cells = [str(c).strip() if c else "" for c in r]
        tick = [j for j, c in enumerate(cells) if c == "Ticker"]
        date = [j for j, c in enumerate(cells)
                if re.match(r"(Change\s+)?Date|Year/Quarter", c)]
        if len(tick) >= 2 and date:
            head = r
            break
    if head is None:
        return pd.DataFrame()
    a, b, d = tick[0], tick[1], date[0]
    out = [(r[d], norm(r[a]), norm(r[b])) for r in rows[rows.index(head) + 1:]
           if len(r) > max(a, b, d) and r[d] is not None and (norm(r[a]) or norm(r[b]))]
    df = pd.DataFrame(out, columns=["date_text", "added", "removed"])
    df["date"] = pd.to_datetime(df.date_text.map(lambda v: v if hasattr(v, "year") else None))
    df["date_text"] = df.date_text.astype(str)
    return df


def parse_composition(rows: list[tuple]) -> pd.DataFrame:
    """Matrix sheet (ticker rows, date columns, ``X`` = member) -> ``date, ticker``."""
    head = next(i for i, r in enumerate(rows[:10]) if r and r[0] == "Ticker")
    cols = [(j, c) for j, c in enumerate(rows[head]) if hasattr(c, "year")]
    out = [(pd.Timestamp(c), norm(r[0])) for r in rows[head + 1:] if norm(r[0])
           for j, c in cols if j < len(r) and str(r[j]).strip().upper() == "X"]
    df = pd.DataFrame(out, columns=["date", "ticker"])
    return df.drop_duplicates().sort_values(["date", "ticker"]).reset_index(drop=True)


def clean() -> None:
    lists = []
    for f in sorted((common.dataset_dir(DS) / "raw").glob("*.xlsx")):
        wb = openpyxl.load_workbook(f, read_only=True)
        names = wb.sheetnames
        wb.close()
        for s in names:
            if re.search(r"Changes|Details", s) and s != "Changes N":
                p = parse_changes(_sheet(f.name, s))
                if len(p):
                    lists.append(p.assign(file=f.name))
    common.save_clean(pd.concat(lists, ignore_index=True), DS, "changes")
    for file, sheet, name in ((NDX, "Composition Summary", "ndx100_month_end"),
                              (SPX, "SP 500 Summary Sheet", "sp500_month_end")):
        common.save_clean(parse_composition(_sheet(file, sheet)), DS, name)


def theirs_daily(comp: pd.DataFrame, changes: pd.DataFrame, days: pd.DatetimeIndex
                 ) -> dict[pd.Timestamp, set]:
    """Their members on each day: the latest composition, with later changes undone going back.

    A change dated ``d`` holds from ``d`` on, as in the desk's files.
    """
    anchor = comp.date.max()
    members = set(comp.loc[comp.date == anchor, "ticker"])
    ch = changes.dropna(subset=["date"])
    ch = ch[ch.date <= anchor].sort_values("date", ascending=False, kind="stable")
    events = list(ch[["date", "added", "removed"]].itertuples(index=False))
    out, k = {}, 0
    for day in sorted(days[days <= anchor], reverse=True):
        while k < len(events) and events[k].date > day:
            e = events[k]
            if isinstance(e.added, str):
                members.discard(e.added)
            if isinstance(e.removed, str):
                members.add(e.removed)
            k += 1
        out[day] = set(members)
    return out


def desk_daily(m: pd.DataFrame, days) -> dict[pd.Timestamp, set]:
    t = m.ticker.map(norm).to_numpy()
    s = pd.to_datetime(m.start).to_numpy()
    e = pd.to_datetime(m.end).fillna(pd.Timestamp("2100-01-01")).to_numpy()
    return {d: set(t[(s <= d.to_datetime64()) & (d.to_datetime64() < e)]) for d in days}


def same_days_pairs(a: dict, b: dict) -> dict:
    """Their symbol -> desk symbol, where each is missing on the other side on exactly the same
    days (at least ``MIN_PAIR_DAYS``): almost always one company under two symbols."""
    theirs: dict[str, list] = {}
    mine: dict[str, list] = {}
    for day in sorted(set(a) & set(b)):
        for t in a[day] - b[day]:
            theirs.setdefault(t, []).append(day)
        for t in b[day] - a[day]:
            mine.setdefault(t, []).append(day)
    by_days: dict[tuple, list] = {}
    for t, days in mine.items():
        by_days.setdefault(tuple(days), []).append(t)
    out = {}
    for t, days in theirs.items():
        match = by_days.get(tuple(days), [])
        if len(days) >= MIN_PAIR_DAYS and len(match) == 1:
            out[t] = match[0]
    return out


def compare(a: dict, b: dict, rename: dict | None = None) -> tuple[dict, pd.DataFrame]:
    """``a`` theirs, ``b`` desk. Share = member-days in both / member-days in either."""
    rename = rename or {}
    rows, both, either = [], 0, 0
    for day in sorted(set(a) & set(b)):
        x = {rename.get(t, t) for t in a[day]}
        y = {rename.get(t, t) for t in b[day]}
        rows += [(day.year, t, "only_zenodo") for t in x - y]
        rows += [(day.year, t, "only_desk") for t in y - x]
        both += len(x & y)
        either += len(x | y)
    d = pd.DataFrame(rows, columns=["year", "ticker", "side"])
    d = d.value_counts(["year", "side", "ticker"]).rename("days").reset_index()
    years = {}
    for year in sorted({k.year for k in set(a) & set(b)}):
        days = [k for k in set(a) & set(b) if k.year == year]
        x = sum(len({rename.get(t, t) for t in a[k]} & {rename.get(t, t) for t in b[k]})
                for k in days)
        y = sum(len({rename.get(t, t) for t in a[k]} | {rename.get(t, t) for t in b[k]})
                for k in days)
        g = d[d.year == year]
        years[int(year)] = {"agree": round(x / y, 4),
                            "names_only_zenodo": int((g.side == "only_zenodo").sum()),
                            "names_only_desk": int((g.side == "only_desk").sum())}
    return {"from": str(min(set(a) & set(b)).date()), "to": str(max(set(a) & set(b)).date()),
            "member_day_agreement": round(both / either, 4), "by_year": years}, d


def change_events(mine: pd.DataFrame, theirs: pd.DataFrame, lo, hi, window: int = 7) -> dict:
    """Desk adds and removals that have the same ticker in their list within ``window`` days."""
    out = {}
    for side, col in (("added", "start"), ("removed", "end")):
        d = mine.assign(t=mine.ticker.map(norm), when=pd.to_datetime(mine[col]))
        d = d[(d.when > lo) & (d.when <= hi)]
        z = theirs.dropna(subset=[side, "date"])
        z = z[(z.date > lo) & (z.date <= hi)]
        hit = sum(bool(((z[side] == r.t) & ((z.date - r.when).abs().dt.days <= window)).any())
                  for r in d.itertuples())
        back = sum(bool(((d.t == getattr(r, side))
                         & ((d.when - r.date).abs().dt.days <= window)).any())
                   for r in z.itertuples())
        out[side] = {"desk_events": len(d), "found_in_zenodo": hit, "zenodo_events": len(z),
                     "found_in_desk": back}
    return out


def check() -> None:
    root = common.ext_root().parent
    etf = pd.read_parquet(common.ext_root() / "etf_daily" / "clean" / "daily.parquet")
    etf = etf.reset_index()
    sessions = pd.DatetimeIndex(etf.loc[etf.ticker == "SPY", "date"].sort_values())
    changes = common.read_clean(DS, "changes")
    res: dict = {"change_rows_by_file": changes.file.value_counts().to_dict()}
    for key, file, comp_name, csv, start in (
            ("ndx100", NDX, "ndx100_month_end", "ndx100_membership.csv", "2007-02-01"),
            ("sp500", SPX, "sp500_month_end", "sp500_membership.csv", "1996-01-02")):
        comp = common.read_clean(DS, comp_name)
        mine = pd.read_csv(root / "meta" / csv)
        ch = changes[changes.file == file]
        days = sessions[(sessions >= start) & (sessions <= comp.date.max())]
        a = theirs_daily(comp, ch, days)
        b = desk_daily(mine, days)
        summary, diff = compare(a, b)
        pairs = same_days_pairs(a, b)
        mapped, _ = compare(a, b, pairs)
        common.save_clean(diff, DS, f"{key}_disagreements")
        # their matrix against their own change list, at month ends
        own = []
        for d, g in comp.groupby("date"):
            i = days.searchsorted(d, side="right") - 1
            if d >= pd.Timestamp(start) and i >= 0:
                x, y = set(g.ticker), a[days[i]]
                own.append(len(x & y) / len(x | y))
        summary["symbol_pairs"] = pairs
        summary["agreement_after_pairing_symbols"] = mapped["member_day_agreement"]
        summary["agreement_after_pairing_by_year"] = {
            y: v["agree"] for y, v in mapped["by_year"].items()}
        summary["their_matrix_vs_their_change_list_month_ends"] = round(
            float(pd.Series(own).mean()), 4)
        summary["median_member_count"] = {
            "zenodo": int(pd.Series([len(v) for v in a.values()]).median()),
            "desk": int(pd.Series([len(v) for v in b.values()]).median())}
        summary["change_events_within_7d"] = change_events(mine, ch, pd.Timestamp(start),
                                                           comp.date.max())
        summary["most_days_disagreed"] = (
            diff.groupby(["ticker", "side"]).days.sum().sort_values(ascending=False)
            .head(30).reset_index().values.tolist())
        res[key] = summary
    out = common.dataset_dir(DS) / "clean" / "checks.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, default=str))
