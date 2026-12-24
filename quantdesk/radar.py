"""Sector radar: which sectors lead or lag, and which large stocks behave unusually, and why.

End-of-day data, one run a day. Descriptive only: nothing here is advice. Design and data contract:
docs/SECTOR_RADAR.md; method and limits: docs/MARKET.md section 5; parameters: config/radar.yaml.

``python -m quantdesk.radar build`` downloads the S&P 500 members and writes the radar into the
market cache; ``python -m quantdesk.radar publish --out site/data`` copies it to the site. No raw
price history is written there: the cache is pushed to a public branch, so it holds figures,
the last close and rebased lines of listed stocks only. The downloaded bars are kept in
``data/cache`` (git-ignored); only a private build puts them on the site (``radar/prices``).
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import os
import re
import shutil
import tempfile
import time
import warnings
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import full_data, private_overlay, store, universe
from . import risk_metrics as rm
from .feeds import calendar
from .providers import normalise_ticker
from .providers.yahoo import YahooProvider, _split_batch
from .refdata import http_get

log = logging.getLogger("quantdesk.radar")

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "radar.yaml"
NAMES = ROOT / "config" / "names.yaml"
DEFAULT_CACHE = "history/market_cache/radar"
BARS = "data/cache/radar_bars.parquet"            # never in the market cache, which is public
BAR_FIELDS = ["open", "high", "low", "close", "volume", "close_raw"]
EXCHANGE = "XNYS"
RISK_KEYS = ["beta", "betam", "vol21", "vol252", "volp", "ewma", "dn", "atr", "dd", "mdd", "p52",
             "var95", "rv", "rvz", "volz", "d50", "d200", "a50", "a200"]
PHRASE = {"1d": "in the last session", "1w": "over the past week", "1m": "over the past month",
          "3m": "over the past three months", "1y": "over the past year"}
SHORT = {"1d": "1 day", "1w": "1 week", "1m": "1 month", "3m": "3 months", "1y": "1 year"}
PREFER = ["1m", "1w", "3m", "1d", "1y"]          # horizon a leader or laggard is described on


class RadarError(RuntimeError):
    """The radar cannot be built; the last good one stays."""


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG).read_text())


# ============================================================================ members
def parse_holdings(text: str, cfg: dict) -> tuple[list[dict], str | None]:
    """iShares holdings CSV -> ``[{t, n, sector, w}]`` and the holdings date.

    Keeps equity lines with a tradable ticker (no warrants, no unlisted lines, one line per
    ticker: the one with the largest weight). ``sector`` is the sector ETF or None.
    """
    lines = text.lstrip("﻿").splitlines()
    head = next((i for i, ln in enumerate(lines)
                 if ln.strip().strip('"').startswith("Ticker")), None)
    if head is None:
        raise RadarError("the holdings file has no table (an error page?)")
    asof = None
    for ln in lines[:head]:
        m = re.match(r'"?Fund Holdings as of"?,\s*"?([^"]+)"?', ln.strip())
        if m:
            stamp = pd.to_datetime(m.group(1).strip(), errors="coerce")
            asof = None if pd.isna(stamp) else stamp.strftime("%Y-%m-%d")
    body = []
    for ln in lines[head:]:
        if not ln.strip() or ln.strip().startswith("\xa0"):
            break
        body.append(ln)
    df = pd.read_csv(io.StringIO("\n".join(body)), dtype=str, keep_default_na=False,
                     on_bad_lines="skip")
    df.columns = [c.strip() for c in df.columns]
    col = {c: df.get(c, pd.Series("", index=df.index)).str.strip()
           for c in ("Ticker", "Name", "Type", "Sector", "Asset Class", "Exchange",
                     "Market Weight")}
    by_sector = {v["from"]: etf for etf, v in cfg["sectors"].items()}
    aliases = cfg["members"].get("aliases", {})
    out: dict[str, dict] = {}
    for i in df.index:
        raw, name = col["Ticker"][i], col["Name"][i]
        if col["Asset Class"][i] != "Equity":
            continue
        if "WARRANT" in col["Type"][i].upper() or "WARRANT" in name.upper():
            continue
        if re.search(r"NO MARKET|UNLISTED", col["Exchange"][i], re.I):
            continue
        if not re.fullmatch(r"[A-Z]{1,6}(?:[ ./-][A-Z]{1,2})?", raw):
            continue
        t = normalise_ticker(aliases.get(raw, raw.replace(" ", "-")))
        w = pd.to_numeric(col["Market Weight"][i].replace(",", ""), errors="coerce")
        w = 0.0 if pd.isna(w) else float(w)
        row = {"t": t, "n": name, "sector": by_sector.get(col["Sector"][i]), "w": w}
        if t not in out or w > out[t]["w"]:
            out[t] = row
    return list(out.values()), asof


_STOCK = (r"(?:Common Stock|Common Shares|Ordinary Shares?|Capital Stock|Common Units|"
          r"Units? of Beneficial Interest|Registry Shares|American Depositary Shares|"
          r"Depositary Shares)")
_LEGAL = re.compile(r"(?:,\s*|\s+)(?:Incorporated|Inc|Corporation|Corp|Company|Companies|Co|"
                    r"Limited|Ltd|plc|N\.V|NV|S\.A|AG|SE|L\.P|LP|LLC|Holdings?|Group|New|"
                    r"& Co|and Company|& Company)\.?$", re.I)


def clean_name(security_name: str) -> str:
    """``'Coca-Cola Company (The) Common Stock'`` -> ``'Coca-Cola'``: share class, security type
    and legal suffixes removed."""
    n = str(security_name).split(" - ")[0]
    n = re.sub(r"\s*\([^)]*\)", "", n)
    n = re.sub(rf"\s*{_STOCK}\b.*$", "", n, flags=re.I)
    n = re.sub(r"\bDBA\s+", "", n)
    n = re.sub(r"\s+(?:(?:Class|Cl)\s+[A-Z]\b|Series\s+[A-Z]\b).*$", "", n, flags=re.I)
    n = n.strip(" ,")
    while True:
        cut = _LEGAL.sub("", n).strip(" ,&")
        if cut == n or not cut:
            break
        n = cut
    n = re.sub(r"^The\s+", "", n)
    return re.sub(r"\.com\b", "", n).strip(" ,.&") or str(security_name)


def title_name(holdings_name: str) -> str:
    """Fallback from the all-capitals name in the holdings file. Short words and initials such as
    AT&T, M&T or U.S. keep their capitals."""
    def word(w: str) -> str:
        if (len(w) <= 3 and w not in ("THE", "AND", "INC", "CO", "LTD", "NEW", "AIR")) \
                or (len(w) <= 5 and ("&" in w or "." in w)):
            return w
        return w.capitalize()
    return clean_name(" ".join(word(w) for w in str(holdings_name).split()))


def directory_names(texts: dict[str, str]) -> dict[str, str]:
    """NASDAQ Trader symbol directory (``{"nasdaq": text, "other": text}``) -> ticker -> name."""
    out: dict[str, str] = {}
    for kind, text in texts.items():
        frame = universe.parse_nasdaqtrader(text, kind)
        for t, name in zip(frame["ticker"], frame["name"], strict=True):
            out.setdefault(normalise_ticker(t), name)
    return out


def save_directory(texts: dict[str, str], path: Path) -> None:
    """Keep the whole symbol directory, ticker -> ``[short name, "stock" or "etf"]``, for the ticker
    names of the site (quantdesk/names.py). A failed download keeps what the file had."""
    out = _read_json(path) or {}
    for kind, text in texts.items():
        frame = universe.parse_nasdaqtrader(text, kind)
        for t, name, what in zip(frame["ticker"], frame["name"], frame["type"], strict=True):
            out[normalise_ticker(t)] = [clean_name(name), what]
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        _atomic_text(path, _dumps(out))


def _configured_names(cfg: dict) -> dict[str, str]:
    names = dict(cfg["members"].get("names", {}))
    if NAMES.exists():
        names.update(yaml.safe_load(NAMES.read_text()) or {})
    return names


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_members(cfg: dict, cache_dir: Path, get=http_get) -> dict:
    """Current members with display names. The list (no prices) is cached and used when the
    download fails; its holdings date is carried along."""
    mcfg = cfg["members"]
    path = cache_dir / "members.json"
    cached = _read_json(path) or {}
    old_names = {m["t"]: m["n"] for m in cached.get("members", [])}
    try:
        rows, asof = parse_holdings(get(mcfg["url"], mcfg["timeout"]), cfg)
        if len(rows) < mcfg["min_lines"]:
            raise RadarError(f"only {len(rows)} members in the holdings file")
    except Exception as exc:
        if not cached.get("members"):
            raise RadarError(f"member list unavailable: {exc}") from exc
        log.warning("holdings download failed (%s); using the list of %s", exc,
                    cached.get("holdings_asof"))
        rows = [dict(m) for m in cached["members"]]
        for r in rows:
            r["n"] = _configured_names(cfg).get(r["t"], r["n"])
        return {"holdings_asof": cached.get("holdings_asof"), "members": rows}
    texts = {}
    for kind, url in mcfg["names_urls"].items():
        try:
            texts[kind] = get(url, mcfg["timeout"])
        except Exception as exc:
            log.warning("symbol directory %s unavailable: %s", kind, exc)
    listed = {}
    try:
        listed = directory_names(texts)
    except Exception as exc:
        log.warning("symbol directory unreadable: %s", exc)
    try:
        save_directory(texts, cache_dir / "directory.json")
    except Exception as exc:  # only the ticker names use it: never costs the radar
        log.warning("symbol directory not kept: %s", exc)
    fixed = _configured_names(cfg)
    for r in rows:
        t = r["t"]
        r["n"] = fixed.get(t) or (clean_name(listed[t]) if t in listed else None) \
            or old_names.get(t) or title_name(r["n"])
    out = {"holdings_asof": asof, "members": rows}
    cache_dir.mkdir(parents=True, exist_ok=True)
    _atomic_text(path, _dumps(out))
    return out


def merge_classes(members: list[dict], frames: dict[str, pd.DataFrame], cfg: dict,
                  alias: dict | None = None) -> list[dict]:
    """One line per company: of several share classes keep the one with the larger value traded
    over the last 63 sessions and add up the weights. ``alias`` collects merged -> kept."""
    by_t = {m["t"]: dict(m) for m in members}
    groups = [[t for t in g if t in by_t] for g in cfg["members"].get("share_classes", [])]
    taken = {t for g in groups for t in g}
    by_name: dict[str, list[str]] = {}
    for t, m in by_t.items():
        if t not in taken:
            by_name.setdefault(m["n"], []).append(t)
    groups += list(by_name.values())

    def traded(t: str) -> float:
        try:
            f = frames.get(t)
            v = float((f["close"] * f["volume"]).iloc[-63:].mean())
        except Exception:                            # no or unreadable bars: the other class
            return -1.0
        return v if np.isfinite(v) else -1.0

    for g in groups:
        if len(g) < 2:
            continue
        keep = max(g, key=lambda t: (traded(t), by_t[t]["w"], t))
        by_t[keep]["w"] = sum(by_t[t]["w"] for t in g)
        for t in g:
            if t != keep:
                log.info("share classes: %s merged into %s", t, keep)
                if alias is not None:
                    alias[t] = keep
                del by_t[t]
    return list(by_t.values())


# ============================================================================ sessions, prices
def completed_session(now, margin_minutes: int) -> date:
    """The latest NYSE session whose close (early closes included) lies at least
    ``margin_minutes`` before ``now``."""
    ts = pd.Timestamp(now)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    d = calendar.last_session(EXCHANGE, ts)
    for _ in range(30):
        s = calendar.session(EXCHANGE, d)
        if s and s[1] + pd.Timedelta(minutes=margin_minutes) <= ts:
            return d
        d -= timedelta(days=1)
    raise RadarError("no completed session found")


class _Recorder(YahooProvider):
    """The Yahoo provider, additionally keeping the split records and respecting a time budget."""

    def __init__(self, deadline: float, clock=time.monotonic, **kw):
        super().__init__(**kw)
        self.deadline, self.clock = deadline, clock
        self.splits: dict[str, dict] = {}

    def _download(self, symbols, start, end):
        if self.clock() > self.deadline:
            log.warning("time budget used up; %d symbols not requested", len(symbols))
            return pd.DataFrame(), False
        raw, limited = super()._download(symbols, start, end)
        for t in symbols:
            part = _split_batch(raw, t.upper())
            if "Stock Splits" in getattr(part, "columns", []):
                s = part["Stock Splits"]
                for d, ratio in s[s > 0].items():
                    day = pd.Timestamp(d)
                    day = day.tz_localize(None) if day.tzinfo is not None else day
                    self.splits.setdefault(t, {})[day.normalize()] = float(ratio)
        return raw, limited


def fetch_prices(tickers: list[str], start: str, cfg: dict) -> tuple[dict, dict]:
    """Download daily bars: ``({ticker: canonical frame}, {ticker: {date: split ratio}})``."""
    d = cfg["download"]
    provider = _Recorder(deadline=time.monotonic() + d["budget_seconds"], pause=d["pause"],
                         max_retries=d["max_retries"], backoff=d["backoff"])
    frames = dict(provider.daily(tickers, start))
    return frames, provider.splits


# ============================================================================ data checks
def _near(ratio: float, targets, tol: float) -> bool:
    return any(abs(np.log(ratio / s)) <= tol for s in targets)


# price ratios (new / old) of common splits, and split ratios as Yahoo records them
_PRICE_RATIOS = [1 / k for k in (2, 3, 4, 5, 6, 8, 10, 15, 20)] + [2 / 3, 3 / 2] + \
    [float(k) for k in (2, 3, 4, 5, 8, 10, 15, 20)]
_SPLIT_RATIOS = [float(k) for k in (2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 25, 30, 40, 50)]
_SPLIT_RATIOS += [1 / k for k in _SPLIT_RATIOS] + [1.5, 4 / 3, 5 / 4]


def series_problem(frame: pd.DataFrame | None, splits: dict, asof: pd.Timestamp,
                   cfg: dict) -> str | None:
    """Why this stock's bars cannot be used (plain English), or None."""
    c = cfg["checks"]
    if frame is None or frame.empty or not frame["close"].notna().any():
        return "no price data"
    f = frame[frame["close"].notna()]
    if f.index[-1] < asof:
        return "no price for the latest session"
    if len(f) < c["min_sessions"]:
        return "listed for less than three months"
    if (f[["close", "high", "low"]] <= 0).any().any():
        return "faulty price data"
    close = f["close"]
    r = close / close.shift(1) - 1
    lr = np.log(close / close.shift(1))
    sd = r.shift(1).rolling(63, min_periods=20).std()
    value = close * f["volume"]
    usual = value.shift(1).rolling(63, min_periods=20).mean()
    heavy = (value / usual.where(usual > 0))
    smallest = min(c["jump_move"], c["split_move"], c["reversal_move"])
    for i in np.flatnonzero((r.abs() >= smallest).to_numpy()):
        if not np.isfinite(usual.iloc[i]):
            continue                                     # first weeks: nothing to compare with
        x, rel = float(r.iloc[i]), float(heavy.iloc[i])
        rel = rel if np.isfinite(rel) else 0.0
        if abs(x) >= c["split_move"] and rel < c["split_volume"] \
                and _near(1 + x, _PRICE_RATIOS, c["split_tolerance"]):
            return "price jumped by a stock-split ratio without a split record"
        if abs(x) >= c["jump_move"] and rel < c["jump_no_volume"] \
                and abs(x) >= c["jump_sigmas"] * sd.iloc[i]:
            return "unexplained one-day price jump with little trading"
        if abs(lr.iloc[i]) >= c["reversal_move"] and i + 1 < len(f) \
                and abs(lr.iloc[i] + lr.iloc[i + 1]) <= c["reversal_left"] * abs(lr.iloc[i]) \
                and rel < c["reversal_volume"]:
            return "one-day price spike undone the next day (likely a bad print)"
    for day, ratio in (splits or {}).items():
        if day > asof or _near(ratio, _SPLIT_RATIOS, 0.002):
            continue
        around = r.loc[day:].iloc[:2].abs()
        if len(around) and around.max() >= c["action_move"]:
            return "price history breaks at a spin-off or similar corporate action"
    return None


