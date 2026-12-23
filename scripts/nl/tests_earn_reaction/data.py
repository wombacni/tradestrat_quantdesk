"""Data of earn_reaction: the fetch functions that ``bench.guard`` calls, the series rules of the
pre-registration ("Company series", "Delisting") and the data check. Nothing here computes a
result of the rule, and no series from here may be written into the repository (Yahoo data, the
delisted set and the SEC builds: no redistribution; the record is statistics only).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every table is cut at ``end`` before anything
is chained, so a fetch returns nothing after the day it was asked for.

* :func:`fetch` - development: history from 2010-06-01. :func:`fetch_locked` - the same panel
  with history from 2016-06-01 (for the reader). :func:`fetch_probe` - every fifth ticker, for
  the look-ahead probe.
* :func:`fetch_osap` - the replication set: the daily decile portfolios of the published
  announcement return as levels, the rows shown beside it as extras.

Sources (main checkout, ``$QUANTDESK_STORE``): ``daily/<ticker>.parquet`` (Yahoo, adjusted
``close`` = total return, ``close_raw``, split-adjusted ``volume``), ``ext/us_stocks_delisted``
(raw bars by the symbol of the day, its splits and dividends; the hold on it was lifted for local
research on 22 Dec 2026, see data/INDEX.md; read directly, two columns, to stay inside 4 GB) and
the ZipLime builds of SEC filings under ``ext/sec_fundamentals/raw``.
"""

from __future__ import annotations

import os
import zlib
from functools import cache, lru_cache
from pathlib import Path

import loaders_factors
import loaders_stocks
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

CONFIG = rule.CONFIG
PREFIX = rule.PREFIX
FUNDS = (rule.INDEX, rule.SHOWN)
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
#: counts of the last build (coverage only; read by the data check)
NOTES: dict = {}


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def sec_dir(name: str) -> Path:
    return store_dir() / "ext" / "sec_fundamentals" / "raw" / name / "data"


def tbill_rates(end) -> pd.Series:
    """DTB3 (percent a year, by observation date) of the store, completed after its end from
    ``ext/fx_rates``, up to ``end``."""
    stored = quant_store.read_rates(store_dir())
    if stored.empty:
        raise RuntimeError("the store holds no T-bill rate")
    newer = xa.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    rates = pd.concat([stored, newer[newer.index > stored.index[-1]]])
    return rates.loc[:pd.Timestamp(end)]


def factors(end) -> pd.DataFrame:
    """The six pre-registered factors, decimal daily returns, days with all six."""
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    return table.loc[:pd.Timestamp(end)].dropna()


# ----------------------------------------------------------------------------- SEC tables
@lru_cache(maxsize=1)
def _calendar_all() -> pd.DataFrame:
    table = pd.read_parquet(
        sec_dir("ZipLime__earnings-calendar") / "earnings" / "part-00000.parquet",
        columns=["cik", "accession_number", "form", "ticker", "session",
                 "first_tradeable_session"])
    return pd.DataFrame({
        "available": pd.to_datetime(table["first_tradeable_session"]).astype("datetime64[ns]"),
        "cik": table["cik"].astype(object), "ticker": table["ticker"].astype(object),
        "session": table["session"].astype(object), "form": table["form"].astype(object),
        "accession": table["accession_number"].astype(object)})


@lru_cache(maxsize=1)
def _filings_all() -> pd.DataFrame:
    """8-K rows of the items the rule needs: results (2.02) and completed deals (2.01, 5.01),
    with the New York day of acceptance."""
    items = [CONFIG["events"]["item"], *CONFIG["delisting"]["deal_items"]]
    parts = [pd.read_parquet(path, columns=["accession_no", "cik", "item_code", "accepted_at"],
                             filters=[("item_code", "in", items)])
             for path in sorted((sec_dir("ZipLime__sec-8k-events") / "items").glob("*.parquet"))]
    table = pd.concat(parts, ignore_index=True)
    day = table["accepted_at"].dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    return pd.DataFrame({"date": day.astype("datetime64[ns]"), "cik": table["cik"].astype(object),
                         "item": table["item_code"].astype(object),
                         "accession": table["accession_no"].astype(object)})


@lru_cache(maxsize=1)
def company_tickers() -> dict:
    """``{cik: every ticker the security master ever saw for it}`` (names only, no dates: a name
    is used only to find a price row within five sessions of a stop)."""
    table = pd.read_parquet(sec_dir("ZipLime__security-master") / "identifiers"
                            / "part-00000.parquet", columns=["cik", "kind", "value"])
    table = table[table["kind"] == "ticker"]
    return {cik: set(group) for cik, group in table.groupby("cik")["value"]}


