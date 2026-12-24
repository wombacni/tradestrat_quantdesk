"""Point-in-time members of four US indices (by fund holdings) since the end of 2015. No network.

    python scripts/data/us_smid_universe.py [--store data/store]

From 2019-09-30: Form N-PORT holdings of IWB, IWM, IJH, IJR (``ext/sec_nport_holdings``). Before:
the first holdings, with the index changes of ``ext/index_changes_zenodo`` undone (local use
only). Symbols of the date, names and company numbers come from the security master and sectors
from the SIC spans, both in ``ext/sec_fundamentals``. Writes ``ext/us_smid_universe/``:
``clean/{membership,spells}.parquet``, ``clean/symbols.csv`` (the pull list of
``alpaca_daily.py``), ``clean/checks.json``, ``provenance.jsonl``, ``QUALITY.md``. Data sheet:
``docs/research/next-level/data/us_smid_universe.md``. No return of any rule is computed.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

from quantdesk import store as store_mod  # noqa: E402
from quantdesk.providers import normalise_ticker  # noqa: E402

FUNDS = {"IWB": "Russell 1000", "IWM": "Russell 2000", "IJH": "S&P MidCap 400",
         "IJR": "S&P SmallCap 600"}
NOMINAL = {"IWB": 1000, "IWM": 2000, "IJH": 400, "IJR": 600}
CHANGE_FILES = {"IWB": "Russell 1000", "IWM": "Russell 2000", "IJH": "MidCap 400",
                "IJR": "SmallCap 600"}
FIRST = pd.Timestamp("2015-12-31")
SYMBOL = r"[A-Z]{1,5}(?:-[A-Z]{1,2})?"
MARGIN = pd.Timedelta(days=200)          # symbol ranges come from filings: their ends are soft
# share classes that no filing writes with a separator (John Wiley's A shares trade as WLY)
CLASSES = {"CWENA": "CWEN-A", "FCEA": "FCE-A", "JWA": "WLY"}


# ------------------------------------------------------------------------------ reference data
def clean_symbol(s) -> str | None:
    """Store form (``BRK-B``); anything that is not a plausible US symbol gives None."""
    if not isinstance(s, str):
        return None
    t = normalise_ticker(s.strip().replace("/", "-"))
    return t if pd.Series([t]).str.fullmatch(SYMBOL).iat[0] and t != "NONE" else None


class Master:
    """Dated symbols by CUSIP and by company number (CIK). Lookups are cached: the walk-back asks
    for the same company and day many times."""

    def __init__(self, cusips: pd.DataFrame, identifiers: pd.DataFrame):
        t = identifiers[identifiers["kind"] == "ticker"].copy()
        t["symbol"] = t["value"].map(clean_symbol)
        t = t.dropna(subset=["symbol"])
        self.by_cik: dict[int, list] = {}            # cik: [(symbol, from, to, sightings)]
        self.by_symbol: dict[str, list] = {}         # symbol: [(cik, from, to, sightings)]
        for r in zip(t["cik"].astype(int), t["symbol"], pd.to_datetime(t["valid_from"]),
                     pd.to_datetime(t["valid_to"]), t["observations"], strict=True):
            cik, sym, a, b, n = r
            self.by_cik.setdefault(cik, []).append((sym, a, b, n))
            self.by_symbol.setdefault(sym, []).append((cik, a, b, n))
        c = cusips.copy()
        c["symbol"] = c["ticker"].map(clean_symbol)
        names = c.dropna(subset=["cik"])
        self.names = dict(zip(names["cik"].astype(int), names["issuer_name"], strict=True))
        c["a"], c["b"] = pd.to_datetime(c["first_seen"]), pd.to_datetime(c["last_seen"])
        c = c.dropna(subset=["symbol", "a", "b"]).sort_values("a", kind="stable")
        self.by_cusip: dict[str, list] = {}          # cusip: [(symbol, from, to)], by start
        for r in zip(c["cusip"], c["symbol"], c["a"], c["b"], strict=True):
            self.by_cusip.setdefault(r[0], []).append(r[1:])
        self._cik: dict = {}
        self._symbol: dict = {}

    def canon(self, symbol: str, cik: int | None) -> str:
        """``BRKB`` -> ``BRK-B`` where the company's filings also write it with the separator
        (CUSIP files write share classes without one)."""
        if symbol in CLASSES:
            return CLASSES[symbol]
        if len(symbol) > 2 and "-" not in symbol and pd.notna(cik):
            dashed = f"{symbol[:-1]}-{symbol[-1]}"
            if any(r[0] == dashed for r in self.by_cik.get(int(cik), ())):
                return dashed
        return symbol

    def cik_of(self, symbol: str, day: pd.Timestamp) -> int | None:
        key = (symbol, day)
        if key not in self._cik:
            x = [r for r in self.by_symbol.get(symbol, ())
                 if r[1] - MARGIN <= day <= r[2] + MARGIN]
            self._cik[key] = int(max(x, key=lambda r: r[3])[0]) if x else None
        return self._cik[key]

    def symbol_at(self, cusip: str | None, cik: int | None, have: str | None,
                  day: pd.Timestamp) -> str | None:
        """The symbol that the security carried on ``day``; ``have`` if nothing says else."""
        key = (cusip, cik, have, day)
        if key not in self._symbol:
            self._symbol[key] = self._symbol_at(cusip, cik, have, day)
        return self._symbol[key]

    def _symbol_at(self, cusip, cik, have, day):
        g = self.by_cusip.get(cusip)
        if g:
            x = [r for r in g if r[1] <= day + pd.Timedelta(days=10) and r[2] >= day - MARGIN]
            x = [r for r in x if r[1] <= day] or x
            if x:
                return x[-1][0]
            have = have or min(g, key=lambda r: abs(r[1] - day))[0]
        x = [r for r in self.by_cik.get(cik, ()) if r[1] - MARGIN <= day <= r[2] + MARGIN]
        if x and have not in {r[0] for r in x}:
            return max(x, key=lambda r: r[3])[0]
        return have


# ----------------------------------------------------------------------------------- walk back
def change_dates(changes: pd.DataFrame) -> pd.Series:
    """Dated rows keep their day; range rows ("1/1 - 12/31/2016") get the range's end."""
    end = changes["date_text"].str.extract(r"-\s*(\d+/\d+/\d{4})")[0]
    return pd.to_datetime(changes["date"], errors="coerce").fillna(
        pd.to_datetime(end, errors="coerce"))


