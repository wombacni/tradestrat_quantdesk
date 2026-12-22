"""Audit of the local data store: coverage, survivorship, wrong-company series, bad prices,
membership dates and an independent cross-check.

Reads ``data/store/{daily,intraday,meta}`` (never writes there) and writes
``data/store/ext/store_audit/clean/``. No strategy performance is computed. The only returns
used are data checks: a member average against a published index, and single-day moves.

Run from the worktree: ``python scripts/nl/data/build_store_audit.py``. Downloads are cached in
``ext/store_audit/raw/`` and are not repeated. Verdicts in the curated tables below were checked
by hand against the cited page; the script recomputes the store numbers each run.
"""

from __future__ import annotations

import hashlib
import io
import json
import random
import re
import sys
import urllib.parse
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[3]))

from common import dataset_dir, ext_root, fetch, save_clean  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.refdata import NDX_ALIASES, apply_ticker_changes  # noqa: E402

DS = "store_audit"
STORE = ext_root().parent
START = pd.Timestamp("2000-01-03")
NDX_START = pd.Timestamp("2007-02-01")


def T(x: str) -> pd.Timestamp:
    return pd.Timestamp(x)


# ====================================================================== downloads

WIKI_PAGES = {
    "wiki_sp500_history.json": "Historical_components_of_the_S&P_500",
    "wiki_sp500_companies.json": "List_of_S&P_500_companies",
    "wiki_ndx_history.json": "Historical_components_of_the_Nasdaq-100",
    "wiki_ndx_companies.json": "List_of_NASDAQ-100_companies",
    "wiki_sp500_article.json": "S&P_500",
}
IEX_URL = ("https://raw.githubusercontent.com/CNuge/kaggle-code/master/stock_data/"
           "individual_stocks_5yr.zip")
SSGA = ("https://www.ssga.com/library-content/products/fund-data/etfs/us/"
        "navhist-us-en-{}.xlsx")
NAV_TICKERS = ("SPY", "XLK", "XLE", "XLF")
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def raw_path(*parts: str) -> Path:
    return dataset_dir(DS).joinpath("raw", *parts)


def fetch_sources() -> None:
    """Download what is not on disk yet. A refusing site is skipped and reported."""
    for name, page in WIKI_PAGES.items():
        url = ("https://en.wikipedia.org/w/api.php?action=parse&format=json&formatversion=2"
               "&prop=wikitext%7Crevid&page=" + urllib.parse.quote(page))
        fetch(url, DS, name, pause=2)
    fetch(IEX_URL, DS, "individual_stocks_5yr.zip", subdir="raw/iex")
    for t in NAV_TICKERS:
        fetch(SSGA.format(t.lower()), DS, f"navhist-{t.lower()}.xlsx", subdir="raw/ssga")
    for n in ("SP500", "DJIA", "VIXCLS"):
        fetch(FRED.format(n), DS, f"{n}.csv", subdir="raw/fred", ua=None)
    fetch_announcements()


def wikitext(name: str) -> str:
    return json.loads(raw_path(name).read_text())["parse"]["wikitext"]


def announcement_urls() -> list[tuple[str, str]]:
    """Index-change press releases cited by Wikipedia: all S&P ones, 34 random Nasdaq ones."""
    def cited(w, hosts):
        urls = re.findall(r"url\s*=\s*(https?://[^\s|}]+)", w)
        return sorted({u for u in urls if any(h in u.split("/")[2] for h in hosts)})

    sp = cited(wikitext("wiki_sp500_history.json"), ["press.spglobal.com", "prnewswire.com"])
    nd = cited(wikitext("wiki_ndx_history.json"), ["globenewswire.com", "ir.nasdaq.com"])
    random.seed(7)
    return [("sp", u) for u in sp] + [("ndx", u) for u in random.sample(nd, min(34, len(nd)))]


def announcement_file(kind: str, url: str) -> str:
    return f"{kind}_{hashlib.sha1(url.encode()).hexdigest()[:10]}.html"


def fetch_announcements() -> None:
    refused: set[str] = set()
    for kind, url in announcement_urls():
        host = url.split("/")[2]
        if host in refused:
            continue
        try:
            fetch(url, DS, announcement_file(kind, url), subdir="raw/announcements",
                  pause=1.2, timeout=30, retries=1)
        except Exception as exc:  # noqa: BLE001 - report and go on, never work around
            print("announcement not fetched:", url, str(exc)[:120])
            if "403" in str(exc):
                refused.add(host)


# ====================================================================== store access

def memberships() -> dict[str, pd.DataFrame]:
    """Resolved membership intervals: ``label, ticker, start, end`` for SP500 and NDX100."""
    sp = store.read_membership(STORE)
    nd = pd.read_csv(store.meta_dir(STORE) / "ndx100_membership.csv", dtype={"ticker": str},
                     keep_default_na=False)
    nd["start"] = pd.to_datetime(nd["start"])
    nd["end"] = pd.to_datetime(nd["end"].replace("", None))
    nd = apply_ticker_changes(nd)
    out = {}
    for name, m in (("sp500", sp), ("ndx100", nd)):
        m = m.rename(columns={"orig": "label"})[["label", "ticker", "start", "end"]].copy()
        m["start"] = pd.to_datetime(m["start"])
        m["end"] = pd.to_datetime(m["end"])
        out[name] = m.reset_index(drop=True)
    return out


class Prices:
    """Lazy cache of store daily files."""

    def __init__(self):
        self.have = set(store.list_daily(STORE))
        self._c: dict[str, pd.DataFrame] = {}
        self.cal = self["SPY"].index

    def __getitem__(self, t: str) -> pd.DataFrame:
        if t not in self._c:
            self._c[t] = (store.read_daily_one(t, STORE) if t in self.have
                          else pd.DataFrame(columns=["open", "high", "low", "close", "volume",
                                                     "close_raw"], index=pd.DatetimeIndex([]),
                                            dtype=float))
        return self._c[t]

    def wide(self, tickers, col: str) -> pd.DataFrame:
        return pd.DataFrame({t: self[t][col] for t in sorted(set(tickers)) if t in self.have}
                            ).reindex(self.cal)

    def at(self, t: str, date, col: str = "close_raw") -> float:
        s = self[t][col].loc[:date]
        return float(s.iloc[-1]) if len(s) else np.nan


# ====================================================================== 1. coverage

ETF_CLASSES = {
    "etf_us_equity_broad": "SPY IVV VOO SPLG RSP DIA QQQ QQQM IWM IWB IWD IWF IWN IWO IWV IJH "
                           "IJR MDY VTI VTV VUG VO VB IVE IVW ITOT MTUM QUAL USMV SPLV SPHB "
                           "SCHD DVY VIG",
    "etf_us_sector": "XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY IYR VNQ IYT",
    "etf_industry_theme": "AMLP ARKK CIBR FDN GDX GDXJ HACK IBB ICLN IGV IHI ITA ITB JETS KBE "
                          "KRE LIT OIH PAVE PBW REM SIL SKYY SMH SOXX TAN URA XAR XBI XES XHB "
                          "XME XOP XPH XRT IAI MOO",
    "etf_international_equity": "ACWI ARGT ASHR ECH EEM EFA EIDO EPHE EWA EWC EWD EWG EWH EWI "
                                "EWJ EWL EWN EWP EWQ EWS EWT EWU EWW EWY EWZ EZA EZU FEZ FXI "
                                "IEFA IEMG INDA KWEB MCHI THD TUR VEA VEU VGK VWO",
    "etf_bond": "AGG BIL BKLN BND EMB GOVT HYG IEF IEI JNK LQD MBB MUB SHV SHY TIP TLH TLT "
                "VCIT ZROZ",
    "etf_commodity": "BNO CPER DBA DBC GLD IAU PDBC PPLT SLV UNG USO",
    "etf_currency": "FXE FXY UUP",
    "etf_volatility": "VIXY",
}


