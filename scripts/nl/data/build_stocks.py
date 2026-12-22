"""US stock history with delisted names (``ext/us_stocks_delisted``).

Source: the public DoltHub database ``post-no-preference/stocks`` (CC BY-SA 4.0 as stated in the
database; upstream source not stated, provenance not verified). Downloads use DoltHub's CSV
export and SQL API, which need no account.

    python scripts/nl/data/build_stocks.py download   # raw CSV files (about 1.6 GB)
    python scripts/nl/data/build_stocks.py clean      # raw -> clean parquet tables
    python scripts/nl/data/build_stocks.py measure    # data checks, no strategy results
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq
import requests

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[3]))

import loaders_store_audit as audit  # noqa: E402
from common import (  # noqa: E402
    GENERIC_UA,
    dataset_dir,
    ext_root,
    fetch,
    read_clean,
    save_clean,
)
from loaders_stocks import load_prices, total_returns  # noqa: E402

from quantdesk import store  # noqa: E402

DS = "us_stocks_delisted"
OWNER = "https://www.dolthub.com"
SQL = OWNER + "/api/v1alpha1/post-no-preference/{repo}/master"
CSV = OWNER + "/csv/post-no-preference/{repo}/master/{table}"
TABLES = (("stocks", "split"), ("stocks", "dividend"), ("stocks", "ohlcv"),
          ("stocks", "symbol_members"))
DELISTED = "https://huggingface.co/datasets/Quotelinks/delisted-companies/resolve/main/"
# The sibling database post-no-preference/earnings is REJECTED: its rank_score table holds Zacks
# Rank labels and Value, Growth, Momentum and VGM grades, so the publisher redistributes a
# vendor's data. raw/dolthub/earnings_earnings_calendar.csv was fetched before that was seen;
# it stays on disk and no code reads it.


def log_provenance(record: dict) -> None:
    path = dataset_dir(DS) / "provenance.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def sql_rows(repo: str, query: str, tries: int = 4) -> list[dict]:
    """One query on the public SQL API, retried on server timeouts (seen as 400 and 5xx).

    A partial answer is an error: the API returns the rows read so far with an error status.
    A 401, 403 or 404 is a refusal and is raised at once.
    """
    for attempt in range(tries):
        r = requests.get(SQL.format(repo=repo), params={"q": query},
                         headers={"User-Agent": GENERIC_UA}, timeout=180)
        if r.status_code in (401, 403, 404):
            r.raise_for_status()
        if r.ok and r.json().get("query_execution_status") == "Success":
            time.sleep(1.0)
            return r.json()["rows"]
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"query failed {tries} times: {query[:120]}")


def raw_csv(repo: str, table: str) -> Path:
    return dataset_dir(DS) / "raw" / "dolthub" / f"{repo}_{table}.csv"


def download_table(repo: str, table: str) -> Path:
    """Stream one table export to disk. An existing file is kept (table-level resume).

    The export does not support byte ranges, so an interrupted table starts again.
    """
    out = raw_csv(repo, table)
    if out.exists() and out.stat().st_size:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    head = sql_rows(repo, "select hashof('master') as h")[0]["h"]
    url = CSV.format(repo=repo, table=table)
    tmp = out.with_name(out.name + ".part")
    digest, size = hashlib.sha256(), 0
    with requests.get(url, headers={"User-Agent": GENERIC_UA}, stream=True, timeout=300) as r:
        r.raise_for_status()
        if "csv" not in r.headers.get("content-type", ""):
            raise RuntimeError(f"not a CSV answer: {r.headers.get('content-type')}")
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
                digest.update(chunk)
                size += len(chunk)
                if size > 9e9:
                    raise RuntimeError("table above the 9 GB limit")
    os.replace(tmp, out)
    log_provenance({"url": url, "file": f"raw/dolthub/{out.name}", "bytes": size,
                    "sha256": digest.hexdigest(), "dolt_commit": head,
                    "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "last_modified": None})
    time.sleep(1.0)
    return out


def member_symbols() -> list[str]:
    """Every label and current ticker of the two membership files, in the database's spelling."""
    root = ext_root().parent
    names: set[str] = set()
    for index in ("sp500", "ndx100"):
        m = audit._membership(index, root)
        names |= {t.replace("-", ".") for t in set(m["orig"]) | set(m["ticker"])}
    return sorted(names)


