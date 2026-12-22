"""Build the event-calendar dataset ``ext/calendars`` (dates and times only, no market returns).

Stages (``python build_calendars.py <stage> ...``; no argument runs all of them):

* ``download``  public files only (no key, no login) into ``ext/calendars/raw/``
* ``build``     parse the raw files into ``ext/calendars/clean/*.parquet``
* ``check``     run the data checks, write ``clean/checks.json``

Every download goes through :func:`common.fetch` (provenance with URL, time, SHA-256).
Sources and their limits are written down in ``docs/research/next-level/data/calendars.md``.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import dataset_dir, ext_root, fetch, read_clean, save_clean  # noqa: E402

DS = "calendars"

# ---------------------------------------------------------------------------- ALFRED (FRED)
ALFRED_BASE = "https://alfred.stlouisfed.org"
ALFRED_RELEASES = {10: "cpi", 50: "empsit", 46: "ppi", 9: "retail", 53: "gdp", 54: "pio"}
# series -> months of history fetched before the first vintage of a batch (about 10 s a request).
# The first vintage that contains a month dates its release: payrolls, unemployment rate, CPI
# (NSA, SA, core SA), advance retail sales (SIC to 2001, NAICS after), then PPI (finished goods,
# final demand), real GNP and GDP, personal income. First-release VALUES come from the same files.
ALFRED_SERIES = {
    "PAYEMS": 18, "UNRATE": 18, "CPIAUCNS": 18, "RETAIL": 18, "RSAFS": 18,
    "CPIAUCSL": 18, "CPILFESL": 18,
    "PPIFGS": 18, "PPIFIS": 18, "GNPC96": 27, "GDPC1": 27, "PI": 18,
}
BATCH = 12  # most lines the public graph download returns


def vintage_list(sid: str) -> list[str]:
    """Vintage dates of one series, read from its ALFRED download page (already on disk)."""

    p = dataset_dir(DS) / "raw" / "alfred" / f"vintages_{sid}.html"
    s = BeautifulSoup(p.read_bytes(), "lxml")
    sel = s.find("select", attrs={"name": "form[selected_vintage_dates][]"})
    if sel is None:
        raise ValueError(f"no vintage list in {p}")
    return sorted(o.get("value") for o in sel.find_all("option"))


def vintage_batches(sid: str) -> list[list[str]]:
    v = vintage_list(sid)
    return [v[i : i + BATCH] for i in range(0, len(v), BATCH)]


def vintage_url(sid: str, vintages: list[str], months_back: int) -> str:
    start = (pd.Timestamp(vintages[0]) - pd.DateOffset(months=months_back)).replace(day=1)
    n = len(vintages)
    return (f"{ALFRED_BASE}/graph/alfredgraph.csv?id={','.join([sid] * n)}"
            f"&vintage_date={','.join(vintages)}&cosd={','.join([f'{start:%Y-%m-%d}'] * n)}")


def download_alfred() -> None:
    for rid, name in ALFRED_RELEASES.items():
        fetch(f"{ALFRED_BASE}/release/downloaddates?rid={rid}&ff=txt", DS,
              f"alfred/release_dates_{rid}_{name}.txt", ua=None)
    for sid, months_back in ALFRED_SERIES.items():
        fetch(f"{ALFRED_BASE}/series/downloaddata?seid={sid}", DS,
              f"alfred/vintages_{sid}.html", ua=None)
        for b in vintage_batches(sid):
            fetch(vintage_url(sid, b, months_back), DS,
                  f"alfred/vint/{sid}/{b[0]}_{b[-1]}.csv", ua=None)
        print(sid, "done", flush=True)


# ---------------------------------------------------------------------------- other downloads
FED = "https://www.federalreserve.gov"
FED_SCHEDULE_RELEASES = [  # tentative meeting schedules: what was public, and when
    "/boarddocs/press/general/1998/199809292/",
    "/boarddocs/press/general/2001/20010716/default.htm",
    "/boarddocs/press/monetary/2002/20020705/default.htm",
    "/boarddocs/press/monetary/2003/20030610/default.htm",
    "/boarddocs/press/monetary/2004/20040625/default.htm",
    "/boarddocs/press/monetary/2005/20050629/default.htm",
    "/boarddocs/press/monetary/2005/20050909/default.htm",
] + [f"/newsevents/pressreleases/monetary{d}.htm" for d in (
    "20060208a", "20060720b", "20070601b", "20080603b", "20090604a", "20100528b", "20110325a",
    "20120516b", "20130405a", "20140605b", "20150511a", "20160628a", "20170511b", "20180525a",
    "20190517a", "20200702a", "20210604a", "20220624a", "20230623a", "20240809a", "20250905a",
    "20261112a", "20110324a", "20130313a")]

JK = "https://raw.githubusercontent.com/marekjarocinski/"
OBAMA_OMB = "https://obamawhitehouse.archives.gov/sites/default/files/omb/"
STATSPOLICY = "https://www.statspolicy.gov/assets/fcsm/files/docs/"
BIDEN = "https://bidenwhitehouse.archives.gov/wp-content/uploads/"
OMB_PDFS = {
    2001: OBAMA_OMB + "assets/inforeg/pei_calendar2001.pdf",
    2008: OBAMA_OMB + "assets/omb/inforeg/pei_calendar2008.pdf",
    2009: OBAMA_OMB + "assets/omb/inforeg/pei_calendar2009.pdf",
    2010: OBAMA_OMB + "assets/information_and_regulatory_affairs/pei_calendar2010.pdf",
    2011: OBAMA_OMB + "inforeg/statpolicy/pei_calendar_2011.pdf",
    2012: OBAMA_OMB + "inforeg/statpolicy/pfei-schedule-of-release-dates-2012.pdf",
    2013: OBAMA_OMB + "inforeg/statpolicy/pfei-schedule-of-release-dates-2013.pdf",
    2014: OBAMA_OMB + "inforeg/statpolicy/pfei-schedule-of-release-dates-2014.pdf",
    2015: OBAMA_OMB + "inforeg/statpolicy/pfei-schedule-of-release-dates-2015-updated.pdf",
    2016: OBAMA_OMB + "inforeg/statpolicy/pfei-schedule-of-release-dates-2016.pdf",
    2018: STATSPOLICY + "OMB_pfei_schedule_of_release_dates_2018.pdf",
    2020: STATSPOLICY + "OMB_pfei_schedule_of_release_dates_2020.pdf",
    2021: STATSPOLICY + "OMB_pfei_schedule_of_release_dates_2021.pdf",
    2022: BIDEN + "2021/09/pfei_schedule_release_dates_2022.pdf",
    2023: BIDEN + "2022/09/pfei_schedule_release_dates_2023.pdf",
    2024: BIDEN + "2023/09/pfei_schedule_release_dates_2024.pdf",
    2025: BIDEN + "2024/09/pfei_schedule_release_dates_cy2025_09202024.pdf",
    2026: "https://www.whitehouse.gov/wp-content/uploads/2025/09/"
          "pfei_schedule_release_dates_cy2026.pdf",
    2027: "https://www.whitehouse.gov/wp-content/uploads/2026/10/FY2027-PFEI.pdf",
}

OTHER_FILES = {
    # NYSE
    "nyse/NYSE-Closings.pdf":
        "https://s3.amazonaws.com/armstrongeconomics-wp/2013/07/NYSE-Closings.pdf",
    "nyse/hours-calendars.html": "https://www.nyse.com/markets/hours-calendars",
    "nyse/nyse_2014_2015.pdf": "https://s2.q4cdn.com/154085107/files/doc_news/archive/"
        "b97d77df-0ecb-4db0-9ced-75bdb9b218ba.pdf",
    "nyse/nyse_2023_2025.pdf": "https://s2.q4cdn.com/154085107/files/doc_news/"
        "NYSE-Group-Announces-2023-2024-and-2025-Holiday-and-Early-Closings-Calendar-2022.pdf",
    "nyse/nyse_2024_2026.pdf": "https://s2.q4cdn.com/154085107/files/doc_news/"
        "NYSE-Group-Announces-2024-2025-and-2026-Holiday-and-Early-Closings-Calendar-2023.pdf",
    # second sources for FOMC times
    "second/jk/jkshocks_update_fed__shocks_fed_jk_t.csv":
        JK + "jkshocks_update_fed/main/shocks_fed_jk_t.csv",
    "second/jk/jkshocks_update_fed__README.md": JK + "jkshocks_update_fed/main/README.md",
    "second/jk/fomc_surprises_source.csv":
        JK + "jkshocks_update_fed/main/source_data/fomc_surprises_jk.csv",
    "second/jk/jkshocks_update_ecb__shocks_ecb_mpd_me_d.csv":
        JK + "jkshocks_update_ecb/main/shocks_ecb_mpd_me_d.csv",
    "second/jk/jkshocks_update_ecb__README.md": JK + "jkshocks_update_ecb/main/README.md",
    "second/frbsf_mps.xlsx":
        "https://www.frbsf.org/wp-content/uploads/monetary-policy-surprises-data.xlsx",
    # Census and BEA schedules
    "census/MARTSreleasedates.xlsx":
        "https://www.census.gov/retail/marts/www/MARTSreleasedates.xlsx",
    "census/calendar-listview.html":
        "https://www.census.gov/economic-indicators/calendar-listview.html",
    "census/calendar-listview-2025.html":
        "https://www.census.gov/economic-indicators/calendar-listview-2025.html",
    "census/calendar-listview-2026.html":
        "https://www.census.gov/economic-indicators/calendar-listview-2026.html",
    "census/retail_release_schedule.html":
        "https://www.census.gov/retail/release_schedule.html",
    "bea/schedule_full.html": "https://www.bea.gov/news/schedule/full",
}


def fed_schedule_name(url_path: str) -> str:
    name = url_path.strip("/").replace("/", "_")
    return name if name.endswith(".htm") else name + ".htm"


def download_fed() -> None:
    for y in range(1980, 2021):
        fetch(f"{FED}/monetarypolicy/fomchistorical{y}.htm", DS, f"fomc/fomchistorical{y}.htm")
    fetch(f"{FED}/monetarypolicy/fomccalendars.htm", DS, "fomc/fomccalendars.htm")
    for y in range(1996, 2006):
        fetch(f"{FED}/newsevents/press/all/{y}all.htm", DS, f"fed_press/{y}all.htm")
    for p in [f"{y}all.htm" for y in range(2006, 2016)] + [
            f"{y}-press.htm" for y in range(2016, 2027)]:
        fetch(f"{FED}/newsevents/pressreleases/{p}", DS, f"fed_press/{p}")
    for u in FED_SCHEDULE_RELEASES:
        fetch(FED + u, DS, f"fed_press/sched_{fed_schedule_name(u)}")


def download_other() -> None:
    for name, url in OTHER_FILES.items():
        fetch(url, DS, name)
    for y, url in OMB_PDFS.items():
        fetch(url, DS, f"omb/pfei_{y}.pdf")


# ---------------------------------------------------------------------------- FOMC parsing
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_M = (r"(?:January|February|March|April|May|June|July|August|September|October|November|December|"
      r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)")
HEADING = re.compile(
    rf"^({_M})(?:/({_M}))?\s+(\d{{1,2}})(?:\s*-\s*(?:({_M})\s+)?(\d{{1,2}}))?\s*"
    r"(?:\(([^)]*)\))?\s*(Meeting|Conference Calls?|Conference call)?\s*-\s*(\d{4})$")


def month_no(name: str) -> int:
    return MONTHS[name[:3].lower()]


def parse_heading(text: str) -> dict | None:
    """``"April/May 30-1 Meeting - 2019"`` -> start, end, kind, label. None if not a meeting."""
    m = HEADING.match(re.sub(r"\s+", " ", text).strip())
    if not m:
        return None
    m1, m1b, d1, m2, d2, label, word, year = m.groups()
    y = int(year)
    start = pd.Timestamp(y, month_no(m1), int(d1))
    end_month = month_no(m2 or m1b or m1)
    end = pd.Timestamp(y + (1 if end_month < start.month else 0), end_month, int(d2 or d1))
    label = (label or "").strip().lower()
    if label in ("cancelled", "notation vote", "unscheduled"):
        kind = label.replace(" ", "_")
    elif word and word.lower().startswith("conference"):
        kind = "conference_call"
    else:
        kind = "meeting"
    return {"start": start, "end": end, "kind": kind}


def _panel(h) -> object:
    par = h
    while par is not None and "panel" not in (par.get("class") or []):
        par = par.parent
    return par


def _released(text: str) -> pd.Timestamp:
    m = re.search(r"\(Released ([A-Z][a-z]+ \d{1,2}, \d{4})\)", text)
    return pd.Timestamp(m.group(1)) if m else pd.NaT


def parse_historical(html: bytes, year: int) -> list[dict]:

    s = BeautifulSoup(html, "lxml")
    rows = []
    for h in s.find_all("h5"):
        head = parse_heading(h.get_text(" ", strip=True))
        if head is None:
            continue
        panel = _panel(h)
        links = [(a.get_text(" ", strip=True), a.get("href") or "") for a in panel.find_all("a")]
        statements = [u for t, u in links if t == "Statement" or (t == "Press Release" and u)]
        minutes = [u for t, u in links if t in ("Minutes", "HTML") and "minutes" in u.lower()]
        txt = re.sub(r"\s+", " ", panel.get_text(" ", strip=True))
        rows.append(head | {
            "heading": h.get_text(" ", strip=True),
            "statement_url": statements[0] if statements else "",
            "extra_statement_urls": " ".join(statements[1:]),
            "minutes_released": _released(txt),
            "minutes_url": minutes[0] if minutes else "",
            "press_conference": any(t == "Press Conference" for t, _ in links),
            "source": f"{FED}/monetarypolicy/fomchistorical{year}.htm",
        })
    return rows


def parse_current(html: bytes) -> list[dict]:
    """The calendar page of 2021 onwards (``fomccalendars.htm``)."""

    s = BeautifulSoup(html, "lxml")
    rows = []
    for d in s.select(".fomc-meeting"):
        year = int(d.find_previous("h4").get_text(strip=True)[:4])
        month = d.select_one("[class*=fomc-meeting__month]").get_text(" ", strip=True)
        days = d.select_one("[class*=fomc-meeting__date]").get_text(" ", strip=True)
        label = re.search(r"\(([^)]*)\)", days)
        nums = re.sub(r"\([^)]*\)", "", days).replace("*", "").strip()
        months = month.split("/")
        heading = f"{months[0]}{'/' + months[1] if len(months) > 1 else ''} {nums}"
        if label:
            heading += f" ({label.group(1)})"
        head = parse_heading(f"{heading} Meeting - {year}")
        if head is None:
            raise ValueError(f"unreadable meeting row: {month} {days} {year}")
        txt = re.sub(r"\s+", " ", d.get_text(" ", strip=True))
        if "Monetary Policy Strategy Meeting" in txt:
            head["kind"] = "strategy_meeting"
        links = [(a.get_text(" ", strip=True), a.get("href") or "") for a in d.find_all("a")]
        statements = [u for t, u in links
                      if re.search(r"/pressreleases/monetary\d{8}a\.htm$", u)]
        minutes = [u for t, u in links if re.search(r"fomcminutes\d{8}\.htm$", u)]
        rows.append(head | {
            "heading": f"{month} {days} {year}",
            "statement_url": statements[0] if statements else "",
            "extra_statement_urls": "",
            "minutes_released": _released(txt),
            "minutes_url": minutes[0] if minutes else "",
            "press_conference": any(t == "Press Conference" for t, _ in links),
            "source": f"{FED}/monetarypolicy/fomccalendars.htm",
        })
    return rows


def fomc_meetings() -> pd.DataFrame:
    """Every meeting, call and vote listed on the Board's pages, 1980 to the last one listed."""
    raw = dataset_dir(DS) / "raw" / "fomc"
    rows: list[dict] = []
    for y in range(1980, 2021):
        rows += parse_historical((raw / f"fomchistorical{y}.htm").read_bytes(), y)
    rows += parse_current((raw / "fomccalendars.htm").read_bytes())
    return pd.DataFrame(rows).sort_values(["end", "start"]).reset_index(drop=True)


