"""World markets board: major equity indices, commodities and government bond yields.

Prices (indices, futures, ETFs) come from Yahoo like the rest of the market overview and get the
same volatility statistics, so each one also has a detail page on the Volatility tab.

Yields are levels, not prices: changes are in basis points and the "normal day" is the EWMA
standard deviation of daily yield changes, also in basis points. Each yield lists sources in
order; the first that returns data wins:

- ``yahoo:<symbol>``     CBOE yield indices (^TNX, ^TYX), live during US hours
- ``treasury:<column>``  US Treasury daily par yield curve CSV, e.g. ``treasury:2 Yr`` (~1 day lag)
- ``fred:<series>``      the same yields via FRED (no key; times out from some cloud runners)
- ``bundesbank:<key>``   daily term structure of listed German Federal securities (~1 day lag)
"""

from __future__ import annotations

import io
import logging

import numpy as np
import pandas as pd

from . import market as mkt

log = logging.getLogger(__name__)

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}"
TSY_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
           "daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
           "&field_tdr_date_value={year}&page&_format=csv")
BBK_URL = "https://api.statistiken.bundesbank.de/rest/data/BBSIS/{key}?format=csv&lang=en"
UA = {"User-Agent": "quantdesk/0.5 (market dashboard)"}


# ----------------------------------------------------------------------------- sources
def _get(url: str) -> str:
    import requests

    r = requests.get(url, timeout=20, headers=UA)
    r.raise_for_status()
    return r.text


def parse_fred(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "value"]
    s = pd.to_numeric(df["value"], errors="coerce")
    return pd.Series(s.values, index=pd.to_datetime(df["date"])).dropna()


def parse_treasury(text: str, column: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    if column not in df.columns:
        return pd.Series(dtype=float)
    s = pd.to_numeric(df[column], errors="coerce")
    idx = pd.to_datetime(df["Date"], format="%m/%d/%Y")
    return pd.Series(s.values, index=idx).dropna().sort_index()  # file is newest-first


def _treasury(column: str, start: str) -> pd.Series:
    """One CSV per calendar year; the last three years are plenty for the board."""
    this = pd.Timestamp.today().year
    years = range(max(pd.Timestamp(start).year, this - 2), this + 1)
    parts = [parse_treasury(_get(TSY_URL.format(year=y)), column) for y in years]
    parts = [p for p in parts if len(p)]
    return pd.concat(parts).sort_index() if parts else pd.Series(dtype=float)


def parse_bundesbank(text: str) -> pd.Series:
    """The Bundesbank CSV has a few header lines, then ``YYYY-MM-DD,value[,flags]`` rows."""
    dates, vals = [], []
    for line in text.splitlines():
        parts = [p.strip().strip('"') for p in line.replace(";", ",").split(",")]
        if len(parts) < 2 or len(parts[0]) != 10 or parts[0][4] != "-":
            continue
        try:
            v = float(parts[1])
            d = pd.Timestamp(parts[0])
        except ValueError:
            continue  # "." = no value, or a header
        dates.append(d)
        vals.append(v)
    return pd.Series(vals, index=pd.DatetimeIndex(dates), dtype=float).sort_index()


def _yahoo_series(symbol: str, start: str) -> pd.Series:
    import yfinance as yf

    raw = yf.download(symbol, start=start, auto_adjust=False, progress=False)
    if raw is None or raw.empty:
        return pd.Series(dtype=float)
    close = raw["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    close.index = pd.to_datetime(close.index).tz_localize(None)
    return close.dropna().astype(float)


def load_yield(sources: list[str], start: str) -> tuple[pd.Series, str | None]:
    """First source that answers wins. Returns (series in %, source used)."""
    for src in sources:
        kind, _, ref = src.partition(":")
        try:
            if kind == "yahoo":
                s = _yahoo_series(ref, start)
            elif kind == "treasury":
                s = _treasury(ref, start)
            elif kind == "fred":
                s = parse_fred(_get(FRED_URL.format(id=ref)))
            elif kind == "bundesbank":
                s = parse_bundesbank(_get(BBK_URL.format(key=ref)))
            else:
                log.warning("unknown yield source %s", src)
                continue
        except Exception as exc:  # network, format change, rate limit
            log.warning("yield source %s failed: %s", src, exc)
            continue
        s = s[s.index >= pd.Timestamp(start)]
        if len(s) > 30:
            return s, kind
        log.warning("yield source %s returned too little data (%d rows)", src, len(s))
    return pd.Series(dtype=float), None


def synthetic_yield(key: str, start: str, seed: int = 5) -> pd.Series:
    idx = pd.bdate_range(start, pd.Timestamp.today().normalize())
    rng = np.random.default_rng(seed + sum(map(ord, key)))
    level = 2.0 + (sum(map(ord, key)) % 30) / 10
    return pd.Series(level + np.cumsum(rng.normal(0, 0.05, len(idx))), index=idx).clip(lower=0.05)


# ----------------------------------------------------------------------------- stats
def yield_stats(y: pd.Series, lam: float) -> dict:
    """Level in %, changes and normal daily move in basis points."""
    y = y.dropna()
    d = y.diff()
    sig = mkt.ewma_sigma(d, lam)
    last = float(y.iloc[-1])

    def chg(n):
        return float((last - y.iloc[-1 - n]) * 100) if len(y) > n else None

    prior = y[y.index.year < y.index[-1].year]
    move = mkt.sigma_moves(d, sig).iloc[-1]
    return {
        "last": last, "date": y.index[-1].strftime("%Y-%m-%d"),
        "chg_1d": chg(1), "chg_5d": chg(5), "chg_20d": chg(21),
        "chg_ytd": float((last - prior.iloc[-1]) * 100) if len(prior) else None,
        "sigma_day": mkt._f(sig.iloc[-1] * 100),       # bp
        "sigma_move": mkt._f(move),
        "spark": [round(float(v), 4) for v in y.iloc[-60:].values],
    }


def build_world(cfg: dict, close: pd.DataFrame, yields: dict[str, tuple[pd.Series, str | None]],
                vcfg: dict) -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    """Return (board categories, asset rows for priced items, per-asset charts)."""
    board, rows, charts = [], {}, {}
    for cat, items in cfg.get("world", {}).items():
        out = []
        for key, meta in items.items():
            item = {"key": key, "name": meta["name"], "sub": meta.get("sub", "")}
            if "yield" in meta:
                s, src = yields.get(key, (pd.Series(dtype=float), None))
                if len(s) < 30:
                    out.append({**item, "kind": "yield", "missing": True})
                    continue
                out.append({**item, "kind": "yield", "source": src,
                            **yield_stats(s, vcfg["ewma_lambda"])})
            else:
                if key not in close or close[key].dropna().shape[0] < vcfg["baseline_window"] + 30:
                    out.append({**item, "kind": "price", "missing": True})
                    continue
                row, chart = mkt.asset_stats(close[key], None, vcfg)
                rows[key] = {"ticker": key, "name": meta["name"], "group": cat, **row}
                charts[key] = chart
                keep = ("last", "date", "ret_1d", "ret_5d", "ret_20d", "ret_ytd",
                        "sigma_day", "sigma_move", "spark")
                out.append({**item, "kind": "price", "ticker": key, **{k: row[k] for k in keep}})
        board.append({"name": cat, "items": out})
    return board, rows, charts
