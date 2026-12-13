"""Build ``meta/universe.csv``: the list of tickers the daily download covers.

Sources, merged in this order (an earlier source wins for name/sector):

1. iShares Russell 3000 ETF (IWV) holdings CSV: current US equities with sector.
2. NASDAQ Trader symbol directory (``nasdaqlisted.txt``, ``otherlisted.txt``): every listed
   stock; used as fallback when iShares fails and to fix iShares' dot-less share classes
   (``BRKB`` -> ``BRK-B``). Test issues, warrants, units, rights and preferreds are dropped.
3. Every ticker that was ever in the S&P 500 (``meta/sp500_membership.csv``). Delisted names
   mostly fail on Yahoo; that is expected and logged.
4. ETFs, indices and extra tickers from ``config/data.yaml``.
5. A user CSV (``--universe-file``), first column or a ``ticker`` column.

All tickers are normalised to Yahoo style (``BRK-B``). Network access is through ``get``.
"""

from __future__ import annotations

import io
import logging
import re
from pathlib import Path

import pandas as pd

from . import store
from .providers import normalise_ticker
from .refdata import http_get

log = logging.getLogger(__name__)

COLS = store.UNIVERSE_COLS
EXCLUDE_NAME = re.compile(
    r"\bwarrants?\b|- units?\b|\bunits?$|- rights?\b|\brights?$|preferred|\bpfd\b|"
    r"depositary shares? (?:each )?representing|\bnotes? due\b|debentures|subordinated|"
    r"\bwhen[- ]issued\b|\bescrow\b|\b\d+(?:\.\d+)?% (?:series|fixed|notes)",
    re.I)


# ---------------------------------------------------------------------------- parsers
def parse_ishares(text: str) -> pd.DataFrame:
    """iShares holdings CSV (preamble lines, then a 'Ticker,Name,Sector,Asset Class,...' header,
    then a disclaimer footer). Keeps Asset Class == Equity."""
    lines = text.lstrip("﻿").splitlines()
    try:
        h = next(i for i, ln in enumerate(lines) if ln.strip().strip('"').startswith("Ticker"))
    except StopIteration:
        hint = " (got an HTML page: check universe.ishares_url in config/data.yaml)" \
            if text.lstrip().lower().startswith(("<!doctype", "<html")) else ""
        raise ValueError(f"no 'Ticker' header in iShares file{hint}") from None
    body = []
    for ln in lines[h:]:
        if not ln.strip() or ln.strip().startswith("\xa0"):
            break
        body.append(ln)
    df = pd.read_csv(io.StringIO("\n".join(body)), dtype=str, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    if "Asset Class" in df.columns:
        df = df[df["Asset Class"].str.strip() == "Equity"]
    # real tickers, incl. share classes written with a space ("BRK B"); drops placeholder ids
    # for untradeable lines such as "P5N994" or "2200964D"
    df = df[df["Ticker"].str.strip().str.fullmatch(r"[A-Z]{1,6}(?:[ ./-][A-Z]{1,2})?")]
    return pd.DataFrame({
        "ticker": df["Ticker"].str.strip(), "name": df.get("Name", "").str.strip(),
        "sector": df.get("Sector", pd.Series("", index=df.index)).str.strip(),
        "industry": "", "type": "stock", "source": "ishares_iwv",
    })


def parse_nasdaqtrader(text: str, kind: str) -> pd.DataFrame:
    """``nasdaqlisted.txt`` (kind='nasdaq') or ``otherlisted.txt`` (kind='other')."""
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("File Creation Time")]
    df = pd.read_csv(io.StringIO("\n".join(lines)), sep="|", dtype=str, keep_default_na=False)
    sym = "Symbol" if kind == "nasdaq" else "ACT Symbol"
    df = df[df.get("Test Issue", "N") != "Y"]
    name = df["Security Name"].fillna("")
    keep = ~name.str.contains(EXCLUDE_NAME)
    s = df[sym].fillna("")
    keep &= ~s.str.contains(r"[\$\^#~]|\.(?:W|WS|U|R|RT|WI)$", regex=True)
    df = df[keep & s.ne("")]
    etf = df.get("ETF", pd.Series("N", index=df.index)).eq("Y")
    return pd.DataFrame({
        "ticker": df[sym].str.strip(), "name": df["Security Name"].str.strip(),
        "sector": "", "industry": "", "type": etf.map({True: "etf", False: "stock"}),
        "source": f"nasdaqtrader_{kind}",
    })


def from_membership(m: pd.DataFrame) -> pd.DataFrame:
    t = sorted(set(m["ticker"])) if len(m) else []
    return pd.DataFrame({"ticker": t, "name": "", "sector": "", "industry": "", "type": "stock",
                         "source": "sp500_membership"})