def press_list_links(pattern: str) -> list[tuple[str, str]]:
    """(title, url) of press releases whose title matches, from the saved annual lists."""

    out = []
    for p in sorted((dataset_dir(DS) / "raw" / "fed_press").glob("[12]*.htm")):
        s = BeautifulSoup(p.read_bytes(), "lxml")
        for a in s.find_all("a", href=True):
            title = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            if re.search(pattern, title):
                out.append((title, a["href"]))
    return out


def page_name(url: str) -> str:
    path = url.replace("http://www.federalreserve.gov", "")
    return re.sub(r"[^A-Za-z0-9]+", "_", path).strip("_")


def download_fed_releases() -> None:
    """Statement pages (release date and, where stated, time) and minutes releases."""
    m = fomc_meetings()
    urls = [u for u in m.statement_url if u]
    urls += [u for x in m.extra_statement_urls for u in x.split()]
    urls += [u for t, u in press_list_links(r"^Minutes of the Federal Open Market Committee")]
    for u in dict.fromkeys(urls):
        full = u if u.startswith("http") else FED + u
        fetch(full.replace("http://", "https://"), DS, f"fed_release/{page_name(u)}.html")


# ---------------------------------------------------------------------------- NYSE calendar
NY = "America/New_York"
SATURDAY_END = pd.Timestamp("1952-09-29")  # no Saturday session from here on
NYSE_PDF_SOURCE = OTHER_FILES["nyse/NYSE-Closings.pdf"]
NYSE_HOURS_SOURCE = OTHER_FILES["nyse/hours-calendars.html"]
# Full closures after the NYSE document ends (January 2011), with the announcement date.
LATER_CLOSURES = [
    # not listed by the NYSE; both price series have no session (the week's Wednesday traded)
    ("1968-11-11", "Veterans Day closing of the four-day-week period", "1968-11-11",
     "https://finance.yahoo.com/quote/%5EGSPC/history/"),
    ("2012-10-29", "Hurricane Sandy", "2012-10-28",
     "https://www.aol.com/news/2012-10-28-nyse-euronext-statement-on-closure-of-us-markets-o.html"),
    ("2012-10-30", "Hurricane Sandy", "2012-10-29",
     "https://csmonitor.com/layout/set/amphtml/Business/Latest-News-Wires/2012/1029/"
     "Hurricane-Sandy-will-keep-markets-closed-Tuesday"),
    ("2018-12-05", "National Day of Mourning, President George H. W. Bush", "2018-12-01",
     "https://ir.theice.com/press/news-details/2018/"
     "New-York-Stock-Exchange-to-Honor-President-George-H-W-Bush/default.aspx"),
    ("2025-01-09", "National Day of Mourning, President Jimmy Carter", "2024-12-30",
     "https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-"
     "Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-"
     "Day-of-Mourning/default.aspx"),
]
_ENTRY_MONTH = r"(?:Jan\.|Feb\.|Mar\.|Apr\.|May|June|July|Aug\.|Sept\.|Oct\.|Nov\.|Dec\.)"
ENTRY = re.compile(
    rf"^({_ENTRY_MONTH})\s+(\d{{1,2}})(?:,\s*(\d{{4}}))?(?:\s*[-–]\s*(?:({_ENTRY_MONTH})\s+)?"
    r"(\d{1,2}))?(?:,\s*(\d{4}))?\s*(?:\(([^)]*)\))?\s*(.*)$")


def pdf_text(pdf: Path) -> str:
    """Text of a PDF through macOS PDFKit (a tiny Swift program of ours), cached as .txt."""
    txt = pdf.with_suffix(".txt")
    if txt.exists() and txt.stat().st_size:
        return txt.read_text(encoding="utf-8")
    code = ("import Foundation\nimport PDFKit\n"
            "guard let d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) "
            "else { exit(1) }\n"
            "for i in 0..<d.pageCount { print(\"=== PAGE \\(i+1)\"); "
            "print(d.page(at: i)?.string ?? \"\") }\n")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "pdftext.swift"
        src.write_text(code, encoding="utf-8")
        out = subprocess.run(["swift", str(src), str(pdf)], capture_output=True, text=True,
                             check=True, timeout=600).stdout
    txt.write_text(out, encoding="utf-8")
    return out


def _clock(text: str) -> str:
    """``"2:00 pm"`` -> ``"14:00"``; ``"12:00 noon"`` -> ``"12:00"``."""
    m = re.match(r"(\d{1,2}):(\d{2})\s*(am|pm|noon)", text)
    h, mi, half = int(m.group(1)), int(m.group(2)), m.group(3)
    if half == "pm" and h != 12:
        h += 12
    return f"{h:02d}:{mi:02d}"


def classify_closing(text: str) -> dict:
    """What one entry of the NYSE special-closings list did to trading.

    ``kind``: ``closed`` (all day), ``early`` (closed before the normal time, ``close`` given),
    ``late_open``, ``halt`` (interruption or moment of silence: the session stays). A late open
    with an early close counts as ``early``.
    """
    t = re.sub(r"\s+", " ", text)
    late = bool(re.search(r"Opened at|delayed|Trading reopened", t))
    if re.search(r"Closed Saturday", t):
        return {"kind": "closed", "weekdays": [5]}
    if "Four day week" in t:
        return {"kind": "closed", "weekdays": [2]}
    if "ended trading for the day" in t:  # circuit breakers of 27 October 1997
        return {"kind": "early", "close": "15:30"}
    m = re.search(r"(\d{1,2}:\d{2} ?pm) (?:closing|close\b)", t)
    if m:
        return {"kind": "early", "close": _clock(m.group(1))}
    m = re.search(r"Floor closed at (\d{1,2}:\d{2} ?(?:am|pm))", t)
    if m and "Reopened" not in t:
        return {"kind": "early", "close": _clock(m.group(1))}
    if re.search(r"silence|silent|halt|Drill|suspended|between|Computer|Closed from|"
                 r"for two minutes|Closed \d{1,2}:\d{2} ?-|Reopened|^Market closed between",
                 t) and not late:
        return {"kind": "halt"}
    m = re.search(r"[Cc]losed (?:shortly after |at )(\d{1,2}:\d{2} ?(?:am|pm|noon))", t)
    if m:
        close = _clock(m.group(1))
        return {"kind": "halt"} if close > "16:00" else {"kind": "early", "close": close}
    if late:
        return {"kind": "late_open"}
    return {"kind": "closed"}


SCHEDULED_REASONS = re.compile(
    r"Thanksgiving|Christmas|Independence Day|New Year|Good Friday|Decoration|Labor Day|"
    r"Washington|Lincoln|Columbus|Paperwork|paperwork|back office|Closed Saturday|Four day|"
    r"Five day|catch up", re.I)


def parse_nyse_closings(text: str) -> pd.DataFrame:
    """One row per (date, entry) of the list "NYSE special closings, 1885-date"."""
    body = text[text.find("NEW YORK STOCK EXCHANGE SPECIAL CLOSINGS"):]
    lines = []
    for ln in body.split("\n"):
        ln = ln.strip()
        if (ln.startswith("=== PAGE") or re.fullmatch(r"\d{1,2}", ln)
                or "SPECIAL CLOSINGS" in ln or ln == "day."
                or re.match(r"^[23] (Not a closing|Beginning)", ln)
                or ln.startswith("observed on the Trading floor")):
            continue
        lines.append(ln)
    start = re.compile(rf"^{_ENTRY_MONTH}\s+\d{{1,2}}\s*[-–,]")
    entries: list[str] = []
    for ln in lines:
        if start.match(ln) and not (entries and entries[-1].rstrip().endswith("-")):
            entries.append(ln)
        elif entries:
            entries[-1] += " " + ln
    rows = []
    for e in entries:
        # typing error in the document: 12 December 1950 was a Tuesday (a session in both price
        # series); the "Saturday before Christmas Eve" was 23 December, absent from the French data
        e = e.replace("Dec. 12, 1950 (Sat)", "Dec. 23, 1950 (Sat)")
        m = ENTRY.match(e)
        if not m:
            raise ValueError(f"unreadable NYSE entry: {e[:80]}")
        m1, d1, y1, m2, d2, y2, _, desc = m.groups()
        year = int(y2 or y1)
        first = pd.Timestamp(int(y1 or year), month_no(m1), int(d1))
        last = pd.Timestamp(year, month_no(m2 or m1), int(d2)) if d2 else first
        c = classify_closing(desc)
        days = pd.date_range(first, last)
        days = days[days.day_of_week.isin(c.get("weekdays", range(6)))]
        for d in days:
            rows.append({"date": d, "kind": c["kind"], "close": c.get("close"),
                         "reason": desc.strip()[:160], "scheduled": bool(
                             SCHEDULED_REASONS.search(desc)), "source": NYSE_PDF_SOURCE})
    return pd.DataFrame(rows)