# ---------------------------------------------------------------------------- calendar
def session_index(frames: dict, stocks: list[str], asof: pd.Timestamp, cfg: dict
                  ) -> pd.DatetimeIndex:
    """The sessions the figures are computed on: the dates most listed stocks have a close for, as
    far as the exchange calendar calls them sessions, plus ``asof``. A day nobody has (an
    unscheduled closure) is not one, and one symbol's missing or extra row moves nothing."""
    have = []
    for t in stocks:
        f = frames.get(t)
        if f is not None and "close" in f and f["close"].notna().any():
            have.append(f.index[f["close"].notna()])
    if not have:
        raise RadarError("no price data for any stock")
    counts = pd.Series(1, index=have[0].append(have[1:])).groupby(level=0).sum().sort_index()
    starts = pd.Series([ix[0] for ix in have]).value_counts().sort_index().cumsum()
    listed = starts.reindex(counts.index.union(starts.index)).ffill().reindex(counts.index)
    common = counts.index[counts >= cfg["checks"]["session_share"] * listed]
    sessions = [d for d in common if calendar.is_session(EXCHANGE, d.date())]
    if len(sessions) < len(common):
        log.warning("%d days with prices for most stocks are not exchange sessions, ignored",
                    len(common) - len(sessions))
    return pd.DatetimeIndex(sorted({*sessions, asof}))