def clamp(changes: pd.DataFrame, anchor_day: pd.Timestamp) -> pd.DataFrame:
    """A range row whose range holds the anchor is dated at the anchor, so that the part of the
    year before the anchor is undone. Its later part finds nothing to undo."""
    start = changes["date_text"].str.extract(r"^(\d+/\d+)\s*-\s*\d+/\d+/(\d{4})")
    begin = pd.to_datetime(start[0] + "/" + start[1], format="%m/%d/%Y", errors="coerce")
    d = changes["d"].mask((begin <= anchor_day) & (changes["d"] > anchor_day), anchor_day)
    return changes.assign(d=d)


def undo(members: list[dict], changes: pd.DataFrame, after: pd.Timestamp, upto: pd.Timestamp,
         master: Master) -> tuple[list[dict], dict]:
    """Members on ``after``, given those on ``upto`` and the changes (columns ``d added removed``)
    of ``after < d <= upto``. A company is found by symbol, else by CIK (renames)."""
    cur = list(members)
    n = {"added": 0, "added_unmatched": 0, "removed": 0, "removed_present": 0,
         "removed_unknown": 0}
    x = changes[(changes["d"] > after) & (changes["d"] <= upto)]
    for d, day in x.sort_values("d", ascending=False, kind="stable").groupby("d", sort=False):
        for s in filter(None, map(clean_symbol, day["added"])):
            n["added"] += 1
            hit = next((i for i, m in enumerate(cur) if m["symbol"] == s), None)
            if hit is None:
                cik = master.cik_of(s, d)
                hit = next((i for i, m in enumerate(cur) if cik and m["cik"] == cik), None)
            if hit is None:
                n["added_unmatched"] += 1
            else:
                cur.pop(hit)
        for s in filter(None, map(clean_symbol, day["removed"])):
            n["removed"] += 1
            cik = master.cik_of(s, d - pd.Timedelta(days=30))
            if any(m["symbol"] == s for m in cur):
                n["removed_present"] += 1
                continue
            n["removed_unknown"] += cik is None
            cur.append({"symbol": s, "cik": cik, "cusip": None, "isin": None,
                        "name": master.names.get(cik), "weight": None})
    return cur, n