def easter(year: int) -> pd.Timestamp:
    """Gregorian Easter Sunday (anonymous algorithm of Meeus, Jones and Butcher)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * ell) // 433
    month = (h + ell - 7 * m + 90) // 25
    day = (h + ell - 7 * m + 33 * month + 19) % 32
    return pd.Timestamp(year, month, day)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> pd.Timestamp:
    """n-th (1-based; -1 = last) given weekday (Mon=0) of a month."""
    if n > 0:
        first = pd.Timestamp(year, month, 1)
        return first + pd.Timedelta(days=(weekday - first.day_of_week) % 7 + 7 * (n - 1))
    last = pd.Timestamp(year, month, 1) + pd.offsets.MonthEnd(0)
    return last - pd.Timedelta(days=(last.day_of_week - weekday) % 7)


def _observed(day: pd.Timestamp, *, saturday_to_friday: bool = True) -> pd.Timestamp | None:
    """NYSE observance of a fixed-date holiday.

    Sunday: the following Monday. Saturday before 29 September 1952: the Saturday itself (a
    trading day then). Saturday from 3 July 1959 (the date the NYSE board adopted the policy):
    the preceding Friday, unless that Friday ends a monthly or yearly accounting period.
    Saturdays in between: no extra closure (those the exchange did close are in its list of
    special closings). ``saturday_to_friday=False`` for New Year's Day (always a year end).
    """
    if day.day_of_week == 6:
        return day + pd.Timedelta(days=1)
    if day.day_of_week == 5 and day >= SATURDAY_END:
        friday = day - pd.Timedelta(days=1)
        ends_month = (friday + pd.offsets.BDay(1)).month != friday.month
        # 29 May 1964 ended a month, yet neither price series has a session that day
        ends_month &= friday != pd.Timestamp("1964-05-29")
        if not saturday_to_friday or day < pd.Timestamp("1959-07-03") or ends_month:
            return None
        return friday
    return day


def nyse_holidays(year: int) -> dict[pd.Timestamp, str]:
    """Regular full-day holidays of one year, 1928 on (the NYSE holiday history)."""
    out: dict[pd.Timestamp, str] = {}

    def add(day, name):
        if day is not None and day.year == year:
            out[day] = name

    add(_observed(pd.Timestamp(year, 1, 1), saturday_to_friday=False), "New Year's Day")
    if year >= 1998:
        add(nth_weekday(year, 1, 0, 3), "Martin Luther King Jr. Day")
    if year <= 1953:
        add(_observed(pd.Timestamp(year, 2, 12)), "Lincoln's Birthday")
    if year >= 1971:
        add(nth_weekday(year, 2, 0, 3), "Washington's Birthday")
        add(nth_weekday(year, 5, 0, -1), "Memorial Day")
    else:
        add(_observed(pd.Timestamp(year, 2, 22)), "Washington's Birthday")
        add(_observed(pd.Timestamp(year, 5, 30)), "Memorial Day")
    add(easter(year) - pd.Timedelta(days=2), "Good Friday")
    if year >= 2022:
        add(_observed(pd.Timestamp(year, 6, 19)), "Juneteenth")
    add(_observed(pd.Timestamp(year, 7, 4)), "Independence Day")
    add(nth_weekday(year, 9, 0, 1), "Labor Day")
    if 1909 <= year <= 1953:
        add(_observed(pd.Timestamp(year, 10, 12)), "Columbus Day")
    if year <= 1968 or year in (1972, 1976, 1980):
        add(nth_weekday(year, 11, 0, 1) + pd.Timedelta(days=1), "Election Day")
    if year in (1918, 1921) or 1934 <= year <= 1953:
        add(_observed(pd.Timestamp(year, 11, 11)), "Armistice Day")
    if 1939 <= year <= 1941:  # the federal date of those years
        add(nth_weekday(year, 11, 3, -1) - pd.Timedelta(days=7), "Thanksgiving Day")
    elif year >= 1942:
        add(nth_weekday(year, 11, 3, 4), "Thanksgiving Day")
    else:
        add(nth_weekday(year, 11, 3, -1), "Thanksgiving Day")
    add(_observed(pd.Timestamp(year, 12, 25)), "Christmas Day")
    return out


def modern_early_closes(year: int) -> dict[pd.Timestamp, str]:
    """13:00 closes by the rule the NYSE has published for recent years (used from 2011).

    Day after Thanksgiving; 24 December and 3 July when they are a Monday to Thursday.
    """
    out = {nth_weekday(year, 11, 3, 4) + pd.Timedelta(days=1): "Day after Thanksgiving"}
    for day, name in ((pd.Timestamp(year, 7, 3), "Day before Independence Day"),
                      (pd.Timestamp(year, 12, 24), "Christmas Eve")):
        if day.day_of_week <= 3:
            out[day] = name
    return out


def normal_close(day: pd.Timestamp) -> str:
    """Regular closing time in New York. Before 1974 it is documented less well (see the sheet)."""
    if day.day_of_week == 5:
        return "12:00"
    if day < SATURDAY_END:
        return "15:00"
    return "15:30" if day < pd.Timestamp("1974-10-01") else "16:00"


def nyse_tables(closings: pd.DataFrame, start: int = 1928, end: int = 2029
                ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rule calendar: (sessions, closures). ``closings`` is :func:`parse_nyse_closings`."""
    holidays: dict[pd.Timestamp, str] = {}
    for y in range(start, end + 1):
        holidays |= nyse_holidays(y)
    closings = closings.assign(date=pd.to_datetime(closings.date))
    special = closings[closings.date.dt.year.between(start, end)]
    closed = special[special.kind == "closed"]
    # "closed on Wednesdays or regular holiday" (1968): no Wednesday closing in a holiday week
    weeks = {d.to_period("W") for d in holidays} | {pd.Timestamp("1968-11-11").to_period("W")}
    closed = closed[~(closed.reason.str.startswith("Four day week")
                      & closed.date.dt.to_period("W").isin(weeks))]
    later = pd.DataFrame([{"date": pd.Timestamp(d), "reason": n, "known_since": pd.Timestamp(k),
                           "source": s} for d, n, k, s in LATER_CLOSURES])
    rows: dict[pd.Timestamp, dict] = {}
    for d, name in holidays.items():
        if d.day_of_week == 6:
            continue
        since = pd.Timestamp(d.year - 1, 1, 1)
        basis = "rule"
        if name == "Juneteenth" and d.year == 2022:
            since, basis = pd.Timestamp("2021-12-31"), "assumed"
        if name == "Martin Luther King Jr. Day" and d.year == 1998:
            since, basis = pd.Timestamp("1997-12-31"), "assumed"
        rows[d] = {"date": d, "type": "holiday", "reason": name, "scheduled": True,
                   "known_since": since, "known_basis": basis, "source": NYSE_PDF_SOURCE
                   if d.year <= 2010 else NYSE_HOURS_SOURCE}
    for r in closed.itertuples():
        if r.date not in rows:
            rows[r.date] = {"date": r.date, "type": "special", "reason": r.reason,
                            "scheduled": False, "known_since": r.date, "known_basis": "same_day",
                            "source": r.source}
    for r in later.itertuples():
        rows[r.date] = {"date": r.date, "type": "special", "reason": r.reason, "scheduled": False,
                        "known_since": r.known_since, "known_basis": "announced"
                        if r.date.year > 2000 else "assumed",
                        "source": r.source}
    closures = pd.DataFrame(rows.values()).sort_values("date").reset_index(drop=True)

    days = pd.date_range(f"{start}-01-01", f"{end}-12-31")
    days = days[(days.day_of_week < 5) | ((days.day_of_week == 5) & (days < SATURDAY_END))]
    days = days[~days.isin(closures.date)]
    ses = pd.DataFrame(index=pd.DatetimeIndex(days, name="date"))
    ses["close_time"] = [normal_close(d) for d in ses.index]
    ses["early_close"] = False
    ses["early_scheduled"] = False
    ses["note"] = ""
    for r in special[special.kind == "early"].itertuples():
        if r.date in ses.index and r.close < ses.at[r.date, "close_time"]:
            ses.loc[r.date, ["close_time", "early_close", "early_scheduled", "note"]] = [
                r.close, True, bool(r.scheduled), r.reason]
    for y in range(max(start, 2011), end + 1):
        for d, name in modern_early_closes(y).items():
            if d in ses.index:
                ses.loc[d, ["close_time", "early_close", "early_scheduled", "note"]] = [
                    "13:00", True, True, name]
    for r in special[special.kind.isin(["late_open", "halt"])].itertuples():
        if r.date in ses.index and not ses.at[r.date, "note"]:
            ses.at[r.date, "note"] = f"{r.kind}: {r.reason}"
    return add_month_position(ses), closures


def add_month_position(ses: pd.DataFrame) -> pd.DataFrame:
    """Turn-of-month columns. Positions count the sessions of the calendar as it turned out, so an
    unscheduled closure near a month end is known here before it was known at the time.

    ``session_of_month`` 1 = first; ``sessions_to_month_end`` 0 = last (tau), 4 = tau-4;
    ``month_end``, ``quarter_end``, ``year_end`` flag the last session of each period.
    """
    out = ses.copy()
    key = out.index.to_period("M")
    g = out.groupby(key)
    out["session_of_month"] = g.cumcount() + 1
    out["sessions_to_month_end"] = g.cumcount(ascending=False)
    out["sessions_in_month"] = g["session_of_month"].transform("size")
    out["month_end"] = out["sessions_to_month_end"] == 0
    out["quarter_end"] = out["month_end"] & out.index.month.isin([3, 6, 9, 12])
    out["year_end"] = out["month_end"] & (out.index.month == 12)
    return out


# ---------------------------------------------------------------------------- FOMC events
_DOW = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday)"
_MN = (r"(?:January|February|March|April|May|June|July|August|September|October|November|"
       r"December)")
SCHED_PAIR = re.compile(
    rf"^{_DOW}, {_MN} \d{{1,2}},? and {_DOW}, ({_MN}) (\d{{1,2}})(?:, (\d{{4}}))?")
SCHED_RANGE = re.compile(
    rf"^({_MN}) (\d{{1,2}})(?:\s*[-–]\s*(?:({_MN}) )?(\d{{1,2}}))?(?:, (\d{{4}}))?\s*(?:\(|\*|$)")


def parse_schedule_release(html: str) -> tuple[pd.Timestamp, list[pd.Timestamp]]:
    """(publication date, decision days listed) of a tentative-schedule press release."""
    soup = BeautifulSoup(html, "lxml")
    main = soup.find(id="article") or soup.find(id="content") or soup.body
    text = main.get_text("\n")
    pub = re.search(rf"(?:Release Date:\s*)?({_MN} \d{{1,2}}, \d{{4}})", text)
    published = pd.Timestamp(pub.group(1))
    year, days = None, []
    pieces = [c.strip() for ln in text.split("\n") for c in re.split(r"\s{3,}|\t", ln.strip())]
    for line in pieces:
        head = re.search(r"(?:schedule for|^For|calendar for|meetings in)\s+(\d{4})", line, re.I)
        if head:
            year = int(head.group(1))
        pair = SCHED_PAIR.match(line)
        rng = None if pair else SCHED_RANGE.match(line)
        if pair:
            month, day, y = pair.groups()
        elif rng and year:
            m1, d1, m2, d2, y = rng.groups()
            month, day = m2 or m1, d2 or d1
        else:
            continue
        value = pd.Timestamp(int(y or year or published.year + 1), month_no(month), int(day))
        if value > published:
            days.append(value)
    return published, days


def schedule_known_since() -> dict[pd.Timestamp, tuple[pd.Timestamp, str]]:
    """Decision day -> (publication date of the first schedule release listing it, URL)."""
    raw = dataset_dir(DS) / "raw" / "fed_press"
    out: dict[pd.Timestamp, tuple[pd.Timestamp, str]] = {}
    for path in FED_SCHEDULE_RELEASES:
        f = raw / f"sched_{fed_schedule_name(path)}"
        published, days = parse_schedule_release(f.read_text(encoding="utf-8", errors="replace"))
        for d in days:
            if d not in out or published < out[d][0]:
                out[d] = (published, FED + path)
    return out


# Meetings added or moved after the tentative schedule: decision day -> (announced, document)
SCHEDULE_CHANGES = {
    "2006-01-31": ("2005-09-09", FED + "/boarddocs/press/monetary/2005/20050909/default.htm"),
    "2006-10-25": ("2006-07-20", FED + "/newsevents/pressreleases/monetary20060720b.htm"),
    **{d: ("2009-02-13", FED + "/newsevents/pressreleases/monetary20090213a.htm")
       for d in ("2009-03-18", "2009-08-12", "2009-09-23", "2009-12-16")},
    "2011-09-21": ("2011-08-26", FED + "/newsevents/speech/bernanke20110826a.htm"),
    "2027-11-17": ("2026-11-12", FED + "/newsevents/pressreleases/monetary20261112a.htm"),
}
CHANGE_FILES = {
    "fed_press/change_20090213a.htm": FED + "/newsevents/pressreleases/monetary20090213a.htm",
    "fed_press/change_bernanke20110826a.htm":
        FED + "/newsevents/speech/bernanke20110826a.htm",
}
RELEASE_AT = re.compile(r"For release at (\d{1,2})(?::(\d\d))? ?([ap])\.?m")
EVENT_COLUMNS = ["event", "period", "release_ts", "date", "scheduled", "known_since",
                 "known_basis", "time_basis", "cancelled_on", "source", "confidence", "note"]


def ts(day, clock: str) -> pd.Timestamp:
    """New York wall-clock time on a date, as a tz-aware stamp (handles daylight saving)."""
    return pd.Timestamp(f"{pd.Timestamp(day):%Y-%m-%d} {clock}").tz_localize(NY)


def event_row(event: str, period: str, release_ts: pd.Timestamp, *, scheduled: bool,
              known_since, known_basis: str, time_basis: str, source: str,
              confidence: str = "high", cancelled_on=None, note: str = "") -> dict:
    return {"event": event, "period": period, "release_ts": release_ts,
            "date": release_ts.tz_localize(None).normalize(), "scheduled": scheduled,
            "known_since": pd.Timestamp(known_since).normalize(), "known_basis": known_basis,
            "time_basis": time_basis,
            "cancelled_on": pd.NaT if cancelled_on is None else pd.Timestamp(cancelled_on),
            "source": source, "confidence": confidence, "note": note}


