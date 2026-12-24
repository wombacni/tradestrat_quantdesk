"""clean/ tables of ext/de_midcaps: ISINs, prices, membership, coverage, checks, pull list.

Run after `de_midcaps_build.py series`. No returns of any rule or signals are computed; daily
steps are looked at only to find data errors.
"""

import csv
import json
import re

import de_midcaps as m
import de_midcaps_build as b
import pandas as pd

from quantdesk.store import xetra_holidays

ISIN = re.compile(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b")
SHARE_WORDS = re.compile(
    r"\b(o ?n|na|ag|se|kgaa|inh|vz|vzo|st|co|plc|nv|n v|s a|sa|o n|namens|eo|yc|wa|z verk)\b"
)
NOTE_CSV = b.HERE.parents[1] / "docs" / "research" / "notes" / "de_midcap_names.csv"


# data errors found before any use: symbol -> last excluded day
EXCLUDE_UNTIL = {
    "LIN.DE": "2018-10-28",  # corrupt record, see data/intl_stocks.md
    "QH9.DE": "2022-07-01",  # 2007-08 line with 3 to 200 shares a day and jumps of 10 to 70 times
}
MIN_BARS = 15  # sessions with a price for a month to count as covered


def isin_valid(code):
    digits = "".join(str(int(c, 36)) for c in code)
    total = 0
    for i, c in enumerate(reversed(digits)):
        v = int(c) * (2 if i % 2 else 1)
        total += v // 10 + v % 10
    return total % 10 == 0


def wiki_article(company):
    path = m.WIKI / f"{m.slug(company)}.json"
    if not path.exists():
        return None, ""
    j = json.loads(path.read_text())
    if "revisions" not in j:
        return None, ""
    return j["title"], j["revisions"][0]["slots"]["main"]["content"]


def isins(companies, comp, check):
    """One ISIN per company with its source; a company without a sure one stays empty."""
    lists = b.instruments()
    lists["short"] = [
        " ".join(SHARE_WORDS.sub(" ", m.norm(x)).split()) for x in lists.Instrument.fillna("")
    ]
    by_company = {}
    for isin, short in zip(lists.ISIN, lists.short, strict=True):
        for name in m.match(short, comp):
            by_company.setdefault(name, []).append((isin, short))
    wikidata = {}
    for r in json.loads((m.ROOT / "raw/wiki/wikidata_isin.json").read_text())["results"][
        "bindings"
    ]:
        labels = [r.get(k, {}).get("value", "") for k in ("de", "en")]
        for label in labels:
            short = " ".join(SHARE_WORDS.sub(" ", m.norm(label)).split())
            for name in m.match(short, comp) if short else []:
                wikidata.setdefault(name, set()).add(r["isin"]["value"])
    chosen = {r.company: r.symbol for r in check[check.chosen].itertuples()}
    out = []
    for company in companies:
        found = {}
        stem = chosen.get(company, "").rsplit(".", 1)[0]
        if stem:
            hit = lists[lists.Mnemonic == stem]
            named = [i for i, s in zip(hit.ISIN, hit.short, strict=True) if b.tokens(company)
                     & b.tokens(s) or company in m.match(s, comp)]  # fmt: skip
            # a .DE series already passed the name test, so its XETRA mnemonic is its own
            if not named and chosen[company].endswith(".DE") and len(set(hit.ISIN)) == 1:
                named = list(hit.ISIN)
            if len(set(named)) == 1:
                found["dbag_mnemonic"] = named[0]
        german = sorted({i for i, _ in by_company.get(company, []) if i[:2] == "DE"})
        if len(german) == 1:
            found["dbag_name"] = german[0]
        title, text = wiki_article(company)
        box = re.search(r"\|\s*ISIN\s*=([^\n]*)", text)
        if box and b.name_fits(company, title, comp):
            codes = [x for x in ISIN.findall(box.group(1)) if isin_valid(x)]
            if codes:
                found["wikipedia"] = codes[0]
        if len(wikidata.get(company, ())) == 1:
            found["wikidata"] = next(iter(wikidata[company]))
        source = next(iter(found), "")
        others = sorted({v for v in found.values() if source and v != found[source]})
        out.append(
            {
                "company": company,
                "isin": found.get(source, ""),
                "isin_source": source,
                "isin_confirmed_by": sum(v == found.get(source) for v in found.values()),
                "other_isins": " ".join(others),
            }  # fmt: skip
        )
    return pd.DataFrame(out)


def prices(check):
    """Accepted series, cleaned: weekdays on the XETRA calendar, coherent bars."""
    frames, dropped = [], {}
    holidays = xetra_holidays(range(1990, 2027))
    for r in check[check.chosen].itertuples():
        d, _ = b.load_series(r.symbol)
        n = len(d)
        off = d.index.isin(holidays) | (d.index.weekday > 4)
        flat = (d.high == d.low) & ~(d.volume > 0)
        top = d[["open", "close"]].max(axis=1)
        bottom = d[["open", "close"]].min(axis=1)
        outside = (top > d.high * 1.001) | (bottom < d.low * 0.999)
        nonpos = (d[["open", "high", "low", "close"]] <= 0).any(axis=1)
        keep = ~(off | flat | outside | nonpos)
        reasons = {"holiday_or_weekend": off, "flat_without_volume": flat,
                   "open_close_outside_range": outside, "non_positive": nonpos}  # fmt: skip
        for key, mask in reasons.items():
            dropped[key] = dropped.get(key, 0) + int(mask.sum())
        dropped["bars_in"] = dropped.get("bars_in", 0) + n
        d = d[keep].copy()
        if r.symbol in EXCLUDE_UNTIL:
            before = len(d)
            d = d.loc[d.index > EXCLUDE_UNTIL[r.symbol]]
            dropped["excluded_by_rule"] = dropped.get("excluded_by_rule", 0) + before - len(d)
        d.loc[d.volume == 0, "volume"] = float("nan")
        d.insert(0, "symbol", r.symbol)
        d.insert(0, "company", r.company)
        frames.append(d.reset_index())
    return pd.concat(frames, ignore_index=True), dropped


def coverage(members, series_by_company):
    """Share of member-months with a price in that month, per year and index."""
    rows = []
    for company, company_spells in members.items():
        for index, month in b.member_months(company_spells):
            row = {"index": index, "year": month.year, "company": company}
            for label, have in series_by_company.items():
                row[label] = month in have.get(company, ())
            rows.append(row)
    return pd.DataFrame(rows)


def checks(px, check, dropped):
    out = {"series": int(px.symbol.nunique()), "rows": len(px), "dropped": dropped}
    out["duplicate_rows"] = int(px.duplicated(["company", "date"]).sum())
    out["non_positive_prices"] = int((px[["open", "high", "low", "close"]] <= 0).any(axis=1).sum())
    holidays = xetra_holidays(range(1996, 2027))
    calendar = pd.bdate_range("2000-01-03", "2026-12-23").difference(pd.DatetimeIndex(holidays))
    missing = expected = 0
    jumps, stale = [], []
    for company, d in px.groupby("company"):
        d = d.set_index("date")
        span = calendar[(calendar >= d.index[0]) & (calendar <= d.index[-1])]
        expected += len(span)
        missing += len(span.difference(d.index))
        step = d.adj_close.pct_change(fill_method=None)
        big = step[step.abs() > 0.40]
        jumps += [
            {
                "company": company,
                "date": str(t.date()),
                "move": round(float(v), 3),
                "split_that_day": bool(d.split.get(t, 1.0) != 1.0),
                "reversed_within_3": bool(
                    ((1 + v) * (1 + step.loc[t:].iloc[1:4]) - 1).abs().lt(0.1).any()
                ),
            }  # fmt: skip
            for t, v in big.items()
        ]
        run = (d.close != d.close.shift()).cumsum()
        length = d.close.groupby(run).transform("size")
        if (length >= 10).any():
            stale.append(
                {"company": company, "bars_in_runs_of_10_or_more": int((length >= 10).sum())}
            )
    out["sessions_missing_inside_series"] = missing
    out["sessions_expected"] = expected
    out["jumps_over_40pct"] = len(jumps)
    out["jumps_reversed_within_3_bars"] = sum(j["reversed_within_3"] for j in jumps)
    out["series_with_stale_runs"] = len(stale)
    pd.DataFrame(jumps).to_csv(b.CLEAN / "jumps.csv", index=False)
    pd.DataFrame(stale).to_csv(b.CLEAN / "stale_runs.csv", index=False)
    return out


def second_source(px):
    """Company-published Xetra figures against the series (close, year high, year low)."""
    rows = []
    for r in b.read_rows(b.CLEAN / "published_prices.csv"):
        d = px[px.symbol == r["ticker"]].set_index("date")
        if d.empty:
            continue
        year = int(r["year"])
        fiscal = "fiscal year" in r["company"]
        g = d.loc[f"{year - 1}-10-01" : f"{year}-09-30"] if fiscal else d.loc[str(year)]
        if g.empty:
            continue
        closes = "closes" in r["basis"]
        ours = {"close": g.close_unadj, "high": g.close_unadj if closes else None,
                "low": g.close_unadj if closes else None}  # fmt: skip
        factor = g.close_unadj / g.close
        ours["high"] = ours["high"] if closes else g.high * factor
        ours["low"] = ours["low"] if closes else g.low * factor
        for field, pick in (("close", "last"), ("high", "max"), ("low", "min")):
            if not r[field]:
                continue
            series = ours[field]
            value = series.iloc[-1] if pick == "last" else getattr(series, pick)()
            day = series.index[-1] if pick == "last" else getattr(series, "idx" + pick)()
            rows.append(
                {
                    "ticker": r["ticker"],
                    "year": year,
                    "field": field,
                    "published": float(r[field]),
                    "ours": round(float(value), 3),
                    "date": str(day.date()),
                    "diff": round(float(value) / float(r[field]) - 1, 5),
                    "basis": r["basis"],
                    "source": r["source"],
                }  # fmt: skip
            )
    out = pd.DataFrame(rows)
    out.to_csv(b.CLEAN / "second_source.csv", index=False)
    return out


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def in_mid_on(company_spells, day):
    return any(
        x[0] in ("MDAX", "SDAX") and x[2] <= day and (x[3] == "" or x[3] > day)
        for x in company_spells
    )


def main():
    comp = m.companies()
    spells = b.spells()
    members = {}
    for s in spells:
        members.setdefault(s[1], []).append(s)
    names = sorted(members)
    check = pd.read_csv(b.CLEAN / "series_check.csv")
    codes = isins(names, comp, check).set_index("company")
    px, dropped = prices(check)
    px.to_parquet(b.CLEAN / "prices.parquet", index=False)
    px[
        ["date", "company"]
    ].drop_duplicates().date.drop_duplicates().sort_values().to_frame().to_csv(
        b.CLEAN / "calendar.csv", index=False
    )
    chosen = {r.company: r.symbol for r in check[check.chosen].itertuples()}
    month_of = {}
    for company, g in px.groupby("company"):
        count = (g.date + pd.offsets.MonthEnd(0)).value_counts()
        month_of[company] = set(count[count >= MIN_BARS].index)
    first_route = {c: v for c, v in month_of.items() if chosen[c].endswith(".DE")}
    cov = coverage(members, {"de_only": first_route, "all_routes": month_of})
    cov.to_csv(b.CLEAN / "coverage_months.csv", index=False)
    by_year = cov.groupby(["index", "year"])[["de_only", "all_routes"]].mean().round(3)
    by_year["member_months"] = cov.groupby(["index", "year"]).size()
    by_year.to_csv(b.CLEAN / "coverage.csv")
    periods = {"2000-2026": (2000, 2026), "2005-2015": (2005, 2015), "2016-2026": (2016, 2026)}
    summary = {}
    for label, (lo, hi) in periods.items():
        part = cov[cov.year.between(lo, hi)]
        summary[label] = {
            idx: {k: round(float(g[k].mean()), 3) for k in ("de_only", "all_routes")}
            for idx, g in [
                ("MDAX", part[part["index"] == "MDAX"]),
                ("SDAX", part[part["index"] == "SDAX"]),
                ("both", part),
            ]  # fmt: skip
        }

    exits = {r["company"]: r for r in b.read_rows(b.EXITS)}
    current = {c for c, s in members.items() if any(x[3] == "" or x[3] > "2026-12-23" for x in s)}
    membership, pull, exit_rows = [], [], []
    for company in names:
        code = codes.loc[company]
        status = "series" if company in chosen else "none"
        ex = exits.get(company, {})
        for index, _, start, end in members[company]:
            row = {"name": company, "index": index, "from": start, "to": end,
                   "isin": code["isin"], "ticker": chosen.get(company, ""),
                   "price_status": status}  # fmt: skip
            membership.append(row | {"isin_source": code["isin_source"],
                                     "aliases": " / ".join(comp[company]["stems"])})  # fmt: skip
            missing = []
            if company not in chosen:
                missing.append("whole price history")
            else:
                have = month_of[company]
                wanted = pd.date_range(max(start, "2000-01-01"), end or b.LAST_MONTH, freq="ME")
                gap = [x for x in wanted if x not in have and str(x.date()) <= b.LAST_MONTH]
                if gap:
                    missing.append(f"{len(gap)} of {len(wanted)} member months from "
                                   f"{gap[0]:%Y-%m}")  # fmt: skip
            if not code["isin"]:
                missing.append("ISIN")
            if missing and (end == "" or end >= "2000-01-01"):
                pull.append({"name": company, "index": index, "from": start, "to": end,
                             "isin": code["isin"], "missing": "; ".join(missing)})  # fmt: skip
        left = company not in current and company not in chosen
        if left and any(s[3] >= "2000-01-01" for s in members[company]):
            exit_rows.append(
                {
                    "name": company,
                    "last_index_day": max(s[3] for s in members[company]),
                    "isin": code["isin"],
                    "reason": ex.get("reason", "not found"),
                    "exit_date": ex.get("date", ""),
                    "offer": ex.get("offer", ""),
                    "source": ex.get("source", ""),
                }  # fmt: skip
            )
    write_csv(b.CLEAN / "membership.csv", membership)
    write_csv(b.CLEAN / "paid_pull_list.csv", pull)
    write_csv(b.CLEAN / "exits.csv", exit_rows)
    codes.to_csv(b.CLEAN / "isin.csv")
    write_csv(NOTE_CSV, [{"name": c, "isin": codes.loc[c]["isin"],
                          "isin_source": codes.loc[c].isin_source} for c in names])  # fmt: skip

    mid = {c for c, s in members.items() if any(x[0] in ("MDAX", "SDAX") for x in s)}
    res = checks(px, check, dropped)
    second = second_source(px)
    res["second_source"] = {
        "values": len(second),
        "stocks": int(second.ticker.nunique()) if len(second) else 0,
        "within_0.1pct": int((second["diff"].abs() < 0.001).sum()) if len(second) else 0,
        "within_1pct": int((second["diff"].abs() < 0.01).sum()) if len(second) else 0,
    }
    res["companies"] = len(names)
    res["companies_mdax_sdax"] = len(mid)
    res["companies_with_series"] = len(chosen)
    res["mdax_sdax_with_series"] = len(mid & set(chosen))
    res["isin_resolved"] = int((codes["isin"] != "").sum())
    res["isin_resolved_mdax_sdax"] = int((codes.loc[sorted(mid)]["isin"] != "").sum())
    res["isin_by_source"] = codes.isin_source.value_counts().to_dict()
    res["isin_two_sources_agree"] = int((codes.isin_confirmed_by > 1).sum())
    res["isin_sources_disagree"] = int((codes.other_isins != "").sum())
    res["exits_rows"] = len(exit_rows)
    res["exits_by_reason"] = pd.Series([r["reason"] for r in exit_rows]).value_counts().to_dict()
    res["exits_with_terminal_value"] = sum(bool(r["offer"]) for r in exit_rows)
    res["pull_list_rows"] = len(pull)
    res["coverage"] = summary
    delisting = []
    for year in range(2005, 2026):
        day = f"{year}-12-31"
        on = [c for c, sp in members.items() if in_mid_on(sp, day)]
        recent = set(px[px.date.between(f"{year}-12-21", day)].company)
        have = [c for c in on if c in recent]
        delisting.append({"year_end": year, "members": len(on), "priced": len(have)})
    res["delisting_coverage"] = delisting
    (b.CLEAN / "checks.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in res.items() if k != "delisting_coverage"}, indent=1))
    for r in delisting[::4]:
        print(r)
