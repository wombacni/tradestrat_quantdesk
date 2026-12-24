"""Build ext/de_midcaps/clean from the raw files. No returns or signals are computed.

  python scripts/data/de_midcaps_build.py series    # verify every Yahoo series against its company
  python scripts/data/de_midcaps_build.py recover   # try symbols from the Deutsche Boerse lists
  python scripts/data/de_midcaps_build.py tables    # tables, coverage, checks, pull list

Manual rulings: de_midcaps_overrides.csv (company,symbol,verdict,reason), de_midcaps_exits.csv.
"""

import csv
import datetime as dt
import functools
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))  # for quantdesk, used by the tables step
import de_midcaps as m  # noqa: E402

CLEAN = m.ROOT / "clean"
DBAG = m.ROOT / "raw" / "dbag"
SUFFIXES = (".DE", ".HM", ".DU", ".F", ".MU")
OVERRIDES = HERE / "de_midcaps_overrides.csv"
EXITS = HERE / "de_midcaps_exits.csv"
LAST_MONTH = "2026-11-30"  # last completed month
GENERIC = {
    "aktiengesellschaft", "holding", "group", "gruppe", "beteiligungs", "international",
    "deutsche", "technologies", "technology", "solutions", "industrie", "media", "software",
    "systems", "immobilien", "energie", "solar", "capital", "real", "estate", "company",
}  # fmt: skip


def read_rows(path):
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def tokens(text):
    return {t for t in m.norm(text).split() if len(t) >= 3 and t not in GENERIC}


def name_fits(company, label, comp):
    if not label:
        return False
    if company in m.match(label, comp):
        return True
    label_norm = m.norm(label).replace(" ", "")
    return any(len(t) >= 4 and t in label_norm for t in tokens(company))


def load_series(symbol):
    """Daily frame and meta data of one raw Yahoo answer."""
    res = json.loads((m.RAW / f"{symbol}.json").read_text())["chart"]["result"][0]
    meta = res["meta"]

    def day(t):
        local = dt.datetime.fromtimestamp(t + meta.get("gmtoffset", 3600), dt.UTC)
        return pd.Timestamp(local.date())

    quote = res["indicators"]["quote"][0]
    d = pd.DataFrame(
        {k: quote.get(k) for k in ("open", "high", "low", "close", "volume")},
        index=pd.DatetimeIndex([day(t) for t in res["timestamp"]], name="date"),
    ).astype(float)
    adj = res["indicators"].get("adjclose")
    d["adj_close"] = pd.array(adj[0]["adjclose"], dtype=float) if adj else float("nan")
    d["dividend"] = 0.0
    d["split"] = 1.0
    events = res.get("events", {})
    for e in events.get("dividends", {}).values():
        if day(e["date"]) in d.index:
            d.loc[day(e["date"]), "dividend"] = e["amount"]
    splits = {day(e["date"]): e["numerator"] / e["denominator"] for e in
              events.get("splits", {}).values() if e.get("denominator")}  # fmt: skip
    for when, ratio in splits.items():
        if when in d.index:
            d.loc[when, "split"] = ratio
    d = d[~d.index.duplicated()].dropna(subset=["close"])
    factor = pd.Series(1.0, index=d.index)
    for when, ratio in splits.items():
        factor[d.index < when] *= ratio
    d["close_unadj"] = d["close"] * factor
    return d, meta


@functools.lru_cache
def spells():
    return m.membership()[0]


def member_months(company_spells):
    """Month ends from 2000 at which the company was in MDAX or SDAX."""
    months = pd.date_range("2000-01-31", LAST_MONTH, freq="ME")
    out = []
    for index, _, start, end in company_spells:
        if index not in ("MDAX", "SDAX"):
            continue
        keep = (months >= start) & (months < (end or "2100-01-01"))
        out += [(index, x) for x in months[keep]]
    return out


def candidates(company, comp):
    stems = list(comp[company]["stems"])
    stems += [r["symbol"] for r in read_rows(CLEAN / "recovered.csv") if r["company"] == company]
    seen = []
    for stem in stems:
        syms = [stem] if "." in stem else [stem + s for s in SUFFIXES]
        seen += [s for s in syms if (m.RAW / f"{s}.json").exists() and s not in seen]
    return seen