def statement_time(url: str) -> str | None:
    """``HH:MM`` printed on a statement page ("For release at 2:00 p.m."), if any."""
    f = dataset_dir(DS) / "raw" / "fed_release" / f"{page_name(url)}.html"
    if not url or not f.exists():
        return None
    text = BeautifulSoup(f.read_bytes(), "lxml").get_text(" ")
    m = RELEASE_AT.search(re.sub(r"\s+", " ", text))
    if not m:
        return None
    hour = int(m.group(1)) % 12 + (12 if m.group(3) == "p" else 0)
    return f"{hour:02d}:{int(m.group(2) or 0):02d}"


def second_source_times() -> pd.DataFrame:
    """FOMC announcement stamps of Bauer and Swanson (1988-2023) and Jarocinski-Karadi."""
    raw = dataset_dir(DS) / "raw" / "second"
    bs = pd.read_excel(raw / "frbsf_mps.xlsx", sheet_name="FOMC (update 2023)")
    clock = pd.to_datetime(bs.Time.astype(str).str.strip().str.upper(), format="%I:%M%p")
    a = pd.DataFrame({"date": pd.to_datetime(bs.Date), "clock": clock.dt.strftime("%H:%M"),
                      "unscheduled": bs.Unscheduled == 1, "who": "bs"})
    jk = pd.read_csv(raw / "jk" / "jkshocks_update_fed__shocks_fed_jk_t.csv")
    start = pd.to_datetime(jk.start)
    b = pd.DataFrame({"date": start.dt.normalize(), "clock": start.dt.strftime("%H:%M"),
                      "unscheduled": pd.NA, "who": "jk"})
    return pd.concat([a, b]).sort_values(["date", "who", "clock"]).reset_index(drop=True)


def regime_time(day: pd.Timestamp, press_conference: bool) -> str:
    """Usual statement time: 14:15 (1994 to 2012), 12:30 on press-conference days of 2011 and
    2012, 14:00 from March 2013."""
    if day >= pd.Timestamp("2013-03-01"):
        return "14:00"
    if day >= pd.Timestamp("2011-04-01") and press_conference:
        return "12:30"
    return "14:15"


def fed_funds_target() -> pd.Series:
    """Days on which the funds-rate target changed (FRED DFEDTAR, then DFEDTARU), 1982 on."""
    raw = dataset_dir(DS) / "raw" / "fred"
    parts = []
    for name in ("DFEDTAR", "DFEDTARU"):
        x = pd.read_csv(raw / f"{name}.csv", index_col=0, parse_dates=True).iloc[:, 0]
        parts.append(pd.to_numeric(x, errors="coerce").dropna())
    level = pd.concat(parts).sort_index()
    return level.diff()[lambda d: d.abs() > 1e-9]


def pre1994_time(day: pd.Timestamp, stamps: pd.DataFrame, sessions: pd.DatetimeIndex
                 ) -> tuple[pd.Timestamp, str]:
    """When the market could read a decision before statements existed (February 1994): the
    open market operations of the following days, about 11:30."""
    near = stamps[(stamps.date > day) & (stamps.date <= day + pd.Timedelta(days=4))]
    if len(near):
        r = near.iloc[0]
        return ts(r.date, r.clock), "second_source_next_operation"
    return ts(sessions[sessions > day][0], "11:30"), "assumed_next_session"