def asset_class(ticker: str, kind: str) -> str:
    if ticker.endswith("=F"):
        return "future_continuous"
    if ticker in ("^TNX", "^TYX", "^IRX"):
        return "index_rate"
    if ticker.startswith("^V"):
        return "index_volatility"
    if ticker.startswith("^"):
        return "index_equity"
    for cls, names in ETF_CLASSES.items():
        if ticker in names.split():
            return cls
    return "etf_unclassified" if kind == "etf" else "stock"


def series_summary(px: Prices) -> pd.DataFrame:
    u = store.read_universe(STORE).drop_duplicates("ticker").set_index("ticker")
    rows = []
    for t in sorted(px.have):
        d = px[t]
        kind = u["type"].get(t, "stock")
        rows.append((t, asset_class(t, kind), d.index[0], d.index[-1], len(d)))
    return pd.DataFrame(rows, columns=["ticker", "asset_class", "first", "last", "rows"])


def coverage_by_class(s: pd.DataFrame) -> pd.DataFrame:
    out = {"series": s.groupby("asset_class").size(),
           "earliest_first": s.groupby("asset_class")["first"].min().dt.date.astype(str),
           "median_first": s.groupby("asset_class")["first"].median().dt.date.astype(str)}
    for y in (2000, 2005, 2010, 2015, 2020, 2025):
        had = (s["first"] <= T(f"{y}-12-31")) & (s["last"] >= T(f"{y}-01-01"))
        out[f"with_data_{y}"] = s[had].groupby("asset_class").size()
    o = pd.DataFrame(out).fillna(0)
    for c in o.columns:
        if c.startswith(("with", "series")):
            o[c] = o[c].astype(int)
    return o.reset_index()


def first_year_counts(s: pd.DataFrame) -> pd.DataFrame:
    return (s.assign(year=s["first"].dt.year).groupby(["asset_class", "year"]).size()
            .rename("series").reset_index())


def intraday_coverage(px: Prices) -> pd.DataFrame:
    rows = []
    for sym in store.list_intraday(STORE):
        m = store.read_intraday_1min(sym, store=STORE)
        day = m.index.tz_localize(None).normalize()
        n = m.groupby(day).size()
        daily = px[sym].index
        early = store.us_early_closes(range(day[0].year, day[-1].year + 1))
        dup = m.index.duplicated()
        bad = (m[["open", "high", "low", "close"]] <= 0).any(axis=1)
        for y, g in n.groupby(n.index.year):
            cal = daily[(daily.year == y) & (daily >= n.index[0]) & (daily <= n.index[-1])]
            expected = None
            if sym != "^GDAXI":
                expected = np.where(g.index.isin(early), 210, 390)
            rows.append(dict(
                symbol=sym, year=y, days=len(g), median_bars=float(g.median()),
                min_bars=int(g.min()),
                days_under_95pct=int((g < 0.95 * (expected if expected is not None
                                                  else g.median())).sum()),
                missing_days=len(cal.difference(g.index)),
                days_not_in_daily=len(g.index.difference(cal)),
                duplicate_stamps=int(dup[day.year == y].sum()),
                nonpositive=int(bad[day.year == y].sum()), tz=str(m.index.tz)))
    return pd.DataFrame(rows)


# ====================================================================== Wikipedia tables

def _clean_cell(c: str) -> str:
    c = re.sub(r"<ref[^>]*/>", "", c)
    c = re.sub(r"<ref.*?</ref>", "", c, flags=re.S)
    c = re.sub(r"\{\{(?:Nyse|Nasdaq|NYSE|NASDAQ|Cboe|BZX)[^|}]*\|([^}|]+)[^}]*\}\}", r"\1", c)
    c = re.sub(r"\{\{[^{}]*\}\}", "", c)
    c = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", c)
    return re.sub(r"''+", "", c).strip()


def parse_changes(w: str) -> pd.DataFrame:
    """The "changes" table of a Wikipedia index page: date, added, removed, reason, refs."""
    i = w.find('id="changes"')
    table = w[i:w.find("\n|}", i)]
    refs = {m.group(1).strip(): m.group(2)
            for m in re.finditer(r'<ref name="?([^">/]+?)"?\s*>(.*?)</ref>', w, re.S)}
    rows = []
    for block in re.split(r"\n\|-", table)[1:]:
        block = block.strip("\n")
        refpart = "".join(re.findall(r"<ref[^>]*?/>|<ref.*?</ref>", block, re.S))
        body = re.sub(r"<ref[^>]*?/>|<ref.*?</ref>", "", block, flags=re.S)
        cells = [_clean_cell(c) for c in re.split(r"\n\|\|?|\|\|", "\n" + body)[1:]]
        if len(cells) < 5:
            continue
        date = pd.to_datetime(cells[0], errors="coerce")
        if pd.isna(date):
            continue
        text = refpart
        for name in re.findall(r'<ref name="?([^">/]+?)"?\s*/>', refpart):
            text += refs.get(name.strip(), "")
        dates = [pd.to_datetime(x.strip(), errors="coerce")
                 for x in re.findall(r"\|\s*date\s*=\s*([^|}<]+)", text)]
        dates = [d for d in dates if pd.notna(d)]
        rows.append(dict(date=date, add=cells[1], add_name=cells[2], rem=cells[3],
                         rem_name=cells[4], reason=cells[5] if len(cells) > 5 else "",
                         ref_date=min(dates) if dates else pd.NaT,
                         urls=re.findall(r"url\s*=\s*(https?://[^\s|}]+)", text)))
    return pd.DataFrame(rows)


def current_names() -> dict[str, dict[str, str]]:
    w = wikitext("wiki_sp500_companies.json")
    i = w.find('id="constituents"')
    sp = {}
    for block in re.split(r"\n\|-", w[i:w.find("\n|}", i)])[2:]:
        cells = [_clean_cell(c) for c in re.split(r"\n\|\|?|\|\|", "\n" + block.strip("\n"))[1:]]
        if len(cells) >= 2:
            sp[cells[0]] = cells[1]
    w = wikitext("wiki_ndx_companies.json")
    pat = r"^\|\s*([A-Z][A-Z0-9.\-]*)\s*\|\|\s*([^|\n]*(?:\|[^|\n]*\]\])?)"
    nd = {a: _clean_cell(b) for a, b in re.findall(pat, w, re.M)}
    return {"sp500": sp, "ndx100": nd}


_STOP = set("the inc incorporated corp corporation co company companies holdings holding group "
            "plc ltd limited class a b c common stock ordinary shares share of and nv sa ag "
            "trust reit international intl enterprises industries systems technologies "
            "technology new l p lp".split())


def name_tokens(s: str) -> list[str]:
    s = re.sub(r"\(.*?\)", " ", str(s).lower())
    s = re.sub(r"[^a-z0-9 ]", " ", s.replace("'", "").replace("&", " and "))
    return [x for x in s.split() if x not in _STOP]


def names_similar(a, b) -> bool | None:
    if not isinstance(a, str) or not isinstance(b, str):
        return None
    x, y = name_tokens(a), name_tokens(b)
    if not x or not y:
        return None
    ja, jb = "".join(x), "".join(y)
    return bool(set(x) & set(y)) or ja.startswith(jb[:5]) or jb.startswith(ja[:5])


def change_row(changes: pd.DataFrame, side: str, labels, date, window: int = 45):
    if pd.isna(date):
        return None
    x = changes[changes[side].isin(labels) & ((changes["date"] - date).abs()
                                              <= pd.Timedelta(days=window))]
    return None if x.empty else x.iloc[0]


# ====================================================================== 3. wrong company

WIKI = "https://en.wikipedia.org/wiki/"
SP_HIST = WIKI + "Historical_components_of_the_S%26P_500"
NDX_HIST = WIKI + "Historical_components_of_the_Nasdaq-100"
SEC_JCI = ("https://www.sec.gov/Archives/edgar/data/0000833444/000104746916014180/"
           "a2229113z424b3.htm")
SEC_DD = "https://sec.gov/Archives/edgar/data/29915/000119312516618408/d125888ddefm14a.htm"
SEC_PLD = ("https://ir.prologis.com/financials/sec-filings/content/0000950123-11-024450/"
           "y58182sv4.htm")