def download_symbols(chunk: int = 300) -> Path:
    """Names of the member symbols from the symbol table, on the SQL API.

    Only these: the CSV export of the whole table times out (HTTP 504) and keyset pages take
    minutes each. A name is the one the symbol carried when last seen, i.e. its latest holder.
    """
    out = raw_csv("stocks", "symbol_members")
    if out.exists() and out.stat().st_size:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    head = sql_rows("stocks", "select hashof('master') as h")[0]["h"]
    cols = ["act_symbol", "security_name", "listing_exchange", "is_etf", "last_seen"]
    wanted = member_symbols()
    rows: list[dict] = []
    for i in range(0, len(wanted), chunk):
        quoted = ",".join("'" + n.replace("'", "''") + "'" for n in wanted[i:i + chunk])
        rows += sql_rows("stocks", f"select {', '.join(cols)} from symbol "
                         f"where act_symbol in ({quoted})", tries=8)
    tmp = out.with_name(out.name + ".part")
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, out)
    log_provenance({"url": SQL.format(repo="stocks") + " (select from symbol, member symbols)",
                    "file": f"raw/dolthub/{out.name}", "bytes": out.stat().st_size,
                    "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "dolt_commit": head,
                    "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "last_modified": None})
    return out


def download() -> None:
    for name in ("README.md", "delisted_companies.csv"):  # CC BY 4.0, closing dates 2021-2026
        fetch(DELISTED + name, DS, name, subdir="raw/delisted_companies")
    for repo, table in TABLES:
        t = time.time()
        path = download_symbols() if table == "symbol_members" else download_table(repo, table)
        print(f"{repo}.{table}: {path.stat().st_size / 1e6:.1f} MB "
              f"({time.time() - t:.0f}s)", flush=True)


def price_order(codes: np.ndarray, days: np.ndarray, close: np.ndarray
                ) -> tuple[np.ndarray, dict]:
    """Row order (symbol, date) of the clean price table and what was dropped.

    ``codes`` are symbol ranks, ``days`` integer dates. Rows without a positive close and repeated
    (symbol, date) keys (the later row is dropped) are left out.
    """
    order = np.lexsort((days, codes))
    bad = ~(close[order] > 0)  # NaN, zero and negative closes
    dup = np.zeros(len(order), dtype=bool)
    dup[1:] = (codes[order][1:] == codes[order][:-1]) & (days[order][1:] == days[order][:-1])
    counts = {"raw_rows": int(len(order)), "duplicate_keys": int(dup.sum()),
              "close_not_positive": int(bad.sum())}
    return order[~(bad | dup)], counts


def read_price_arrays(src: Path) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Raw OHLCV CSV -> one array per column, read in blocks to stay below 4 GB of memory.

    Returns the columns (``code`` is the alphabetical rank of the symbol, ``day`` days since
    1970-01-01) and the symbol names in rank order.
    """
    types = {"date": pa.date32(), "act_symbol": pa.string(), "volume": pa.int64()}
    types |= {c: pa.float64() for c in ("open", "high", "low", "close")}
    seen: dict[str, int] = {}
    parts: dict[str, list] = {c: [] for c in ("code", "day", "open", "high", "low", "close",
                                              "volume")}
    reader = pacsv.open_csv(src, read_options=pacsv.ReadOptions(block_size=32 << 20),
                            convert_options=pacsv.ConvertOptions(column_types=types))
    for batch in reader:
        enc = pc.dictionary_encode(batch.column("act_symbol"))
        local = np.array([seen.setdefault(n, len(seen)) for n in enc.dictionary.to_pylist()],
                         dtype=np.int32)
        parts["code"].append(local[enc.indices.to_numpy(zero_copy_only=False)])
        parts["day"].append(batch.column("date").cast(pa.int32())
                            .to_numpy(zero_copy_only=False).copy())
        for c in ("open", "high", "low", "close", "volume"):
            parts[c].append(batch.column(c).to_numpy(zero_copy_only=False).copy())
    cols = {c: np.concatenate(parts.pop(c)) for c in list(parts)}
    names = np.array(list(seen), dtype=str)
    rank = np.empty(len(names), dtype=np.int32)
    rank[np.argsort(names)] = np.arange(len(names), dtype=np.int32)
    cols["code"] = rank[cols["code"]]
    return cols, np.sort(names)


def stale_rows(cols: dict[str, np.ndarray], share: float = 0.25, at_least: int = 50
               ) -> tuple[np.ndarray, list[str]]:
    """Rows that carry the previous day's close on days where much of the market does.

    ``cols`` sorted by symbol and date. A day is bad when more than ``share`` of the liquid
    symbols (previous close above 5 USD and volume above 100,000; at least ``at_least`` of them)
    repeat their close exactly; on a normal day 2% do. On bad days every repeated close is flagged.
    """
    code, day, close = cols["code"], cols["day"], cols["close"]
    same = np.r_[False, code[1:] == code[:-1]]
    repeat = same & np.r_[False, close[1:] == close[:-1]]
    liquid = same & np.r_[False, (close[:-1] > 5) & (cols["volume"][:-1] > 100_000)]
    days, inverse = np.unique(day[liquid], return_inverse=True)
    n = np.bincount(inverse, minlength=len(days))
    hit = np.bincount(inverse, weights=repeat[liquid], minlength=len(days))
    bad = days[(n >= at_least) & (hit > share * n)]
    return repeat & np.isin(day, bad), [str(np.datetime64(int(d), "D")) for d in bad]


def write_prices(cols: dict[str, np.ndarray], names: np.ndarray, out: Path,
                 not_sessions: np.ndarray | None = None, group: int = 500_000) -> dict:
    """Sort by symbol and date, drop bad rows, null false values, write parquet.

    Dropped: repeated keys, rows without a positive close, rows dated on ``not_sessions`` (days
    since 1970-01-01). Nulled: non-positive open/high/low, and closes copied from the day before
    (see ``stale_rows``; open, high, low and volume too where they were copied as well).
    """
    order, counts = price_order(cols["code"], cols["day"], cols["close"])
    if not_sessions is not None:
        off = np.isin(cols["day"][order], not_sessions)
        counts["rows_on_days_without_a_session"] = int(off.sum())
        order = order[~off]
    for c in list(cols):
        cols[c] = cols[c][order]
    del order
    stale, dates = stale_rows(cols)
    counts["stale_close_dates"] = dates
    counts["closes_nulled_as_copied"] = int(stale.sum())
    copied = stale.copy()
    for c in ("open", "high", "low"):
        copied[1:] &= cols[c][1:] == cols[c][:-1]
    for c in ("open", "high", "low"):
        cols[c] = np.where(copied, np.nan, cols[c])
    cols["volume"] = np.where(copied, np.nan, cols["volume"])
    cols["close"] = np.where(stale, np.nan, cols["close"])
    del stale, copied
    dictionary = pa.array(names)
    for c in ("open", "high", "low", "close"):
        counts[f"{c}_null"] = int((~(cols[c] > 0)).sum())
    writer = None
    tmp = out.with_name(out.name + ".tmp")
    for i in range(0, max(len(cols["day"]), 1), group):
        part = {c: v[i:i + group] for c, v in cols.items()}
        table = {"date": pa.array(part["day"].astype("datetime64[D]").astype("datetime64[ms]")),
                 "symbol": pa.DictionaryArray.from_arrays(pa.array(part["code"]), dictionary)}
        for c in ("open", "high", "low", "close"):
            x = np.where(part[c] > 0, part[c], np.nan)
            table[c] = pa.array(x, from_pandas=True)
        table["volume"] = pa.array(part["volume"], from_pandas=True).cast(pa.int64())
        t = pa.table(table)
        writer = writer or pq.ParquetWriter(tmp, t.schema, compression="zstd")
        writer.write_table(t)
    writer.close()
    os.replace(tmp, out)
    counts["clean_rows"] = int(len(cols["day"]))
    return counts


def clean_events(splits: pd.DataFrame, dividends: pd.DataFrame
                 ) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Split and dividend CSVs -> typed tables; rows without a positive value are dropped."""
    s = splits.rename(columns={"act_symbol": "symbol"}).copy()
    s["ex_date"] = pd.to_datetime(s["ex_date"])
    ok = (s["to_factor"] > 0) & (s["for_factor"] > 0)
    s = s[ok].assign(ratio=s["to_factor"] / s["for_factor"])
    d = dividends.rename(columns={"act_symbol": "symbol"}).copy()
    d["ex_date"] = pd.to_datetime(d["ex_date"])
    dok = d["amount"] > 0
    counts = {"split_rows_dropped": int((~ok).sum()), "dividend_rows_dropped": int((~dok).sum())}
    order = ["symbol", "ex_date"]
    return (s.sort_values(order).reset_index(drop=True),
            d[dok].sort_values(order).reset_index(drop=True), counts)


def clean() -> dict:
    out = dataset_dir(DS) / "clean" / "prices.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    cal = store.read_daily_one("SPY", ext_root().parent)["close"].dropna().index
    days = pd.date_range("2011-01-01", cal.max())
    off = days.difference(cal).values.astype("datetime64[D]").astype(np.int32)
    counts = write_prices(*read_price_arrays(raw_csv("stocks", "ohlcv")), out, off)
    keep = {"keep_default_na": False, "na_values": [""]}  # "NA" is a ticker
    splits, divs, ev = clean_events(pd.read_csv(raw_csv("stocks", "split"), **keep),
                                    pd.read_csv(raw_csv("stocks", "dividend"), **keep))
    save_clean(splits, DS, "splits")
    save_clean(divs, DS, "dividends")
    counts |= ev
    symbols = raw_csv("stocks", "symbol_members")
    if symbols.exists():
        sym = pd.read_csv(symbols, **keep).rename(columns={"act_symbol": "symbol"})
        save_clean(sym, DS, "symbols")
        counts["symbols_rows"] = len(sym)
    (out.parent / "clean_counts.json").write_text(json.dumps(counts, indent=1))
    return counts


# Rows per date returned by the SQL API on 2026-12-22, to check the CSV export is complete.
SQL_DATE_COUNTS = {"2012-06-01": 4167, "2015-06-01": 5037, "2017-03-01": 5675,
                   "2018-01-02": 6128, "2018-12-03": 7580, "2019-01-02": 7577,
                   "2020-01-02": 7924, "2023-06-01": 10680}
LIVE_FROM = pd.Timestamp("2018-01-16")  # first session of the live collection (found below)
END = pd.Timestamp("2026-12-11")  # last session of the store
MIN_DOLLAR_VOLUME = 5e6  # below this a series is not taken to be an index member's


def symbol_blocks(path: Path):
    """The clean price table in blocks that never split a symbol's rows."""
    pf = pq.ParquetFile(path)
    held = None
    for i in range(pf.num_row_groups):
        g = pf.read_row_group(i).to_pandas()
        g["symbol"] = g["symbol"].astype(str)
        if held is not None:
            g = pd.concat([held, g], ignore_index=True)
        last = g["symbol"].iloc[-1]
        held = g[g["symbol"] == last]
        if len(held) < len(g):
            yield g[g["symbol"] != last].reset_index(drop=True)
    if held is not None:
        yield held.reset_index(drop=True)


def block_checks(p: pd.DataFrame, splits: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Counts for one block sorted by symbol and date, and one row per symbol."""
    sym = p["symbol"].to_numpy()
    day = p["date"].to_numpy()
    c, h, low = (p[k].to_numpy(dtype="float64") for k in ("close", "high", "low"))
    same = np.r_[False, sym[1:] == sym[:-1]]
    out = {"rows": len(p), "high_below_low": int((h < low).sum()),
           "close_outside_range_over_1pct": int(((c > h * 1.01) | (c < low * 0.99)).sum()),
           "zero_volume_rows": int((p["volume"] == 0).sum()),
           "null_closes": int(np.isnan(c).sum())}
    stale = same & np.r_[False, c[1:] == c[:-1]]
    run_id = np.cumsum(~stale)
    out["stale_runs_5_or_more"] = int((np.bincount(run_id[stale]) >= 5).sum())
    gap = same & np.r_[False, (day[1:] - day[:-1]) > np.timedelta64(60, "D")]
    out["gaps_over_60_days"] = int(gap.sum())
    first = np.flatnonzero(~same)
    last = np.r_[first[1:], len(p)] - 1
    per = pd.DataFrame({"symbol": sym[first], "first": day[first], "last": day[last],
                        "gaps": np.add.reduceat(gap.astype(int), first)})
    ratio = np.ones(len(p))
    where = {s: (a, b + 1) for s, a, b in zip(sym[first], first, last, strict=True)}
    for r in splits[splits["symbol"].isin(where)].itertuples(index=False):
        a, b = where[r.symbol]
        k = a + np.searchsorted(day[a:b], np.datetime64(r.ex_date))
        if a < k < b:
            ratio[k] *= r.ratio
    change = np.full(len(p), np.nan)
    change[1:] = c[1:] * ratio[1:] / c[:-1] - 1
    consecutive = same & np.r_[False, (day[1:] - day[:-1]) <= np.timedelta64(5, "D")]
    big = consecutive & ((change > 1.0) | (change < -0.5))
    out["unexplained_moves_up_100_or_down_50pct"] = int(big.sum())
    out["of_which_from_a_price_above_5_usd"] = int((big & np.r_[False, c[:-1] > 5]).sum())
    return out, per


def mechanical_checks(cal: pd.DatetimeIndex) -> dict:
    """Section 7 checks of the clean price table (no returns are summarised)."""
    path = dataset_dir(DS) / "clean" / "prices.parquet"
    splits = read_clean(DS, "splits")
    totals: dict = {}
    pers = []
    for block in symbol_blocks(path):
        counts, per = block_checks(block, splits)
        for k, v in counts.items():
            totals[k] = totals.get(k, 0) + v
        pers.append(per)
    per = pd.concat(pers, ignore_index=True)
    n = pd.read_parquet(path, columns=["date"])["date"].value_counts().sort_index()
    out = totals | {"symbols": len(per), "first": str(n.index.min().date()),
                    "last": str(n.index.max().date())}
    inside = cal[(cal >= n.index.min()) & (cal <= n.index.max())]
    ours = n.index[n.index <= cal.max()]
    out["sessions_missing"] = [str(d.date()) for d in inside.difference(ours)]
    out["dates_not_sessions"] = [str(d.date()) for d in ours.difference(cal)]
    out["symbols_by_first_date"] = {str(k.date()): int(v) for k, v in
                                    per["first"].value_counts().head(6).items()}
    out["symbols_by_last_year"] = {int(k): int(v) for k, v in
                                   per["last"].dt.year.value_counts().sort_index().items()}
    out["symbols_with_a_gap_over_60_days"] = int((per["gaps"] > 0).sum())
    out["splits_in_table_first"] = str(splits["ex_date"].min().date())
    by_year = pd.read_parquet(path, columns=["date", "symbol"])
    out["symbols_with_rows_by_year"] = {int(k): int(v) for k, v in by_year.groupby(
        by_year["date"].dt.year)["symbol"].nunique().items()}
    return out


def raw_date_counts() -> dict:
    """Rows per date in the raw export against the counts the SQL API returned."""
    dates = pacsv.read_csv(raw_csv("stocks", "ohlcv"), convert_options=pacsv.ConvertOptions(
        include_columns=["date"], column_types={"date": pa.date32()}))["date"]
    n = pd.Series(pc.value_counts(dates).field("counts").to_numpy(),
                  index=pd.to_datetime(pc.value_counts(dates).field("values").to_pandas()))
    return {d: bool(n.get(pd.Timestamp(d)) == v) for d, v in SQL_DATE_COUNTS.items()}


def pairs_at(m: pd.DataFrame, d: pd.Timestamp) -> list[tuple[str, str]]:
    live = m[(m["start"] <= d) & (m["end"].isna() | (m["end"] > d))]
    return list(dict(zip(live["orig"], live["ticker"], strict=True)).items())


def dolt_names(label: str, ticker: str) -> list[str]:
    """Symbols under which the database may hold a member: the label of its time first, then the
    ticker it trades under now (rows before 2018 were filled in under later symbols)."""
    return list(dict.fromkeys([label.replace("-", "."), ticker.replace("-", ".")]))


def session_flags(symbols: list[str], cal: pd.DatetimeIndex, window: int = 60
                  ) -> dict[str, pd.Series]:
    """Per symbol: 1 on sessions with a row whose trailing median dollar volume is large enough
    to be an index member, 0 where the row looks like another instrument, NaN without a row."""
    px = load_prices(symbols, start=cal[0], end=cal[-1], acknowledge_unapproved=True)
    out = {}
    for sym, g in px.groupby("symbol"):
        dv = (g["close"] * g["volume"]).rolling(window, min_periods=1).median()
        out[sym] = (dv >= MIN_DOLLAR_VOLUME).astype(float).reindex(cal)
    return out


def coverage(index: str, cal: pd.DatetimeIndex) -> dict:
    """Month-end coverage of point-in-time members: store (audit definition) and with DoltHub."""
    m = audit._membership(index, ext_root().parent)
    wrong = audit.wrong_company_series()
    wrong = wrong[(wrong["index"] == index) & (wrong["verdict"] == "wrong")]
    rec = audit.recovery_map()
    rec = rec[rec["index"] == index]
    files = set(m["ticker"]) | set(rec["file"])
    have = set(store.list_daily(ext_root().parent))
    closes = {t: store.read_daily_one(t, ext_root().parent)["close"].dropna().index
              for t in files & have}
    names = sorted({n for r in m.itertuples() for n in dolt_names(r.orig, r.ticker)})
    flags = session_flags(names, cal)
    month_ends = pd.Series(cal, index=cal).resample("ME").last().dropna()
    month_ends = month_ends[(month_ends >= "2011-01-01") & (month_ends < "2026-12-01")]
    rows = []
    for d in month_ends:
        i = cal.searchsorted(d, side="right")
        lo = cal[max(i - 5, 0)]
        store_n = dolt_raw = both_n = 0
        pairs = pairs_at(m, d)
        for label, ticker in pairs:
            t = ticker
            w = wrong[(wrong["label"] == label) & (wrong["start"] <= d) & (wrong["end"] > d)]
            r = rec[(rec["label"] == label) & (rec["start"] <= d)
                    & (rec["end"].isna() | (rec["end"] > d))]
            if len(r):
                t = r["file"].iloc[-1]
            elif len(w):
                t = None
            in_store = t in closes and closes[t].searchsorted(lo) < closes[t].searchsorted(
                d, side="right")
            seen = [flags[n].loc[lo:d].max() for n in dolt_names(label, ticker) if n in flags]
            any_row = any(pd.notna(x) for x in seen)
            good = any(x == 1.0 for x in seen)
            store_n += in_store
            dolt_raw += in_store or any_row
            both_n += in_store or good
        rows.append({"date": d, "members": len(pairs), "store": store_n / len(pairs),
                     "with_dolthub_any_row": dolt_raw / len(pairs),
                     "with_dolthub": both_n / len(pairs)})
    monthly = pd.DataFrame(rows)
    save_clean(monthly, DS, f"coverage_{index}")
    yearly = monthly.groupby(monthly["date"].dt.year)[
        ["store", "with_dolthub_any_row", "with_dolthub"]].mean().round(4)
    # the labels the audit lists as missing
    miss = read_clean("store_audit", "missing_members")
    miss = miss[miss["index"] == index]
    res = []
    for r in miss.itertuples(index=False):
        a = max(pd.Timestamp(r.start), pd.Timestamp("2011-01-03"))
        b = END + pd.Timedelta(days=1) if pd.isna(r.end) else min(pd.Timestamp(r.end),
                                                                  END + pd.Timedelta(days=1))
        days = cal[(cal >= a) & (cal < b)]
        if not len(days):
            continue
        hit = np.zeros(len(days), dtype=bool)
        for n in dolt_names(r.label, r.ticker):
            if n in flags:
                hit |= flags[n].reindex(days).to_numpy() == 1.0
        for y in sorted(set(days.year)):
            sel = days.year == y
            res.append({"label": r.label, "year": int(y), "sessions": int(sel.sum()),
                        "found": int(hit[sel].sum())})
    res = pd.DataFrame(res)
    save_clean(res, DS, f"missing_recovered_{index}")
    res["half"] = res["found"] >= 0.5 * res["sessions"]
    res["nearly_all"] = res["found"] >= 0.95 * res["sessions"]
    per_year = res.groupby("year").agg(missing=("label", "nunique"), half=("half", "sum"),
                                       nearly_all=("nearly_all", "sum"))
    total = res.groupby("label")[["sessions", "found"]].sum()
    share = total["found"] / total["sessions"]
    return {"yearly": yearly.to_dict("index"), "missing_labels_per_year":
            per_year.astype(int).to_dict("index"),
            "missing_labels_all": int(miss["label"].nunique()),
            "missing_labels_member_after_2010": int(len(total)),
            "of_these_half_or_more": int((share >= 0.5).sum()),
            "of_these_95pct_or_more": int((share >= 0.95).sum())}


def agreement(cal: pd.DatetimeIndex) -> dict:
    """Raw closes and daily total returns against the Yahoo store, members of either index."""
    root = ext_root().parent
    have = set(store.list_daily(root))
    tickers = sorted({t for ix in ("sp500", "ndx100")
                      for t in audit._membership(ix, root)["ticker"]} & have)
    splits = read_clean(DS, "splits")
    divs = read_clean(DS, "dividends")
    px = load_prices([t.replace("-", ".") for t in tickers], acknowledge_unapproved=True)
    by_sym = dict(tuple(px.groupby("symbol")))
    frames = []
    for t in tickers:
        sym = t.replace("-", ".")
        if sym not in by_sym:
            continue
        d = by_sym[sym]["close"]
        y = store.read_daily_one(t, root).loc["2011-01-03":]
        sp = splits[splits["symbol"] == sym].set_index("ex_date")["ratio"]
        dv = divs[divs["symbol"] == sym].set_index("ex_date")["amount"]
        f = pd.DataFrame({"dolt": d, "raw": y["close_raw"]}).join(
            pd.DataFrame({"r_dolt": total_returns(d, sp, dv),
                          "prev_dolt": d.index.to_series().shift(1)}))
        f["r_store"] = y["close"].pct_change(fill_method=None)
        f["prev_store"] = y.index.to_series().shift(1)
        f["ex_div"] = f.index.isin(dv.index)
        f["split"] = f.index.isin(sp.index)
        f["div"] = dv.reindex(f.index)
        f["raw_prev"] = y["close_raw"].shift(1)
        f["ticker"] = t
        frames.append(f.dropna(subset=["dolt", "raw"]))
    a = pd.concat(frames)
    a.index.name = "date"
    level = (a["dolt"] / a["raw"] - 1).abs()
    a["level_gap"] = level
    comparable = (a["prev_dolt"] == a["prev_store"]) & a["r_dolt"].notna() & a["r_store"].notna()
    a["ret_gap"] = (a["r_dolt"] - a["r_store"]).abs().where(comparable)
    save_clean(a.reset_index()[["date", "ticker", "dolt", "raw", "r_dolt", "r_store",
                                "level_gap", "ret_gap", "ex_div", "split", "div", "raw_prev"]],
               DS, "agreement_store")
    years = a.index.year

    def summary(x: pd.DataFrame) -> dict:
        r = x["ret_gap"].dropna()
        return {"days": int(len(x)), "close_within_0_1pct": round(float(
            (x["level_gap"] <= 0.001).mean()), 4),
            "close_off_over_5pct": round(float((x["level_gap"] > 0.05).mean()), 4),
            "return_days": int(len(r)),
            "return_within_10bp": round(float((r <= 0.001).mean()), 4),
            "return_off_over_1pct": int((r > 0.01).sum()),
            "return_off_over_5pct": int((r > 0.05).sum())}

    out = {"tickers": int(a["ticker"].nunique()), "all": summary(a),
           "by_year": {int(y): summary(a[years == y]) for y in sorted(set(years))}}
    # why do days disagree by more than 1%?
    big = a[a["ret_gap"] > 0.01].copy()
    q = a.groupby(["ticker", years])["level_gap"].median()
    other = set(q[q > 0.05].index)  # whole years where the two series are different things
    big["cause"] = "other"
    big.loc[big["ex_div"], "cause"] = "dividend day"
    raw_move = (big["dolt"] / big["raw_prev"] - 1).abs()
    big.loc[~big["split"] & (raw_move > 0.3) & (big["r_store"].abs() < 0.3), "cause"] = \
        "split missing in DoltHub"
    big.loc[big["split"], "cause"] = "split day"
    big.loc[[(t, d.year) in other for t, d in zip(big["ticker"], big.index, strict=True)],
            "cause"] = "different price level all year (other company, share basis or error)"
    out["gaps_over_1pct_by_cause"] = big["cause"].value_counts().to_dict()
    out["ticker_years_with_different_level"] = len(other)
    clean_days = a[[(t, d.year) not in other for t, d in zip(a["ticker"], a.index, strict=True)]]
    out["without_those_years"] = summary(clean_days)
    # dividend amounts against the amount implied by the store's adjusted close
    ex = a[a["ex_div"] & ~a["split"] & a["ret_gap"].notna()].copy()
    ex["implied"] = ex["raw_prev"] - ex["raw"] / (1 + ex["r_store"])
    q = (ex["div"] / ex["implied"]).where(ex["implied"] > 0.02)
    ex["class"] = np.select(
        [q.isna(), (q - 1).abs() <= 0.05, q < 0.95], ["not comparable", "same", "smaller"],
        "larger")
    out["dividend_days"] = {int(y): ex[ex.index.year == y]["class"].value_counts().to_dict()
                            for y in sorted(set(ex.index.year))}
    return out


def compare_closes(a: pd.Series, b: pd.Series) -> tuple[int, float, float]:
    """Common days, median relative level gap, correlation of daily price changes."""
    both = pd.concat([a, b], axis=1, join="inner").dropna()
    if not len(both):
        return 0, np.nan, np.nan
    x, y = both.iloc[:, 0], both.iloc[:, 1]
    rx, ry = x.pct_change(fill_method=None), y.pct_change(fill_method=None)
    calm = (rx.abs() < 0.3) & (ry.abs() < 0.3)  # splits and bad points do not decide
    corr = rx[calm].corr(ry[calm]) if calm.sum() >= 20 else np.nan
    return len(both), float((x / y - 1).abs().median()), float(corr)


def identity_verdict(days: int, level_gap: float, corr: float) -> str:
    """Is the second series the same company? Returns decide, price level only supports."""
    if days < 20 or np.isnan(corr):
        return "not testable"
    if corr < 0.5 and level_gap > 0.05:
        return "another company"
    if corr >= 0.8 and level_gap <= 0.02:
        return "same"
    if corr >= 0.8:
        return "same company, other price basis"
    return "unclear"


def read_iex() -> dict[str, pd.Series]:
    """Closes of the 2013-2018 IEX S&P 500 set (cross-check only, licence not stated)."""
    path = ext_root() / "store_audit" / "raw" / "iex" / "individual_stocks_5yr.zip"
    if not path.exists():
        return {}
    out = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.endswith("_data.csv") and "__MACOSX" not in name:
                with z.open(name) as fh:
                    x = pd.read_csv(fh, usecols=["date", "close"], parse_dates=["date"])
                out[Path(name).name.removesuffix("_data.csv")] = x.set_index("date")["close"]
    return out


def member_identity(index: str, cal: pd.DatetimeIndex, iex: dict[str, pd.Series]
                    ) -> pd.DataFrame:
    """One row per membership interval: which series the database holds and whether it is the
    member's, judged against the store and the IEX set where either has the same days."""
    root = ext_root().parent
    m = audit._membership(index, root)
    wrong = audit.wrong_company_series()
    wrong = wrong[(wrong["index"] == index) & (wrong["verdict"] == "wrong")]
    rec = audit.recovery_map()
    rec = rec[rec["index"] == index]
    have = set(store.list_daily(root))
    names = sorted({n for r in m.itertuples() for n in dolt_names(r.orig, r.ticker)})
    px = load_prices(names, start=cal[0], end=cal[-1], acknowledge_unapproved=True)
    closes = {k: g["close"] for k, g in px.groupby("symbol")}
    dollars = {k: g["close"] * g["volume"] for k, g in px.groupby("symbol")}
    rows = []
    for r in m.itertuples(index=False):
        a = max(r.start, cal[0])
        b = cal[-1] + pd.Timedelta(days=1) if pd.isna(r.end) else r.end
        days = cal[(cal >= a) & (cal < b)]
        if not len(days):
            continue
        found = {n: closes[n].reindex(days).dropna() for n in dolt_names(r.orig, r.ticker)
                 if n in closes}
        found = {n: x for n, x in found.items() if len(x)}
        row = {"index": index, "label": r.orig, "ticker": r.ticker, "start": a,
               "end": r.end, "sessions": len(days), "symbol": None, "covered": 0,
               "dollar_volume": np.nan, "source": None, "days": 0, "level_gap": np.nan,
               "corr": np.nan, "verdict": "no data"}
        if found:
            sym = next(iter(found))  # the label of the time first
            x = found[sym]
            row |= {"symbol": sym, "covered": len(x), "verdict": "not testable",
                    "dollar_volume": float(dollars[sym].reindex(x.index).median())}
            others = []
            if sym in iex:
                others.append(("iex", iex[sym]))
            override = rec[(rec["label"] == r.orig) & (rec["start"] < b)
                           & (rec["end"].isna() | (rec["end"] > a))]
            flagged = wrong[(wrong["label"] == r.orig) & (wrong["start"] < b)
                            & (wrong["end"] > a)]
            t = override["file"].iloc[-1] if len(override) else r.ticker
            if t in have and not (len(flagged) and not len(override)):
                others.append(("store", store.read_daily_one(t, root)["close_raw"]))
            for source, other in others:
                n, gap, corr = compare_closes(x, other.reindex(x.index).dropna())
                verdict = identity_verdict(n, gap, corr)
                if verdict != "not testable":
                    row |= {"source": source, "days": n, "level_gap": gap, "corr": corr,
                            "verdict": verdict}
                    break
        rows.append(row)
    return pd.DataFrame(rows)


def later_holders(identity: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Series under a former member's symbol that are not the member's.

    Either rows that start again after a break of over 60 days once the member had left, or, where
    the database has no row of the member at all, any rows under its label afterwards (MON from
    2021 is a shell company, not Monsanto). A relisting of the same firm also shows up here.
    """
    left = identity[identity["end"].notna()].copy()
    left["name"] = left["symbol"].where(left["symbol"].notna(),
                                        left["label"].str.replace("-", ".", regex=False))
    px = load_prices(sorted(set(left["name"])), acknowledge_unapproved=True)
    sym = dataset_dir(DS) / "clean" / "symbols.parquet"
    title = (read_clean(DS, "symbols").set_index("symbol")["security_name"].to_dict()
             if sym.exists() else {})
    groups = dict(tuple(px.groupby("symbol")))
    rows = []
    for r in left.itertuples(index=False):
        if r.name not in groups:
            continue
        idx = groups[r.name].index
        if pd.isna(r.symbol):
            after = list(idx[idx >= r.end])[:1]
        else:
            starts = idx[1:][(idx[1:] - idx[:-1]) > pd.Timedelta(days=60)]
            after = [d for d in starts if d >= r.end - pd.Timedelta(days=10)]
        if after:
            rows.append({"index": r.index, "label": r.label, "member_until": r.end,
                         "symbol": r.name, "member_rows": int(r.covered),
                         "other_from": after[0], "other_to": idx[-1],
                         "latest_name": title.get(r.name)})
    return pd.DataFrame(rows)


def last_day_offset(days: pd.DatetimeIndex, ref: pd.Timestamp, cal: pd.DatetimeIndex
                    ) -> tuple[pd.Timestamp | None, int | None, bool]:
    """Last row of a symbol before a delisting reference date.

    Returns the date, the number of sessions from it to the last session on or before ``ref``
    (0: rows run to that day, 1: they end one session earlier, negative never) and whether rows
    go on past the reference date without a break (then nothing was delisted in this series).
    """
    before = days[days <= ref]
    if not len(before) or (ref - before.max()).days > 120:
        return None, None, False
    goes_on = bool(((days > ref + pd.Timedelta(days=3))
                    & (days <= ref + pd.Timedelta(days=20))).any())
    last = before.max()
    offset = int(cal.searchsorted(ref, side="right") - cal.searchsorted(last, side="right"))
    return last, offset, goes_on


def delisted_check(cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Last rows against the closing and Form 25 dates of a public delisting list (2021-2026)."""
    src = dataset_dir(DS) / "raw" / "delisted_companies" / "delisted_companies.csv"
    d = pd.read_csv(src, keep_default_na=False)
    d["symbol"] = d["symbol"].str.replace("-", ".", regex=False)
    px = load_prices(sorted(set(d["symbol"])), acknowledge_unapproved=True)
    groups = dict(tuple(px.dropna(subset=["close"]).groupby("symbol")))
    rows = []
    for r in d.itertuples(index=False):
        ref = pd.to_datetime(r.closed or r.form25_date or None)
        row = {"symbol": r.symbol, "company": r.company, "outcome": r.outcome,
               "reference": ref, "reference_is": "closed" if r.closed else "form25_date",
               "payment": r.payment, "last_row": None, "sessions_before": None,
               "rows_go_on": False, "last_close": None, "terms": r.terms}
        if pd.notna(ref) and r.symbol in groups and ref <= cal[-1]:
            g = groups[r.symbol]
            last, offset, goes_on = last_day_offset(pd.DatetimeIndex(g.index), ref, cal)
            if last is not None:
                row |= {"last_row": last, "sessions_before": offset, "rows_go_on": goes_on,
                        "last_close": float(g.loc[last, "close"])}
        rows.append(row)
    return pd.DataFrame(rows)


def measure() -> None:
    root = ext_root().parent
    cal = store.read_daily_one("SPY", root)["close"].dropna().loc["2011-01-03":END].index
    out = dataset_dir(DS) / "clean" / "measure.json"
    result = {"raw_dates_match_sql_counts": raw_date_counts(),
              "mechanical": mechanical_checks(cal)}
    for index in ("sp500", "ndx100"):
        result[f"coverage_{index}"] = coverage(index, cal)
    iex = read_iex()
    idents = []
    for index in ("sp500", "ndx100"):
        x = member_identity(index, cal, iex)
        idents.append(x)
        result[f"identity_{index}"] = x["verdict"].value_counts().to_dict()
    idents = pd.concat(idents, ignore_index=True)
    save_clean(idents, DS, "member_identity")
    save_clean(later_holders(idents, cal), DS, "later_holders")
    gone = delisted_check(cal)
    save_clean(gone, DS, "delisted_check")
    seen = gone[gone["last_row"].notna() & ~gone["rows_go_on"].astype(bool)]
    result["delisted_check"] = {
        "listed": len(gone), "with_rows_near_the_date": int(gone["last_row"].notna().sum()),
        "rows_go_on": int(gone["rows_go_on"].sum()), "compared": len(seen),
        "sessions_before_date": {int(k): int(v) for k, v in
                                 seen["sessions_before"].value_counts().sort_index().items()}}
    result["agreement_with_store"] = agreement(cal)
    out.write_text(json.dumps(result, indent=1, default=str))


if __name__ == "__main__":
    steps = {"download": download, "clean": clean, "measure": measure}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        raise SystemExit(f"usage: build_stocks.py {'|'.join(steps)}")
    result = steps[sys.argv[1]]()
    if result is not None:
        print(json.dumps(result, indent=1, default=str))