def relabel(members: list[dict], day: pd.Timestamp, master: Master) -> list[dict]:
    return [{**m, "symbol": master.symbol_at(m["cusip"], m["cik"], m["symbol"], day)}
            for m in members]


def walk_back(anchor: list[dict], anchor_day: pd.Timestamp, targets: list[pd.Timestamp],
              changes: pd.DataFrame, master: Master) -> tuple[dict, dict]:
    """``{target day: members}`` for targets before ``anchor_day``, and the counts per target."""
    out, counts, cur, upto = {}, {}, anchor, anchor_day
    changes = clamp(changes, anchor_day)
    for t in sorted(targets, reverse=True):
        cur, counts[t] = undo(cur, changes, t, upto, master)
        cur = relabel(cur, t, master)
        out[t], upto = cur, t
    return out, counts


def recovery(holdings: dict, changes: pd.DataFrame, master: Master,
             first_target: pd.Timestamp) -> list[dict]:
    """The walk-back tried where the truth is known: from a later report to one, two and three
    years before. ``found`` = share of the reported companies (symbol or CIK) that come back."""
    rows = []
    days = sorted(holdings)
    for h in (1, 2, 3):
        for t in days:
            a = t + pd.DateOffset(years=h) + pd.offsets.QuarterEnd(0)
            if a not in holdings or t < first_target or a > pd.Timestamp("2022-12-31"):
                continue
            targets = [d for d in days if t <= d < a]
            got = walk_back(holdings[a], a, targets, changes, master)[0][t]
            truth = holdings[t]

            def found(ref, other):
                s = {m["symbol"] for m in other if m["symbol"]}
                c = {m["cik"] for m in other if m["cik"]}
                return sum(m["symbol"] in s or m["cik"] in c for m in ref) / len(ref)

            rows.append({"years_back": h, "target": t, "found": found(truth, got),
                         "right": found(got, truth),
                         "found_without_changes": found(truth, holdings[a])})
    return rows


# -------------------------------------------------------------------------------- the tables
def series_of(m: pd.DataFrame) -> pd.DataFrame:
    """One label per (symbol, company). Rows are the same company if they share the CIK or the
    CUSIP issuer number, or follow each other within 200 days under the same first name word.
    A symbol with two companies gets ``SYM`` for the later and ``SYM@<last year>`` for the
    earlier one. Adds ``company`` and ``label``."""
    m = m.sort_values(["ticker", "date"], kind="stable").reset_index(drop=True)
    labels, companies = pd.Series(index=m.index, dtype=object), pd.Series(index=m.index,
                                                                          dtype=int)
    cols = m[["ticker", "date", "cik", "cusip", "name"]].astype(object)
    by_symbol: dict[str, list] = {}
    for i, r in zip(m.index, cols.to_dict("records"), strict=True):
        by_symbol.setdefault(r["ticker"], []).append((i, r))
    for sym, g in by_symbol.items():
        groups: list[dict] = []
        for i, r in g:
            keys = {("cik", int(r["cik"]))} if pd.notna(r["cik"]) else set()
            if isinstance(r["cusip"], str):
                keys.add(("cusip6", r["cusip"][:6]))
            word = str(r["name"]).split()[0].strip(",.").upper() if isinstance(r["name"],
                                                                               str) else ""
            hit = [x for x in groups if x["keys"] & keys or
                   ((r["date"] - x["last"]).days <= 200 and (not keys or word == x["word"]))
                   or (not keys and word and word == x["word"])]
            if not hit:
                hit = [{"keys": set(), "rows": [], "last": r["date"], "word": word}]
                groups.append(hit[0])
            x = hit[0]
            for other in hit[1:]:
                x["keys"] |= other["keys"]
                x["rows"] += other["rows"]
                groups.remove(other)
            x["keys"] |= keys
            x["rows"].append(i)
            x["last"], x["word"] = r["date"], word or x["word"]
        groups.sort(key=lambda x: x["last"])
        used: set[str] = set()
        for n, x in enumerate(groups):
            label = sym if n == len(groups) - 1 else f"{sym}@{x['last'].year}"
            while label in used:
                label += "b"
            used.add(label)
            labels[x["rows"]], companies[x["rows"]] = label, n + 1
    return m.assign(label=labels, company=companies)