def releases(first, end) -> tuple[pd.DataFrame, dict]:
    """The calendar rows with day 0 from ``first`` to ``end`` whose accession is an item 2.02
    row of the 8-K file, and the counts."""
    table = _calendar_all()
    table = table[(table["available"] >= pd.Timestamp(first))
                  & (table["available"] <= pd.Timestamp(end))]
    filed = _filings_all()
    results = filed[(filed["item"] == CONFIG["events"]["item"])
                    & (filed["date"] <= pd.Timestamp(end))]
    known = table["accession"].isin(set(results["accession"]))
    out = table[known.to_numpy()].sort_values(["available", "cik", "accession"], kind="stable")
    return out.reset_index(drop=True), {"calendar_rows": len(table),
                                        "not_an_item_2_02_row": int((~known).sum())}


def deals(end) -> pd.DataFrame:
    filed = _filings_all()
    return filed[filed["item"].isin(CONFIG["delisting"]["deal_items"])
                 & (filed["date"] <= pd.Timestamp(end))]


# -------------------------------------------------------------------------------- prices
def read_store(ticker: str, end) -> pd.DataFrame | None:
    path = store_dir() / "daily" / f"{ticker}.parquet"
    if not path.exists():
        return None
    return pd.read_parquet(path, columns=["close", "volume", "close_raw"]).loc[:pd.Timestamp(end)]


def store_block(tickers, sessions: pd.DatetimeIndex, end) -> dict:
    """Adjusted close, raw close, volume and dollar volume (adjusted close x volume) of the store
    files named like ``tickers``, on ``sessions``."""
    found, cols = [], []
    for ticker in tickers:
        frame = read_store(ticker, end)
        if frame is None or frame.empty:
            continue
        rows = sessions.get_indexer(frame.index)
        frame = frame[rows >= 0]
        values = frame.to_numpy(float)
        good = np.isfinite(values[:, 0]) & (values[:, 0] > 0) & np.isfinite(values[:, 2]) \
            & (values[:, 2] > 0)
        if not good.any():
            continue
        block = np.full((len(sessions), 3), np.nan)
        block[rows[rows >= 0][good]] = values[good]
        found.append(ticker)
        cols.append(block)
    if not found:
        empty = np.empty((len(sessions), 0))
        return {"names": [], "level": empty, "raw": empty, "volume": empty, "dollar": empty}
    cube = np.stack(cols, axis=1)
    return {"names": found, "level": cube[:, :, 0], "raw": cube[:, :, 2],
            "volume": cube[:, :, 1], "dollar": cube[:, :, 0] * cube[:, :, 1]}


def read_set(symbols, first, end) -> pd.DataFrame:
    """Rows of the delisted set (date, symbol, close, volume) with a positive close."""
    path = store_dir() / "ext" / "us_stocks_delisted" / "clean" / "prices.parquet"
    table = pd.read_parquet(path, columns=["date", "symbol", "close", "volume"],
                            filters=[("symbol", "in", sorted(set(symbols))),
                                     ("date", ">=", pd.Timestamp(first)),
                                     ("date", "<=", pd.Timestamp(end))])
    table = table[table["close"].notna() & (table["close"] > 0)]
    table["symbol"] = table["symbol"].astype(str)
    table["date"] = table["date"].astype("datetime64[ns]")
    return table.sort_values(["symbol", "date"], kind="stable").reset_index(drop=True)


def set_actions(end) -> tuple[dict, dict]:
    """Splits (new shares per old) and dividends (cash per share) of the set by symbol."""
    ok = {"acknowledge_unapproved": True}   # the hold was lifted for local research (INDEX.md)
    out = []
    for table, value in ((loaders_stocks.load_splits(**ok), "ratio"),
                         (loaders_stocks.load_dividends(**ok), "amount")):
        table = table[table["ex_date"] <= pd.Timestamp(end)]
        out.append({symbol: group.set_index("ex_date")[value].sort_index()
                    for symbol, group in table.groupby("symbol")})
    return out[0], out[1]