CB_NEWS = "https://www.insurancejournal.com/news/national/2015/07/01/373637.htm"
CNC_10K = "https://www.sec.gov/Archives/edgar/data/0000719241/000071924103000008/final.txt"


def _w(index, label, start, end, series_is, evidence, url, *, verdict="wrong",
       check=None, cited=None, other=None):
    return dict(index=index, label=label, start=T(start), end=T(end), series_is=series_is,
                verdict=verdict, evidence=evidence, url=url, check_date=check,
                store_expect=cited, member_price=other)


# end is exclusive. Each "wrong" row was checked by hand against the page in ``url``.
WRONG = [
    _w("sp500", "EP", "1999-10-26", "2012-05-25", "Empire Petroleum",
       "store name is Empire Petroleum, median price about 0.12 USD; the member El Paso Corp "
       "was bought by Kinder Morgan in 2012", WIKI + "El_Paso_Corporation"),
    _w("ndx100", "VIP", "2013-10-29", "2015-12-21", "Vulcan Infrastructure and Power",
       "member is VimpelCom (renamed VEON); store VIP trades a few thousand shares a day",
       WIKI + "VEON"),
    _w("sp500", "CCU", "1997-09-02", "2008-07-31", "Compania Cervecerias Unidas (Chile)",
       "member is Clear Channel (taken private 2008); series has about 80,000 shares a day and "
       "goes on after the buyout", WIKI + "IHeartMedia"),
    _w("sp500", "CSR", "1996-01-02", "2000-06-16", "Centerspace REIT",
       "member is Central and South West (bought by AEP in 2000); series trades a few hundred "
       "to few thousand shares a day", WIKI + "American_Electric_Power"),
    _w("sp500", "WEN", "1996-01-02", "2008-09-29", "Triarc (before the 2008 merger)",
       "Triarc took the name Wendy's/Arby's and the symbol WEN at the merger; volume jumps "
       "from 0.4m to 38m shares", WIKI + "The_Wendy%27s_Company"),
    _w("sp500", "CNC", "2001-12-13", "2002-07-25", "Centene",
       "series starts with Centene's December 2001 listing while the member Conseco was still "
       "on the NYSE (until 2002-08-09, Conseco 10-K)", CNC_10K),
    _w("sp500", "PARA", "2022-02-17", "2025-08-08", "Parabolic Technologies",
       "store name is Parabolic Technologies, median 31 shares a day, 73% zero-volume days",
       WIKI + "Paramount_Global"),
    _w("ndx100", "GENZ", "2007-02-01", "2011-04-04", "unknown later user of the symbol",
       "member Genzyme was bought by Sanofi in 2011; series starts 2008-01 with about 9,000 "
       "shares a day (already dropped by config/ticker_changes.yaml)", WIKI + "Genzyme"),
    _w("sp500", "CB", "1996-01-02", "2010-07-14", "ACE Ltd (not yet a member)",
       "old Chubb closed 95.14 on 2015-06-30; store shows 101.68 (ACE)", CB_NEWS,
       check="2015-06-30", cited=101.68, other=95.14),
    _w("sp500", "CB", "2010-07-14", "2016-01-19", "ACE Ltd (itself a member then)",
       "series is ACE, member under its own right from 2010-07-14; old Chubb is missing",
       CB_NEWS, check="2015-06-30", cited=101.68, other=95.14),
    _w("sp500", "JCI", "1996-01-02", "2016-09-06", "Tyco International",
       "on 2016-01-22 Johnson Controls closed 35.60 and Tyco 30.59; store shows 30.59. Tyco "
       "was itself a member for much of the time (at least 2010-08 to 2016-09)", SEC_JCI,
       check="2016-01-22", cited=30.59, other=35.60),
    _w("sp500", "DD", "1996-01-02", "2017-09-01", "Dow Chemical",
       "on 2015-12-10 Dow closed 54.91 and DuPont 74.55; store shows 54.91. Dow was itself a "
       "member", SEC_DD, check="2015-12-10", cited=54.91, other=74.55),
    _w("sp500", "PLD", "2003-07-17", "2011-06-03", "AMB Property",
       "on 2011-01-28 AMB closed 32.93 and ProLogis 15.21; store shows 32.93", SEC_PLD,
       check="2011-01-28", cited=32.93, other=15.21),
    # legal-successor series that were not checked against a second page
    _w("sp500", "JPM", "1996-01-02", "2000-12-31", "Chase Manhattan",
       "price and volume on the 2000 merger announcement match Chase, the legal survivor",
       "", verdict="suspicious"),
    _w("sp500", "USB", "1996-01-02", "2001-02-28", "Firstar",
       "price level before the 2001 merger is Firstar's", "", verdict="suspicious"),
    _w("sp500", "T", "1996-01-02", "2005-11-18", "SBC Communications",
       "price level before 2005 is SBC's; the member AT&T Corp is a different company", "",
       verdict="suspicious"),
]


def _r(index, label, start, end, file, basis, evidence):
    return dict(index=index, label=label, start=T(start),
                end=T(end) if end else pd.NaT, file=file, basis=basis, evidence=evidence)


# Member history that sits in another store file. "iex" = same closes as the independent IEX
# data 2013-2018; "filing" = price cited above; "inferred" = rename and price level only.
RECOVERY = [
    _r("sp500", "PX", "1996-01-02", "2018-10-31", "LIN", "iex", "Praxair closes = LIN"),
    _r("sp500", "DWDP", "2017-09-01", "2019-06-03", "DD", "iex", "DowDuPont closes = DD"),
    _r("sp500", "DOW", "1996-01-02", "2017-09-01", "DD", "filing",
       "Dow close of 2015-12-10 = DD"),
    _r("sp500", "ARNC", "1996-01-02", "2016-11-01", "AA", "iex",
       "Alcoa Inc closes before Nov 2016 = AA"),
    _r("sp500", "MYL", "2004-04-23", "2020-11-17", "VTRS", "iex", "Mylan closes = VTRS"),
    _r("ndx100", "MYL", "2007-02-01", "2020-12-21", "VTRS", "iex", "Mylan closes = VTRS"),
    _r("sp500", "CBS", "2005-12-05", "2019-12-05", "SKYD", "iex", "CBS closes = SKYD"),
    _r("sp500", "PARA", "2022-02-17", "2025-08-08", "SKYD", "inferred",
       "successor of CBS; price level of Paramount"),
    _r("sp500", "EQR", "2001-12-03", "2026-08-18", "VMRK", "iex",
       "Equity Residential closes = VMRK (renamed 2026)"),
    _r("sp500", "ATGE", "2009-06-09", "2012-10-01", "CVSA", "inferred",
       "DeVry, later Adtalem, renamed Covista"),
    _r("sp500", "CB", "2010-07-14", "2016-01-19", "CB", "filing", "ACE, a member then"),
    _r("sp500", "JCI", "2010-08-26", "2016-09-06", "JCI", "filing",
       "Tyco, a member then (earlier Tyco membership not verified)"),
    _r("ndx100", "VIP", "2013-10-29", "2015-12-21", "VEON", "inferred", "VimpelCom = VEON"),
    _r("sp500", "CCE", "1998-10-08", "2016-05-31", "CCEP", "inferred",
       "price break at the May 2016 merger"),
    _r("sp500", "NCR", "2000-01-04", "2007-10-01", "VYX", "inferred", "NCR renamed NCR Voyix"),
    _r("ndx100", "HANS", "2007-12-24", "2009-12-21", "MNST", "inferred",
       "Hansen Natural renamed Monster"),
    _r("ndx100", "RIMM", "2007-02-01", "2012-12-24", "BB", "inferred", "RIM renamed BlackBerry"),
    _r("ndx100", "UAUA", "2007-03-08", "2008-07-21", "UAL", "inferred", "UAL Corp symbol"),
]

# heuristic flags reviewed by hand and found to be the right company
REVIEWED_FINE = set("MRK COP CAR KDP LIN NC OKE TKR FMC DLX WOR DDS DOC SSP ATI AVGO AIV BFH CNX "
                    "CPAY CPRI DINO HWM IBM LHX META NWSA OI PCG SLB TT WAB BATRA BATRK GOOG "
                    "ILMN MNST MSTR PDD TCOM FOX FOXA".split())