def check_funds(frames: dict, funds: list[str], index: pd.DatetimeIndex, cfg: dict) -> None:
    """The market and sector funds are what every figure is measured against: a session of the
    window used that one of them lacks would give wrong figures, so the build fails."""
    required = index[-cfg["checks"]["sessions_window"]:]
    for e in funds:
        f = frames.get(e)
        have = pd.DatetimeIndex([]) if f is None else f.index[f["close"].notna()]
        missing = required.difference(have)
        if len(missing):
            raise RadarError(f"{e} has no price for {missing[-1]:%Y-%m-%d} ({len(missing)} of the "
                             f"last {len(required)} sessions missing)")


# ---------------------------------------------------------------------------- corporate actions
def apply_adjustments(frames: dict, splits: dict, cfg: dict) -> tuple[list, dict]:
    """Distributions the provider does not record (config ``adjustments``: spin-offs, warrants):
    the return of the ex-date is restated to include the value received, with the store's price
    correction loader, which scales all earlier prices. Changes ``frames``; returns the adjusted
    ``(ticker, date)`` pairs and ``{ticker: why}`` for those that cannot be adjusted."""
    done, failed = [], {}
    for entry in cfg.get("adjustments") or []:
        t, day = entry["ticker"], pd.Timestamp(entry["date"])
        f = frames.get(t)
        try:
            if f is None or f.empty or f.index[0] >= day or f.index[-1] < day:
                continue                                # nothing on both sides of the ex-date
            i = f.index.get_loc(day)
            step = float(f["close"].iloc[i] / f["close"].iloc[i - 1])
            full = step * (1 + float(entry["value"]) / float(f["close_raw"].iloc[i])) - 1
            if not np.isfinite(full):
                raise ValueError("no price around the ex-date")
        except Exception as exc:
            log.warning("%s: adjustment of %s not possible (%r)", t, day.date(), exc)
            failed[t] = "a known spin-off could not be adjusted for"
            continue
        if day in splits.get(t, {}) or abs(full) >= abs(step - 1):
            log.warning("%s: the adjustment of %s is not applied, the provider seems to include "
                        "it now; check config/radar.yaml", t, day.date())
            continue
        frames[t] = store.apply_price_corrections(
            f, [{"date": day, "action": "set_return", "value": full}], t)
        done.append((t, day))
    return done, failed


def possible_breaks(frames: dict, tickers: list[str], splits: dict, known: list,
                    index: pd.DatetimeIndex, cfg: dict) -> list[dict]:
    """For the log only: large falls at the open without a split record, on moderate trading, in
    the last year. An unrecorded spin-off looks like this, and so do some result days; a human
    decides whether it belongs into ``adjustments``."""
    c = cfg["checks"]
    since = index[-c["gap_warn_sessions"]:][0]
    out = []
    for t in tickers:
        f = frames[t]
        gap = f["open"] / f["close"].shift(1) - 1
        value = f["close"] * f["volume"]
        usual = value.shift(1).rolling(63, min_periods=20).mean()
        times = value / usual.where(usual > 0)
        hit = (gap <= -c["gap_warn"]) & (times < c["gap_warn_volume"]) & (gap.index >= since)
        for day in gap.index[hit.to_numpy()]:
            if day not in splits.get(t, {}) and (t, day) not in known:
                out.append({"t": t, "date": day.strftime("%Y-%m-%d"),
                            "gap": round(float(gap[day]), 3),
                            "volume": round(float(times[day]), 1)})
    return out


# ============================================================================ metrics
def compute(close, high, low, volume, x_sec, x_mkt, cfg: dict, baseline: dict | None = None
            ) -> dict:
    """Every measure as a full time series (dates x tickers). ``x_sec`` / ``x_mkt`` are the daily
    log returns of the sector ETF of each column and of the market. ``baseline`` gives the daily
    cross-sectional medians of the raw volume and volatility z (default: of these columns)."""
    w = cfg["windows"]
    lr = rm.log_returns(close)
    out: dict = {"lr": lr}
    for key, h in w["horizons"].items():
        out["ret_" + key] = rm.period_return(close, h)
        out["own_" + key], out["z_" + key] = rm.excess_move(lr, x_sec, h, w["beta"],
                                                            w["beta_min"])
        out["ownm_" + key], out["zm_" + key] = rm.excess_move(lr, x_mkt, h, w["beta"],
                                                              w["beta_min"])
    year, ymin, rng = w["year"], w["year_min"], w["range_min"]
    out["rv"] = rm.relative_volume(volume, w["rv_short"], w["rv_long"], w["rv_long_min"])
    out["vol21"] = rm.realised_vol(lr, w["vol_short"], w["vol_short_min"])
    raw = {"rvz": rm.z_against_past(np.log(out["rv"].where(out["rv"] > 0)), w["signal_past"],
                                    w["signal_past_min"]),
           "volz": rm.z_against_past(np.log(out["vol21"].where(out["vol21"] > 0)),
                                     w["signal_past"], w["signal_past_min"])}
    out["baseline"] = baseline or {k: v.median(axis=1) for k, v in raw.items()}
    for k, v in raw.items():
        out[k] = v.sub(out["baseline"][k], axis=0)
    out["vol252"] = rm.realised_vol(lr, year, ymin)
    out["volp"] = rm.percentile_in_window(out["vol21"], year, ymin)
    out["ewma"] = rm.ewma_vol(lr, w["ewma_lambda"])
    out["dn"] = rm.downside_deviation(lr, year, ymin)
    out["atr"] = rm.atr_pct(high, low, close, w["atr"], w["atr_min"])
    out["dd"] = rm.drawdown_now(close, year, rng)
    out["mdd"] = rm.max_drawdown(close, year, rng)
    out["p52"] = rm.range_position(close, year, rng)
    out["var95"] = rm.historical_var(np.expm1(lr), year, 0.95, ymin)
    out["beta"] = rm.rolling_beta(lr, x_sec, w["beta"], ymin)[0]
    out["betam"] = rm.rolling_beta(lr, x_mkt, w["beta"], ymin)[0]
    for n in (50, 200):
        least = w["ma_min"][n]                       # a single missing bar does not blank it
        out[f"d{n}"] = rm.distance_to_ma(close, n, least)
        out[f"a{n}"] = rm.distance_to_ma_atr(close, out["atr"], n, least)
    return out


def signal_names(cfg: dict) -> list[str]:
    return [*cfg["attention"]["move_horizons"], "volume", "volatility"]