def set_series(dates: pd.DatetimeIndex, close: np.ndarray, volume: np.ndarray,
               splits: pd.Series | None, dividends: pd.Series | None) -> pd.DataFrame:
    """One symbol of the set on its own rows: ``level`` (total return, 100 on the first row),
    ``raw``, ``volume`` (on the share basis of the last row) and ``dollar`` (raw close x raw
    volume). Return of a row: ratio x (close + dividend) / previous close - 1, where an ex-date
    without a row counts on the next row; a rise above 80% without a split row counts as 0%."""
    n = len(dates)
    ratio, cash, split_row = np.ones(n), np.zeros(n), np.zeros(n, dtype=bool)
    for table, how in ((splits, "split"), (dividends, "cash")):
        if table is None or not len(table):
            continue
        at = dates.searchsorted(pd.DatetimeIndex(table.index), side="left")
        for k, value in zip(at, table.to_numpy(float), strict=True):
            if 0 < k < n and np.isfinite(value) and value > 0:
                if how == "split":
                    ratio[k] *= value
                    split_row[k] = True
                else:
                    cash[k] += value
    ret = np.zeros(n)
    ret[1:] = ratio[1:] * (close[1:] + cash[1:]) / close[:-1] - 1.0
    ret[(ret > CONFIG["series"]["missed_split_rise"]) & ~split_row] = 0.0
    later = np.concatenate([np.cumprod(ratio[::-1])[::-1][1:], [1.0]])
    return pd.DataFrame({"level": 100.0 * np.cumprod(1.0 + ret), "raw": close,
                         "volume": volume * later, "dollar": close * volume}, index=dates)


def differing_closes(rows: pd.DataFrame, sessions: pd.DatetimeIndex, names: list[str],
                     raw: np.ndarray) -> tuple[pd.DataFrame, dict]:
    """Days on which the set's close and the store's raw close of the same symbol differ by more
    than the tolerance, and how many symbol-days were compared."""
    day = sessions.get_indexer(pd.DatetimeIndex(rows["date"]))
    col = pd.Index(names).get_indexer(rows["symbol"])
    both = (day >= 0) & (col >= 0)
    theirs = np.full(len(rows), np.nan)
    theirs[both] = raw[day[both], col[both]]
    compared = both & np.isfinite(theirs)
    with np.errstate(invalid="ignore"):
        apart = compared & (np.abs(rows["close"].to_numpy(float) / theirs - 1.0)
                            > CONFIG["series"]["identity_tolerance"])
    table = rows.loc[apart, ["date", "symbol"]].reset_index(drop=True)
    return table, {"symbol_days_compared": int(compared.sum()),
                   "symbol_days_differing": int(apart.sum()),
                   "symbols_differing": int(table["symbol"].nunique())}


def _last_row(values: np.ndarray) -> np.ndarray:
    """Position of the last finite value of each column (-1: none)."""
    has = np.isfinite(values)
    return np.where(has.any(axis=0), len(values) - 1 - np.argmax(has[::-1], axis=0), -1)


def continue_stopped(level: np.ndarray, raw: np.ndarray, names: list[str],
                     company: dict, tickers_of: dict, lookup) -> list[dict]:
    """Rule (3): a series that stops continues on another ticker of the same company that has a
    row within five sessions, bridged at the raw closes. ``level`` is changed in place.

    ``company``: series -> CIK at its stop; ``tickers_of``: CIK -> tickers; ``lookup(ticker)``
    -> ``[(source, raw, level)]`` on the panel's sessions (store first, then set). Returns the
    continuations made.
    """
    cfg = CONFIG["series"]
    n = len(level)
    alive_from = n - 1 - 5      # the engine's END_GAP_DAYS: a later last row is a gap, not a stop
    made = []
    for j in np.flatnonzero((_last_row(level) >= 0) & (_last_row(level) < alive_from)):
        name = names[j]
        cik = company.get(name)
        if cik is None:
            continue
        own = name[len(PREFIX):] if name.startswith(PREFIX) else name
        used, last = {own}, int(_last_row(level[:, [j]])[0])
        tail_raw = raw[last, j]
        for _ in range(cfg["continuation_chain"]):
            best = None
            for ticker in sorted(tickers_of.get(cik, set()) - used):
                for source, their_raw, their_level in lookup(ticker):
                    window = their_raw[last + 1:last + 1 + cfg["continuation_sessions"]]
                    rows = np.flatnonzero(np.isfinite(window))
                    if not len(rows):
                        continue
                    key = (int(rows[0]), source != "store", ticker)
                    if best is None or key < best[0]:
                        best = (key, ticker, source, their_raw, their_level)
            if best is None or not np.isfinite(tail_raw):
                break
            _, ticker, source, their_raw, their_level = best
            first = last + 1 + best[0][0]
            scale = level[last, j] * their_raw[first] / tail_raw / their_level[first]
            level[first:, j] = their_level[first:] * scale
            made.append({"symbol": name, "position": first, "to": ticker, "source": source})
            used.add(ticker)
            last = int(_last_row(their_level[:, None])[0])
            tail_raw = their_raw[last]
            if last >= alive_from:
                break
    return made