def interval_metrics(px: Prices, t: str, start, end) -> dict:
    end = px.cal[-1] + pd.Timedelta(days=1) if pd.isna(end) else end
    lo = max(start, START)
    days = px.cal[(px.cal >= lo) & (px.cal < end)]
    out = dict(sessions=len(days), priced=0, file_first=pd.NaT, file_last=pd.NaT,
               median_dollar_vol=np.nan, median_price=np.nan, zero_vol_share=np.nan, max_gap=0)
    d = px[t]
    if d.empty:
        return out
    out["file_first"], out["file_last"] = d.index[0], d.index[-1]
    x = d.loc[(d.index >= lo) & (d.index < end)]
    if x.empty:
        return out
    out["priced"] = len(x)
    out["median_dollar_vol"] = float((x["close"] * x["volume"]).median())
    out["median_price"] = float(x["close_raw"].median())
    out["zero_vol_share"] = float((x["volume"].fillna(0) == 0).mean())
    gaps = x.index.to_series().diff().dt.days
    out["max_gap"] = int(gaps.max()) if len(x) > 1 else 0
    return out


def wrong_company_scan(px: Prices, mem: dict, changes: dict) -> pd.DataFrame:
    """Every member interval (S&P 500 and Nasdaq-100) with flags and a verdict."""
    u = store.read_universe(STORE).drop_duplicates("ticker").set_index("ticker")["name"]
    cur = current_names()
    curated = pd.DataFrame(WRONG)
    rows = []
    for index, m in mem.items():
        lo = START if index == "sp500" else NDX_START
        for r in m.itertuples(index=False):
            end = r.end if pd.notna(r.end) else px.cal[-1] + pd.Timedelta(days=1)
            if end <= lo:
                continue
            x = dict(index=index, label=r.label, ticker=r.ticker, start=r.start, end=r.end)
            x.update(interval_metrics(px, r.ticker, r.start, r.end))
            labels = [r.label, r.ticker]
            row = change_row(changes[index], "rem", labels, r.end)
            name = row["rem_name"] if row is not None else None
            if name is None:
                row = change_row(changes[index], "add", labels, r.start)
                name = row["add_name"] if row is not None else None
            if name is None and pd.isna(r.end):
                name = cur[index].get(r.label) or cur[index].get(r.ticker)
            x["member_name"], x["store_name"] = name, u.get(r.ticker)
            flags = []
            if x["priced"]:
                if x["file_first"] > max(r.start, START) + pd.Timedelta(days=15):
                    flags.append("starts_inside_interval")
                if x["median_dollar_vol"] < 2e6:
                    flags.append("low_dollar_volume")
                if x["zero_vol_share"] > 0.05:
                    flags.append("zero_volume")
                if x["max_gap"] > 20:
                    flags.append("long_gap")
                if names_similar(name, x["store_name"]) is False:
                    flags.append("name_mismatch")
            stub = (0 < x["priced"] < 0.05 * x["sessions"]
                    and x["file_first"] >= px.cal[-1] - pd.Timedelta(days=180))
            if stub:
                flags = ["stub_series"]
            later = not x["priced"] and pd.notna(x["file_first"]) and x["file_first"] >= end
            if later:
                flags.append("file_starts_after_interval")
            x["flags"] = ",".join(flags)
            hit = curated[(curated["index"] == index) & (curated["label"] == r.label)
                          & (curated["start"] < end) & (curated["end"] > max(r.start, lo))]
            if len(hit):
                x["verdict"] = "wrong" if (hit["verdict"] == "wrong").any() else "suspicious"
                x["evidence"] = "; ".join(hit["evidence"])
                x["source_url"] = " ".join(dict.fromkeys(hit["url"]))
            elif not x["priced"] or stub:
                x["verdict"], x["evidence"], x["source_url"] = "no data", "", ""
            elif flags and r.ticker not in REVIEWED_FINE:
                x["verdict"] = "suspicious"
                x["evidence"], x["source_url"] = "heuristic flag, not checked by hand", ""
            else:
                x["verdict"], x["evidence"], x["source_url"] = "fine", "", ""
            x["action"] = {"wrong": "drop the interval, see recovery table",
                           "suspicious": "keep, check before single-name use",
                           "no data": "none", "fine": "keep"}[x["verdict"]]
            rows.append(x)
    return pd.DataFrame(rows)


def wrong_company_table(px: Prices) -> pd.DataFrame:
    """The curated rows, with the store's own number on the cited date."""
    w = pd.DataFrame(WRONG)
    w["ticker"] = w["label"]
    w["store_first"] = [px[t].index[0] if len(px[t]) else pd.NaT for t in w["ticker"]]
    w["store_value"] = [px.at(r.ticker, r.check_date) if isinstance(r.check_date, str) else np.nan
                        for r in w.itertuples()]
    w["cited_value_matches"] = np.where(
        w["store_expect"].notna(), (w["store_value"] / w["store_expect"] - 1).abs() < 0.001, None)
    w["recover_from"] = [", ".join(x["file"] for x in RECOVERY
                                   if x["index"] == r.index_ and x["label"] == r.label)
                         for r in w.rename(columns={"index": "index_"}).itertuples()]
    w["action"] = np.where(w["verdict"] == "wrong", "drop interval", "keep, flag")
    return w


# ====================================================================== 2. survivorship

def covered(px: Prices, tickers, date) -> list[str]:
    """Tickers with a close in the 5 sessions up to ``date``."""
    i = px.cal.searchsorted(date, side="right")
    lo = px.cal[max(i - 5, 0)]
    return [t for t in tickers if len(px[t].loc[lo:date])]


def members_at(m: pd.DataFrame, date) -> pd.DataFrame:
    return m[(m["start"] <= date) & (m["end"].isna() | (m["end"] > date))]


def wrong_labels_at(index: str, date) -> set[str]:
    return {w["label"] for w in WRONG if w["index"] == index and w["verdict"] == "wrong"
            and w["start"] <= date < w["end"]}


def recovery_at(index: str, date) -> dict[str, str]:
    return {r["label"]: r["file"] for r in RECOVERY if r["index"] == index
            and r["start"] <= date and (pd.isna(r["end"]) or date < r["end"])}


def monthly_coverage(px: Prices, m: pd.DataFrame, index: str) -> pd.DataFrame:
    month_ends = pd.Series(px.cal, index=px.cal).resample("ME").last().dropna()
    first = START if index == "sp500" else NDX_START
    rows = []
    for d in month_ends[month_ends >= first]:
        live = members_at(m, d)
        pairs = dict(zip(live["label"], live["ticker"], strict=True))
        raw = set(covered(px, sorted(set(pairs.values())), d))
        priced = sum(t in raw for t in pairs.values())
        bad = wrong_labels_at(index, d)
        clean = {lab: t for lab, t in pairs.items() if lab not in bad}
        clean_n = sum(t in raw for t in clean.values())
        for lab, f in recovery_at(index, d).items():
            if lab in pairs:
                clean[lab] = f
        rec = set(covered(px, sorted(set(clean.values())), d))
        rec_n = len({t for t in clean.values() if t in rec})
        n = len(pairs)
        rows.append(dict(date=d, members=n, priced=priced, priced_clean=clean_n,
                         priced_recovered=rec_n, share=priced / n, share_clean=clean_n / n,
                         share_recovered=rec_n / n))
    return pd.DataFrame(rows)


def missing_members(px: Prices, m: pd.DataFrame, index: str) -> pd.DataFrame:
    """Member intervals where the store has a price on less than half of the sessions, or a
    series of the wrong company."""
    lo = START if index == "sp500" else NDX_START
    rows = []
    for r in m.itertuples(index=False):
        x = interval_metrics(px, r.ticker, max(r.start, lo), r.end)
        if not x["sessions"]:
            continue
        wrong = any(w["index"] == index and w["label"] == r.label and w["verdict"] == "wrong"
                    and w["start"] <= max(r.start, lo) < w["end"] for w in WRONG)
        share = x["priced"] / x["sessions"]
        if share >= 0.5 and not wrong:
            continue
        rec = [v["file"] for v in RECOVERY if v["index"] == index and v["label"] == r.label]
        rows.append(dict(index=index, label=r.label, ticker=r.ticker, start=r.start, end=r.end,
                         sessions=x["sessions"], priced=x["priced"], share_priced=share,
                         wrong_series=wrong, recover_from=", ".join(rec)))
    return pd.DataFrame(rows)