def spells_of(m: pd.DataFrame, days: list[pd.Timestamp]) -> pd.DataFrame:
    """Unbroken runs of a label in an index over the snapshot days. ``until`` = the first snapshot
    without it (empty: still a member at the last one)."""
    pos = {d: i for i, d in enumerate(days)}
    rows = []
    for (label, index), g in m.groupby(["label", "index"], sort=True):
        d = sorted(set(g["date"]))
        start = d[0]
        for a, b in zip(d, d[1:] + [None], strict=True):
            if b is None or pos[b] != pos[a] + 1:
                nxt = days[pos[a] + 1] if pos[a] + 1 < len(days) else pd.NaT
                rows.append((label, g["ticker"].iat[0], index, start, a, nxt))
                start = b
    return pd.DataFrame(rows, columns=["label", "ticker", "index", "first", "last", "until"])


def pull_list(m: pd.DataFrame, last_day: pd.Timestamp) -> pd.DataFrame:
    """``label symbol asof first last group``: ``asof`` = the last snapshot on which the symbol
    meant this company, empty if it still does at the newest one."""
    g = m.groupby("label")
    x = pd.DataFrame({"symbol": g["ticker"].first(), "first": g["date"].min(),
                      "last": g["date"].max()}).reset_index()
    x["asof"] = x["last"].where(x["last"] < last_day)
    x["group"] = "index"
    return x[["label", "symbol", "asof", "first", "last", "group"]].sort_values("label")


def add_sectors(m: pd.DataFrame, spans: pd.DataFrame) -> pd.DataFrame:
    """SIC code and sector of the company: the filing span that holds the date (``dated``), else
    the nearest one (``nearest``: it may be later knowledge)."""
    s = spans.copy()
    s["cik"] = s["cik"].astype(int)
    s["a"], s["b"] = pd.to_datetime(s["valid_from"]), pd.to_datetime(s["valid_to"])
    s = s.sort_values(["a", "rank_for_filer"], ascending=[True, False], kind="stable")
    by: dict[int, list] = {}
    for r in zip(s["cik"], s["a"], s["b"], s["sic"], s["sector"], s["industry"], strict=True):
        by.setdefault(r[0], []).append(r[1:])
    out = []
    for cik, day in zip(m["cik"].astype(object), m["date"], strict=True):
        g = by.get(int(cik)) if pd.notna(cik) else None
        if g is None:
            out.append((None, None, None, None))
            continue
        began = [r for r in g if r[0] <= day]
        r, how = (began[-1], "dated") if began else (g[0], "nearest")
        out.append((r[2], r[3], r[4], how))
    cols = ["sic", "sector", "industry", "sector_basis"]
    return m.join(pd.DataFrame(out, columns=cols, index=m.index))


