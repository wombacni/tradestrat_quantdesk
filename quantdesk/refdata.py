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
SP500_FALLBACK_NAMES = ["S&P 500 Historical Components & Changes (Updated).csv",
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