# Why the sampled names are missing, where the change table does not say. Value: (category,
# statement, page). Pages are the Wikipedia articles fetched on 2026-12-22 unless given.
FATE = {
    "AAMRQ": ("bankrupt", "Chapter 11 in 2011, merged 2013", "AMR_Corporation"),
    "ACAS": ("acquired", "sold in January 2017", "American_Capital"),
    "AMCC": ("acquired", "bought by MACOM 2017", "Applied_Micro_Circuits_Corporation"),
    "ATGE": ("renamed, still listed", "Adtalem renamed Covista 2026", "Adtalem_Global_Education"),
    "AVP": ("acquired", "bought by Natura 2020", "Avon_Products"),
    "CEN": ("split or renamed", "split 2001, old Ceridian became Arbitron", "Ceridian"),
    "CF": ("acquired", "Charter One bought by Citizens 2004", "Citizens_Financial_Group"),
    "CMVT": ("delisted", "Nasdaq delisting 2007 (accounting)", "Comverse_Technology"),
    "CNG": ("acquired", "bought by Dominion 2000", "Dominion_Energy"),
    "CVH": ("acquired", "bought by Aetna (change table)",
            "Historical_components_of_the_S%26P_500"),
    "DISH": ("acquired", "merged back into EchoStar 2023", "Dish_Network"),
    "ESV": ("acquired", "Valaris bought by Transocean 2026", "Valaris_Limited"),
    "ETS": ("taken private", "Enterasys went private 2005-06", "Enterasys_Networks"),
    "FPC": ("acquired", "merged with Carolina P&L 2000", "Progress_Energy_Inc"),
    "FTR": ("bankrupt", "bankruptcy filing April 2020", "Frontier_Communications"),
    "G": ("acquired", "merged into Procter & Gamble 2005", "Gillette"),
    "GTW": ("acquired", "bought by Acer", "Gateway,_Inc."),
    "HSH": ("acquired", "bought by Tyson 2014", "Hillshire_Brands"),
    "JNS": ("acquired", "merged with Henderson 2017", "Janus_Capital_Group"),
    "MEDI": ("acquired", "bought by AstraZeneca 2007", "MedImmune"),
    "MWV": ("acquired", "merged with Rock-Tenn 2015", "MeadWestvaco"),
    "OGN": ("acquired", "bought by Sun Pharma 2026", "Organon_%26_Co."),
    "PBY": ("acquired", "merger agreement with Icahn 2015", "Pep_Boys"),
    "QEP": ("acquired", "bought by Diamondback 2021", "Diamondback_Energy"),
    "SEBL": ("acquired", "bought by Oracle", "Siebel_Systems"),
    "SMI": ("taken private", "Springs went private 2001", "Springs_Global"),
    "SOV": ("acquired", "bought by Santander 2009", "Santander_Bank"),
    "SVU": ("acquired", "bought by United Natural Foods 2018", "SuperValu_(United_States)"),
    "TECH": ("acquired", "bought by Merck KGaA, December 2026", "Bio-Techne"),
    "TEK": ("acquired", "bought by Danaher 2007", "Tektronix"),
    "TLAB": ("taken private", "bought by Marlin Equity 2013", "Tellabs"),
    "TOS": ("acquired", "merged into Phillips 2001", "Tosco_Corporation"),
    "TRW": ("acquired", "bought by Northrop Grumman 2002", "TRW_Inc."),
    "TUP": ("bankrupt", "Chapter 11 2024", "Tupperware_Brands"),
    "UPC": ("acquired", "bought by Regions 2004", "Union_Planters_Bank"),
    "WLA": ("acquired", "bought by Pfizer 2000", "Warner%E2%80%93Lambert"),
    "WLP": ("acquired", "merged with Anthem 2004", "Elevance_Health"),
    "WRK": ("acquired", "merged with Smurfit Kappa 2024", "WestRock"),
}


def missing_sample(missing: pd.DataFrame, changes: pd.DataFrame, n: int = 60,
                   seed: int = 2026) -> pd.DataFrame:
    """Random sample of missing S&P 500 names with a cited reason where one could be found."""
    base = missing[~missing["wrong_series"]].drop_duplicates("ticker")
    s = base.sample(n, random_state=seed).sort_values("ticker")
    rows = []
    for r in s.itertuples(index=False):
        row = change_row(changes, "rem", [r.label], r.end)
        cat, text, url = "not determined", "", ""
        if row is not None and name_tokens(row["rem_name"])[:1] and \
                name_tokens(row["rem_name"])[0] in name_tokens(row["reason"]) and \
                re.search("acquir|merg|bought|purchas", row["reason"], re.I):
            cat, text, url = "acquired", row["reason"], SP_HIST
        if r.label in FATE:
            cat, text, page = FATE[r.label]
            url = WIKI + page
        rows.append(dict(label=r.label, start=r.start, end=r.end, category=cat, reason=text,
                         source_url=url))
    return pd.DataFrame(rows)


def exit_side(px: Prices, m: pd.DataFrame, changes: pd.DataFrame, index: str) -> pd.DataFrame:
    """Each departure since 2000 with whether the store has a close in the 60 days after."""
    rows = []
    lo = START if index == "sp500" else NDX_START
    last_ok = px.cal[-1] - pd.Timedelta(days=60)
    for r in m.itertuples(index=False):
        if pd.isna(r.end) or not (lo < r.end <= last_ok):
            continue
        again = m[(m["start"] >= r.end - pd.Timedelta(days=3))
                  & (m["start"] <= r.end + pd.Timedelta(days=3))
                  & ((m["ticker"] == r.ticker) | (m["label"] == r.label))]
        if len(again):
            continue  # a relabel, not a departure
        after = px[r.ticker].loc[r.end + pd.Timedelta(days=1): r.end + pd.Timedelta(days=60)]
        row = change_row(changes, "rem", [r.label, r.ticker], r.end)
        reason = "" if row is None else row["reason"]
        if re.search("market cap|market value|representative", reason, re.I):
            cat = "market value"
        elif re.search("acquir|merg|bought|purchas|private", reason, re.I):
            cat = "deal"
        elif re.search("bankrupt|chapter 11|receivership|conservator", reason, re.I):
            cat = "failure"
        else:
            cat = "other or not stated"
        wrong = r.label in wrong_labels_at(index, r.end - pd.Timedelta(days=1))
        rows.append(dict(index=index, label=r.label, end=r.end, category=cat,
                         price_after=bool(len(after)) and not wrong))
    return pd.DataFrame(rows)


def equal_weight_gap(px: Prices, m: pd.DataFrame) -> pd.DataFrame:
    """Data check: yearly return of an equal-weight average of the priced point-in-time members
    minus RSP (from 2004) and minus the French market. Only the gaps are kept."""
    tickers = sorted(set(m["ticker"]) & px.have)
    close = px.wide([*tickers, "RSP"], "close")
    me = close.resample("ME").last()
    ret = me.pct_change(fill_method=None)
    ew = {}
    for prev, cur in zip(me.index[:-1], me.index[1:], strict=True):
        live = members_at(m, prev)
        bad = wrong_labels_at("sp500", prev)
        names = [t for t in set(live.loc[~live["label"].isin(bad), "ticker"]) if t in ret.columns]
        ew[cur] = ret.loc[cur, names].mean()
    ew = pd.Series(ew)
    french = pd.read_parquet(ext_root() / "french" / "daily.parquet")
    market = (1 + french["mkt_rf"] + french["rf"]).resample("ME").prod() - 1
    rows = []
    for y in range(2000, 2026):
        e = ew[ew.index.year == y]
        if len(e) != 12:
            continue
        year = (1 + e).prod() - 1
        rsp = ret["RSP"][ret.index.year == y]
        mk = market[market.index.year == y]
        rows.append(dict(
            year=y,
            gap_vs_rsp=year - ((1 + rsp).prod() - 1) if rsp.notna().sum() == 12 else np.nan,
            gap_vs_french_market=year - ((1 + mk).prod() - 1) if len(mk) == 12 else np.nan))
    return pd.DataFrame(rows)