def from_config(cfg: dict) -> pd.DataFrame:
    rows = []
    for t in cfg.get("etfs", []) or []:
        rows.append({"ticker": str(t), "type": "index" if str(t).startswith("^") else "etf",
                     "source": "config_etfs"})
    for t in cfg.get("indices", []) or []:
        rows.append({"ticker": str(t), "type": "index", "source": "config_indices"})
    for t in cfg.get("extra_tickers", []) or []:
        rows.append({"ticker": str(t), "type": "stock", "source": "config_extra"})
    df = pd.DataFrame(rows, columns=["ticker", "type", "source"])
    for c in ("name", "sector", "industry"):
        df[c] = ""
    return df[COLS]


def from_user_file(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    col = next((c for c in df.columns if c.strip().lower() in ("ticker", "symbol")), df.columns[0])
    out = pd.DataFrame({"ticker": df[col]})
    for c in ("name", "sector", "industry"):
        out[c] = df[c] if c in df.columns else ""
    out["type"] = df["type"] if "type" in df.columns else "stock"
    out["source"] = "user_file"
    return out[COLS]


# ----------------------------------------------------------------------------- merging
def fix_dotless_classes(tickers: pd.Series, known: set[str], aliases: dict[str, str]) -> pd.Series:
    """iShares writes share classes without separator (BRKB). Map to a known 'BRK-B' if the
    plain symbol is unknown but exactly one known ticker equals it without the dash."""
    nodash: dict[str, list[str]] = {}
    for k in known:
        if "-" in k:
            nodash.setdefault(k.replace("-", ""), []).append(k)

    def fix(t: str) -> str:
        if t in aliases:
            return aliases[t]
        if t not in known and len(nodash.get(t, [])) == 1:
            return nodash[t][0]
        return t
    return tickers.map(fix)


def merge_sources(frames: list[pd.DataFrame], aliases: dict[str, str] | None = None
                  ) -> pd.DataFrame:
    """Concatenate in preference order, normalise, fix share classes, deduplicate.

    For each ticker the first non-empty name/sector/industry wins, ``type`` prefers etf/index
    over stock, and ``source`` lists every source that had it.
    """
    frames = [f[COLS] for f in frames if f is not None and len(f)]
    if not frames:
        return pd.DataFrame(columns=COLS)
    df = pd.concat(frames, ignore_index=True).fillna("")
    df["ticker"] = df["ticker"].map(normalise_ticker)
    df = df[df["ticker"].str.len() > 0]
    known = set(df.loc[~df["source"].eq("ishares_iwv"), "ticker"])
    df["ticker"] = fix_dotless_classes(df["ticker"], known, aliases or {})

    def first(s: pd.Series) -> str:
        s = s[s.astype(str).str.len() > 0]
        return s.iloc[0] if len(s) else ""

    def typ(s: pd.Series) -> str:
        for t in ("index", "etf", "stock"):
            if (s == t).any():
                return t
        return first(s) or "stock"

    g = df.groupby("ticker", sort=True)
    out = pd.DataFrame({
        "name": g["name"].agg(first), "sector": g["sector"].agg(first),
        "industry": g["industry"].agg(first), "type": g["type"].agg(typ),
        "source": g["source"].agg(lambda s: "+".join(dict.fromkeys(s))),
    }).reset_index()
    return out[COLS]


def build_universe(cfg: dict, store_root=None, user_file: str | None = None,
                   get=http_get) -> pd.DataFrame:
    """Download / read every source, merge and write ``meta/universe.csv``."""
    ucfg = cfg.get("universe", {})
    sources = ucfg.get("sources", ["ishares", "nasdaqtrader", "sp500", "config"])
    frames = []
    if "ishares" in sources:
        try:
            frames.append(parse_ishares(get(ucfg["ishares_url"])))
            log.info("iShares IWV: %d equities", len(frames[-1]))
        except Exception as exc:
            log.warning("iShares holdings unavailable (%s); relying on NASDAQ Trader", exc)
    if "nasdaqtrader" in sources:
        for kind, key in (("nasdaq", "nasdaqlisted_url"), ("other", "otherlisted_url")):
            try:
                nt = parse_nasdaqtrader(get(ucfg[key]), kind)
                if not ucfg.get("include_listed_etfs", False):
                    nt = nt[nt["type"] != "etf"]       # the curated ETF list comes from config
                frames.append(nt)
                log.info("NASDAQ Trader %s: %d symbols", kind, len(nt))
            except Exception as exc:
                log.warning("NASDAQ Trader %s unavailable: %s", kind, exc)
    if "sp500" in sources:
        m = store.read_membership(store_root)
        if len(m):
            frames.append(from_membership(m))
        else:
            log.warning("no meta/sp500_membership.csv yet; run `fetch_data.py meta` first")
    if "config" in sources:
        frames.append(from_config(cfg))
    if user_file:
        frames.append(from_user_file(user_file))
    uni = merge_sources(frames, ucfg.get("aliases", {}))
    if uni.empty:
        raise RuntimeError("universe is empty: every source failed")
    store.write_universe(uni, store_root)
    return uni