def delisting_table(level: np.ndarray, names: list[str], sessions: pd.DatetimeIndex,
                    company: dict, deal_days: dict) -> pd.DataFrame:
    """One row per series whose last price lies more than five sessions before the end: the
    return of the rule (0% after a completed deal, otherwise -55%) and the reason."""
    cfg = CONFIG["delisting"]
    last = _last_row(level)
    rows = []
    for j in np.flatnonzero((last >= 0) & (last < len(level) - 1 - 5)):
        day = sessions[last[j]]
        filed = deal_days.get(company.get(names[j]), ())
        deal = any(abs((d - day).days) <= cfg["deal_days"] for d in filed)
        rows.append({"date": day, "symbol": names[j],
                     "ret": cfg["deal_return"] if deal else cfg["other_return"],
                     "reason": "deal" if deal else "other"})
    return pd.DataFrame(rows, columns=["date", "symbol", "ret", "reason"]).astype(
        {"date": "datetime64[ns]"})


def in_probe(ticker: str) -> bool:
    return zlib.crc32(ticker.encode()) % int(CONFIG["probe_share"]) == 0


def build(first, end, probe: bool = False) -> dict:
    """The panel from ``first`` to ``end``."""
    first, end = pd.Timestamp(first), pd.Timestamp(end)
    index = read_store(rule.INDEX, end)
    if index is None:
        raise RuntimeError(f"the store has no series for {rule.INDEX}")
    sessions = pd.DatetimeIndex(index.index[index.index >= first])
    funds = store_block(FUNDS, sessions, end)
    if funds["names"] != list(FUNDS):
        raise RuntimeError(f"the store has no series for {FUNDS}")

    table, counts = releases(first, end)
    if probe:
        table = table[[isinstance(t, str) and in_probe(t) for t in table["ticker"]]]
        table = table.reset_index(drop=True)
    tickers = sorted({t for t in table["ticker"] if isinstance(t, str) and t not in FUNDS})
    store = store_block(tickers, sessions, end)
    spot = {name: j for j, name in enumerate(store["names"])}

    rows = read_set(tickers, first, end)
    mismatch, compared = differing_closes(rows, sessions, store["names"], store["raw"])
    splits, dividends = set_actions(end)
    by_symbol = {symbol: group for symbol, group in rows.groupby("symbol", sort=False)}
    del rows

    @cache
    def from_set(symbol: str):
        """(raw, level, volume, dollar) of a set symbol on the sessions, or None."""
        group = by_symbol.get(symbol)
        if group is None:
            return None
        at = sessions.get_indexer(pd.DatetimeIndex(group["date"]))
        group = group[at >= 0]
        if not len(group):
            return None
        got = set_series(pd.DatetimeIndex(group["date"]), group["close"].to_numpy(float),
                         group["volume"].to_numpy(float), splits.get(symbol),
                         dividends.get(symbol))
        out = np.full((len(sessions), 4), np.nan)
        out[at[at >= 0]] = got[["raw", "level", "volume", "dollar"]].to_numpy()
        return out

    # a set column for every ticker with an event of the rule that the store has no row for
    events = rule.event_rows(table, sessions)
    pos = sessions.get_indexer(pd.DatetimeIndex(events["available"]))
    col = np.array([spot.get(t, -1) for t in events["ticker"]])
    has = (col >= 0) & np.isfinite(store["raw"][pos, np.maximum(col, 0)])
    wanted = sorted({t for t in events["ticker"][~has] if t in by_symbol})
    set_names, blocks = [], []
    for symbol in wanted:
        block = from_set(symbol)
        if block is not None:
            set_names.append(PREFIX + symbol)
            blocks.append(block)
    cube = np.stack(blocks, axis=1) if blocks else np.empty((len(sessions), 0, 4))
    names = store["names"] + set_names
    level = np.concatenate([store["level"], cube[:, :, 1]], axis=1)
    raw = np.concatenate([store["raw"], cube[:, :, 0]], axis=1)
    volume = np.concatenate([store["volume"], cube[:, :, 2]], axis=1)
    dollar = np.concatenate([store["dollar"], cube[:, :, 3]], axis=1)

    # the company of each series at its stop: the latest release that carried its ticker
    last_day = sessions[np.maximum(_last_row(level), 0)]
    latest = table.dropna(subset=["ticker", "cik"]).groupby("ticker")
    carried = {ticker: (group["available"].to_numpy(), group["cik"].to_numpy())
               for ticker, group in latest}
    company = {}
    for j, name in enumerate(names):
        days, ciks = carried.get(name[len(PREFIX):] if name.startswith(PREFIX) else name,
                                 (np.array([], dtype="datetime64[ns]"), np.array([])))
        k = int(np.searchsorted(days, np.datetime64(last_day[j]), side="right")) - 1
        if k >= 0:
            company[name] = ciks[k]
    tickers_of = {cik: set(names_) for cik, names_ in company_tickers().items()}
    for cik, group in table.dropna(subset=["ticker", "cik"]).groupby("cik")["ticker"]:
        tickers_of.setdefault(cik, set()).update(group)

    def lookup(ticker: str) -> list:
        out = []
        if ticker in spot:
            j = spot[ticker]
            out.append(("store", store["raw"][:, j], store["level"][:, j]))
        block = from_set(ticker)
        if block is not None:
            out.append(("set", block[:, 0], block[:, 1]))
        return out

    native_last = _last_row(level)
    made = continue_stopped(level, raw, names, company, tickers_of, lookup)
    filed = deals(end)
    deal_days = {cik: list(group) for cik, group in filed.groupby("cik")["date"]}
    gone = delisting_table(level, names, sessions, company, deal_days)

    def frame(values: np.ndarray, columns: list[str]) -> pd.DataFrame:
        out = pd.DataFrame(values, index=sessions, columns=columns)
        out.index.name = "date"
        return out

    prices = frame(np.concatenate([funds["level"], level], axis=1), [*funds["names"], *names])
    stitches = pd.DataFrame([{"date": sessions[m["position"]], "symbol": m["symbol"],
                              "to": m["to"], "source": m["source"]} for m in made],
                            columns=["date", "symbol", "to", "source"]).astype(
                                {"date": "datetime64[ns]"})
    rf = tbill_daily(tbill_rates(end), sessions).rename("rf")
    NOTES.clear()
    NOTES.update({
        **counts, **compared, "first": str(sessions[0].date()), "last": str(sessions[-1].date()),
        "sessions": len(sessions), "store_series": len(store["names"]),
        "set_series": len(set_names), "tickers_in_calendar": len(tickers),
        "series_stopped": int(((native_last >= 0) & (native_last < len(sessions) - 6)).sum()),
        "series_continued": len({m["symbol"] for m in made}),
        "series_delisted": len(gone),
        "delisted_after_a_deal": int((gone["reason"] == "deal").sum()),
    })
    return {"prices": prices, "rf": rf,
            "extra": {"raw": frame(raw, names), "volume": frame(volume, names),
                      "dollar": frame(dollar, names), "events": table, "mismatch": mismatch,
                      "delisting": gone, "stitches": stitches, "factors": factors(end)}}