# ====================================================================== 4. bad prices

# Spin-off days. ``after`` = (parent close + child value) / close before - 1, with the ratios from
# the cited document. "lower" = bound with the unpriced child counted as zero.
SPINOFFS = [
    dict(ticker="DHR", date="2016-07-05", child="FTV", per_share=0.5, old=1, bound=False,
         url="https://sec.gov/Archives/edgar/data/313616/000119312516609932/d16636dex991.htm"),
    dict(ticker="XRX", date="2017-01-03", child="CNDT", per_share=0.2, old=1, bound=False,
         url="https://www.kmworld.com/Articles/News/News/"
             "Xerox-Completes-Separation-of-Conduent-115535.aspx"),
    dict(ticker="EXPE", date="2011-12-21", child="TRIP", per_share=0.5, old=2, bound=False,
         url="https://prnewswire.com/news-releases/"
             "expedia-inc-completes-spin-off-of-tripadvisor-inc-135968313.html"),
    dict(ticker="VTR", date="2015-08-18", child=None, per_share=0.25, old=1, bound=True,
         url="https://www.sec.gov/Archives/edgar/data/0000740260/000104746915006934/"
             "a2225758zex-99_1.htm"),
    dict(ticker="JCI", date="2007-07-02", child="TEL", per_share=1.0, old=4, bound=True,
         url="https://www.sec.gov/Archives/edgar/data/0001385157/000104746907004833/"
             "a2178368zex-99_1.htm"),
]
SPIN_UNVERIFIED = [("DD", "2019-06-03"), ("DLX", "2001-01-02"), ("ETN", "2001-01-02"),
                   ("CNP", "2002-10-01")]


def day_returns(px: Prices, t: str, date) -> tuple[float, float, float, float]:
    d = px[t]
    i = d.index.get_loc(T(date))
    adj = d["close"].iloc[i] / d["close"].iloc[i - 1] - 1
    raw = d["close_raw"].iloc[i] / d["close_raw"].iloc[i - 1] - 1
    return float(adj), float(raw), float(d["close_raw"].iloc[i - 1]), float(d["close_raw"].iloc[i])


def spinoff_checks(px: Prices) -> pd.DataFrame:
    rows = []
    for s in SPINOFFS:
        adj, raw, before, after = day_returns(px, s["ticker"], s["date"])
        child = 0.0 if s["child"] is None else px.at(s["child"], s["date"])
        implied = (after + s["per_share"] * child) / (s["old"] * before) - 1
        rows.append(dict(ticker=s["ticker"], date=T(s["date"]), store_return=adj,
                         raw_return=raw, implied_return=implied, implied_is_lower_bound=s["bound"],
                         error=adj - implied, verdict="wrong", url=s["url"]))
    for t, date in SPIN_UNVERIFIED:
        adj, raw, _, _ = day_returns(px, t, date)
        rows.append(dict(ticker=t, date=T(date), store_return=adj, raw_return=raw,
                         implied_return=np.nan, implied_is_lower_bound=False, error=np.nan,
                         verdict="suspicious", url=""))
    return pd.DataFrame(rows)


def etf_tickers() -> set[str]:
    return {t for names in ETF_CLASSES.values() for t in names.split()}


def member_mask(px: Prices, mem: dict, ticker: str) -> np.ndarray:
    """Sessions on which ``ticker`` is in either index (ETFs: always)."""
    if ticker in etf_tickers():
        return np.ones(len(px.cal), bool)
    mask = np.zeros(len(px.cal), bool)
    for m in mem.values():
        for r in m[m["ticker"] == ticker].itertuples(index=False):
            end = r.end if pd.notna(r.end) else px.cal[-1] + pd.Timedelta(days=1)
            mask |= (px.cal >= r.start) & (px.cal < end)
    return mask


def mechanical_checks(px: Prices, mem: dict) -> pd.DataFrame:
    """Stale runs, zero-volume runs, OHLC contradictions, reversing spikes and non-split
    changes of the raw/adjusted factor, on index members and ETFs."""
    etfs = etf_tickers()
    tickers = sorted((set(mem["sp500"]["ticker"]) | set(mem["ndx100"]["ticker"]) | etfs) & px.have)
    spy = px["SPY"]["close"].pct_change()
    splits = np.array([2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 50, 1.5, 1.25, 2.5, 4 / 3])
    splits = np.concatenate([splits, 1 / splits])
    rows = []

    def add(t, issue, a, b, n, note=""):
        rows.append(dict(ticker=t, is_etf=t in etfs, issue=issue, start=a, end=b, n=int(n),
                         note=note))

    for t in tickers:
        own = px[t].index
        if own.duplicated().any():
            add(t, "duplicate_dates", own[own.duplicated()][0], own[own.duplicated()][-1],
                own.duplicated().sum())
        inside = px.cal[member_mask(px, mem, t)]
        inside = inside[(inside >= own[0]) & (inside <= own[-1])]
        holes = inside.difference(own)
        if len(holes):
            add(t, "missing_sessions", holes[0], holes[-1], len(holes))
        d = px[t].reindex(px.cal)
        w = member_mask(px, mem, t) & d["close"].notna().to_numpy()
        if not w.any():
            continue
        x = d[w]
        for issue, flag, least in (("stale_run", x["close_raw"].diff() == 0, 5),
                                   ("zero_volume_run", x["volume"].fillna(0) == 0, 3)):
            group = (~flag).cumsum()
            for k, n in flag.groupby(group).sum().items():
                if n >= least:
                    idx = x.index[(group == k) & flag]
                    add(t, issue, idx[0], idx[-1], n)
        bad = ((x["high"] < x["low"] * (1 - 1e-4)) | (x["close"] > x["high"] * 1.005)
               | (x["close"] < x["low"] * 0.995) | (x["open"] > x["high"] * 1.005)
               | (x["open"] < x["low"] * 0.995))
        if bad.any():
            add(t, "ohlc_contradiction", x.index[bad][0], x.index[bad][-1], bad.sum())
        nonpos = (x[["open", "high", "low", "close", "close_raw"]] <= 0).any(axis=1)
        if nonpos.any():
            add(t, "nonpositive_price", x.index[nonpos][0], x.index[nonpos][-1], nonpos.sum())
        close = px[t]["close"]
        r = close.pct_change()
        nxt = r.shift(-1)
        thr = 0.07 if t in etfs else 0.15
        spike = ((r.abs() > thr) & (nxt.abs() > thr * 0.7) & (np.sign(r) != np.sign(nxt))
                 & (((1 + r) * (1 + nxt) - 1).abs() < 0.35 * r.abs())
                 & (spy.reindex(r.index).abs() < 0.02))
        in_mask = pd.Series(member_mask(px, mem, t), index=px.cal)
        for day in r.index[spike.fillna(False)]:
            if in_mask.get(day, False):
                add(t, "reversing_spike", day, day, 1, f"{r[day]:+.1%} then {nxt[day]:+.1%}")
        factor = px[t]["close_raw"] / close
        step = factor / factor.shift(1)
        step = step[(step - 1).abs() > 0.08]
        for day, f in step.items():
            if np.min(np.abs(f / splits - 1)) > 0.005:
                add(t, "adjustment_step", day, day, 1,
                    f"raw/adjusted factor steps by {f:.3f}, not a normal split: spin-off or "
                    "special dividend; check close_raw and the return before use")
    return pd.DataFrame(rows)


