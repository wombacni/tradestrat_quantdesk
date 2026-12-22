"""Reference data: point-in-time S&P 500 membership and the T-bill rate.

- Membership comes from https://github.com/fja05680/sp500 (built from Andreas Clenow's list,
  1996 on, kept up to date from Wikipedia). The file "S&P 500 Historical Components &
  Changes(...).csv" has one row per change date: ``date,tickers`` with all members on that day
  as one comma-separated string. Its name changes (dated suffix, "(Updated)"), so it is found
  through the GitHub contents API, with known names as fallback. We store it as intervals
  ``ticker,start,end`` (end exclusive, empty while still a member).
- Rates: FRED ``DTB3`` (3-month T-bill, secondary market, % p.a.).

Network access goes through ``http_get`` only.
"""

from __future__ import annotations

import io
import json
import logging
import re
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import yaml

from .providers import normalise_ticker

log = logging.getLogger(__name__)

SP500_CONTENTS = "https://api.github.com/repos/fja05680/sp500/contents"
SP500_RAW = "https://raw.githubusercontent.com/fja05680/sp500/master/{name}"
# newest name first; the source renamed the file in December 2026
SP500_FALLBACK_NAMES = ["S&P 500 Historical Components.csv",
                        "S&P 500 Historical Components & Changes (Updated).csv",
                        "S&P 500 Historical Components & Changes.csv"]
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}"


def http_get(url: str, timeout: int = 60) -> str:
    """GET with requests' default User-Agent. Do not set a custom one: FRED's edge silently
    drops requests with an unknown agent (read timeout) and resets HTTP/2 streams for a faked
    browser agent, while the default ``python-requests/x`` agent is served (checked Dec 2026).
    GitHub, iShares and NASDAQ Trader accept it too."""
    import requests

    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    return r.text


# ------------------------------------------------------------------------- membership
def pick_membership_file(names: list[str]) -> str | None:
    """Choose the newest 'Historical Components & Changes' file from a repo listing.

    Preference: a dated suffix (newest date) > "(Updated)" > the plain original.
    """
    cands = [n for n in names if n.lower().startswith("s&p 500 historical components")
             and n.lower().endswith(".csv")]
    if not cands:
        return None

    def rank(n: str):
        m = re.search(r"(\d{1,2})[-_.](\d{1,2})[-_.](\d{4})", n)
        if m:
            mm, dd, yy = (int(x) for x in m.groups())
            return (2, yy, mm, dd)
        return (1, 0, 0, 0) if "updated" in n.lower() else (0, 0, 0, 0)
    return max(cands, key=rank)


def membership_url(get=http_get) -> list[str]:
    """Candidate raw URLs, discovered name first."""
    urls = []
    try:
        listing = json.loads(get(SP500_CONTENTS))
        name = pick_membership_file([x["name"] for x in listing if x.get("type") == "file"])
        if name:
            item = next(x for x in listing if x["name"] == name)
            urls.append(item.get("download_url") or SP500_RAW.format(name=quote(name)))
    except Exception as exc:
        log.warning("GitHub contents API failed (%s); trying known file names", exc)
    urls += [SP500_RAW.format(name=quote(n)) for n in SP500_FALLBACK_NAMES]
    return list(dict.fromkeys(urls))


def _clean_member(t: str) -> str:
    t = t.strip().strip('"')
    t = re.sub(r"-\d{6}$", "", t)          # original file: 'AAL-199702' = left in Feb 1997
    return normalise_ticker(t)