# ------------------------------------------------------------------------------------- build
def records(g: pd.DataFrame) -> list[dict]:
    return [{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in g.to_dict("records")]


def holdings_by_fund(held: pd.DataFrame, master: Master) -> tuple[dict, dict]:
    """``{fund: {report day: members}}`` (latest filing per report) and filed dates."""
    h = held[(held["asset_category"] == "EC") & held["fund"].isin(list(FUNDS))].copy()
    h["day"] = pd.to_datetime(h["report_date"]) + pd.offsets.QuarterEnd(0)
    h["filed"] = pd.to_datetime(h["filed_date"])
    h = h[h["filed"] == h.groupby(["fund", "day"])["filed"].transform("max")]
    h = h.drop_duplicates(["fund", "day", "cusip"])
    out: dict = {}
    known = {}
    for (fund, day), g in h.groupby(["fund", "day"]):
        members = []
        for r in g.itertuples(index=False):
            cik = int(r.issuer_cik) if pd.notna(r.issuer_cik) else None
            cusip = r.cusip if isinstance(r.cusip, str) else None
            hint = clean_symbol(r.ticker) or clean_symbol(r.map_ticker)
            exact = master.by_cusip.get(cusip) is not None
            sym = master.symbol_at(cusip, cik, None if exact else hint, day) or hint
            members.append({"symbol": sym, "cik": cik, "cusip": cusip,
                            "isin": r.isin if isinstance(r.isin, str) else None,
                            "name": r.issuer_name, "weight": r.percent_of_net_assets})
        out.setdefault(fund, {})[day] = members
        known[fund, day] = g["filed"].max()
    return out, known


def build(held: pd.DataFrame, changes: pd.DataFrame, master: Master,
          spans: pd.DataFrame) -> dict:
    changes = changes.assign(d=change_dates(changes))
    holdings, known = holdings_by_fund(held, master)
    rows, walk, rec = [], [], []
    for fund, by_day in holdings.items():
        first = min(by_day)
        ch = changes[changes["file"].str.contains(CHANGE_FILES[fund])]
        targets = list(pd.date_range(FIRST, first - pd.Timedelta(days=1), freq="QE"))
        back, counts = walk_back(by_day[first], first, targets, ch, master)
        for day, members in {**back, **by_day}.items():
            src = "nport" if day in by_day else "walked_back"
            for m in members:
                rows.append({"index": FUNDS[fund], "fund": fund, "date": day,
                             "ticker": m["symbol"], "name": m["name"], "cik": m["cik"],
                             "cusip": m["cusip"], "isin": m["isin"], "weight": m["weight"],
                             "source": src,
                             "known_from": known.get((fund, day), day)})
        walk += [{"fund": fund, "target": t, **c} for t, c in counts.items()]
        rec += [{"fund": fund, **r} for r in recovery(by_day, ch, master, first)]
    m = pd.DataFrame(rows)
    m["cik"] = m["cik"].astype("Int64")
    nosym = m[m["ticker"].isna()]
    m = m.dropna(subset=["ticker"])
    m = m.assign(ticker=[master.canon(t, c) for t, c in
                         zip(m["ticker"], m["cik"].astype(object), strict=True)])
    m = series_of(m)
    # two share lines under one symbol on one day: keep the one with the larger weight
    m = m.sort_values("weight", ascending=False, kind="stable", na_position="last")
    m = m.drop_duplicates(["date", "fund", "label"])
    m = add_sectors(m, spans).sort_values(["date", "index", "ticker"], ignore_index=True)
    days = sorted(m["date"].unique())
    return {"membership": m, "spells": spells_of(m, days), "symbols": pull_list(m, days[-1]),
            "walk": pd.DataFrame(walk), "recovery": pd.DataFrame(rec), "no_symbol": nosym}


def md(x: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, x.columns)) + " |"
    body = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |"
            for r in x.astype(object).itertuples(index=False)]
    return "\n".join([head, "|" + "---|" * len(x.columns), *body])


def quality(r: dict) -> tuple[str, dict]:
    m, sp, w, rc = r["membership"], r["spells"], r["walk"], r["recovery"]
    n = m.groupby(["date", "fund"]).size().unstack()
    year_end = n[(n.index.month == 12) | (n.index == n.index.max())]
    sizes = year_end.reset_index().assign(date=lambda x: x["date"].dt.date)
    gone = sp.dropna(subset=["until"]).assign(year=lambda x: x["until"].dt.year)
    left = gone.pivot_table(index="year", columns="index", values="label", aggfunc="size")
    # gone from all four indices for good: the dead and departed
    last = m.groupby("label")["date"].max()
    dead = last[last < m["date"].max()].dt.year.value_counts().sort_index()
    reuse = sorted(m.loc[m["label"].str.contains("@"), "label"].unique())
    w = w.assign(year=w["target"].dt.year).groupby(["year", "fund"])[
        ["added", "added_unmatched", "removed", "removed_present", "removed_unknown"]].sum()
    rc = rc.assign(year=rc["target"].dt.year).groupby(["years_back", "year", "fund"])[
        ["found", "right", "found_without_changes"]].mean().round(3)
    nos = r["no_symbol"].groupby("fund").size()
    sec = m.assign(year=m["date"].dt.year).groupby("year")["sector_basis"].value_counts(
        normalize=True, dropna=False).unstack().round(3).fillna(0)
    sec.columns = [str(c) if isinstance(c, str) else "none" for c in sec.columns]
    facts = {"rows": len(m), "labels": int(m["label"].nunique()),
             "symbols": int(m["ticker"].nunique()), "reused_labels": len(reuse),
             "first": str(m["date"].min().date()), "last": str(m["date"].max().date()),
             "rows_without_symbol": {k: int(v) for k, v in nos.items()},
             "left_all_indices_by_year": {int(k): int(v) for k, v in dead.items()}}
    text = "\n\n".join([
        "# us_smid_universe: quality report",
        "Written by `scripts/data/us_smid_universe.py`. Nothing here is edited by hand.",
        f"{facts['rows']:,} member rows, {facts['labels']:,} series (symbol and company), "
        f"{facts['first']} to {facts['last']}, quarter ends.",
        "## Members per year end against the nominal size "
        "(IWB 1,000, IWM 2,000, IJH 400, IJR 600)", md(sizes),
        "## Spells that end, by year (leaving an index; includes moves between indices)",
        md(left.fillna(0).astype(int).reset_index()),
        "## Series gone from all four indices for good, by year of the last snapshot",
        md(dead.rename_axis("year").reset_index(name="series")),
        "## Walk-back: changes applied, by year of the target date",
        "`added_unmatched`: an addition to undo whose company was not in the list. "
        "`removed_present`: a removal whose company was still there. `removed_unknown`: no "
        "company number found for the removed symbol. Russell 1000 changes are yearly ranges "
        "up to 2019: its quarters within a year show the start-of-year list.",
        md(w.reset_index()),
        "## Recovery where the truth is known (walk back from a later N-PORT report)",
        "`found`: share of the reported companies that come back; `right`: share of the walked "
        "list that was reported. 2016 to mid 2019 cannot be checked: these are the nearest "
        "measure, by the number of years walked.",
        md(rc.reset_index()),
        "## Sector label (SIC of the filings; the holdings carry no sector)",
        md(sec.reset_index()),
        "## Rows without a symbol (dropped)", md(nos.rename_axis("fund").reset_index(name="rows")),
        f"## Symbols used by two companies ({len(reuse)} earlier series)", ", ".join(reuse), ""])
    return text, facts