def bad_ranges(px: Prices, mech: pd.DataFrame, spins: pd.DataFrame,
               wrong: pd.DataFrame) -> pd.DataFrame:
    """The exclusion list. ``exclude``: do not use these rows; ``caution``: usable with care."""
    rows = []

    def add(t, a, b, issue, action, evidence):
        rows.append(dict(ticker=t, start=T(a), end=T(b), issue=issue, action=action,
                         evidence=evidence))

    for r in wrong[wrong["verdict"] == "wrong"].itertuples(index=False):
        if r.series_is.endswith("(itself a member then)") or r.label in ("JCI", "DD"):
            add(r.label, r.start, r.end - pd.Timedelta(days=1), "wrong_company", "caution",
                f"series is {r.series_is}, not the company of the membership label")
        else:
            add(r.label, r.start, r.end - pd.Timedelta(days=1), "wrong_company", "exclude",
                f"series is {r.series_is}")
    for r in spins.itertuples(index=False):
        action = "exclude" if r.verdict == "wrong" else "caution"
        add(r.ticker, r.date, r.date, "spin_off_adjustment", action,
            f"store {r.store_return:+.1%}" + ("" if np.isnan(r.implied_return) else
                                               f", implied {r.implied_return:+.1%}"))
    add("CPER", "2014-12-04", "2014-12-05", "bad_print", "exclude", "-33% then +50%, no volume")
    add("CPER", "2015-02-02", "2015-02-03", "bad_print", "exclude", "-29% then +46%, no volume")
    add("CPER", "2012-05-24", "2018-05-22", "thin_trading", "caution",
        "repeated stale and zero-volume runs")
    add("^VIX", "2026-02-06", "2026-02-06", "disagrees_with_fred", "exclude",
        "store 20.37, FRED VIXCLS 17.76")
    z = mech[(mech["issue"] == "zero_volume_run") & ~mech["ticker"].isin(
        ["CPER", "EP", "PARA", "CSR", "VIP", "GENZ", "WBD"])]
    for t, g in z.groupby("ticker"):
        add(t, g["start"].min(), g["end"].max(), "zero_volume", "caution",
            f"{int(g['n'].sum())} zero-volume sessions in the range")
    for r in mech[mech["issue"] == "adjustment_step"].itertuples(index=False):
        add(r.ticker, r.start, r.end, "adjustment_step", "caution", r.note)
    add("WBD", "2026-10-05", "2026-10-05", "bad_print", "exclude", "one stub row with open 0")
    return pd.DataFrame(rows).sort_values(["ticker", "start"]).reset_index(drop=True)


# ====================================================================== cross-checks

def iex_closes() -> pd.DataFrame:
    z = zipfile.ZipFile(raw_path("iex", "individual_stocks_5yr.zip"))
    cols = {}
    for n in z.namelist():
        if n.endswith("_data.csv") and "/._" not in n:
            t = n.split("/")[-1][:-9].replace(".", "-")
            cols[t] = pd.read_csv(io.BytesIO(z.read(n)), parse_dates=["date"]
                                  ).set_index("date")["close"]
    return pd.DataFrame(cols)


def iex_check(px: Prices, iex: pd.DataFrame, n_sample: int = 200, seed: int = 11):
    """Same-ticker comparison (after the recovery and rename table) with the IEX closes."""
    rename = {r["label"]: r["file"] for r in RECOVERY if r["basis"] == "iex"}
    mem = store.read_membership(STORE)
    rename.update({o: t for o, t in zip(mem["orig"], mem["ticker"], strict=True) if o != t})
    pairs = []
    for c in iex.columns:
        t = rename.get(c, c)
        if t not in px.have:
            continue
        j = pd.concat([iex[c], px[t][["close_raw", "close"]]], axis=1, join="inner").dropna()
        if len(j) < 20:
            continue
        j.columns = ["iex", "raw", "adj"]
        j["ri"], j["ra"] = j["iex"].pct_change(), j["adj"].pct_change()
        pairs.append(j.assign(ticker=t, iex_ticker=c))
    p = pd.concat(pairs)
    factors = np.array([1, 2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 50, 1.5, 1.25, 2.5])
    factors = np.unique(np.concatenate([factors, 1 / factors]))
    ratio = (p["iex"] / p["raw"]).to_numpy()
    p["price_ok"] = np.abs(ratio[:, None] / factors[None, :] - 1).min(axis=1) < 1e-3
    diff = (p["ri"] - p["ra"]).abs()
    summary = dict(source="IEX via CNuge/kaggle-code, 2013-02 to 2018-02",
                   tickers=int(p["ticker"].nunique()), instrument_days=int(len(p)),
                   close_within_0_1pct=float((np.abs(ratio - 1) < 1e-3).mean()),
                   close_within_0_1pct_up_to_split=float(p["price_ok"].mean()),
                   return_within_10bp=float((diff.dropna() < 0.001).mean()),
                   return_within_1pct=float((diff.dropna() < 0.01).mean()),
                   days_return_gap_over_5pct=int((diff > 0.05).sum()),
                   iex_tickers=int(iex.shape[1]))
    sample = p.sample(n_sample, random_state=seed).rename_axis("date").reset_index()
    big = p[diff > 0.05].rename_axis("date").reset_index()
    return summary, sample, big


def nav_series(t: str) -> pd.Series:
    import openpyxl
    wb = openpyxl.load_workbook(raw_path("ssga", f"navhist-{t.lower()}.xlsx"), read_only=True,
                                data_only=True)
    rows = {pd.to_datetime(r[0], format="%d-%b-%Y"): r[1]
            for r in wb.worksheets[0].iter_rows(values_only=True)
            if r[0] and isinstance(r[1], int | float)}
    return pd.Series(rows).sort_index()


def other_checks(px: Prices) -> pd.DataFrame:
    """Store closes against issuer NAV, Cboe, FRED and the Alpaca minute bars."""
    rows = []

    def add(name, a, b, note=""):
        j = pd.concat([a, b], axis=1, join="inner").dropna()
        rel = (j.iloc[:, 0] / j.iloc[:, 1] - 1).abs()
        rows.append(dict(check=name, days=len(j), median_abs_bp=float(rel.median() * 1e4),
                         p99_abs_bp=float(rel.quantile(0.99) * 1e4),
                         days_over_50bp=int((rel > 0.005).sum()),
                         days_over_5pct=int((rel > 0.05).sum()), note=note))

    for t in NAV_TICKERS:
        add(f"{t} close_raw vs SSGA NAV", px[t]["close_raw"], nav_series(t),
            "NAV is not the closing price")
    for t, f in (("^GSPC", "SP500"), ("^DJI", "DJIA"), ("^VIX", "VIXCLS")):
        ref = pd.read_csv(raw_path("fred", f"{f}.csv"), parse_dates=[0], index_col=0).iloc[:, 0]
        add(f"{t} vs FRED {f}", px[t]["close"], pd.to_numeric(ref, errors="coerce"))
    for t in ("SPY", "QQQ"):
        m = store.read_intraday_1min(t, store=STORE)
        last = m.groupby(m.index.tz_localize(None).normalize())["close"].last()
        add(f"{t} last Alpaca minute vs Yahoo close_raw", last, px[t]["close_raw"],
            "Alpaca bars are split-adjusted")
    return pd.DataFrame(rows)


def published_number(px: Prices) -> pd.DataFrame:
    """S&P 500 calendar 2008: price and total return as printed in the Wikipedia article."""
    w = wikitext("wiki_sp500_article.json")
    m = re.search(r'\|2008\n\|[^\n]*?([−-]\d+\.\d+)%\n\|[^\n]*?([−-]\d+\.\d+)%', w)
    price, total = (float(g.replace("−", "-")) / 100 for g in m.groups())

    def year(t):
        c = px[t]["close"]
        return float(c.loc[:"2008-12-31"].iloc[-1] / c.loc[:"2007-12-31"].iloc[-1] - 1)

    return pd.DataFrame([
        dict(number="S&P 500 price return 2008 (^GSPC)", published=price, store=year("^GSPC")),
        dict(number="S&P 500 total return 2008 (SPY, adjusted)", published=total,
             store=year("SPY")),
    ]).assign(difference=lambda d: d["store"] - d["published"], url=WIKI + "S%26P_500")


# ====================================================================== 5. membership dates