def parse_membership(text: str) -> pd.DataFrame:
    """Snapshot CSV (``date,tickers``) -> intervals ``ticker,start,end`` (end exclusive)."""
    df = pd.read_csv(io.StringIO(text), dtype=str)
    df.columns = [c.strip().lower() for c in df.columns]
    dcol = next(c for c in df.columns if "date" in c)
    tcol = next(c for c in df.columns if "ticker" in c or "symbol" in c or "component" in c)
    df = df[[dcol, tcol]].dropna()
    df[dcol] = pd.to_datetime(df[dcol].str.strip(), errors="coerce")
    df = df.dropna().sort_values(dcol).drop_duplicates(dcol, keep="last")
    snaps = [(d, {_clean_member(t) for t in s.split(",") if t.strip()})
             for d, s in zip(df[dcol], df[tcol], strict=True)]
    rows, open_ = [], {}
    prev: set[str] = set()
    for d, members in snaps:
        for t in members - prev:
            open_[t] = d
        for t in prev - members:
            rows.append((t, open_.pop(t), d))
        prev = members
    rows += [(t, s, pd.NaT) for t, s in open_.items()]
    out = pd.DataFrame(rows, columns=["ticker", "start", "end"])
    return out.sort_values(["ticker", "start"]).reset_index(drop=True)


# ------------------------------------------------------------ ticker changes (resolution)
TICKER_CHANGES_PATH = Path(__file__).resolve().parent.parent / "config" / "ticker_changes.yaml"