def strongest_signal(m: dict, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per day and stock: the largest standardised signal and which one it is (index into
    :func:`signal_names`). Moves count in both directions, volume and volatility only upward."""
    parts = [m["z_" + h].abs() for h in cfg["attention"]["move_horizons"]]
    parts += [m["rvz"].clip(lower=0), m["volz"].clip(lower=0)]
    cube = np.stack([p.to_numpy(float) for p in parts])
    cube = np.where(np.isfinite(cube), cube, -1.0)
    base = cube.max(axis=0)
    who = cube.argmax(axis=0)
    idx, cols = m["rvz"].index, m["rvz"].columns
    return (pd.DataFrame(np.where(base < 0, 0.0, base), index=idx, columns=cols),
            pd.DataFrame(who, index=idx, columns=cols))


def size_bonus(weights: pd.Series, most: float) -> pd.Series:
    """``most`` for the largest company down to 0 for the smallest, linear in the weight rank."""
    n = len(weights)
    if n < 2:
        return pd.Series(most, index=weights.index)
    rank = weights.sort_index().rank(ascending=False, method="first")
    return (most * (n - rank) / (n - 1)).reindex(weights.index)


def typical_counts(z: dict[str, pd.DataFrame], cfg: dict) -> tuple[list, list]:
    """Stocks with |z| >= 2 today and on a typical day of the past quarter, per horizon."""
    w = cfg["windows"]
    found, typical = [], []
    for key in w["horizons"]:
        frame = z[key]
        count = (frame.abs() >= 2).sum(axis=1)
        enough = frame.notna().sum(axis=1) >= 0.5 * frame.shape[1]
        found.append(int(count.iloc[-1]))
        past = count[enough].iloc[-w["typical_days"]:]
        past = past[past.index >= frame.index[-w["typical_days"]:][0]]
        typical.append(int(round(float(past.median())))
                       if len(past) >= w["typical_min_days"] else None)
    return found, typical


# ============================================================================ wording
def _move(x: float | None) -> str:
    if x is None:
        return "has no figure"
    if abs(x) < 0.0005:
        return "was flat"
    return f"{'rose' if x > 0 else 'fell'} {abs(x) * 100:.1f}%"


def _sessions_date(d) -> str:
    return f"{d.day} {d:%b}"


def one_day_jumps(ret: pd.DataFrame, z: pd.DataFrame, ewma: pd.DataFrame, cfg: dict) -> dict:
    """``{ticker: (return, date)}`` of the most unusual day of the last few sessions: the gap to
    the sector at least ``jump_z`` times usual **and** the stock's own move large in the same
    direction (a flat stock on a day its sector jumps did not itself jump)."""
    t = cfg["tags"]
    own = np.log1p(ret).abs() >= t["jump_own"] * ewma.shift(1)
    big = (z.abs() >= t["jump_z"]) & own & (np.sign(ret) == np.sign(z))
    recent = z.abs().where(big).iloc[-t["jump_days"]:]
    out = {}
    for name in recent.columns[recent.notna().any()]:
        day = recent[name].idxmax()
        out[name] = (float(ret.at[day, name]), _sessions_date(day))
    return out


def tags_for(row: dict, cfg: dict, new: bool) -> list[str]:
    """Tags in plain words, most telling first."""
    t = cfg["tags"]
    out = []
    if row.get("jump"):
        move, day = row["jump"]
        out.append(f"one-day {'jump' if move > 0 else 'drop'} {move * 100:+.1f}% on {day}")
    z1w, z3m = row["z"]["1w"], row["z"]["3m"]
    if z1w is not None and z3m is not None:
        if z1w >= t["turn_z"] and z3m <= -t["turn_z"]:
            out.append("strong week in a weak quarter")
        elif z1w <= -t["turn_z"] and z3m >= t["turn_z"]:
            out.append("weak week in a strong quarter")
    if row["rv"] is not None and row["rv"] >= t["volume_times"]:
        out.append(f"volume {row['rv']:.1f}× normal")
    volp = row["volp"]
    if volp is not None and volp >= t["wild_percentile"]:
        out.append("more volatile than usual")
    if new:
        out.append("new on the list")
    dd = row["dd"]
    if dd is not None and dd >= -t["near_high"]:
        out.append("near 52-week high")
    elif dd is not None and dd <= -t["far_below_high"]:
        out.append("far below 52-week high")
    if volp is not None and volp <= t["calm_percentile"]:
        out.append("calmer than usual")
    return out


def pick_reason(row: dict, on: list[str], cfg: dict) -> tuple[str, str | None, bool]:
    """(kind, horizon, against the market?) of the main reason: the strongest signal if it is
    unusual, else the sector list the stock is on, else the whole-market list. ``on`` holds entries
    like ``"leaders:1m"``, ``"largest"``, ``"market:laggards:1d"``."""
    if row["base"] >= cfg["lists"]["unusual_min"]:
        kind = row["signal"]
        return ("move", kind, False) if kind in PHRASE else (kind, None, False)
    for prefix, market in (("", False), ("market:", True)):
        for h in PREFER:
            if f"{prefix}leaders:{h}" in on:
                return "lead", h, market
            if f"{prefix}laggards:{h}" in on:
                return "lag", h, market
    if "largest" in on:
        return "largest", None, False
    market = bool(on) and all(x.startswith("market:") for x in on)
    return ("largest" if "market:largest" in on else "none"), None, market


def _versus(r: float | None, ref: float | None, bench: str, when: str = "") -> str | None:
    """'it rose 2.0% <when> while the sector rose 1.0%', without what is missing."""
    if r is None:
        return None
    text = f"it {_move(r)}{' ' + when if when else ''}"
    return text if ref is None else f"{text} while {bench} {_move(ref)}"


def describe(row: dict, on: list[str], cfg: dict) -> tuple[str, str]:
    """(short reason, one or two sentences). Every figure may be missing."""
    kind, h, market = pick_reason(row, on, cfg)
    bench = "the S&P 500" if market else "the sector"
    ref = row["mret"] if market else row["sret"]

    if kind == "move":
        r, b, own, z = row["ret"][h], row["sret"][h], row["own"][h], row["z"][h]
        known = r is not None and b is not None
        first = (f"Listed because it {_move(r)} {PHRASE[h]} while the sector {_move(b)}." if known
                 else f"Listed because of an unusual move {PHRASE[h]}.")
        if own is None or z is None:
            return f"unusual move, {SHORT[h]}", first
        times = f"{abs(z):.1f}"
        if known and np.sign(own) != np.sign(r - b):
            short = f"{'better' if z > 0 else 'worse'} than expected, {SHORT[h]}: {times}× usual"
        else:
            short = f"{'ahead of' if z > 0 else 'behind'} sector, {SHORT[h]}: {times}× usual"
        return short, (f"{first} Its own move, after allowing for how it usually follows the "
                       f"sector, was {own * 100:+.1f}%: {times} times its usual size.")

    week = _versus(row["ret"]["1w"], row["sret"]["1w"], "the sector", "in that week")
    week = f"; {week}." if week else "."
    if kind == "volume":
        rv = row["rv"]
        if rv is not None and rv >= 1.3:
            return (f"volume {rv:.1f}× normal",
                    f"Listed because it traded {rv:.1f} times its normal volume over the past "
                    f"five sessions{week}")
        level = "" if rv is None else f", {rv:.1f} times normal,"
        return ("volume high for the week",
                f"Listed because its trading volume over the past five sessions{level} is "
                f"unusually high for it next to other stocks{week}")
    if kind == "volatility":
        now, usual = row["vol21"], row["vol252"]
        if now is None:
            text = "Listed because its daily swings are large for it next to other stocks."
        elif usual is not None and now > usual:
            text = (f"Listed because its daily swings have grown: about {now * 100:.1f}% on a "
                    f"typical day over the past month, against {usual * 100:.1f}% over the past "
                    "year.")
        else:
            text = (f"Listed because its daily swings, about {now * 100:.1f}% on a typical day "
                    "over the past month, are large for it next to other stocks.")
        return "swinging more than usual", text
    if kind in ("lead", "lag"):
        word = "strongest" if kind == "lead" else "weakest"
        where = "against the S&P 500" if market else "in its sector"
        figures = _versus(row["ret"][h], ref[h], bench)
        return (f"{word} {'vs S&P 500' if market else 'in sector'}, {SHORT[h]}",
                f"Listed because it is among the {word} {where} {PHRASE[h]}"
                + (f": {figures}." if figures else "."))
    month = _versus(row["ret"]["1m"], ref["1m"], bench)
    month = f" Over the past month {month}." if month else ""
    if kind == "largest":
        group = "in the S&P 500" if market else "in the sector"
        return ("one of the largest",
                f"Listed because it is one of the largest companies {group}. Nothing else stands "
                f"out in the latest data.{month}")
    return "nothing stands out", f"Nothing stands out in the latest data.{month}"


# ============================================================================ payload
def _num(x, nd: int = 4):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(x):
        return None
    v = round(x, nd)
    return 0.0 if v == 0 else v


def _horizons(values: dict, keys, nd: int = 4) -> list:
    return [_num(values[k], nd) for k in keys]


def _top(values: pd.Series, mask: pd.Series, n: int, ascending: bool = False) -> list[str]:
    s = values[mask.reindex(values.index).fillna(False)].dropna()
    order = sorted(s.index, key=lambda t: (s[t] if ascending else -s[t], t))
    return order[:n]


def build_lists(snap: pd.DataFrame, members: list[str], size: int, z_col: str, gap_col: str,
                cfg: dict, keys: list[str]) -> dict:
    """unusual / leaders / laggards / largest among ``members``."""
    lc = cfg["lists"]
    s = snap.loc[members]
    lists = {"unusual": _top(s["score"], s["base"] >= lc["unusual_min"], size),
             "leaders": {}, "laggards": {}, "largest": _top(s["w"], s["w"].notna(), size)}
    for h in keys:
        z, gap = s[f"{z_col}{h}"], s[f"{gap_col}{h}"]
        lists["leaders"][h] = _top(gap, (z >= lc["leader_min_z"]) & (gap > 0), size)
        lists["laggards"][h] = _top(gap, (z <= -lc["leader_min_z"]) & (gap < 0), size,
                                    ascending=True)
    return lists


def memberships(lists: dict, names=("unusual", "leaders", "laggards", "largest")) -> dict:
    out: dict[str, list[str]] = {}
    for name in names:
        if name not in lists:
            continue
        groups = lists[name].items() if isinstance(lists[name], dict) else [(None, lists[name])]
        for h, tickers in groups:
            for t in tickers:
                out.setdefault(t, []).append(name if h is None else f"{name}:{h}")
    return out


def roll_state(state: dict | None, asof: str, unusual: list[str]) -> tuple[dict, set | None]:
    """New state and the previous session's unusual list (None if there is none). Building the
    same date again compares with the same previous list."""
    state = state or {}
    current, previous = state.get("current"), state.get("previous")
    if current and current.get("asof", "") < asof:
        previous = current
    elif current and current.get("asof", "") > asof:
        previous = None
    new = {"current": {"asof": asof, "unusual": sorted(unusual)}, "previous": previous}
    return new, None if previous is None else set(previous.get("unusual", []))


BROKEN = "could not be processed (see the build log)"


class _BadStocks(Exception):
    """Stocks whose figures or texts could not be made: build again without them."""

    def __init__(self, why: dict[str, str]):
        super().__init__(", ".join(why))
        self.why = why


def build_payload(members: list[dict], frames: dict, splits: dict, asof: date, cfg: dict,
                  state: dict | None = None, holdings_asof: str | None = None,
                  generated_at: str | None = None, synthetic: bool = False
                  ) -> tuple[dict, dict, dict]:
    """Members and bars -> ``(files, state, info)``; ``files`` maps file name to JSON object.

    One odd stock never stops the build: it is left out, counted and logged.
    """
    skip: dict[str, str] = {}
    while True:
        try:
            return _payload(members, frames, splits, asof, cfg, state, holdings_asof,
                            generated_at, synthetic, skip)
        except _BadStocks as bad:
            skip = {**skip, **bad.why}                # each round excludes at least one more


def _payload(members, frames, splits, asof, cfg, state, holdings_asof, generated_at, synthetic,
             skip):
    keys = list(cfg["windows"]["horizons"])
    sessions = [cfg["windows"]["horizons"][k] for k in keys]
    asof_ts = pd.Timestamp(asof)
    frames = {t: f[(f.index <= asof_ts) & ~f.index.duplicated(keep="last")]
              for t, f in frames.items() if f is not None and len(f)}
    bench = cfg["market"]["etf"]
    etfs = list(cfg["sectors"])
    funds = [bench, *etfs]
    for e in funds:
        f = frames.get(e)
        if f is None or f.empty or f.index[-1] != asof_ts or not np.isfinite(f["close"].iloc[-1]):
            raise RadarError(f"no price for {e} on {asof}")
    index = session_index(frames, [m["t"] for m in members], asof_ts, cfg)
    check_funds(frames, funds, index, cfg)
    frames = {t: f[f.index.isin(index)] for t, f in frames.items()}
    adjusted, unadjusted = apply_adjustments(frames, splits, cfg)

    lines, alias = len(members), {}
    members = merge_classes(members, frames, cfg, alias)

    def problem(t: str) -> str | None:
        try:
            if t in frames:
                frames[t] = frames[t].astype(float)
            return series_problem(frames.get(t), splits.get(t, {}), asof_ts, cfg)
        except Exception:
            log.warning("%s: bars unreadable", t, exc_info=True)
            return BROKEN

    left_out, used = [], []
    for m in sorted(members, key=lambda m: m["t"]):
        t = m["t"]
        if m.get("sector") not in cfg["sectors"]:
            why = "no sector in the holdings file"
        else:
            why = skip.get(t) or unadjusted.get(t) or problem(t)
        if why:
            left_out.append({"t": t, "n": m["n"], "why": why})
        else:
            used.append(m)
    companies = len(members)
    coverage = len(used) / companies if companies else 0.0
    if coverage < cfg["checks"]["coverage_min"]:
        raise RadarError(f"only {len(used)} of {companies} companies have usable data "
                         f"({coverage:.0%}, needed {cfg['checks']['coverage_min']:.0%})")
    tickers = [m["t"] for m in used]
    empty = [e for e in etfs if not any(m["sector"] == e for m in used)]
    if empty:
        raise RadarError(f"no stock left in {', '.join(empty)}")

    def panel(field: str, names: list[str]) -> pd.DataFrame:
        return pd.DataFrame({t: frames[t][field] for t in names}).reindex(index).astype(float)

    close, high, low = panel("close", tickers), panel("high", tickers), panel("low", tickers)
    volume, last_raw = panel("volume", tickers), panel("close_raw", tickers).iloc[-1]
    fclose = panel("close", funds)
    flr = rm.log_returns(fclose)
    sector_of = {m["t"]: m["sector"] for m in used}
    x_sec = pd.DataFrame({t: flr[sector_of[t]] for t in tickers}, index=index)
    x_mkt = flr[bench]
    m_ = compute(close, high, low, volume, x_sec, x_mkt, cfg)
    f_ = compute(fclose, panel("high", funds), panel("low", funds), panel("volume", funds),
                 pd.DataFrame({e: x_mkt for e in funds}, index=index), x_mkt, cfg,
                 baseline=m_["baseline"])

    # ---- today's snapshot, one row per stock
    base, who = strongest_signal(m_, cfg)
    weights = pd.Series({m["t"]: m["w"] for m in used})
    snap = pd.DataFrame(index=tickers)
    snap["w"] = weights
    snap["base"] = base.iloc[-1]
    snap["signal"] = [signal_names(cfg)[i] for i in who.iloc[-1]]
    snap["score"] = snap["base"] + size_bonus(weights, cfg["attention"]["size_bonus"])
    fret = {k: f_["ret_" + k].iloc[-1] for k in keys}
    for k in keys:
        for name in ("ret_", "z_", "zm_", "own_", "ownm_"):
            snap[name + k] = m_[name + k].iloc[-1]
        snap["gap_" + k] = snap["ret_" + k] - snap.index.map(sector_of).map(fret[k]).astype(float)
        snap["mgap_" + k] = snap["ret_" + k] - float(fret[k][bench])
    for k in RISK_KEYS:
        snap[k] = m_[k].iloc[-1]
    jumps = one_day_jumps(m_["ret_1d"], m_["z_1d"], m_["ewma"], cfg)

    sector_members = {e: [t for t in tickers if sector_of[t] == e] for e in etfs}
    lc = cfg["lists"]
    sec_lists = {e: build_lists(snap, sector_members[e], lc["sector_size"], "z_", "gap_", cfg, keys)
                 for e in etfs}
    mkt_lists = build_lists(snap, tickers, lc["market_size"], "zm_", "mgap_", cfg, keys)
    unusual = set(mkt_lists["unusual"]).union(*[set(v["unusual"]) for v in sec_lists.values()])
    state, previous = roll_state(state, asof.isoformat(), sorted(unusual))
    new = set() if previous is None else unusual - previous

    names = {m["t"]: m["n"] for m in members}
    dates = [d.strftime("%Y-%m-%d") for d in index]
    nd, nw = cfg["windows"]["line_days"], cfg["windows"]["line_weeks"]
    day_pos = list(range(max(0, len(index) - nd - 1), len(index)))
    # every 5th session back from asof; the first point is the close the 1-year figures start from
    last, year = len(index) - 1, sessions[-1]
    week_pos = sorted(p for p in {last - year, *(last - 5 * k for k in range(nw - 1))} if p >= 0)

    def rebased(ratio: np.ndarray, pos: list[int]) -> list:
        v = ratio[pos]
        ok = np.flatnonzero(np.isfinite(v))
        if not len(ok):
            return [None] * len(pos)
        return [_num(x, 2) for x in v / v[ok[0]] * 100]

    def line(num: pd.Series, den: pd.Series) -> dict:
        ratio = (num / den).to_numpy(float)
        return {"d": rebased(ratio, day_pos), "w": rebased(ratio, week_pos)}

    # ---- every stock's rows and texts: a failure leaves that stock out, not the radar
    index_lists = {k: mkt_lists[k] for k in ("unusual", "leaders", "laggards")}
    in_index = memberships(index_lists)
    mon = memberships(mkt_lists)
    in_sector = {t: on for e in etfs for t, on in memberships(sec_lists[e]).items()}
    rows, sector_rows, market_rows, notes, bad = {}, {}, {}, {}, {}
    for t in tickers:
        try:
            s = snap.loc[t]
            row = {"base": float(s["base"]), "signal": s["signal"],
                   "ret": {k: _num(s["ret_" + k]) for k in keys},
                   "own": {k: _num(s["own_" + k]) for k in keys},
                   "ownm": {k: _num(s["ownm_" + k]) for k in keys},
                   "z": {k: _num(s["z_" + k], 2) for k in keys},
                   "zm": {k: _num(s["zm_" + k], 2) for k in keys},
                   "sret": {k: _num(fret[k][sector_of[t]]) for k in keys},
                   "mret": {k: _num(fret[k][bench]) for k in keys},
                   "jump": jumps.get(t)}
            row.update({k: _num(s[k], 2 if k in ("rvz", "volz", "a50", "a200") else 4)
                        for k in RISK_KEYS})
            row["tags"] = tags_for(row, cfg, t in new)
            rows[t] = row
            market_on = [f"market:{x}" for x in mon.get(t, [])]
            on = in_sector.get(t, []) + market_on
            why, say = describe(row, on, cfg)
            out = {"t": t, "n": names[t], "s": sector_of[t], "w": _num(s["w"], 3),
                   "last": _num(last_raw[t], 2),
                   **{key: [row[key][k] for k in keys] for key in ("ret", "own", "ownm", "z",
                                                                   "zm")},
                   **{k: row[k] for k in RISK_KEYS}, "score": _num(s["score"], 2), "why": why,
                   "say": say, "tags": row["tags"], "in": on}
            if on:
                out["line"] = line(close[t], fclose[sector_of[t]])
            sector_rows[t] = out
            if market_on:
                why, say = describe(row, market_on, cfg)
                market_rows[t] = {**out, "why": why, "say": say, "in": mon[t],
                                  "line": line(close[t], fclose[bench])}
                if t in in_index:
                    notes[t] = {"why": why, "tags": row["tags"]}
        except Exception:
            log.warning("%s left out: its figures could not be processed", t, exc_info=True)
            bad[t] = BROKEN
    if bad:
        raise _BadStocks(bad)

    head = {"schema": 1, "asof": asof.isoformat(), "synthetic": synthetic}
    days_weeks = {"days": [dates[p] for p in day_pos], "weeks": [dates[p] for p in week_pos]}

    def fund_block(e: str) -> dict:
        return {k: _num(f_[k][e].iloc[-1], 2 if k in ("rvz", "volz", "a50", "a200") else 4)
                for k in RISK_KEYS}

    files: dict[str, dict] = {}
    sectors = []
    for e in etfs:
        sm, info = sector_members[e], cfg["sectors"][e]
        r = snap.loc[sm, ["ret_" + k for k in keys]]
        ahead = [_num((r["ret_" + k].dropna() > fret[k][e]).mean()) for k in keys]
        up = [_num((r["ret_" + k].dropna() > 0).mean()) for k in keys]
        ret = [_num(fret[k][e]) for k in keys]
        rel = [_num(fret[k][e] - fret[k][bench]) for k in keys]
        own = [_num(f_["own_" + k][e].iloc[-1]) for k in keys]
        z = [_num(f_["z_" + k][e].iloc[-1], 2) for k in keys]
        lists = sec_lists[e]
        weight = _num(sum(weights[t] for t in sm), 2)
        sectors.append({"id": e, "name": info["name"], "short": info["short"], "n": len(sm),
                        "weight": weight, "ret": ret, "rel": rel, "own": own, "z": z,
                        "ahead": ahead, "up": up,
                        "best": [(lists["leaders"][k] or [None])[0] for k in keys],
                        "worst": [(lists["laggards"][k] or [None])[0] for k in keys],
                        "vol21": _num(f_["vol21"][e].iloc[-1]),
                        "volp": _num(f_["volp"][e].iloc[-1])})
        files[f"{e}.json"] = {
            **head, "id": e, "etf": e, "name": info["name"], "short": info["short"], "n": len(sm),
            "weight": weight, "ret": ret, "rel": rel, "own": own, "z": z, "ahead": ahead,
            "up": up, "mret": [_num(fret[k][bench]) for k in keys], "risk": fund_block(e),
            **days_weeks, "line": line(fclose[e], fclose[bench]), "lists": lists,
            "rows": [sector_rows[t] for t in sorted(sm, key=lambda t: (-weights[t], t))]}

    all_ret = {k: snap["ret_" + k].dropna() for k in keys}
    market = {"id": "market", "etf": bench, "name": cfg["market"]["name"], "n": len(tickers),
              "ret": [_num(fret[k][bench]) for k in keys],
              "up": [_num((all_ret[k] > 0).mean()) for k in keys],
              "beat": [_num((all_ret[k] > fret[k][bench]).mean()) for k in keys],
              "best": [(mkt_lists["leaders"][k] or [None])[0] for k in keys],
              "worst": [(mkt_lists["laggards"][k] or [None])[0] for k in keys]}
    files["market.json"] = {
        **head, "id": "market", "etf": bench, "name": market["name"], "short": "Market",
        "n": market["n"], "weight": _num(sum(weights), 2), "ret": market["ret"],
        "rel": [0.0] * len(keys), "own": [None] * len(keys), "z": [None] * len(keys),
        "ahead": market["beat"], "up": market["up"], "mret": market["ret"],
        "risk": fund_block(bench), **days_weeks, "line": None, "lists": mkt_lists,
        "rows": [market_rows[t] for t in sorted(market_rows, key=lambda t: (-weights[t], t))]}

    # how unusual the move behind each leader and laggard is, for its own list and span
    listz = {kind: {k: [rows[t]["zm"][k] for t in index_lists[kind][k]] for k in keys}
             for kind in ("leaders", "laggards")}
    bits = {}
    for t in tickers:
        u = 0
        for i, k in enumerate(keys):
            z, zm = snap.at[t, "z_" + k], snap.at[t, "zm_" + k]
            u |= (1 << i) if abs(z) >= 2 else 0
            u |= (1 << (len(keys) + i)) if abs(zm) >= 2 else 0
        bits[t] = u
    found, typical = typical_counts({k: m_["z_" + k] for k in keys}, cfg)
    counts: dict[str, int] = {}
    for x in left_out:
        counts[x["why"]] = counts.get(x["why"], 0) + 1
    order = sorted(tickers, key=lambda t: (-weights[t], t))
    files["index.json"] = {
        **head, "generated_at": generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "synthetic" if synthetic else
        "Yahoo Finance daily bars; members and weights: iShares Core S&P 500 holdings",
        "stale": False, "status": {"last_attempt": generated_at, "ok": True, "message": ""},
        "universe": {"name": "S&P 500", "holdings_asof": holdings_asof,
                     "members": lines, "companies": companies, "used": len(used),
                     "coverage": _num(coverage), "left_out": left_out, "left_out_counts": counts},
        "horizons": keys, "sessions": sessions,
        "base": [dates[-1 - h] if len(dates) > h else None for h in sessions],
        "market": market, "sectors": sectors,
        "stocks": {"t": order, "n": [names[t] for t in order],
                   "s": [etfs.index(sector_of[t]) for t in order],
                   "r": [[rows[t]["ret"][k] for k in keys] for t in order],
                   "u": [bits[t] for t in order]},
        "alias": {a: t for a, t in sorted(alias.items()) if t in sector_of},
        "lists": index_lists, "listz": listz, "notes": notes,
        "chance": {"theory": _num(0.0455 * len(used), 1), "found": found, "typical": typical}}

    info = {"used": len(used), "companies": companies, "coverage": coverage,
            "left_out": left_out, "suspects": sector_suspects(m_["lr"], flr, sector_of, cfg),
            "adjusted": [(t, d.strftime("%Y-%m-%d")) for t, d in adjusted],
            "breaks": possible_breaks(frames, tickers, splits, adjusted, index, cfg),
            "signals": signal_split(base, who, m_, snap["w"], sector_of, cfg)}
    return files, state, info


# ---------------------------------------------------------------------------- diagnostics
def sector_suspects(lr: pd.DataFrame, flr: pd.DataFrame, sector_of: dict, cfg: dict) -> list:
    """Stocks whose daily returns follow another sector fund much more than their own (logged
    only; the holdings file's sector is kept)."""
    c = cfg["checks"]
    year = cfg["windows"]["year"]
    stocks, funds = lr.iloc[-year:], flr.iloc[-year:][list(cfg["sectors"])]
    corr = pd.DataFrame({e: stocks.corrwith(funds[e]) for e in funds.columns})
    out = []
    for t, row in corr.iterrows():
        own = row.get(sector_of[t])
        best = row.drop(sector_of[t]).idxmax() if row.drop(sector_of[t]).notna().any() else None
        if best and np.isfinite(own) and row[best] >= c["sector_corr_min"] \
                and row[best] - own >= c["sector_corr_gap"]:
            out.append({"t": t, "sector": sector_of[t], "corr": round(float(own), 2),
                        "closer": best, "corr_closer": round(float(row[best]), 2)})
    return out


def signal_split(base, who, m_: dict, weights, sector_of: dict, cfg: dict) -> dict:
    """Which signal wins among the stocks that reach the unusual list's size over the last 60
    sessions (top 10 of the market each day): a check that no signal type dominates."""
    names = signal_names(cfg)
    bonus = size_bonus(weights, cfg["attention"]["size_bonus"])
    score = (base + bonus).iloc[-60:]
    b = base.iloc[-60:].to_numpy()
    w = who.iloc[-60:].to_numpy()
    top = np.zeros(len(names), int)
    every = np.zeros(len(names), int)
    for i in range(len(score)):
        ok = np.flatnonzero(b[i] >= cfg["lists"]["unusual_min"])
        np.add.at(every, w[i, ok], 1)
        order = np.argsort(-score.to_numpy()[i, ok], kind="stable")
        best = ok[order][: cfg["lists"]["market_size"]]
        np.add.at(top, w[i, best], 1)

    def shares(a):
        total = max(int(a.sum()), 1)
        return {n: round(int(v) / total, 3) for n, v in zip(names, a, strict=True)}

    return {"top10": shares(top), "all_unusual": shares(every),
            "unusual_per_day": round(float(every.sum()) / max(len(score), 1), 1)}


def validate(files: dict[str, dict], cfg: dict) -> None:
    """Last check before the files replace the good ones: complete and consistent."""
    index = files.get("index.json")
    if not index:
        raise RadarError("validation: no index")
    n = len(index["horizons"])
    stocks = index["stocks"]
    if len({len(stocks[k]) for k in ("t", "n", "s", "r", "u")}) != 1:
        raise RadarError("validation: stock columns differ in length")
    ids = [s["id"] for s in index["sectors"]]
    if ids != list(cfg["sectors"]):
        raise RadarError("validation: sectors missing")
    for name in [*ids, "market"]:
        f = files.get(f"{name}.json")
        if not f or f["asof"] != index["asof"] or len(f["ret"]) != n:
            raise RadarError(f"validation: {name}.json missing or inconsistent")
        if any(v is None for v in f["ret"]):
            raise RadarError(f"validation: no fund return for {name}")
        if name != "market" and len(f["rows"]) != f["n"]:
            raise RadarError(f"validation: {name}.json has not every stock")
    known = set(stocks["t"])
    listed = set(index["lists"]["unusual"])
    for kind in ("leaders", "laggards"):
        listed.update(*index["lists"][kind].values())
    if not listed <= known or not listed <= set(index["notes"]):
        raise RadarError("validation: a listed stock is unknown or has no note")


def load_set(folder: Path, cfg: dict) -> dict | None:
    """A written radar, if every file of it parses and they fit together; else None."""
    names = ["index", *cfg["sectors"], "market"]
    files = {f"{n}.json": _read_json(folder / f"{n}.json") for n in names}
    if any(v is None for v in files.values()):
        return None
    try:
        validate(files, cfg)
    except Exception as exc:                        # wrong types, missing keys, inconsistent
        log.warning("cached radar unusable: %r", exc)
        return None
    return files


# ============================================================================ files
def _dumps(obj) -> str:
    return json.dumps(obj, separators=(",", ":"), allow_nan=False, ensure_ascii=False)


def _atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def write_set(files: dict[str, dict], target: Path) -> None:
    """Replace directory ``target`` by one holding exactly these files, all or nothing."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    texts = {name: _dumps(obj) for name, obj in files.items()}
    tmp = Path(tempfile.mkdtemp(prefix=".tmp-", dir=target.parent))
    old = target.parent / f".old-{target.name}-{os.getpid()}"
    try:
        os.chmod(tmp, 0o755)
        for name, text in texts.items():
            (tmp / name).write_text(text, encoding="utf-8")
        shutil.rmtree(old, ignore_errors=True)
        if target.exists():
            os.rename(target, old)
        try:
            os.rename(tmp, target)
        except OSError:
            if old.exists():
                os.rename(old, target)
            raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)


def _sweep(cache_dir: Path) -> None:
    """Remove leftovers of a killed run and keep them out of the cache branch."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    for p in [*cache_dir.glob(".tmp-*"), *cache_dir.glob(".old-*")]:
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    ignore = cache_dir / ".gitignore"
    if not ignore.exists():
        ignore.write_text(".tmp-*\n.old-*\n")


def _stamp(now) -> str:
    return pd.Timestamp(now).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now(now=None) -> pd.Timestamp:
    ts = pd.Timestamp(now if now is not None else datetime.now(UTC))
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _warn(message: str) -> None:
    log.warning(message)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning::sector radar: {message}")


def save_bars(path: str | Path, frames: dict) -> None:
    """Keep the bars of a build for the private site (see :data:`BARS`)."""
    parts = [f[BAR_FIELDS].assign(ticker=t) for t, f in frames.items() if f is not None and len(f)]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    pd.concat(parts).rename_axis("date").reset_index().to_parquet(tmp, index=False)
    os.replace(tmp, path)


def load_bars(path: str | Path = BARS) -> dict:
    """``{ticker: bars}`` of the last build on this machine; empty when there are none."""
    path = Path(path)
    if not path.is_file():
        return {}
    table = pd.read_parquet(path)
    return {t: g.drop(columns="ticker").set_index("date") for t, g in table.groupby("ticker")}


def build(cache_dir: str | Path = DEFAULT_CACHE, cfg: dict | None = None, source: str = "yahoo",
          if_missing: bool = False, force: bool = False, now=None, get=http_get,
          fetch=fetch_prices, bars: str | Path | None = None) -> dict:
    """Build the radar into ``cache_dir``. Returns ``{ok, built, message, ...}``; a failure
    keeps the last good files and records why in ``status.json``. ``bars``: also keep the
    downloaded bars in this file."""
    cfg = cfg or load_config()
    cache_dir, ts = Path(cache_dir), _now(now)
    current = cache_dir / "current"
    started = time.monotonic()
    try:
        _sweep(cache_dir)
        if source == "synthetic":
            build_synthetic(current, cfg)
            return {"ok": True, "built": True, "message": "synthetic radar written"}
        files = load_set(current, cfg)
        cached = files["index.json"] if files else None
        if cached is None and current.exists():
            _warn("the cached radar is damaged or incomplete; building it again")
        if cached and cached.get("synthetic"):
            cached = None
        target = completed_session(ts, cfg["download"]["close_margin_minutes"])
        if cached and not force:
            if cached["asof"] >= target.isoformat():
                return {"ok": True, "built": False,
                        "message": f"radar of {cached['asof']} is up to date"}
            if if_missing:
                return {"ok": True, "built": False,
                        "message": f"a radar exists ({cached['asof']}); --if-missing"}
        members = load_members(cfg, cache_dir, get)
        funds = [cfg["market"]["etf"], *cfg["sectors"]]
        start = (target - timedelta(days=cfg["download"]["start_days"])).isoformat()
        frames, splits = fetch([*funds, *[m["t"] for m in members["members"]]], start, cfg)
        state = _read_json(cache_dir / "state.json")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            files, state, info = build_payload(
                members["members"], frames, splits, target, cfg, state=state,
                holdings_asof=members["holdings_asof"], generated_at=_stamp(ts))
        validate(files, cfg)
        size = len(_dumps(files["index.json"]).encode())
        if size > 80_000:
            _warn(f"index.json is {size / 1000:.0f} KB (limit 80 KB)")
        write_set(files, current)
        _atomic_text(cache_dir / "state.json", _dumps(state))
        if bars is not None:
            try:                                    # the radar itself does not need them
                save_bars(bars, frames)
            except Exception as exc:
                log.warning("bars not kept: %s", type(exc).__name__)
        message = (f"radar of {target}: {info['used']} of {info['companies']} companies in "
                   f"{time.monotonic() - started:.0f}s")
        _atomic_text(cache_dir / "status.json",
                     _dumps({"last_attempt": _stamp(ts), "ok": True, "message": ""}))
        return {"ok": True, "built": True, "message": message, "info": info}
    except Exception as exc:
        message = str(exc) if isinstance(exc, RadarError) else f"{type(exc).__name__}: {exc}"
        message = message[:300]
        _warn(f"not updated, the last good one stays: {message}")
        try:
            _atomic_text(cache_dir / "status.json",
                         _dumps({"last_attempt": _stamp(ts), "ok": False, "message": message}))
        except OSError as err:
            log.warning("status file not written: %s", err)
        return {"ok": False, "built": False, "message": message}


def publish(out: str | Path, cache_dir: str | Path = DEFAULT_CACHE, cfg: dict | None = None,
            now=None) -> bool:
    """Copy the cached radar to ``<out>/radar`` with ``stale`` and ``status`` set. Without a
    cached radar ``<out>/radar`` is removed (the page then hides its panel)."""
    cfg = cfg or load_config()
    cache_dir, target = Path(cache_dir), Path(out) / "radar"
    current = cache_dir / "current"
    files = load_set(current, cfg)
    if not files:
        shutil.rmtree(target, ignore_errors=True)
        if current.exists():
            _warn("cached radar is damaged, nothing published")
        else:
            log.info("sector radar: none cached, nothing published")
        return False
    head = files["index.json"]
    due = completed_session(_now(now), cfg["download"]["stale_after_minutes"])
    head["stale"] = not head.get("synthetic") and head["asof"] < due.isoformat()
    head["status"] = _read_json(cache_dir / "status.json") or head.get("status")
    files["index.json"] = head
    write_set(files, target)
    log.info("sector radar: end of day %s published%s", head["asof"],
             " (stale)" if head["stale"] else "")
    return True


def for_site(out: str | Path, source: str, cache_dir: str | Path = DEFAULT_CACHE,
             bars: str | Path = BARS) -> None:
    """Called by the pipeline: synthetic data for the synthetic build, else the cached radar. A
    private build adds the daily bars of every stock and fund of the radar."""
    if source == "synthetic":
        build_synthetic(Path(out) / "radar", load_config())
    elif not publish(out, cache_dir):
        return
    if private_overlay.is_private():
        frames = synthetic_inputs(load_config())[1] if source == "synthetic" else load_bars(bars)
        add_prices(Path(out), frames, source)


def add_prices(out: Path, frames: dict, source: str) -> None:
    """Write the bars below ``<out>/radar/prices`` and say so in the index (``prices``; its ``n`` is
    0 when no build on this machine has kept any yet)."""
    path = out / "radar" / "index.json"
    index = json.loads(path.read_text())
    known = {*index["stocks"]["t"], index["market"]["etf"], *(s["id"] for s in index["sectors"])}
    index["prices"] = full_data.write_bars(
        out, {t: f for t, f in frames.items() if t in known},
        "synthetic" if source == "synthetic" else "Yahoo Finance daily bars")
    _atomic_text(path, _dumps(index))
    log.info("private radar: daily bars of %d stocks and funds", index["prices"]["n"])


# ============================================================================ synthetic
def synthetic_inputs(cfg: dict) -> tuple[list[dict], dict, dict, date]:
    """A small, deterministic made-up market (for builds and tests without network access)."""
    s = cfg["synthetic"]
    rng = np.random.default_rng(s["seed"])
    asof = date.fromisoformat(s["asof"])
    days, d = [], asof
    while len(days) < s["sessions"]:
        if calendar.is_session(EXCHANGE, d):
            days.append(d)
        d -= timedelta(days=1)
    index = pd.DatetimeIndex(sorted(days))
    n = len(index)

    def frame(returns: np.ndarray, start: float, shares: float) -> pd.DataFrame:
        close = start * np.exp(np.cumsum(returns))
        spread = np.abs(rng.normal(0, 0.008, n))
        volume = shares * np.exp(rng.normal(0, 0.25, n) + 8 * np.abs(returns))
        return pd.DataFrame({"open": close, "high": close * (1 + spread),
                             "low": close * (1 - spread), "close": close, "volume": volume,
                             "close_raw": close}, index=index)

    market = rng.normal(0.0004, 0.009, n)
    frames = {cfg["market"]["etf"]: frame(market, 500.0, 6e7)}
    members = []
    for i, (etf, info) in enumerate(cfg["sectors"].items()):
        sector = market + rng.normal(0.0, 0.006, n)
        frames[etf] = frame(sector, 80.0 + 5 * i, 1e7)
        for j in range(s["per_sector"]):
            own = rng.normal(0.0, 0.011 + 0.002 * (j % 3), n)
            r = (0.7 + 0.15 * (j % 5)) * sector + own
            if (i + j) % 7 == 0:                      # a few planted outliers, so lists fill
                r[-3] += 0.09 if i % 2 == 0 else -0.09
            if (i + j) % 11 == 0:
                r[-21:] += 0.008 if j % 2 == 0 else -0.008
            t = f"Z{etf[2:]}{chr(65 + j // 26) if j >= 26 else ''}{chr(65 + j % 26)}"
            f = frame(r, 40.0 + 7 * ((i * 5 + j * 3) % 23), 2e6 * (1 + j % 6))
            if (i + j) % 7 == 0:
                f.iloc[-3, f.columns.get_loc("volume")] *= 6
            frames[t] = f
            share = 100 / (len(cfg["sectors"]) * s["per_sector"])
            members.append({"t": t, "n": f"Sample {info['short']} {j + 1}", "sector": etf,
                            "w": round(share * (1.8 - 1.5 * j / s["per_sector"]) + 0.01 * i, 3)})
    return members, frames, {}, asof


def build_synthetic(target: str | Path, cfg: dict) -> dict:
    """Write a synthetic radar (``"synthetic": true``) straight into ``target``."""
    members, frames, splits, asof = synthetic_inputs(cfg)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        files, _, info = build_payload(members, frames, splits, asof, cfg, holdings_asof=str(asof),
                                       generated_at=f"{asof}T22:45:00Z", synthetic=True)
    validate(files, cfg)
    write_set(files, Path(target))
    return info


# ============================================================================ command line
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sector radar: build and publish.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="compute the radar into the market cache")
    b.add_argument("--cache", default=DEFAULT_CACHE)
    b.add_argument("--if-missing", action="store_true", help="only if there is no radar yet")
    b.add_argument("--force", action="store_true", help="rebuild even if up to date")
    b.add_argument("--source", default="yahoo", choices=["yahoo", "synthetic"])
    b.add_argument("--bars", default=BARS, help="where the downloaded bars are kept")
    b.add_argument("--strict", action="store_true", help="exit 1 if the build failed")
    p = sub.add_parser("publish", help="copy the cached radar to the site data")
    p.add_argument("--out", default="site/data")
    p.add_argument("--cache", default=DEFAULT_CACHE)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    if args.cmd == "publish":
        publish(args.out, args.cache)
        return 0
    res = build(args.cache, source=args.source, if_missing=args.if_missing, force=args.force,
                bars=args.bars)
    log.info("sector radar: %s", res["message"])
    info = res.get("info")
    if info:
        for x in info["left_out"]:
            log.info("left out %-6s %s: %s", x["t"], x["n"], x["why"])
        for t, day in info["adjusted"]:
            log.info("adjusted %-6s for the distribution of %s (config/radar.yaml)", t, day)
        if info["breaks"]:
            log.warning("%d large falls at the open without a split record in the past year; "
                        "most are result days, an unrecorded spin-off would look the same "
                        "(config/radar.yaml, adjustments)", len(info["breaks"]))
        for x in sorted(info["breaks"], key=lambda x: x["date"], reverse=True):
            log.info("possible break %-6s %s: %.0f%% at the open on %.1fx the usual value traded",
                     x["t"], x["date"], x["gap"] * 100, x["volume"])
        for x in info["suspects"]:
            log.info("sector check %-6s filed under %s (correlation %.2f), moves with %s (%.2f)",
                     x["t"], x["sector"], x["corr"], x["closer"], x["corr_closer"])
        log.info("winning signals, last 60 sessions: %s", info["signals"])
    return 1 if args.strict and not res["ok"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