def inputs(ext: Path) -> dict:
    sm = ext / "sec_fundamentals" / "raw" / "ZipLime__security-master" / "data"
    ic = ext / "sec_fundamentals" / "raw" / "ZipLime__industry-classification" / "data"
    one = {"holdings": [ext / "sec_nport_holdings" / "clean" / "etf_holdings.parquet"],
           "changes": [ext / "index_changes_zenodo" / "clean" / "changes.parquet"]}
    for key, pattern in (("cusips", sm / "cusip_map" / "*.parquet"),
                         ("identifiers", sm / "identifiers" / "*.parquet"),
                         ("spans", ic / "*" / "*.parquet")):
        one[key] = [Path(p) for p in sorted(glob.glob(str(pattern)))]
    # the industry folder holds several tables: the dated SIC spans by company
    want = {"cik", "sic", "valid_from", "valid_to", "rank_for_filer", "sector", "industry"}
    one["spans"] = [p for p in one["spans"] if want <= set(_columns(p))]
    return one


def _columns(p: Path) -> list[str]:
    import pyarrow.parquet as pq

    return pq.read_schema(p).names


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", help="store root (default $QUANTDESK_STORE or data/store)")
    ext = store_mod.root(ap.parse_args(argv).store) / "ext"
    files = inputs(ext)
    empty = [k for k, v in files.items() if not v or not all(p.exists() for p in v)]
    if empty:
        raise SystemExit(f"missing inputs: {', '.join(empty)}")
    read = {k: pd.concat([pd.read_parquet(p) for p in v], ignore_index=True)
            for k, v in files.items()}
    r = build(read["holdings"], read["changes"], Master(read["cusips"], read["identifiers"]),
              read["spans"])
    out = ext / "us_smid_universe"
    (out / "clean").mkdir(parents=True, exist_ok=True)
    r["membership"].to_parquet(out / "clean" / "membership.parquet", index=False)
    r["spells"].to_parquet(out / "clean" / "spells.parquet", index=False)
    r["symbols"].to_csv(out / "clean" / "symbols.csv", index=False, date_format="%Y-%m-%d")
    text, facts = quality(r)
    (out / "clean" / "checks.json").write_text(json.dumps(facts, indent=1))
    (out / "QUALITY.md").write_text(text)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    (out / "provenance.jsonl").write_text("".join(json.dumps(
        {"input": str(p.relative_to(ext)), "bytes": p.stat().st_size,
         "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "built_utc": now}) + "\n"
        for v in files.values() for p in v))
    print(json.dumps(facts, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