def load_ticker_changes(path: str | Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read ``config/ticker_changes.yaml`` -> (changes, symbol_reuse) frames.

    ``changes``: ``old, new, start, end`` (``end`` exclusive, yaml keys ``from`` / ``to``);
    ``symbol_reuse``: ``ticker, start, end``.
    Missing file or section gives empty frames, so the raw membership is returned unchanged.
    """
    p = Path(path) if path else TICKER_CHANGES_PATH
    cfg = yaml.safe_load(p.read_text()) if p.exists() else {}
    cfg = cfg or {}

    def frame(rows, cols):
        df = pd.DataFrame(rows or [], columns=None)
        for c in cols:
            if c not in df.columns:
                df[c] = pd.Series(dtype=object)
        df = df[cols].rename(columns={"from": "start", "to": "end"})
        for c in ("start", "end"):
            df[c] = pd.to_datetime(df[c])
        return df

    return (frame(cfg.get("changes"), ["old", "new", "from", "to"]),
            frame(cfg.get("symbol_reuse"), ["ticker", "from", "to"]))


_FAR = pd.Timestamp("2200-01-01")        # stand-in for "still a member" while cutting


def _cut(rows: pd.DataFrame, lo, hi) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split membership rows into the part inside [lo, hi) and the parts outside it."""
    end = rows["end"].astype("datetime64[ns]").fillna(_FAR)
    inner_s, inner_e = rows["start"].clip(lower=lo), end.clip(upper=hi)
    has = inner_s < inner_e
    inner = rows[has].copy()
    inner["start"], inner["end"] = inner_s[has], inner_e[has]
    inner.loc[inner["end"] == _FAR, "end"] = pd.NaT
    before = rows[rows["start"] < lo].copy()
    before["end"] = [min(e, lo) if pd.notna(e) else lo for e in before["end"]]
    after = rows[end > hi].copy()
    after["start"] = after["start"].clip(lower=hi)
    return inner, pd.concat([before, after])


def apply_ticker_changes(m: pd.DataFrame, changes: pd.DataFrame | None = None,
                         reuse: pd.DataFrame | None = None) -> pd.DataFrame:
    """Translate membership labels to the ticker Yahoo/the store serves.

    Adds the column ``orig`` (label in the membership file; for display). A row is renamed only
    for the part of its interval inside the change's ``[from, to)``; the rest keeps its label.
    Rows of a reused symbol inside its ``symbol_reuse`` range are dropped (another company).
    """
    if changes is None or reuse is None:
        c0, r0 = load_ticker_changes()
        changes = c0 if changes is None else changes
        reuse = r0 if reuse is None else reuse
    m = m.copy()
    m["orig"] = m["ticker"]
    for r in reuse.itertuples(index=False):
        sel = m["ticker"] == r.ticker
        _, rest = _cut(m[sel], r.start, r.end)
        m = pd.concat([m[~sel], rest])
    for r in changes.itertuples(index=False):
        sel = m["ticker"] == r.old
        if not sel.any():
            continue
        inner, rest = _cut(m[sel], r.start, r.end)
        inner["ticker"] = r.new
        m = pd.concat([m[~sel], rest, inner])
    cols = ["ticker", "start", "end", "orig"]
    return m[cols].sort_values(["ticker", "start"]).reset_index(drop=True)


def fetch_membership(get=http_get) -> tuple[pd.DataFrame, str]:
    last_exc: Exception | None = None
    for url in membership_url(get):
        try:
            return parse_membership(get(url)), url
        except Exception as exc:
            last_exc = exc
            log.warning("membership download failed from %s: %s", url, exc)
    raise RuntimeError(f"S&P 500 membership unavailable: {last_exc}")


def membership_to_csv(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["start"] = pd.to_datetime(out["start"]).dt.strftime("%Y-%m-%d")
    out["end"] = pd.to_datetime(out["end"]).dt.strftime("%Y-%m-%d").fillna("")
    return out


# ------------------------------------------------------------------------------ rates
def parse_fred_csv(text: str, name: str = "dtb3") -> pd.DataFrame:
    """FRED graph CSV (``DATE`` or ``observation_date`` + value; '.' = missing) -> date,value."""
    df = pd.read_csv(io.StringIO(text), dtype=str)
    dcol = next(c for c in df.columns if c.strip().lower() in ("date", "observation_date"))
    vcol = next(c for c in df.columns if c != dcol)
    out = pd.DataFrame({"date": pd.to_datetime(df[dcol]),
                        name: pd.to_numeric(df[vcol].str.strip(), errors="coerce")})
    return out.dropna().reset_index(drop=True)


def fetch_rates(series: str = "DTB3", get=http_get) -> pd.DataFrame:
    return parse_fred_csv(get(FRED_CSV.format(id=series)), series.lower())


# ------------------------------------------------------------- Nasdaq-100 membership
# Source: Wikipedia, "Historical components of the Nasdaq-100": one row per change (effective
# date, ticker added, ticker removed) from 2007-02-01 on, each row citing a Nasdaq press
# release. Intervals are rebuilt BACKWARDS from today's member list ("List of NASDAQ-100
# companies"): the set before a change is the set after it minus the additions plus the
# removals. There is no free point-in-time list before 2007, so none is invented: the first
# date is the first logged change (``NDX_FIRST_DATE`` in the output's ``start`` column).
NDX_CHANGES_URL = ("https://en.wikipedia.org/w/api.php?action=parse&format=json&formatversion=2"
                   "&prop=wikitext&page=Historical_components_of_the_Nasdaq-100")
NDX_CURRENT_URL = ("https://en.wikipedia.org/w/api.php?action=parse&format=json&formatversion=2"
                   "&prop=wikitext&page=List_of_NASDAQ-100_companies")
# The change log names an entity by the ticker it had on the day (PCLN, then BKNG), today's list
# by its current one; both must give one label, the one Yahoo serves for the whole history.
NDX_ALIASES = {"PCLN": "BKNG", "KFT": "MDLZ", "NWSA": "FOXA", "NLOK": "GEN", "FI": "FISV"}
# Gaps of the change log found by comparing the rebuilt sets with dated revisions of Wikipedia's
# own member lists (2009-06-30, 2012-12-31, 2016-12-28, 2019-12-31, 2021-12-27, 2023-12-29).
# (ticker, start, end): "first" = the first logged change; a start/end None keeps the rebuilt one.
NDX_PATCHES = [
    ("CMCSA", "first", None),            # in the 2009 and 2012 lists; the log adds it in 2014
    ("DISCK", "2014-12-22", None),       # multi-class members of the Dec 2014 rule change are
    ("LMCK", "2014-12-22", None),        # missing in the log (their removals are logged)
    ("BRCM", "first", "2016-02-01"),     # Broadcom Corp: in the 2009 list, never removed in the log
]


def _ndx_ticker(cell: str) -> str:
    m = re.search(r"[A-Z][A-Z0-9.\-]*", cell)
    return NDX_ALIASES.get(m.group(0), m.group(0)) if m else ""


def parse_ndx_changes(wikitext: str) -> pd.DataFrame:
    """Change table of the 'Historical components' page -> ``date, added, removed`` (one
    ticker per column and row; a row with only one side leaves the other empty)."""
    start = wikitext.index("!Ticker")
    end = wikitext.index("\n|}", start)
    rows = []
    for block in re.split(r"\n\|-\s*(?=\n)", wikitext[start:end])[1:]:
        cells = [c.strip() for c in re.split(r"\n\|", "\n" + block.strip())][1:]
        if len(cells) != 6:
            continue
        d = pd.to_datetime(cells[0], errors="coerce")
        if pd.isna(d):
            continue
        rows.append((d, _ndx_ticker(cells[1]), _ndx_ticker(cells[3])))
    out = pd.DataFrame(rows, columns=["date", "added", "removed"])
    return out.sort_values("date", kind="stable").reset_index(drop=True)


def parse_ndx_current(wikitext: str) -> list[str]:
    """Tickers of today's constituents table (first column ``| TICKER || Company ...``)."""
    return sorted({_ndx_ticker(t) for t in re.findall(r"^\|\s*([A-Z][A-Z0-9.\-]*)\s*\|\|",
                                                      wikitext, re.M)})


def build_ndx_membership(changes: pd.DataFrame, current: list[str],
                         patches=NDX_PATCHES) -> pd.DataFrame:
    """Intervals ``ticker, start, end`` (end exclusive, NaT = still a member), from walking the
    change log back from the current member list. Members of the set before the first logged
    change start on that change's date. Additions that are not in the running set (a log
    inconsistency) are ignored on the way back and counted in ``attrs["inconsistencies"]``."""
    ch = changes.sort_values("date", kind="stable")
    members = set(current)
    start = {t: None for t in members}                      # None = member since before ...
    rows: list[tuple] = []
    problems = []
    for d, a, r in ch.iloc[::-1][["date", "added", "removed"]].itertuples(index=False):
        if a:
            if a in members:
                members.discard(a)
                rows.append((a, d, start.pop(a)))
            else:
                problems.append((d, "added but not a member after", a))
        if r:
            if r in members:
                problems.append((d, "removed but already a member before", r))
            else:
                members.add(r)
                start[r] = d                                # left on d: interval ends there
    first = ch["date"].min()
    rows += [(t, first, e) for t, e in start.items()]
    # NB: `start` holds the END date of each interval walked back so far (None = open)
    out = pd.DataFrame(rows, columns=["ticker", "start", "end"])
    out["start"], out["end"] = pd.to_datetime(out["start"]), pd.to_datetime(out["end"])
    for t, s0, e0 in patches:
        s_ = first if s0 == "first" else pd.Timestamp(s0)
        sel = out["ticker"] == t
        if sel.any():
            i = out[sel]["start"].idxmin()
            out.loc[i, "start"] = s_
        else:
            out.loc[len(out)] = [t, s_, pd.Timestamp(e0) if e0 else pd.NaT]
    out = out[out["end"].isna() | (out["start"] < out["end"])]   # removed on the first date: gone
    out = out.sort_values(["ticker", "start"]).reset_index(drop=True)
    out.attrs["inconsistencies"] = problems
    return out


def wikipedia_get(url: str, timeout: int = 60) -> str:
    """GET with a descriptive agent: Wikipedia's API refuses python-requests' default (403)."""
    import requests

    r = requests.get(url, timeout=timeout, headers={"User-Agent": "quantdesk-research/0.1"})
    r.raise_for_status()
    return r.text


def fetch_ndx_membership(get=wikipedia_get) -> tuple[pd.DataFrame, dict]:
    """Download both Wikipedia pages and build the intervals; returns (intervals, info)."""
    changes = parse_ndx_changes(json.loads(get(NDX_CHANGES_URL))["parse"]["wikitext"])
    current = parse_ndx_current(json.loads(get(NDX_CURRENT_URL))["parse"]["wikitext"])
    m = build_ndx_membership(changes, current)
    info = {"url": NDX_CHANGES_URL, "changes": len(changes), "current": len(current),
            "first_date": str(changes["date"].min().date()),
            "inconsistencies": [(str(d.date()), why, t) for d, why, t in
                                m.attrs.get("inconsistencies", [])]}
    return m, info