def _slice(data: dict, start) -> dict:
    if start is None:
        return data
    day = pd.Timestamp(start)
    extra = {}
    for key, value in data["extra"].items():
        if isinstance(value.index, pd.DatetimeIndex):
            extra[key] = value.loc[day:]
        else:
            column = "available" if "available" in value.columns else "date"
            extra[key] = value[value[column] >= day]
    return {"prices": data["prices"].loc[day:], "rf": data["rf"].loc[day:], "extra": extra}


def fetch(start, end) -> dict:
    return _slice(build(CONFIG["history"]["dev"], end), start)


def fetch_locked(start, end) -> dict:
    return _slice(build(CONFIG["history"]["locked"], end), start)


def fetch_probe(start, end) -> dict:
    return _slice(build(CONFIG["history"]["dev"], end, probe=True), start)


# -------------------------------------------------------------------------- OSAP replication
def osap_column(cell: str, port: str) -> str:
    return f"{cell}_{port}"


def fetch_osap(start, end) -> dict:
    """Levels chained from the daily decile returns of the published announcement return (one
    column per weighting and decile); extras: the earnings surprise the same way (daily returns)
    and the monthly tables shown beside it."""
    cfg, end = CONFIG["osap"], pd.Timestamp(end)
    daily, beside = {}, {}
    for cell, variant in cfg["cells"].items():
        for signal, into in ((cfg["signal"], daily), (cfg["beside"], beside)):
            table = loaders_factors.load_osap_ports(signal, variant=variant, daily=True).loc[:end]
            for port in [f"{k:02d}" for k in range(1, 11)]:
                into[osap_column(cell, port)] = table[port]
    returns = pd.DataFrame(daily).sort_index()
    known = returns.notna()
    inside = known.cummax() & known[::-1].cummax()[::-1]       # a hole inside a series: level
    first = returns.index[0] - pd.offsets.BDay(1)              # carried, the day marked unknown
    prices = series.levels(returns.where(~(inside & ~known), 0.0).reindex(
        returns.index.insert(0, first)))
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    rf.iloc[0] = 0.0                       # the added first row: nothing is held before it
    extra = {"beside_daily": pd.DataFrame(beside).sort_index(),
             "known": known.astype(float)}
    for signal in (cfg["signal"], cfg["beside"]):
        for variant in (*cfg["check_against"].values(), *cfg["monthly_rows"]):
            table = loaders_factors.load_osap_ports(signal, variant=variant).loc[:end]
            extra[f"monthly_{signal}_{variant}"] = table
    return _slice({"prices": prices, "rf": rf, "extra": extra}, start)


