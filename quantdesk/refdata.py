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
from urllib.parse import quote

import pandas as pd

from .providers import normalise_ticker

log = logging.getLogger(__name__)

SP500_CONTENTS = "https://api.github.com/repos/fja05680/sp500/contents"
SP500_RAW = "https://raw.githubusercontent.com/fja05680/sp500/master/{name}"
SP500_FALLBACK_NAMES = ["S&P 500 Historical Components & Changes (Updated).csv",
                        "S&P 500 Historical Components & Changes.csv"]
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}"
UA = {"User-Agent": "quantdesk-data/1.0"}


def http_get(url: str, timeout: int = 60) -> str:
    import requests

    r = requests.get(url, timeout=timeout, headers=UA)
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