def judge(company, symbol, comp, company_spells, overrides):
    d, meta = load_series(symbol)
    label = meta.get("longName") or meta.get("shortName") or ""
    row = {"company": company, "symbol": symbol, "yahoo_name": label,
           "currency": meta.get("currency"), "exchange": meta.get("exchangeName"),
           "first": "", "last": "", "bars": len(d), "traded_bars": int((d.volume > 0).sum()),
           "member_months": 0, "covered_months": 0}  # fmt: skip
    if len(d):
        row["first"], row["last"] = str(d.index[0].date()), str(d.index[-1].date())
    months = {x for _, x in member_months(company_spells)}
    have = set(d.index + pd.offsets.MonthEnd(0))
    row["member_months"], row["covered_months"] = len(months), len(months & have)
    spell_days = [
        d.loc[start : (end or "2026-12-31")].shape[0] for _, _, start, end in company_spells
    ]
    verdict, reason = "ok", ""
    if meta.get("currency") != "EUR":
        verdict, reason = "reject", "not quoted in EUR"
    elif not name_fits(company, label, comp):
        verdict, reason = "doubtful", "name does not fit"
    elif len(d) < 60:
        verdict, reason = "doubtful", "fewer than 60 bars"
    elif not sum(spell_days):
        verdict, reason = "doubtful", "no bar inside any membership spell"
    ruling = overrides.get((company, symbol)) or overrides.get((company, "*"))
    if ruling:
        verdict, reason = ruling["verdict"], "ruling: " + ruling["reason"]
    return row | {"verdict": verdict, "reason": reason}


def series():
    comp, names = m.wanted()
    overrides = {(r["company"], r["symbol"]): r for r in read_rows(OVERRIDES)}
    by_company = {}
    for s in spells():
        by_company.setdefault(s[1], []).append(s)
    rows = []
    for company in names:
        for symbol in candidates(company, comp):
            rows.append(judge(company, symbol, comp, by_company.get(company, []), overrides))
    out = pd.DataFrame(rows)
    out["chosen"] = False
    order = {s: i for i, s in enumerate(SUFFIXES)}
    ok = out[out.verdict == "ok"].copy()
    ok["rank"] = [order.get("." + s.rsplit(".", 1)[1], 9) for s in ok.symbol]
    ok = ok.sort_values(["company", "covered_months", "rank", "bars"],
                        ascending=[True, False, True, False])  # fmt: skip
    out.loc[ok.groupby("company").head(1).index, "chosen"] = True
    # one symbol must not stand for two companies
    twice = out[out.chosen][lambda x: x.symbol.duplicated(keep=False)]
    out.to_csv(CLEAN / "series_check.csv", index=False)
    print("series", len(out), "companies", out.company.nunique(), "chosen", int(out.chosen.sum()))
    print(out.groupby(["verdict", "reason"]).size().to_string())
    print("symbol used twice:", twice[["company", "symbol"]].values.tolist())


def instruments():
    frames = []
    for path in sorted(DBAG.glob("*allTradableInstruments.csv")):
        d = pd.read_csv(path, sep=";", skiprows=2, dtype=str,
                        usecols=["Instrument", "ISIN", "Mnemonic", "Instrument Type"])  # fmt: skip
        frames.append(d[d["Instrument Type"] == "CS"])
    return pd.concat(frames).dropna(subset=["Mnemonic"]).drop_duplicates(["ISIN", "Mnemonic"])


def german_listing(company, comp, lists):
    """Rows of the Deutsche Boerse share lists whose name is this company."""
    hit = lists[[company in m.match(x, comp) for x in lists.Instrument]]
    return hit[hit.ISIN.str[:2].isin(["DE", "AT", "NL", "LU", "CH"])]


def recover():
    """For companies with no accepted series: the mnemonic of the current share lists."""
    comp, names = m.wanted()
    done = pd.read_csv(CLEAN / "series_check.csv")
    have = set(done[done.chosen].company)
    lists = instruments()
    fails, found = [], []
    with open(m.ROOT / "provenance.jsonl", "a") as prov:
        for company in names:
            if company in have:
                continue
            hits = german_listing(company, comp, lists)
            for mnemonic in list(dict.fromkeys(hits.Mnemonic))[:2]:
                if mnemonic in comp[company]["stems"]:
                    continue
                for suffix in (".DE", ".F"):
                    j = m.get(mnemonic + suffix, prov, fails)
                    if m.nbars(j) > 250:
                        found.append({"company": company, "symbol": mnemonic})
                        print("recovered", company, mnemonic + suffix, flush=True)
                        break
    found = read_rows(CLEAN / "recovered.csv") + found  # earlier finds stay
    out = pd.DataFrame(found, columns=["company", "symbol"]).drop_duplicates()
    out.to_csv(CLEAN / "recovered.csv", index=False)
    print("done", len(found))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "series"
    if cmd == "tables":
        import de_midcaps_tables

        de_midcaps_tables.main()
    else:
        {"series": series, "recover": recover}[cmd]()