# ------------------------------------------------------------------------------ data check
def check(panel) -> dict:
    """Coverage and the checks of protocol section 7 that this panel allows. Counts only."""
    prices, extra = panel.prices, panel.extra
    index = prices.index
    stock = [c for c in prices.columns if c not in FUNDS]
    level = prices[stock].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        move = level[1:] / level[:-1] - 1.0
    in_set = np.array([c.startswith(PREFIX) for c in stock])
    feat = rule.features(panel)
    feat["year"] = pd.DatetimeIndex(feat["available"]).year
    feat["series"] = np.where(feat["reason"] == "", np.where(
        [isinstance(c, str) and c.startswith(PREFIX) for c in feat["col"]], "set", "store"),
        feat["reason"])
    feat["eligible"] = rule.eligible(feat)
    by_year = feat.groupby("year").agg(events=("pos", "size"), eligible=("eligible", "sum"))
    for key in ("store", "set", "identity", "no price"):
        by_year[key.replace(" ", "_")] = (feat["series"] == key).groupby(feat["year"]).sum()
    table = extra["events"]
    session = table["session"].value_counts().to_dict()
    equal = np.isfinite(move) & (move == 0)
    runs = np.zeros(level.shape[1], dtype=int)
    streak = np.zeros(level.shape[1], dtype=int)
    for row in equal:
        streak = np.where(row, streak + 1, 0)
        runs = np.maximum(runs, streak)
    return {
        "window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
        "session_dates_unique_and_sorted": bool(index.is_unique and index.is_monotonic_increasing),
        "index_fund_days_missing": int(prices[list(FUNDS)].isna().to_numpy().sum()),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
        "series": {"store": int((~in_set).sum()), "set": int(in_set.sum())},
        "calendar": {"rows": len(table), "by_session": session,
                     "duplicate_accessions": int(table["accession"].duplicated().sum()),
                     "without_ticker": int(table["ticker"].isna().sum())},
        "events_by_year": {int(y): {k: int(v) for k, v in row.items()}
                           for y, row in by_year.iterrows()},
        "day_moves": {"above_100_percent": {"store": int((move[:, ~in_set] > 1.0).sum()),
                                            "set": int((move[:, in_set] > 1.0).sum())},
                      "below_minus_50_percent": {"store": int((move[:, ~in_set] < -0.5).sum()),
                                                 "set": int((move[:, in_set] < -0.5).sum())}},
        "series_with_5_equal_closes_in_a_row": int((runs >= 5).sum()),
        "stitches": len(extra["stitches"]),
        "delisting": extra["delisting"]["reason"].value_counts().to_dict(),
        "build": dict(NOTES),
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    if not checked["session_dates_unique_and_sorted"]:
        out.append("session dates are not unique and sorted")
    if checked["index_fund_days_missing"]:
        out.append(f"{checked['index_fund_days_missing']} missing days in SPY or IWM")
    if checked["calendar"]["duplicate_accessions"]:
        out.append("duplicate accessions in the calendar")
    if not checked["rf_mean_a_year"] >= 0:
        out.append("the T-bill rate is negative on average")
    years = checked["events_by_year"]
    later = [row["eligible"] for year, row in sorted(years.items())][1:]   # the first is warm-up
    if not later or min(later) == 0:
        out.append("a year without an eligible event")
    return out