_MON = (r"(?:Jan(?:uary|\.)?|Feb(?:ruary|\.)?|Mar(?:ch|\.)?|Apr(?:il|\.)?|May|June?|July?|"
        r"Aug(?:ust|\.)?|Sep(?:t(?:ember|\.)?|\.)?|Oct(?:ober|\.)?|Nov(?:ember|\.)?|"
        r"Dec(?:ember|\.)?)")
_DATE = (rf"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday),?\s+)?({_MON})\.?\s+(\d{{1,2}})"
         r"(?:,?\s+(\d{4}))?")
_EFFECTIVE = [
    (r"prior to (?:the )?(?:market )?open(?:ing)?(?: of (?:the )?(?:market|trading))?"
     r"(?: (?:on|for))?\s*", "open"),
    (r"before (?:the )?(?:market )?open(?:ing)?(?: of (?:the )?(?:market|trading))?"
     r"(?: (?:on|for))?\s*", "open"),
    (r"after (?:the )?close of (?:trading|business)(?: on)?\s*", "close"),
    (r"Index(?:®|\s)*(?:\([^)]*\)\s*)?Beginning\s+", "open"),
    (r"Beginning\s+", "open"),
]


def _month(m: str) -> int:
    return "jan feb mar apr may jun jul aug sep oct nov dec".split().index(m[:3].lower()) + 1


def parse_release(html: str) -> tuple[pd.Timestamp | None, list[tuple[pd.Timestamp, str]]]:
    """Release date and the effective dates (``open`` / ``close``) of an index announcement."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "lxml")
    for x in soup(["script", "style", "noscript"]):
        x.extract()
    text = re.sub(r"\s+", " ", soup.get_text(" "))
    title = soup.title.get_text() if soup.title else ""
    m = (re.search(rf"(?:NEW YORK|New York)\s*,?\s*({_MON})\.?\s+(\d{{1,2}}),?\s+(\d{{4}})", text)
         or re.search(rf" - ({_MON})\.? (\d{{1,2}}), (\d{{4}})", title)
         or re.search(rf"({_MON})\.?\s+(\d{{1,2}}),\s+(\d{{4}})", text))
    pub = pd.Timestamp(int(m.group(3)), _month(m.group(1)), int(m.group(2))) if m else None
    eff = []
    for pattern, kind in _EFFECTIVE:
        for x in re.finditer(pattern + _DATE, text):
            month, day, year = _month(x.group(1)), int(x.group(2)), x.group(3)
            if not year and pub is None:
                continue
            y = int(year) if year else pub.year + (1 if month < pub.month - 6 else 0)
            eff.append((pd.Timestamp(y, month, day), kind))
    return pub, sorted(set(eff))


def membership_file_vs_wiki(changes: dict) -> pd.DataFrame:
    """Every S&P 500 add/remove since 2000: file date minus Wikipedia date in days."""
    m = store.read_membership(STORE, raw=True)
    rows = []
    for r in changes["sp500"][changes["sp500"]["date"] >= START].itertuples(index=False):
        for side, col, t in (("add", "start", r.add), ("remove", "end", r.rem)):
            if not t:
                continue
            x = m[(m["ticker"] == t.strip().upper().replace("-", ".")) & m[col].notna()]
            diff = np.nan
            if len(x):
                d = (x[col] - r.date).dt.days
                if d.abs().min() <= 60:
                    diff = int(d[d.abs().idxmin()])
            rows.append(dict(wiki_date=r.date, side=side, ticker=t, file_minus_wiki=diff))
    return pd.DataFrame(rows)


def release_checks(px: Prices, changes: dict) -> pd.DataFrame:
    """File dates against the first trading day announced in the press releases."""
    files = {"sp500": store.read_membership(STORE, raw=True),
             "ndx100": pd.read_csv(store.meta_dir(STORE) / "ndx100_membership.csv",
                                   parse_dates=["start", "end"])}
    rows = []
    for kind, url in announcement_urls():
        path = raw_path("announcements", announcement_file(kind, url))
        if not path.exists():
            continue
        pub, eff = parse_release(path.read_text(encoding="utf-8", errors="replace"))
        index = "sp500" if kind == "sp" else "ndx100"
        ch = changes[index]
        for c in ch[ch["urls"].apply(lambda u, url=url: url in u)].itertuples(index=False):
            days = []
            for e, how in eff:
                if how == "close":
                    after = px.cal[px.cal > e]
                    e = after[0] if len(after) else e + pd.offsets.BDay(1)
                days.append(e)
            if not days:
                continue
            first = min(days, key=lambda d, c=c: abs((d - c.date).days))
            if abs((c.date - first).days) > 60:
                continue  # the cited release is about another change
            for side, col, label in (("add", "start", c.add), ("remove", "end", c.rem)):
                if not label:
                    continue
                t = NDX_ALIASES.get(label, label) if index == "ndx100" else label
                m = files[index]
                x = m[(m["ticker"] == t) & m[col].notna()]
                got = pd.NaT
                if len(x):
                    d = (x[col] - c.date).abs()
                    if d.min().days <= 60:
                        got = x.loc[d.idxmin(), col]
                rows.append(dict(index=index, ticker=label, side=side, announced=pub,
                                 first_day=first, wiki_date=c.date, file_date=got, url=url))
    out = pd.DataFrame(rows).drop_duplicates(["index", "ticker", "side", "wiki_date"])
    out["file_minus_announced_day"] = (out["file_date"] - out["first_day"]).dt.days
    out["notice_days"] = (out["first_day"] - out["announced"]).dt.days
    # parser slip: the release gave no date for this change and another index's date was taken
    return out[~out["ticker"].isin(["LRCX", "NVLS"])].reset_index(drop=True)


# ====================================================================== main

def main() -> None:
    fetch_sources()
    px = Prices()
    mem = memberships()
    changes = {"sp500": parse_changes(wikitext("wiki_sp500_history.json")),
               "ndx100": parse_changes(wikitext("wiki_ndx_history.json"))}

    def save(df, name, csv=False):
        df = df.copy()
        for c in df.columns:
            if df[c].dtype == object:
                df[c] = df[c].map(lambda v: None if v is None else str(v))
        save_clean(df, DS, name)
        if csv:
            df.to_csv(dataset_dir(DS) / "clean" / f"{name}.csv", index=False)
        return df

    summary = series_summary(px)
    save(summary, "series_summary")
    save(coverage_by_class(summary), "coverage_by_class", csv=True)
    save(first_year_counts(summary), "series_first_year")
    save(intraday_coverage(px), "intraday_coverage", csv=True)

    for index, m in mem.items():
        save(monthly_coverage(px, m, index), f"member_coverage_{index}")
    missing = pd.concat([missing_members(px, m, i) for i, m in mem.items()], ignore_index=True)
    save(missing, "missing_members", csv=True)
    save(missing_sample(missing[missing["index"] == "sp500"], changes["sp500"]),
         "missing_sample60", csv=True)
    exits = pd.concat([exit_side(px, m, changes[i], i) for i, m in mem.items()])
    save(exits, "exit_side")
    save(equal_weight_gap(px, mem["sp500"]), "equal_weight_gap", csv=True)

    save(wrong_company_scan(px, mem, changes), "wrong_company_scan", csv=True)
    wrong = wrong_company_table(px)
    save(wrong, "wrong_company_series", csv=True)
    save(pd.DataFrame(RECOVERY), "recovery_map", csv=True)

    spins = spinoff_checks(px)
    save(spins, "spinoff_checks", csv=True)
    mech = mechanical_checks(px, mem)
    save(mech, "mechanical_checks")
    save(bad_ranges(px, mech, spins, wrong), "bad_price_ranges", csv=True)

    iex, sample, big = iex_check(px, iex_closes())
    save(pd.DataFrame([iex]), "crosscheck_iex_summary")
    save(sample, "crosscheck_iex_sample", csv=True)
    save(big, "crosscheck_iex_large_gaps", csv=True)
    save(other_checks(px), "crosscheck_other", csv=True)
    save(published_number(px), "published_number", csv=True)

    save(membership_file_vs_wiki(changes), "membership_vs_wiki", csv=True)
    save(release_checks(px, changes), "membership_vs_releases", csv=True)
    print("done:", dataset_dir(DS) / "clean")


if __name__ == "__main__":
    main()