def fomc_events(sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """FOMC_SCHEDULED, FOMC_UNSCHEDULED, FOMC_MINUTES and FOMC_PRESSCONF rows."""
    m = fomc_meetings()
    m.loc[m.end == pd.Timestamp("2003-09-15"), "kind"] = "strategy_meeting"  # no decision
    stamps = second_source_times()
    listed = schedule_known_since()
    rows = []

    def known(day):
        key = f"{day:%Y-%m-%d}"
        if key in SCHEDULE_CHANGES:
            return SCHEDULE_CHANGES[key][0], "schedule_change"
        if day in listed:
            return listed[day][0], "schedule_release"
        return f"{day.year}-01-01", "assumed_1_january"

    for r in m[m.kind.isin(["meeting", "cancelled"])].itertuples():
        day = r.end
        since, basis = known(day)
        period = f"{r.start:%Y-%m-%d}/{day:%Y-%m-%d}"
        url = r.statement_url or ""
        full = url if url.startswith("http") or not url else FED + url
        common = dict(scheduled=True, known_since=since, known_basis=basis)
        if r.kind == "cancelled":
            rows.append(event_row(
                "FOMC_SCHEDULED", period, ts(day, "14:00"), time_basis="regime",
                source=r.source, cancelled_on="2020-03-15",
                note="meeting cancelled after the unscheduled action of 15 March", **common))
            continue
        stamp = stamps[(stamps.date == day)]
        stated = statement_time(url)
        if day < pd.Timestamp("1994-01-01"):
            when, tb = pre1994_time(day, stamps, sessions)
            conf, note = "low", "no statement before February 1994; market inference time"
        elif stated:
            when, tb, conf, note = ts(day, stated), "statement_page", "high", ""
        elif len(stamp):
            when, tb = ts(day, stamp.iloc[0].clock), "second_source"
            conf, note = "high", ""
        else:
            when, tb = ts(day, regime_time(day, r.press_conference)), "regime"
            conf, note = "medium", ""
        if not url and pd.Timestamp("1994-01-01") <= day <= pd.Timestamp("2000-01-01"):
            note = "no statement released (no change); outcome known by its absence"
        rows.append(event_row("FOMC_SCHEDULED", period, when, time_basis=tb,
                              source=full or r.source, confidence=conf, note=note, **common))
        if pd.notna(r.minutes_released):
            modern = r.minutes_released >= pd.Timestamp("2005-01-01")
            rows.append(event_row(
                "FOMC_MINUTES", period, ts(r.minutes_released, "14:00" if modern else "16:00"),
                scheduled=True, known_since=day if modern else r.minutes_released,
                known_basis="three_week_rule" if modern else "assumed",
                time_basis="regime" if modern else "assumed_late",
                source=r.minutes_url or r.source, confidence="high" if modern else "low"))
        if r.press_conference:
            rows.append(event_row(
                "FOMC_PRESSCONF", period,
                ts(day, "14:15" if day < pd.Timestamp("2013-01-01") else "14:30"),
                time_basis="regime", source=r.source, **common))

    # public statements outside scheduled meetings
    seen: set[pd.Timestamp] = set(m[m.kind == "meeting"].end)
    for r in m[m.kind != "cancelled"].itertuples():
        urls = r.extra_statement_urls.split()
        if r.kind != "meeting":
            urls = [r.statement_url or "", *urls]
        for url in filter(None, urls):
            d = re.search(r"((?:19|20)\d{6})", url)
            if not d:
                continue
            day = pd.Timestamp(d.group(1))
            if day in seen:
                continue
            seen.add(day)
            stated = statement_time(url)
            stamp = stamps[stamps.date == day]
            clock = stated or (stamp.iloc[0].clock if len(stamp) else None)
            rows.append(event_row(
                "FOMC_UNSCHEDULED", f"{r.start:%Y-%m-%d}/{r.end:%Y-%m-%d}",
                ts(day, clock or "16:00"), scheduled=False, known_since=day,
                known_basis="same_day",
                time_basis="statement_page" if stated else
                "second_source" if clock else "assumed_late",
                source=url if url.startswith("http") else FED + url,
                confidence="high" if clock else "low"))

    # rate changes not covered by a meeting or statement above (mostly before 1994)
    scheduled_days = sorted(m[m.kind == "meeting"].end)
    changes = fed_funds_target()
    for row in rows:
        if row["event"] == "FOMC_UNSCHEDULED":
            step = changes[(changes.index - row["date"]).to_series().abs().values
                           <= pd.Timedelta(days=1)]
            row["note"] = (f"funds-rate target change of {step.iloc[0]:+.4g} points"
                           if len(step) else "statement without a target change")
    for day, step in changes.items():
        explained = any(abs((day - d).days) <= 1 for d in seen)
        if explained or day < pd.Timestamp("1988-01-01"):
            continue
        near = stamps[(stamps.date >= day) & (stamps.date <= day + pd.Timedelta(days=1))]
        if day < pd.Timestamp("1994-02-01"):
            when, tb = ((ts(near.iloc[0].date, near.iloc[0].clock), "second_source")
                        if len(near) else (ts(day, "11:30"), "assumed"))
        else:
            when, tb = ts(day, near.iloc[0].clock if len(near) else "16:00"), "second_source"
        last = [d for d in scheduled_days if d <= day]
        rows.append(event_row(
            "FOMC_UNSCHEDULED", f"{last[-1]:%Y-%m-%d}/{day:%Y-%m-%d}", when, scheduled=False,
            known_since=when.tz_localize(None), known_basis="same_day", time_basis=tb,
            source="https://fred.stlouisfed.org/series/DFEDTAR", confidence="low",
            note=f"funds-rate target change of {step:+.4g} points without a statement"))
    return pd.DataFrame(rows, columns=EVENT_COLUMNS)


# ---------------------------------------------------------------------------- Treasury auctions
FISCAL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/"
TD = "https://www.treasurydirect.gov/TA_WS/securities/"


def download_treasury() -> None:
    """Every auction since late 1979 (fiscaldata) and the latest ones (TreasuryDirect)."""
    url = FISCAL + "auctions_query?sort=auction_date&page%5Bsize%5D=10000&page%5Bnumber%5D={}"
    first = fetch(url.format(1), DS, "treasury/auctions_p1.json")
    pages = json.loads(first.read_text(encoding="utf-8"))["meta"]["total-pages"]
    for n in range(2, pages + 1):
        fetch(url.format(n), DS, f"treasury/auctions_p{n}.json")
    fetch(TD + "auctioned?days=120&format=json", DS, "treasury/td_auctioned.json")
    fetch(TD + "announced?days=30&format=json", DS, "treasury/td_announced.json")


def build_auctions() -> pd.DataFrame:
    """One row per auction. ``closing_ts`` is the competitive closing time (results follow within
    minutes); before 2008 the record has no time and 13:00 is assumed (``time_assumed``)."""
    raw = dataset_dir(DS) / "raw" / "treasury"
    rows = []
    for f in sorted(raw.glob("auctions_p*.json")):
        for r in json.loads(f.read_text(encoding="utf-8"))["data"]:
            r = {k: (None if v == "null" else v) for k, v in r.items()}
            rows.append({
                "cusip": r["cusip"], "security_type": r["security_type"],
                "security_term": r["security_term"], "original_term": r["original_security_term"],
                "announcement_date": r["announcemt_date"], "auction_date": r["auction_date"],
                "issue_date": r["issue_date"], "maturity_date": r["maturity_date"],
                "reopening": r["reopening"] == "Yes",
                "offering_amount": r["offering_amt"], "tips": r["inflation_index_security"],
                "frn": r["floating_rate"], "cmb": r["cash_management_bill_cmb"],
                "closing_time": r["closing_time_comp"], "source": FISCAL + "auctions_query"})
    for name in ("td_auctioned", "td_announced"):
        for r in json.loads((raw / f"{name}.json").read_text(encoding="utf-8")):
            rows.append({
                "cusip": r["cusip"], "security_type": r["securityType"],
                "security_term": r["securityTerm"],
                "original_term": r.get("originalSecurityTerm") or None,
                "announcement_date": r["announcementDate"][:10],
                "auction_date": r["competitiveAuctionCloseDate"][:10],
                "issue_date": r["issueDate"][:10], "maturity_date": r["maturityDate"][:10],
                "reopening": r.get("reopening") == "Yes",
                "offering_amount": r.get("offeringAmount") or None,
                "tips": r.get("tips"), "frn": r.get("floatingRate"),
                "cmb": r.get("cashManagementBillCMB"),
                "closing_time": r.get("competitiveAuctionCloseTime") or None,
                "source": TD + name.split("_")[1]})
    x = pd.DataFrame(rows).drop_duplicates(["cusip", "auction_date"], keep="first")
    for col in ("announcement_date", "auction_date", "issue_date", "maturity_date"):
        x[col] = pd.to_datetime(x[col])
    x["offering_amount"] = pd.to_numeric(x.offering_amount, errors="coerce")
    for col in ("tips", "frn", "cmb"):
        x[col] = x[col].eq("Yes")
    clock = pd.to_datetime(x.closing_time, format="%I:%M %p", errors="coerce")
    x["time_assumed"] = clock.isna()
    text = clock.dt.strftime("%H:%M").fillna("13:00")
    x["closing_ts"] = pd.DatetimeIndex(
        x.auction_date + pd.to_timedelta(text + ":00")).tz_localize(NY)
    x["known_since"] = x.announcement_date
    return x.drop(columns="closing_time").sort_values(["auction_date", "cusip"]).reset_index(
        drop=True)


# ---------------------------------------------------------------------------- expiries
OCC_2013 = "https://www.govinfo.gov/content/pkg/FR-2013-05-06/html/2013-10605.htm"
FRIDAY_EXPIRY = pd.Timestamp("2015-02-01")
# Sources of the SPX weekly introduction dates. The cboe.com pages were read once and are not
# in any download list (no further requests to that host).
CBOE_2016 = ("https://ir.cboe.com/news/news-details/2016/"
             "CBOE-to-List-SPX-Monday-Expiring-Weeklys-Options-07-11-2016/default.aspx")
CBOE_2022 = ("https://ir.cboe.com/news/news-details/2022/"
             "Cboe-to-Add-Tuesday-and-Thursday-Expirations-for-SPX-Weeklys-Options-04-13-2022/"
             "default.aspx")
AUG_2016 = ("https://www.prnewswire.com/news-releases/"
            "cboe-holdings-reports-august-2016-trading-volume-300321837.html")
# Federal Register notice (June 2015) that states the VIX settlement-day rule and its holiday cases
VIX_RULE = "https://www.govinfo.gov/content/pkg/FR-2015-06-12/pdf/2015-14362.pdf"
EXPIRY_FILES = {"occ/fr_2013-10605.html": OCC_2013, "cboe/aug2016_volume.html": AUG_2016,
                "govinfo/fr_2015-14362.pdf": VIX_RULE}
# first day a new SPX weekly expiration was listed: (weekday, date, precision, source)
SPX_WEEKLY_INTRODUCTIONS = [
    ("Friday", "2005-01-01", "year", CBOE_2016),
    ("Wednesday", "2016-02-01", "month", CBOE_2016),
    ("Monday", "2016-08-15", "day", AUG_2016),
    ("Tuesday", "2022-04-18", "day", CBOE_2022),
    ("Thursday", "2022-05-11", "day", CBOE_2022),
]


def previous_session(day: pd.Timestamp, sessions: pd.DatetimeIndex) -> pd.Timestamp:
    """The last NYSE session on or before ``day``."""
    return sessions[sessions <= day][-1]


def monthly_option_expiries(sessions: pd.DatetimeIndex, start: str = "1973-04",
                            end: str = "2028-12") -> pd.DataFrame:
    """Standard monthly equity-option expiry: the third Friday, or the session before it.

    ``date`` is the last trading day. Before February 2015 the contracts legally expired on the
    following Saturday (``expiration_date``). ``triple_witching``: March, June, September and
    December from 1983 on (stock-index options exist from that year).
    """
    rows = []
    for p in pd.period_range(start, end, freq="M"):
        third = nth_weekday(p.year, p.month, 4, 3)
        last = previous_session(third, sessions)
        saturday = third + pd.Timedelta(days=1)
        rows.append({
            "kind": "MONTHLY_OPTIONS", "month": str(p), "date": last,
            "expiration_date": saturday if third < FRIDAY_EXPIRY else last,
            "holiday_shifted": last != third,
            "triple_witching": p.month % 3 == 0 and p.year >= 1983})
    out = pd.DataFrame(rows)
    out["known_since"] = out.date - pd.DateOffset(years=1)
    out["known_basis"] = "rule"
    out["source"] = OCC_2013
    return out


def vix_expiry_rule(month: pd.Period, sessions: pd.DatetimeIndex) -> pd.Timestamp:
    """Settlement day of the monthly VIX future or option: the Wednesday 30 days before the
    third Friday of the following month, or the session before it if that Wednesday or that
    Friday is a holiday."""
    nxt = month + 1
    friday = nth_weekday(nxt.year, nxt.month, 4, 3)
    friday = previous_session(friday, sessions) if friday not in sessions else friday
    return previous_session(friday - pd.Timedelta(days=30), sessions)


def build_expiries(sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """Monthly option expiries and VIX monthly settlement days, both from published rules.

    The VIX dates apply :func:`vix_expiry_rule` to the NYSE calendar from April 2004 (VIX
    futures began in 2004). They are not checked against any exchange list: Cboe's terms rule
    out using its files for that, pending the owner's decision.
    """
    options = monthly_option_expiries(sessions)
    rows = []
    for month in pd.period_range("2004-04", "2028-12", freq="M"):
        day = vix_expiry_rule(month, sessions)
        rows.append({"kind": "VIX_MONTHLY", "month": str(month), "date": day,
                     "expiration_date": day, "holiday_shifted": day.day_of_week != 2,
                     "triple_witching": False, "known_since": day - pd.DateOffset(months=3),
                     "known_basis": "rule", "source": VIX_RULE})
    out = pd.concat([options, pd.DataFrame(rows)], ignore_index=True)
    return out.sort_values(["date", "kind"]).reset_index(drop=True)


# ---------------------------------------------------------------------------- shutdowns, DST,
# tax days, elections
HOUSE = "https://history.house.gov/Institution/Shutdown/Government-Shutdowns/"
ECB_TIMES = "https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220627~73acedf868.en.html"
MORE_FILES = {
    "shutdown/house.html": HOUSE,
    "shutdown/crs_rs20348.html": "https://www.everycrsreport.com/reports/RS20348.html",
    "ecb/new_times_2022.html": ECB_TIMES,
    "tax/irs_2020.html": "https://www.irs.gov/newsroom/tax-day-now-july-15-treasury-irs-extend-"
    "filing-deadline-and-federal-tax-payments-regardless-of-amount-owed",
    "tax/irs_2021.html": "https://www.irs.gov/newsroom/tax-day-for-individuals-extended-to-may-17-"
    "treasury-irs-extend-filing-and-payment-deadline",
}


def parse_funding_gaps(html: str) -> pd.DataFrame:
    """The House historian's table: one row per funding gap since fiscal 1977.

    ``start`` is the first day without budget authority, ``end`` the day funding was restored.
    """
    rows = []
    table = BeautifulSoup(html, "lxml").find("table")
    for tr in table.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
        if len(cells) < 5 or not re.match(r"\d{4}", cells[0]):
            continue
        ended, restored = (pd.Timestamp(re.search(r"[A-Z][a-z]+ \d{1,2}, \d{4}", c).group(0))
                           for c in (cells[1], cells[3]))
        rows.append({
            "fiscal_year": int(cells[0][:4]), "start": ended + pd.Timedelta(days=1),
            "end": restored,
            "full_or_partial": cells[0].split()[-1],
            "shutdown_procedures": cells[4].startswith("Yes"), "source": HOUSE})
    return pd.DataFrame(rows)


def dst_transitions(start: int = 1967, end: int = 2029) -> pd.DataFrame:
    """Dates on which New York's UTC offset changes (the zone database, from the Uniform Time
    Act on); ``offset_hours`` is the offset from that day."""
    days = pd.date_range(f"{start}-01-01", f"{end}-12-31")
    noon = (days + pd.Timedelta(hours=12)).tz_localize(NY)
    off = pd.Series([t.utcoffset().total_seconds() / 3600 for t in noon], index=days)
    change = off[off.diff().fillna(0) != 0]
    return pd.DataFrame({"date": change.index, "offset_hours": change.values.astype(int),
                         "source": "IANA time zone database (zoneinfo)"})


TAX_DAY_OVERRIDES = {2020: ("2020-07-15", "2020-03-21", "tax/irs_2020.html"),
                     2021: ("2021-05-17", "2021-03-17", "tax/irs_2021.html")}


def tax_days(start: int = 1955, end: int = 2028) -> pd.DataFrame:
    """Federal individual filing deadline (15 April, shifted for weekends and, from 2007, for
    Emancipation Day in the District of Columbia; postponed in 2020 and 2021)."""
    rows = []
    for y in range(start, end + 1):
        holidays = set()
        if y >= 2007:
            day = pd.Timestamp(y, 4, 16)
            shift = {5: -1, 6: 1}.get(day.day_of_week, 0)
            holidays.add(day + pd.Timedelta(days=shift))
        due = pd.Timestamp(y, 4, 15)
        while due.day_of_week >= 5 or due in holidays:
            due += pd.Timedelta(days=1)
        since, source = pd.Timestamp(y - 1, 1, 1), "rule (15 April, next business day)"
        if y in TAX_DAY_OVERRIDES:
            d, k, f = TAX_DAY_OVERRIDES[y]
            due, since, source = pd.Timestamp(d), pd.Timestamp(k), MORE_FILES[f]
        rows.append({"year": y, "date": due, "known_since": since, "source": source})
    return pd.DataFrame(rows)


def elections(start: int = 1928, end: int = 2028) -> pd.DataFrame:
    """US general elections: the Tuesday after the first Monday of November, even years."""
    rows = []
    for y in range(start, end + 1, 2):
        day = nth_weekday(y, 11, 0, 1) + pd.Timedelta(days=1)
        rows.append({"date": day, "kind": "presidential" if y % 4 == 0 else "midterm",
                     "source": "statute rule (3 U.S.C. 1; 2 U.S.C. 7)"})
    return pd.DataFrame(rows)


def ecb_events() -> list[dict]:
    """ECB Governing Council monetary decisions, dates of Jarocinski and Karadi (1999 on).

    Publication at 13:45 Frankfurt time, from 21 July 2022 at 14:15.
    """
    f = dataset_dir(DS) / "raw" / "second" / "jk" / "jkshocks_update_ecb__shocks_ecb_mpd_me_d.csv"
    rows = []
    for day in pd.to_datetime(pd.read_csv(f).date):
        clock = "14:15" if day >= pd.Timestamp("2022-07-21") else "13:45"
        local = pd.Timestamp(f"{day:%Y-%m-%d} {clock}").tz_localize("Europe/Berlin")
        rows.append(event_row(
            "ECB_DECISION", f"{day:%Y-%m-%d}", local.tz_convert(NY), scheduled=True,
            known_since=pd.Timestamp(day.year, 1, 1), known_basis="assumed_1_january",
            time_basis="regime",
            source="https://github.com/marekjarocinski/jkshocks_update_ecb_202401",
            confidence="medium", note="scheduled flag assumed; times from the usual clock"))
    return rows


# ---------------------------------------------------------------------------- index events
NDX_METHOD = "https://indexes.nasdaqomx.com/docs/methodology_NDX.pdf"
RUSSELL = ("https://lseg.com/en/media-centre/press-releases/ftse-russell/2025/"
           "russell-us-indexes-move-to-semi-annual-reconstitution")
RUSSELL_DEC_2026 = ("https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/"
                    "ftse-russell-announces-december-2026-russell-us-indexes-reconstitution-"
                    "schedule")
MSCI_DATES = "https://www.msci.com/eqb/pressreleases/archive/ir_dates.pdf"
NDX_RELEASES_CHECKED = {
    2013: "2013-12-13", 2020: "2020-12-11", 2021: "2021-12-10", 2022: "2022-12-09",
    2023: "2023-12-08", 2024: "2024-12-13", 2025: "2025-12-12", 2026: "2026-12-11"}
# MSCI "effective date" (first day of the new index) from the review-date release of 11 Nov 2026
MSCI_FUTURE = [("2027-02-09", "2027-03-01"), ("2027-05-10", "2027-05-28"),
               ("2027-08-12", "2027-09-01"), ("2027-11-11", "2027-12-01"),
               ("2028-02-10", "2028-03-01"), ("2028-05-11", "2028-06-01"),
               ("2028-08-14", "2028-09-01"), ("2028-11-13", "2028-12-01")]


def index_events(sessions: pd.DatetimeIndex) -> list[dict]:
    """Announcement and implementation (the close that carries the change) of index reviews.

    Rows are rule-based except where a note says otherwise; see the data sheet.
    """
    rows = []

    def add(event, period, day, *, source, confidence, known, basis, clock="16:00",
            time_basis="close", note=""):
        rows.append(event_row(
            event, period, ts(day, clock), scheduled=True, known_since=known, known_basis=basis,
            time_basis=time_basis, source=source, confidence=confidence, note=note))

    for y in range(2005, 2028):
        for mth in (3, 6, 9, 12):
            period = f"{y}-{mth:02d}"
            add("SP_REBALANCE_CLOSE", period,
                previous_session(nth_weekday(y, mth, 4, 3), sessions),
                source="rule: third Friday of March, June, September, December",
                confidence="medium", known=f"{y}-01-01", basis="rule")
            add("SP_REBALANCE_ANNOUNCEMENT", period,
                previous_session(nth_weekday(y, mth, 4, 1), sessions), clock="17:15",
                time_basis="assumed", source="rule: first Friday of the rebalance month (custom)",
                confidence="low", known=f"{y}-01-01", basis="rule",
                note="customary announcement day, not verified release by release")
    for y in range(2005, 2027):
        third = nth_weekday(y, 12, 4, 3)
        effective = sessions[sessions > third][0]
        announced = sessions[sessions < effective][-6]
        checked = NDX_RELEASES_CHECKED.get(y)
        if checked and announced != pd.Timestamp(checked):
            raise ValueError(f"Nasdaq-100 {y}: rule {announced:%F}, release {checked}")
        conf = "high" if checked else "low" if y < 2013 else "medium"
        add("NDX_RECONSTITUTION_CLOSE", f"{y}-12", previous_session(third, sessions),
            source=NDX_METHOD, confidence=conf, known=f"{y}-01-01", basis="rule",
            note="effective at the open of the next session")
        add("NDX_RECONSTITUTION_ANNOUNCEMENT", f"{y}-12", announced, clock="20:00",
            time_basis="assumed", source=NDX_METHOD, confidence=conf, known=f"{y}-01-01",
            basis="rule", note="release date checked" if checked else "methodology rule")
    for y in range(2004, 2027):
        add("RUSSELL_RECONSTITUTION_CLOSE", f"{y}-06",
            previous_session(nth_weekday(y, 6, 4, 4), sessions), source=RUSSELL,
            confidence="high" if y >= 2024 else "medium", known=f"{y}-03-01", basis="rule")
    add("RUSSELL_RECONSTITUTION_CLOSE", "2026-12", pd.Timestamp("2026-12-11"),
        source=RUSSELL_DEC_2026, confidence="high", known="2026-09-01", basis="announced",
        note="first December reconstitution (proposed as November in January 2025)")
    for y in range(2010, 2027):
        for mth in (2, 5, 8, 11):
            last = sessions[(sessions.year == y) & (sessions.month == mth)][-1]
            add("MSCI_REVIEW_CLOSE", f"{y}-{mth:02d}", last,
                source="rule: last session of February, May, August, November",
                confidence="low", known=f"{y}-01-01", basis="rule")
    for announced, effective in MSCI_FUTURE:
        eff = pd.Timestamp(effective)
        period = f"{eff - pd.Timedelta(days=5):%Y-%m}"
        add("MSCI_REVIEW_CLOSE", period, sessions[sessions < eff][-1], source=MSCI_DATES,
            confidence="high", known="2026-11-11", basis="announced",
            note=f"session before the effective date {effective}")
        add("MSCI_REVIEW_ANNOUNCEMENT", period, pd.Timestamp(announced), clock="17:00",
            time_basis="assumed", source=MSCI_DATES, confidence="high", known="2026-11-11",
            basis="announced")
    return rows


# ---------------------------------------------------------------------------- economic releases
OMB_NAMES = {
    "CPI": "Consumer Price Index", "EMPLOYMENT": "The Employment Situation",
    "PPI": "Producer Price Index", "RETAIL_SALES": "Advance Monthly Sales for Retail",
    "GDP": "Gross Domestic Product", "PCE": "Personal Income and Outlays"}
# event -> (series whose first vintage with a period dates the release, months per period)
RELEASE_SERIES = {
    "CPI": (("CPIAUCNS",), 1), "EMPLOYMENT": (("PAYEMS",), 1),
    "PPI": (("PPIFGS", "PPIFIS"), 1), "RETAIL_SALES": (("RETAIL", "RSAFS"), 1),
    "GDP": (("GNPC96", "GDPC1"), 3), "PCE": (("PI",), 1)}
FIRST_RELEASE_SERIES = ("PAYEMS", "UNRATE", "CPIAUCNS", "CPIAUCSL", "CPILFESL", "RETAIL",
                        "RSAFS", "PPIFGS", "PPIFIS", "GNPC96", "GDPC1", "PI")
# days after the period ends beyond which a first print is unusually late
USUAL_MAX_LAG = {"PAYEMS": 20, "UNRATE": 20, "CPIAUCNS": 35, "CPIAUCSL": 35, "CPILFESL": 35,
                 "RETAIL": 25, "RSAFS": 25, "PPIFGS": 30, "PPIFIS": 30, "GNPC96": 45,
                 "GDPC1": 45, "PI": 40}
# announcements of new dates after the 2025 lapse, read from news reports
RESCHEDULE_ANNOUNCED = {("CPI", "2025-09"): "2025-10-10", ("EMPLOYMENT", "2025-09"): "2025-11-14"}
CANCELLED = [  # (event, period, date originally due per the OMB schedule, announced, source)
    ("CPI", "2025-10", None, "2025-11-21",
     "https://www.aljazeera.com/economy/2025/11/21/us-cancels-release-of-october-inflation-report"),
]


def load_vintages(sid: str) -> pd.DataFrame:
    """Every downloaded vintage of one series, long: obs_date, vintage, value."""
    folder = dataset_dir(DS) / "raw" / "alfred" / "vint" / sid
    parts = []
    for f in sorted(folder.glob("*.csv")):
        x = pd.read_csv(f, index_col=0, parse_dates=True, na_values=".")
        x.columns = pd.to_datetime([c.rsplit("_", 1)[1] for c in x.columns])
        long = x.rename_axis(index="obs_date", columns="vintage").stack().rename("value")
        parts.append(long.reset_index())
    out = pd.concat(parts, ignore_index=True)
    out["value"] = pd.to_numeric(out.value, errors="coerce")
    return out.dropna().drop_duplicates(["obs_date", "vintage"]).sort_values(
        ["obs_date", "vintage"]).reset_index(drop=True)


def first_releases(vintages: pd.DataFrame, months: int = 1) -> pd.DataFrame:
    """First published value of each period, with the previous period as printed that day.

    Periods already present in the earliest vintage are dropped: their release date is unknown.
    """
    earliest = vintages.vintage.min()
    old = set(vintages.obs_date[vintages.vintage == earliest])
    first = vintages[~vintages.obs_date.isin(old)].groupby("obs_date", as_index=False).first()
    prev = vintages.rename(columns={"obs_date": "prev_date", "value": "prev_value"})
    first["prev_date"] = first.obs_date - pd.DateOffset(months=months)
    out = first.merge(prev, on=["prev_date", "vintage"], how="left").drop(columns="prev_date")
    return out


def parse_omb(text: str) -> dict[str, list[int | None]]:
    """Twelve day-of-month numbers per indicator from the text of an OMB schedule PDF.

    Indicators whose row cannot be read as exactly twelve entries are left out.
    """
    lines = [ln.strip() for ln in text.split("\n")]
    token = re.compile(r"^(\d{1,2}|--|-|—|–)\*{0,3}$")
    out: dict[str, list[int | None]] = {}
    for event, name in OMB_NAMES.items():
        hits = [i for i, ln in enumerate(lines)
                if name.lower() in ln.lower() and "Quarterly" not in ln]
        found: list[int | None] = []
        for i in hits:
            for j in range(i, min(i + 6, len(lines))):
                tail = lines[j]
                if j == i:
                    tail = tail[tail.lower().find(name.lower()) + len(name):]
                    tail = re.sub(r"\([^)]*\)", " ", tail)
                run = []
                for t in reversed(tail.split()):
                    if not token.match(t):
                        break
                    run.append(None if not t[0].isdigit() else int(t.rstrip("*")))
                if len(run) >= 3:
                    found += run[::-1]
                    break
            if len(found) >= 12:
                break
        if len(found) == 12 and None not in found:  # a shifted or partial row is not used
            out[event] = found
    return out


def pdf_words(pdf: Path) -> pd.DataFrame:
    """Every word of a PDF with its box (page, x, y, w, h, text), cached as .words.tsv."""
    tsv = pdf.with_suffix(".words.tsv")
    if not (tsv.exists() and tsv.stat().st_size):
        code = r'''import Foundation
import PDFKit
guard let d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else { exit(1) }
let re = try! NSRegularExpression(pattern: "\\S+")
for p in 0..<d.pageCount {
    guard let page = d.page(at: p), let s = page.string else { continue }
    let ns = s as NSString
    for m in re.matches(in: s, range: NSRange(location: 0, length: ns.length)) {
        guard let sel = page.selection(for: m.range) else { continue }
        let b = sel.bounds(for: page)
        print("\(p)\t\(b.minX)\t\(b.minY)\t\(b.width)\t\(b.height)\t"
              + ns.substring(with: m.range))
    }
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "pdfwords.swift"
            src.write_text(code, encoding="utf-8")
            out = subprocess.run(["swift", str(src), str(pdf)], capture_output=True, text=True,
                                 check=True, timeout=600).stdout
        tsv.write_text(out, encoding="utf-8")
    rows = [ln.split("\t") for ln in tsv.read_text(encoding="utf-8").split("\n")
            if ln.count("\t") == 5]
    out = pd.DataFrame(rows, columns=["page", "x", "y", "w", "h", "text"])
    return out.astype({"page": int, "x": float, "y": float, "w": float, "h": float})


MONTH_HEADS = {m: i for i, m in enumerate(
    "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}
MONTH_HEADS.update({"APRIL": 4, "JUNE": 6, "JULY": 7, "SEPT": 9})


def omb_row(words: pd.DataFrame, label: str, after: str) -> list[tuple[int, int]]:
    """(month, day) entries of one table row, assigned to months by their position on the page.

    The row runs from the word starting with ``label`` to the word starting with ``after``.
    Cells that hold two dates are read; a cell drawn outside that band is missed, so the list
    can be incomplete but a day is never moved to another month by reading order.
    """
    for _, page in words.groupby("page"):
        lab = page[page.text.str.startswith(label)]
        nxt = page[page.text.str.startswith(after)]
        head = page[page.text.str.upper().str.rstrip(".").isin(MONTH_HEADS)].copy()
        if lab.empty or nxt.empty or head.empty:
            continue
        head["m"] = head.text.str.upper().str.rstrip(".").map(MONTH_HEADS)
        if head.m.nunique() < 12:
            continue
        cy, cx = head.y + head.h / 2, head.x + head.w / 2
        turned = cy.max() - cy.min() > cx.max() - cx.min()  # page drawn sideways

        def col(d, turned=turned):
            return d.y + d.h / 2 if turned else d.x + d.w / 2

        def line(d, turned=turned):
            return d.x + d.w / 2 if turned else d.y + d.h / 2

        centres = col(head).groupby(head.m).median()
        first = line(lab.iloc[0])
        ends = line(nxt)
        last = ends.iloc[(ends - first).abs().argmin()]
        sign = 1 if last > first else -1
        r = line(page)
        band = page[((r - first) * sign > -7) & ((last - r) * sign > 7)]
        half = centres.diff().median() / 2
        follows = page.text.shift(-1).fillna("")
        got = []
        for i, t in band.iterrows():
            m = re.fullmatch(r"(\d{1,2})\*{0,3}", t.text)
            c = col(t)
            if (m and not follows[i].startswith(("a.m", "p.m"))
                    and centres.iloc[0] - half <= c <= centres.iloc[-1] + half):
                got.append((int((centres - c).abs().idxmin()), int(m.group(1))))
        return sorted(got)
    return []


OMB_BY_POSITION = {"PCE": ("Outlays", "Domestic"), "GDP": ("Domestic", "Corporate")}


def omb_schedule() -> pd.DataFrame:
    """Scheduled release dates from the OMB annual schedules on disk (event, date).

    PCE and GDP rows are read by position (their cells wrap), the other rows from the text.
    ``complete`` is True where at least twelve dates of that event and year were read.
    """
    rows = []
    for year, url in OMB_PDFS.items():
        pdf = dataset_dir(DS) / "raw" / "omb" / f"pfei_{year}.pdf"
        found = {event: [(m, d) for m, d in enumerate(days, start=1) if d is not None]
                 for event, days in parse_omb(pdf_text(pdf)).items()
                 if event not in OMB_BY_POSITION}
        words = pdf_words(pdf)
        for event, (label, after) in OMB_BY_POSITION.items():
            found[event] = omb_row(words, label, after)
        for event, entries in found.items():
            for month, day in entries:
                try:
                    date = pd.Timestamp(year, month, day)
                except ValueError:
                    continue
                rows.append({"event": event, "date": date, "source": url,
                             "complete": len(entries) >= 12})
    return pd.DataFrame(rows).drop_duplicates(["event", "date"]).reset_index(drop=True)


def census_retail_dates() -> pd.DataFrame:
    """Official advance retail sales release days (Census workbook, column = release month)."""
    f = dataset_dir(DS) / "raw" / "census" / "MARTSreleasedates.xlsx"
    x = pd.read_excel(f, header=None)
    rows = []
    header = None
    for r in x.itertuples(index=False):
        cells = [str(c).strip() for c in r]
        if any(c[:3].lower() == "jan" for c in cells[1:3]):
            header = 1 if cells[1][:3].lower() == "jan" else 2
            continue
        year = re.match(r"^(19|20)\d\d", cells[0])
        if header is None or not year:
            continue
        for month in range(1, 13):
            m = re.match(r"^(\d{1,2})(?:\.0)?\s*(\**)", cells[header + month - 1])
            if m:
                rows.append({"date": pd.Timestamp(int(cells[0][:4]), month, int(m.group(1))),
                             "delayed": bool(m.group(2))})
    return pd.DataFrame(rows)


def bea_schedule() -> list[tuple[pd.Timestamp, str, str]]:
    """(day, HH:MM, row text) of the year shown on BEA's schedule page."""
    f = dataset_dir(DS) / "raw" / "bea" / "schedule_full.html"
    table = BeautifulSoup(f.read_bytes(), "lxml").find("table")
    year = int(re.search(r"Year (20\d\d)", table.find("th").get_text(" ")).group(1))
    rows = []
    pat = re.compile(r"^(" + "|".join(MONTHS_LONG) + r") (\d{1,2}) (\d{1,2}):(\d\d) ([AP])M\b")
    for tr in table.find_all("tr"):
        text = " ".join(tr.get_text(" ", strip=True).split())
        m = pat.match(text)
        if m:
            hour = int(m.group(3)) % 12 + (12 if m.group(5) == "P" else 0)
            day = pd.Timestamp(year, MONTHS_LONG.index(m.group(1)) + 1, int(m.group(2)))
            rows.append((day, f"{hour:02d}:{m.group(4)}", text))
    return rows


def bea_times() -> dict[pd.Timestamp, str]:
    """Personal Income and Outlays release times of the year shown on BEA's schedule page."""
    return {day: clock for day, clock, text in bea_schedule()
            if "Personal Income and Outlays" in text}


MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]


def release_dates_by_period(event: str) -> pd.DataFrame:
    """obs_date, release date and the number of periods first seen that day, for one event."""
    sids, months = RELEASE_SERIES[event]
    parts = [first_releases(load_vintages(s), months)[["obs_date", "vintage"]] for s in sids]
    out = pd.concat(parts).sort_values(["obs_date", "vintage"]).drop_duplicates("obs_date")
    out["batch"] = out.groupby("vintage").obs_date.transform("size")
    return out.reset_index(drop=True)


def retail_table(census: pd.DataFrame, alfred: pd.DataFrame) -> pd.DataFrame:
    """Advance retail release days: the Census workbook, checked against ALFRED vintage dates.

    Period = the month before the release (for delayed releases, the next one in sequence).
    Where a vintage a few days away falls on a weekday it wins over the workbook (two cases in
    2003); where it falls on a weekend the workbook wins. April 1970 to February 1972 had no
    advance report: the ALFRED dates there are a later monthly figure and are marked so.
    """
    rows, previous = [], None
    vintages = alfred.vintage.drop_duplicates()
    for r in census.sort_values("date").itertuples():
        period = r.date.to_period("M") - 1
        if r.delayed and previous is not None:
            period = previous + 1
        day, note = r.date, ""
        near = vintages[(vintages - r.date).abs() <= pd.Timedelta(days=5)]
        if len(near) and r.date not in set(near):
            other = near.iloc[0]
            if other.day_of_week < 5:
                day, note = other, f"Census workbook gives {r.date:%F}"
            else:
                note = f"ALFRED vintage is dated {other:%F}, a weekend"
        rows.append({"obs_date": period.to_timestamp(), "vintage": day, "batch": 1,
                     "delayed": r.delayed, "note": note})
        previous = period
    gap = alfred[(alfred.vintage >= "1970-05-01") & (alfred.vintage <= "1972-03-31")]
    have = {x["vintage"].to_period("M") for x in rows}
    for r in gap.itertuples():
        if r.vintage.to_period("M") not in have:
            rows.append({"obs_date": r.obs_date, "vintage": r.vintage, "batch": r.batch,
                         "delayed": False, "note": "no advance report April 1970 to February "
                         "1972 (Census); date of a later monthly figure"})
    return pd.DataFrame(rows).sort_values(["vintage", "obs_date"]).reset_index(drop=True)


def release_events(shutdowns: pd.DataFrame) -> list[dict]:
    """CPI, EMPLOYMENT, PPI, RETAIL_SALES, PCE and GDP_ADVANCE/SECOND/THIRD rows."""
    omb = omb_schedule()
    omb_dates = {e: set(g.date) for e, g in omb.groupby("event")}
    omb_url = {(r.event, r.date.year): r.source for r in omb.itertuples()}
    full_years = {(r.event, r.date.year) for r in omb[omb.complete].itertuples()}
    times = bea_times()
    lapses = shutdowns[shutdowns.shutdown_procedures]
    rows = []
    for event, (sids, months) in RELEASE_SERIES.items():
        table = release_dates_by_period(event)
        if event == "RETAIL_SALES":
            table = retail_table(census_retail_dates(), table)
            table = table[table.vintage <= pd.Timestamp(vintage_list("RSAFS")[-1])]
        table = table.reset_index(drop=True)
        lag = (table.vintage - (table.obs_date + pd.DateOffset(months=months))).dt.days
        usual = lag.rolling(25, center=True, min_periods=6).median()
        vintages = sorted(set().union(*(set(vintage_list(s)) for s in sids)))
        later = [pd.Timestamp(v) for v in vintages]
        previous: pd.Timestamp | None = None
        for i, r in enumerate(table.itertuples()):
            obs, day = r.obs_date, r.vintage
            stages = [("", day)]
            if months == 3:
                second = next((v for v in later if v >= day + pd.Timedelta(days=20)), None)
                third = None if second is None else next(
                    (v for v in later if v >= second + pd.Timedelta(days=20)), None)
                stages = [("_ADVANCE", day), ("_SECOND", second), ("_THIRD", third)]
            period = f"{obs.year}Q{obs.quarter}" if months == 3 else f"{obs:%Y-%m}"
            for suffix, date in stages:
                if date is None:
                    continue
                lapse = lapses[(date >= lapses.start)
                               & (date <= lapses.end + pd.Timedelta(days=110))]
                off_schedule = ((event, date.year) in full_years
                                and date not in omb_dates[event])
                late = bool(lag.iloc[i] > usual.iloc[i] + 5)
                moved = len(lapse) > 0 and (off_schedule or late)
                extra = getattr(r, "note", "")
                moved = moved or bool(getattr(r, "delayed", False))
                note, conf = [extra] if extra else [], "high"
                if extra:
                    conf = "low" if "no advance report" in extra else "medium"
                if moved:  # which lapse caused it is not asserted
                    note.append("released late after a funding lapse (lapses beginning "
                                + ", ".join(f"{d:%F}" for d in lapse.start) + ")")
                elif off_schedule:
                    note.append("differs from the OMB schedule")
                    conf = "medium"
                if months == 1 and r.batch > 1 and not moved:
                    note.append("several periods first seen in one vintage")
                    conf = "low"
                if date < pd.Timestamp("1997-01-01"):
                    conf = "medium" if conf == "high" else conf
                if months == 3 and not moved:
                    gaps = [(b_[1] - a_[1]).days for a_, b_ in zip(stages, stages[1:], strict=False)
                            if a_[1] is not None and b_[1] is not None]
                    if lag.iloc[i] > 40 or any(g < 20 or g > 45 for g in gaps):
                        note.append("vintages sparse here: stage and date uncertain")
                        conf = "low"
                if date.year < 1965 and event != "RETAIL_SALES":
                    note.append("before 1965 the vintage date is not verified as the release day")
                    conf = "low"
                if date.day_of_week >= 5:
                    note.append("vintage date falls on a weekend, not a real release stamp")
                    conf = "low"
                key = (event, period)
                if moved and key in RESCHEDULE_ANNOUNCED:
                    known, basis = RESCHEDULE_ANNOUNCED[key], "reschedule_announced"
                elif moved:
                    known, basis = date, "assumed_release_day"
                elif date.year >= 1998:
                    known = pd.Timestamp(date.year - 1, 10, 31)
                    basis = ("omb_annual_schedule" if (event, date.year) in omb_url
                             else "assumed_annual_schedule")
                else:
                    known = previous if previous is not None else date
                    basis = "assumed_previous_release"
                clock = times.get(date, "08:30") if event == "PCE" else "08:30"
                rows.append(event_row(
                    event + suffix, period, ts(date, clock), scheduled=True,
                    known_since=known, known_basis=basis,
                    time_basis="source_page" if event == "PCE" and date in times else
                    "regime" if date >= pd.Timestamp("1985-01-01") else "assumed",
                    source=f"{ALFRED_BASE}/series?seid={sids[-1] if date.year > 2001 else sids[0]}",
                    confidence=conf, note="; ".join(note)))
            previous = day
    for event, period, _, announced, source in CANCELLED:
        year, month = int(period[:4]), int(period[5:])
        due = sorted(d for d in omb_dates.get(event, set())
                     if d.year == year and d.month == month % 12 + 1)
        if due:
            rows.append(event_row(
                event, period, ts(due[0], "08:30"), scheduled=True,
                known_since=f"{year - 1}-10-31", known_basis="omb_annual_schedule",
                time_basis="regime", cancelled_on=announced, source=source,
                note="release cancelled, no data were collected"))
    return rows + future_releases(rows, omb)


def future_releases(past: list[dict], omb: pd.DataFrame) -> list[dict]:
    """Announced dates after the last published one: the OMB schedule of 2027 (Census workbook
    for retail sales) and BEA's page for the rest of 2026."""
    last: dict[str, pd.Timestamp] = {}
    for r in past:
        if pd.isna(r["cancelled_on"]):
            last[r["event"]] = max(last.get(r["event"], r["date"]), r["date"])
    rows = []

    def add(event, period, day, source, known, basis, clock="08:30"):
        rows.append(event_row(
            event, period, ts(day, clock), scheduled=True, known_since=known,
            known_basis=basis, time_basis="regime", source=source, confidence="medium",
            note="scheduled date, not yet published when this table was built"))

    for event in ("CPI", "EMPLOYMENT", "PPI", "PCE"):
        for r in omb[(omb.event == event) & (omb.date > last[event])].itertuples():
            add(event, f"{r.date.to_period('M') - 1}", r.date, r.source,
                f"{r.date.year - 1}-10-31", "omb_annual_schedule")
    for r in omb[(omb.event == "GDP") & (omb.date.dt.year > last["GDP_THIRD"].year)].itertuples():
        stage = ("_ADVANCE", "_SECOND", "_THIRD")[(r.date.month - 1) % 3]
        add("GDP" + stage, f"{r.date.to_period('Q') - 1}", r.date, r.source,
            f"{r.date.year - 1}-10-31", "omb_annual_schedule")
    census = census_retail_dates()
    for day in census.date[census.date > last["RETAIL_SALES"]]:
        add("RETAIL_SALES", f"{day.to_period('M') - 1}", day,
            OTHER_FILES["census/MARTSreleasedates.xlsx"], "2026-10-31", "census_schedule")
    for day, clock, text in bea_schedule():
        if day > last["PCE"] and "Personal Income and Outlays" in text:
            add("PCE", f"{day.to_period('M') - 1}", day, OTHER_FILES["bea/schedule_full.html"],
                "2026-10-31", "bea_schedule", clock)
        if day > last["GDP_THIRD"] and "GDP" in text and "Third Estimate" in text:
            add("GDP_THIRD", f"{day.to_period('Q') - 1}", day,
                OTHER_FILES["bea/schedule_full.html"], "2026-10-31", "bea_schedule", clock)
    unique = {}
    for r in rows:  # the OMB and BEA lists can both carry a date
        unique.setdefault((r["event"], r["date"]), r)
    return list(unique.values())


def first_release_table(events: pd.DataFrame) -> pd.DataFrame:
    """First-printed values: series, period, available (release stamp), value, prev_value."""
    parts = []
    for sid in FIRST_RELEASE_SERIES:
        months = 3 if sid in ("GNPC96", "GDPC1") else 1
        x = first_releases(load_vintages(sid), months)
        x.insert(0, "series", sid)
        ended = x.obs_date + pd.DateOffset(months=months)
        x["lag_days"] = (x.vintage - ended).dt.days + 1
        x["unusual_lag"] = x.lag_days > USUAL_MAX_LAG[sid]
        x["available"] = pd.DatetimeIndex(x.vintage + pd.Timedelta("08:30:00")).tz_localize(NY)
        parts.append(x.rename(columns={"obs_date": "period"}))
    return pd.concat(parts, ignore_index=True)[
        ["series", "period", "vintage", "available", "value", "prev_value", "lag_days",
         "unusual_lag"]]


# ---------------------------------------------------------------------------- download, build
EXTRA_FILES = {
    "index/msci_ir_dates.pdf": MSCI_DATES,
    "index/russell_semiannual_2025.html": RUSSELL,
    "index/russell_dec2026_schedule.html": RUSSELL_DEC_2026,
    "index/russell_2026_schedule.html": "https://www.lseg.com/en/media-centre/press-releases/"
    "ftse-russell/2026/russell-reconstitution-2026-schedule",
    "index/ndx_method.pdf": NDX_METHOD,
    "index/nasdaq_ir_109786.pdf": "https://ir.nasdaq.com/node/109786/pdf",
    "index/nasdaq_ir_108396.pdf": "https://ir.nasdaq.com/node/108396/pdf",
    **{f"index/ndx_{y}.html": "https://www.globenewswire.com/" + path for y, path in {
        2013: "news-release/2013/12/14/596871/10061456/en/"
              "Annual-Changes-to-the-NASDAQ-100-Index.html",
        2020: "news-release/2020/12/12/2144096/0/en/Annual-Changes-to-the-Nasdaq-100-Index.html",
        2021: "en/news-release/2021/12/11/2350269/6948/en/"
              "Annual-Changes-to-the-Nasdaq-100-Index.html",
        2022: "en/news-release/2022/12/10/2571355/6948/en/"
              "Annual-Changes-to-the-Nasdaq-100-Index.html",
        2023: "news-release/2023/12/09/2793414/0/en/Annual-Changes-to-the-Nasdaq-100-Index.html",
        2026: "news-release/2026/12/12/3420290/6948/en/"
              "nasdaq-announces-annual-reconstitution-of-the-nasdaq-100-index.html"}.items()},
    "paper/lucca_moench_sr512.pdf": "https://www.newyorkfed.org/medialibrary/media/research/"
    "staff_reports/sr512.pdf",
}


def download_extra() -> None:
    for group in (CHANGE_FILES, EXPIRY_FILES, MORE_FILES, EXTRA_FILES):
        for name, url in group.items():
            fetch(url, DS, name)
    for sid in ("DFEDTAR", "DFEDTARU", "DGS10"):
        fetch(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", DS,
              f"fred/{sid}.csv", ua=None)


def build_nyse() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sessions (with bond-market and month-position columns) and closures."""
    pdf = dataset_dir(DS) / "raw" / "nyse" / "NYSE-Closings.pdf"
    sessions, closures = nyse_tables(parse_nyse_closings(pdf_text(pdf)))
    bond = pd.read_csv(dataset_dir(DS) / "raw" / "fred" / "DGS10.csv", index_col=0,
                       parse_dates=True, na_values=".").iloc[:, 0]
    inside = (sessions.index >= bond.index.min()) & (sessions.index <= bond.index.max())
    traded = sessions.index.isin(bond.dropna().index)
    sessions["bond_open"] = pd.Series(traded, index=sessions.index, dtype="boolean").where(inside)
    open_days = sessions[sessions.bond_open.fillna(True).astype(bool)]
    last = open_days.groupby(open_days.index.to_period("M")).tail(1).index
    sessions["index_extension_day"] = sessions.index.isin(last)
    close = pd.DatetimeIndex(sessions.index + pd.to_timedelta(sessions.close_time + ":00"))
    sessions["close_ts"] = close.tz_localize(NY)
    return sessions, closures


def build() -> None:
    sessions, closures = build_nyse()
    days = sessions.index
    raw = dataset_dir(DS) / "raw"
    shutdowns = parse_funding_gaps((raw / "shutdown" / "house.html").read_text(
        encoding="utf-8", errors="replace"))
    events = pd.concat([
        fomc_events(days),
        pd.DataFrame(release_events(shutdowns) + index_events(days) + ecb_events(),
                     columns=EVENT_COLUMNS)], ignore_index=True)
    events = events.sort_values(["release_ts", "event", "period"]).reset_index(drop=True)
    if events.duplicated(["event", "period", "release_ts"]).any():
        bad = events[events.duplicated(["event", "period", "release_ts"], keep=False)]
        print("duplicate events dropped:\n", bad[["event", "period", "date"]].to_string())
        events = events.drop_duplicates(["event", "period", "release_ts"])
    save_clean(events, DS, "events")
    save_clean(sessions.reset_index(), DS, "nyse_sessions")
    save_clean(closures, DS, "nyse_closures")
    save_clean(build_expiries(days), DS, "expiries")
    intro = pd.DataFrame(SPX_WEEKLY_INTRODUCTIONS,
                         columns=["weekday", "first_listed", "precision", "source"])
    intro["first_listed"] = pd.to_datetime(intro.first_listed)
    save_clean(intro, DS, "spx_weekly_introductions")
    save_clean(build_auctions(), DS, "auctions")
    save_clean(shutdowns, DS, "shutdowns")
    save_clean(dst_transitions(), DS, "dst_transitions")
    save_clean(tax_days(), DS, "tax_days")
    save_clean(elections(), DS, "elections")
    save_clean(first_release_table(events), DS, "first_releases")
    print(events.event.value_counts().to_string())


# ---------------------------------------------------------------------------- checks
def _days(index) -> list[str]:
    return [f"{d:%F}" for d in index]


def check_nyse(sessions: pd.DataFrame) -> dict:
    """Session dates against two daily price series and minute bars."""
    out: dict = {}
    idx = pd.read_parquet(ext_root() / "index_daily" / "clean" / "daily.parquet")
    french = pd.read_parquet(ext_root() / "french" / "clean" /
                             "f-f_research_data_factors_daily__factors_daily.parquet")
    for name, days, saturdays in (
            ("yahoo_gspc", pd.DatetimeIndex(idx.index[idx.symbol == "^GSPC"]), False),
            ("french_factors", pd.DatetimeIndex(french.index.unique()).sort_values(), True)):
        days = days[days >= "1928-01-01"]
        cal = sessions.loc[days.min():days.max()].index
        if not saturdays:
            cal = cal[cal.day_of_week < 5]
        out[name] = {"first": f"{days.min():%F}", "last": f"{days.max():%F}", "days": len(days),
                     "in_data_not_calendar": _days(days.difference(cal)),
                     "in_calendar_not_data": _days(cal.difference(days))}
    for symbol in ("SPY", "QQQ"):
        files = sorted((ext_root().parent / "intraday" / symbol).glob("*.parquet"))
        if not files:
            out[f"minute_{symbol}"] = "no files"
            continue
        x = pd.concat([pd.read_parquet(f) for f in files])
        stamps = pd.DatetimeIndex(x.index if isinstance(x.index, pd.DatetimeIndex)
                                  else x["timestamp"])
        if stamps.tz is not None:
            stamps = stamps.tz_convert(NY).tz_localize(None)
        last = pd.Series(stamps).groupby(stamps.normalize()).max()
        cal = sessions.loc[last.index.min():last.index.max()]
        common = cal.index.intersection(last.index)
        bar = last.loc[common].dt.strftime("%H:%M")
        early = cal.loc[common, "close_time"] != "16:00"
        out[f"minute_{symbol}"] = {
            "days": len(last), "first": f"{last.index.min():%F}", "last": f"{last.index.max():%F}",
            "in_data_not_calendar": _days(last.index.difference(cal.index)),
            "in_calendar_not_data": _days(cal.index.difference(last.index)),
            "calendar_early_closes": int(early.sum()),
            "early_closes_confirmed": int((early & (bar <= "13:00")).sum()),
            "early_close_days_with_later_bars": _days(common[early & (bar > "13:00")]),
            "full_days_ending_before_15_55": _days(common[~early & (bar < "15:55")])}
    return out


def check_fomc(events: pd.DataFrame) -> dict:
    s = events[(events.event == "FOMC_SCHEDULED") & events.cancelled_on.isna()]
    public = events[events.event.isin(["FOMC_SCHEDULED", "FOMC_UNSCHEDULED"])
                    & events.cancelled_on.isna()]
    changes = fed_funds_target()
    changes = changes[changes.index >= "1994-02-01"]
    unmatched = [d for d in changes.index
                 if not ((public.date >= d - pd.Timedelta(days=1)) & (public.date <= d)).any()]
    stamps = second_source_times()
    bs = stamps[(stamps.who == "bs") & (stamps.date >= "1994-01-01")
                & (stamps.unscheduled == False)]  # noqa: E712 (column holds NA too)
    bs_days = pd.DatetimeIndex(bs.date.unique())
    ours = pd.DatetimeIndex(s.date)
    page = events[events.time_basis == "statement_page"]
    pairs = [(r.date, r.release_ts.strftime("%H:%M"), c)
             for r in page.itertuples() for c in stamps.clock[stamps.date == r.date].unique()]
    per_year = s.date.dt.year.value_counts().sort_index()
    y2009 = s[s.date.dt.year == 2009]
    two_day = sum(p.split("/")[0] != p.split("/")[1] for p in y2009.period)
    window = s[(s.date >= "1994-09-01") & (s.date <= "2011-03-31")]
    return {
        "scheduled_meetings": len(s),
        "years_without_8_scheduled": {int(y): int(n) for y, n in per_year.items() if n != 8},
        "target_changes_since_1994": len(changes),
        "target_changes_without_event": _days(unmatched),
        "bauer_swanson_scheduled_dates": len(bs_days),
        "of_which_in_calendar": int(bs_days.isin(ours).sum()),
        "not_in_calendar": _days(bs_days.difference(ours)),
        "statement_page_vs_second_source_pairs": len(pairs),
        "differences": [(f"{d:%F}", a, b) for d, a, b in pairs if a != b],
        "published_2009_all_eight_two_day": {"published": 8, "calendar_two_day": int(two_day),
                                             "calendar_meetings": len(y2009)},
        "lucca_moench_sep1994_mar2011": {"published_with_dropped_day": 132,
                                         "calendar": len(window)},
    }


def check_releases(events: pd.DataFrame, closures: pd.DataFrame) -> dict:
    out: dict = {}
    omb = omb_schedule()
    holidays = set(closures.date)
    groups = {"CPI": ["CPI"], "EMPLOYMENT": ["EMPLOYMENT"], "PPI": ["PPI"],
              "RETAIL_SALES": ["RETAIL_SALES"], "PCE": ["PCE"],
              "GDP": ["GDP_ADVANCE", "GDP_SECOND", "GDP_THIRD"]}
    for name, kinds in groups.items():
        x = events[events.event.isin(kinds) & events.cancelled_on.isna()]
        sched = omb[(omb.event == name) & (omb.date <= x.date.max())]
        sched = sched[sched.date >= x.date.min()]
        miss = sched.date[~sched.date.isin(x.date)]
        per_year = x.date.dt.year.value_counts().sort_index()
        want = 12
        out[name] = {
            "events": len(x), "first": f"{x.date.min():%F}", "last": f"{x.date.max():%F}",
            "omb_dates_compared": len(sched), "omb_dates_matched": int(len(sched) - len(miss)),
            "omb_dates_not_matched": _days(miss),
            "years_with_other_count": {int(y): int(n) for y, n in per_year.items() if n != want},
            "weekend_dates": _days(x.date[x.date.dt.day_of_week >= 5]),
            "on_nyse_holiday": int(x.date.isin(holidays).sum()),
            "confidence": x.confidence.value_counts().to_dict()}
    census = census_retail_dates()
    x = events[(events.event == "RETAIL_SALES") & events.cancelled_on.isna()]
    month = x.date.dt.to_period("M")
    cen = census[census.date.dt.to_period("M").isin(set(month))]
    cen = cen[cen.date <= x.date.max()]
    miss = cen.date[~cen.date.isin(x.date)]
    out["retail_vs_census"] = {
        "compared": len(cen), "matched": int(len(cen) - len(miss)),
        "not_matched_by_decade": {int(k): int(v) for k, v in
                                  (miss.dt.year // 10 * 10).value_counts().sort_index().items()},
        "not_matched_since_1997": _days(miss[miss >= "1997-01-01"])}
    return out


def check_other(sessions: pd.DataFrame) -> dict:
    a = read_clean(DS, "auctions")
    x = read_clean(DS, "expiries")
    v = x[x.kind == "VIX_MONTHLY"]
    e = read_clean(DS, "events")
    return {
        "auctions": {"rows": len(a), "first": f"{a.auction_date.min():%F}",
                     "last": f"{a.auction_date.max():%F}",
                     "duplicate_cusip_date": int(a.duplicated(["cusip", "auction_date"]).sum()),
                     "weekend": int((a.auction_date.dt.day_of_week >= 5).sum()),
                     "announced_after_auction": int((a.announcement_date > a.auction_date).sum()),
                     "issued_before_auction": int((a.issue_date < a.auction_date).sum()),
                     "closing_time_assumed": int(a.time_assumed.sum()),
                     "not_on_nyse_session": _days(pd.DatetimeIndex(a.auction_date[
                         (a.auction_date <= sessions.index.max())
                         & ~a.auction_date.isin(sessions.index)].unique()))},
        "vix": {"expiries": len(v), "moved_for_holidays": _days(v.date[v.holiday_shifted]),
                "not_on_nyse_session": _days(v.date[~v.date.isin(sessions.index)]),
                "compared_with_exchange_list": "not done"},
        "events": {"rows": len(e),
                   "duplicates": int(e.duplicated(["event", "period", "release_ts"]).sum()),
                   "known_after_release": int((e.known_since > e.date).sum()),
                   "counts": e.event.value_counts().to_dict()},
    }


def check() -> None:
    sessions = read_clean(DS, "nyse_sessions").set_index("date")
    closures = read_clean(DS, "nyse_closures")
    events = read_clean(DS, "events")
    out = {"nyse": check_nyse(sessions), "fomc": check_fomc(events),
           "releases": check_releases(events, closures), **check_other(sessions)}
    path = dataset_dir(DS) / "clean" / "checks.json"
    path.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, default=str))


def main(argv: list[str]) -> None:
    stages = {
        "download": lambda: (download_fed(), download_fed_releases(), download_other(),
                             download_extra(), download_treasury(), download_alfred()),
        "download-fed": lambda: (download_fed(), download_fed_releases()),
        "download-alfred": download_alfred,
        "build": build,
        "check": check,
    }
    for name in argv or ["download", "build", "check"]:
        if name not in stages:
            raise SystemExit(f"unknown stage {name}; one of {', '.join(stages)}")
        stages[name]()


if __name__ == "__main__":
    main(sys.argv[1:])
