"""Volatility datasets: Cboe VX/VXM futures, Cboe index histories, volatility ETPs (yfinance).

usage (from the repo root): .venv/bin/python -I scripts/nl/data/build_vol.py <step> [...]
steps: download (Cboe files), etps (yfinance and FRED), build (clean tables from raw; or one of
indices, etp_tables, futures). The two final settlement CSVs are fetched by ``download``.
Raw and clean files live in data/store/ext/{cboe_vix_futures,cboe_indices,vol_etps}/.
Nothing here computes strategy performance.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script directory

from common import dataset_dir, fetch, save_clean  # noqa: E402

FUT = "cboe_vix_futures"
IDX = "cboe_indices"
ETP = "vol_etps"

CDN = "https://cdn.cboe.com"
LIST_URL = "https://www.cboe.com/us/futures/market_statistics/historical_data/product/list/{}/"
INDEX_URL = CDN + "/api/global/us_indices/daily_prices/{}_History.csv"
ARCHIVE_URL = CDN + "/resources/futures/archive/volume-and-price/CFE_{}{:02d}_VX.csv"
# VX files offered on Cboe's "Historical Data Archive" page (list read from the page's script
# on 2026-12-22): year -> month codes.
ARCHIVE_MONTHS = {2004: "KMNQUVX", 2005: "FGHKMQVXZ",
                  **{y: "FGHJKMNQUVXZ" for y in range(2006, 2014)}}

INDEX_SYMBOLS = [
    "VIX", "VIX9D", "VIX3M", "VIX6M", "VIX1Y", "VIX1D", "VVIX", "SKEW", "VXN", "RVX", "VXD",
    "GVZ", "OVX", "VXEEM", "VXO", "VXTLT", "COR1M", "COR3M", "DSPX", "SPX",
    "PUT", "PUTR", "WPUT", "BXM", "BXMD", "BXMW", "BXY", "BXRD", "CLL", "CLLZ", "CNDR",
    "BFLY", "PPUT", "PPUT3M", "CMBO", "VPD", "VPN", "VXTH", "VXSLV", "EVZ",
]


def _try(url: str, dataset: str, name: str, subdir: str, failed: list) -> None:
    try:
        fetch(url, dataset, name, subdir=subdir, pause=0.75)
    except requests.RequestException as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        failed.append({"url": url, "status": code, "error": type(exc).__name__})
        print("FAILED", code, url, flush=True)


def _note_failures(dataset: str, failed: list) -> None:
    out = dataset_dir(dataset) / "failed_downloads.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(failed, indent=1), encoding="utf-8")


def download() -> None:
    failed: list = []
    for sym in INDEX_SYMBOLS:
        _try(INDEX_URL.format(sym), IDX, f"{sym}_History.csv", "raw", failed)
    _note_failures(IDX, failed)
    print("indices done", flush=True)

    failed = []
    _try(CDN + "/resources/futures/archive/volume-and-price/CFE_FinalSettlement_Archive.csv",
         FUT, "CFE_FinalSettlement_Archive.csv", "raw", failed)
    _try("https://www-api.cboe.com/us/futures/market_statistics/final_settlement_prices/csv/",
         FUT, "final_settlement_current.csv", "raw", failed)
    for product, sub in (("VX", "current"), ("VXM", "vxm")):
        listing = fetch(LIST_URL.format(product), FUT, f"product_list_{product}.json", pause=1.0)
        files = [rec for year in json.loads(listing.read_text()).values() for rec in year]
        for i, rec in enumerate(sorted(files, key=lambda r: r["expire_date"])):
            _try(f"{CDN}/{rec['path']}", FUT, rec["path"].rsplit("/", 1)[1], f"raw/{sub}", failed)
            if i % 50 == 0:
                print(product, i, len(files), flush=True)
        if product == "VX":
            for year, months in ARCHIVE_MONTHS.items():
                for m in months:
                    url = ARCHIVE_URL.format(m, year % 100)
                    _try(url, FUT, url.rsplit("/", 1)[1], "raw/archive", failed)
                print("archive", year, flush=True)
    _note_failures(FUT, failed)
    print("download done, failed:", len(failed), flush=True)


ETP_TICKERS = ["VXX", "VXXB", "VIXY", "VIXM", "VXZ", "SVXY", "UVXY", "SVIX", "UVIX", "ZIV",
               "XIV", "SVOL", "SPY"]  # SPY only as the trading calendar
YAHOO_INDICES = ["^VIX", "^VVIX", "^VIX3M", "^VIX9D", "^VXN", "^SKEW"]  # second source
FRED_IDS = ["VIXCLS", "VXOCLS", "VXNCLS", "RVXCLS", "GVZCLS", "OVXCLS", "VXEEMCLS"]
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def etps() -> None:
    """yfinance histories (unadjusted close, dividends, splits) and the FRED second source."""
    import hashlib
    from datetime import UTC, datetime

    import yfinance as yf

    for dataset, tickers in ((ETP, ETP_TICKERS), (IDX, YAHOO_INDICES)):
        raw = dataset_dir(dataset) / "raw" / "yahoo"
        raw.mkdir(parents=True, exist_ok=True)
        status = {}
        for t in tickers:
            h = yf.Ticker(t).history(period="max", auto_adjust=False, actions=True)
            status[t] = {"rows": int(len(h))}
            if len(h):
                out = raw / f"{t.replace('^', '_')}.csv"
                h.to_csv(out)
                status[t].update(first=str(h.index[0].date()), last=str(h.index[-1].date()))
                rec = {"url": f"yfinance:{t} period=max auto_adjust=False actions=True",
                       "file": f"raw/yahoo/{out.name}", "bytes": out.stat().st_size,
                       "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                       "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
                with open(dataset_dir(dataset) / "provenance.jsonl", "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
            print(dataset, t, status[t], flush=True)
            time.sleep(1.0)
        (raw / "status.json").write_text(json.dumps(status, indent=1))
    failed: list = []
    for sid in FRED_IDS:
        try:
            fetch(FRED_URL.format(sid), IDX, f"{sid}.csv", subdir="raw/fred", ua=None)
        except requests.RequestException as exc:
            failed.append({"id": sid, "error": type(exc).__name__})
            print("FAILED FRED", sid, flush=True)
    print("etps done", failed, flush=True)


# ------------------------------------------------------------------------------ build: futures
RESCALE_DATE = pd.Timestamp("2007-03-26")  # multiplier $100 -> $1000, quoted price / 10
MONTH_CODE = dict(zip("FGHJKMNQUVXZ", range(1, 13), strict=True))
PRICE_COLS = ["open", "high", "low", "close", "settle", "change"]
COLUMNS = {"Trade Date": "trade_date", "Futures": "contract", "Open": "open", "High": "high",
           "Low": "low", "Close": "close", "Settle": "settle", "Change": "change",
           "Total Volume": "volume", "EFP": "efp", "Open Interest": "oi"}


# Published settlement values that cannot be right: (trade_date, expiry, reason). Set to NaN.
BAD_SETTLES = [("2008-04-21", "2009-02-18", "1.000 between 23.55 and 23.48, trade at 22.67")]


def parse_contract_csv(text: str) -> pd.DataFrame:
    """One Cboe per-contract file (current or archive layout) as raw numbers.

    Disclaimer or footer lines are skipped: only lines after the ``Trade Date`` header that
    start with a date are data. Accepts ISO and US dates and trailing empty fields.
    """
    lines = text.lstrip("\ufeff").splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Trade Date"))
    header = [h.strip() for h in lines[start].split(",") if h.strip()]
    rows = []
    for ln in lines[start + 1:]:
        if not re.match(r"\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\s*,", ln):
            continue
        rows.append([x.strip() for x in ln.split(",")][: len(header)])
    d = pd.DataFrame(rows, columns=header).rename(columns=COLUMNS)
    d["trade_date"] = pd.to_datetime(d["trade_date"], format="mixed")
    for c in d.columns.drop(["trade_date", "contract"]):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def clean_prices(d: pd.DataFrame) -> pd.DataFrame:
    """Rescale pre-2007-03-26 rows and turn "no value" zeros into NaN.

    settle 0 means not given; open/high/low/close 0 means no trade. On days with zero volume
    Cboe's OHLC fields hold quotes or placeholders, so open and close are NaN there.
    """
    d = d.astype(dict.fromkeys(PRICE_COLS, "float64"))
    old = d["trade_date"] < RESCALE_DATE
    d.loc[old, PRICE_COLS] = d.loc[old, PRICE_COLS] / 10
    d["rescaled"] = old
    for c in ["open", "high", "low", "close", "settle"]:
        d.loc[d[c] <= 0, c] = np.nan
    d.loc[d["volume"] == 0, ["open", "high", "low", "close"]] = np.nan
    return d


def nyse_holidays(first: int, last: int) -> pd.DatetimeIndex:
    """Scheduled NYSE/CFE full holidays for FUTURE years (rules as of 2026)."""
    from pandas.tseries.holiday import (
        AbstractHolidayCalendar,
        GoodFriday,
        Holiday,
        USLaborDay,
        USMartinLutherKingJr,
        USMemorialDay,
        USPresidentsDay,
        USThanksgivingDay,
        nearest_workday,
        sunday_to_monday,
    )

    class Cal(AbstractHolidayCalendar):
        rules = [
            Holiday("NewYear", month=1, day=1, observance=sunday_to_monday),
            USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay,
            Holiday("Juneteenth", month=6, day=19, observance=nearest_workday,
                    start_date="2022-01-01"),
            Holiday("July4", month=7, day=4, observance=nearest_workday),
            USLaborDay, USThanksgivingDay,
            Holiday("Christmas", month=12, day=25, observance=nearest_workday),
        ]

    return Cal().holidays(f"{first}-01-01", f"{last}-12-31")


def rule_expiry(year: int, month: int, is_holiday) -> pd.Timestamp:
    """Cboe rule: Wednesday 30 days before the third Friday of the following month.

    If that Wednesday or that Friday is a holiday: the business day before the Wednesday.
    """
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    first = pd.Timestamp(ny, nm, 1)
    third_fri = first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)
    wed = third_fri - pd.Timedelta(days=30)
    if is_holiday(third_fri) or is_holiday(wed):
        wed -= pd.Timedelta(days=1)
        while wed.weekday() >= 5 or is_holiday(wed):
            wed -= pd.Timedelta(days=1)
    return wed


def _read_futures(raw: Path) -> tuple[pd.DataFrame, dict]:
    listing = {}
    for product in ("VX", "VXM"):
        js = json.loads((raw / f"product_list_{product}.json").read_text())
        for year in js.values():
            for rec in year:
                listing[rec["path"].rsplit("/", 1)[1]] = rec
    parts, notes = [], {"empty_files": [], "footer_or_other_lines": 0}
    for sub, symbol in (("current", "VX"), ("vxm", "VXM")):
        for f in sorted((raw / sub).glob("*.csv")):
            d = parse_contract_csv(f.read_text(encoding="latin-1"))
            if d.empty:
                notes["empty_files"].append(f.name)
                continue
            rec = listing[f.name]
            d["expiry"] = pd.Timestamp(rec["expire_date"])
            d["weekly"] = rec["duration_type"] == "W"
            d["symbol"], d["source"] = symbol, "current"
            parts.append(d)
    for f in sorted((raw / "archive").glob("CFE_*_VX.csv")):
        d = parse_contract_csv(f.read_text(encoding="latin-1"))
        code = f.name.split("_")[1]
        d["ym"] = (2000 + int(code[1:])) * 100 + MONTH_CODE[code[0]]
        d["symbol"], d["source"], d["weekly"] = "VX", "archive", False
        parts.append(d)
    return pd.concat(parts, ignore_index=True), notes


def build_futures() -> None:
    raw = dataset_dir(FUT) / "raw"
    all_rows, notes = _read_futures(raw)

    # expiry of archive contracts: from the current listing if present, else the last trade date
    cur = all_rows[(all_rows.source == "current") & (all_rows.symbol == "VX") & ~all_rows.weekly]
    listed = {(e.year * 100 + e.month): e for e in cur.expiry.unique()}
    arch = all_rows.source == "archive"
    last_date = all_rows[arch].groupby("ym").trade_date.max()
    arch_exp = {ym: listed.get(ym, last_date[ym]) for ym in last_date.index}
    all_rows.loc[arch, "expiry"] = all_rows.loc[arch, "ym"].map(arch_exp)
    all_rows["expiry"] = pd.to_datetime(all_rows["expiry"])
    notes["archive_last_date_differs_from_listed_expiry"] = {
        str(ym): [str(last_date[ym].date()), str(listed[ym].date())]
        for ym in last_date.index if ym in listed and last_date[ym] != listed[ym]}

    raw_prices = all_rows.copy()
    d = clean_prices(all_rows)
    notes["rows_after_expiry_dropped"] = int((d.trade_date > d.expiry).sum())
    d = d[d.trade_date <= d.expiry]
    key = ["symbol", "expiry", "weekly", "trade_date"]

    # 2013 exists in both layouts: compare, then prefer the archive row (it has settles)
    a, c = d[d.source == "archive"].set_index(key), d[d.source == "current"].set_index(key)
    both = a.index.intersection(c.index)
    overlap = {"rows": int(len(both))}
    for col in ["open", "high", "low", "close", "settle", "volume", "oi"]:
        x, y = a.loc[both, col], c.loc[both, col]
        ok = x.notna() & y.notna()
        overlap[col] = {"compared": int(ok.sum()),
                        "differ": int(((x - y).abs()[ok] > 0.0051).sum())}
    notes["archive_vs_current_overlap"] = overlap
    d["_pref"] = np.where(d.source == "archive", 0, 1)
    notes["duplicate_rows_within_one_layout"] = int(d.duplicated([*key, "source"]).sum())
    d = d.sort_values([*key, "_pref"]).drop_duplicates(key, keep="first").drop(columns="_pref")

    for day, exp, _ in BAD_SETTLES:
        m = ((d.symbol == "VX") & ~d.weekly & (d.trade_date == pd.Timestamp(day))
             & (d.expiry == pd.Timestamp(exp)))
        if m.sum() != 1:
            raise ValueError(f"listed bad settlement not found: {day} {exp}")
        d.loc[m, "settle"] = np.nan

    # official final settlement values
    old = pd.read_csv(raw / "CFE_FinalSettlement_Archive.csv", encoding="latin-1")
    old = old[old.Symbol.isin(["VX", "VM"])]
    new = pd.read_csv(raw / "final_settlement_current.csv", encoding="latin-1")
    new = new[new.Product.isin(["VX", "VXM"])]
    final = pd.DataFrame({"expiry": pd.to_datetime(new["Expiration Date"]), "value": new["Price"],
                          "weekly": new["Duration Type"] != "Monthly", "symbol": new["Product"],
                          "source": "final_settlement_prices/csv"})
    monthly_exp = d[(d.symbol == "VX") & ~d.weekly].expiry.drop_duplicates()
    by_month = {(e.year, e.month): e for e in monthly_exp}
    old = old[old.Symbol == "VX"]
    have = {(e.year, e.month) for e in final[(final.symbol == "VX") & ~final.weekly].expiry}
    rows = []
    for r in old.itertuples():
        ym = (int(r.SettlementYear), int(r.SettlementMonth))
        if ym in by_month and ym not in have:
            e = by_month[ym]
            v = r.SettlementPrice / 10 if e < RESCALE_DATE else r.SettlementPrice
            rows.append({"expiry": e, "value": v, "weekly": False, "symbol": "VX",
                         "source": "CFE_FinalSettlement_Archive.csv"})
    final = pd.concat([final, pd.DataFrame(rows)], ignore_index=True)
    final = final.sort_values(["symbol", "expiry"]).set_index("expiry")

    # trading days: observed CFE dates plus scheduled future ones
    seen = pd.DatetimeIndex(sorted(d.trade_date.unique()))
    fut = pd.bdate_range(seen[-1] + pd.Timedelta(days=1), "2028-12-31")
    fut = fut.difference(nyse_holidays(seen[-1].year, 2028))
    days = seen.append(fut)

    def is_holiday(x):
        return x.weekday() < 5 and x <= days[-1] and x >= days[0] and x not in days

    # monthly expiry calendar: listed contracts, otherwise the rule
    expiries, mismatches = [], []
    for year in range(2004, 2029):
        for month in range(1, 13):
            rule = rule_expiry(year, month, is_holiday)
            if (year, month) in by_month:
                real = by_month[(year, month)]
                expiries.append(real)
                if real != rule:
                    mismatches.append([str(real.date()), str(rule.date())])
            elif rule > days[0]:
                expiries.append(rule)
    notes["listed_expiry_vs_rule"] = {"compared": len(by_month), "mismatch": mismatches}
    expiries = pd.DatetimeIndex(sorted(expiries))

    d["days_to_expiry"] = (d.expiry - d.trade_date).dt.days
    d["bdays_to_expiry"] = (days.searchsorted(d.expiry, side="right")
                            - days.searchsorted(d.trade_date, side="right"))
    cols = ["trade_date", "expiry", "contract", "symbol", "weekly", *PRICE_COLS, "volume",
            "efp", "oi", "days_to_expiry", "bdays_to_expiry", "source", "rescaled"]
    long = d[cols].sort_values(["trade_date", "symbol", "expiry"]).set_index("trade_date")
    save_clean(long, FUT, "contracts")
    save_clean(final, FUT, "final_settlement")
    save_clean(pd.DataFrame({"date": days}), FUT, "trading_days")
    save_clean(pd.DataFrame({"expiry": expiries}), FUT, "monthly_expiries")

    wide_parts = []
    for symbol in ("VX", "VXM"):
        m = long[(long.symbol == symbol) & ~long.weekly].reset_index()
        piv = {c: m.pivot(index="trade_date", columns="expiry", values=c)
               for c in ("settle", "volume", "oi")}
        idx = piv["settle"].index
        pos = expiries.searchsorted(idx, side="right")
        out = {}
        for k in range(1, 9):
            e = expiries[pos + k - 1]
            out[f"expiry_{k}"] = e
            for c, t in piv.items():
                arr = t.reindex(columns=expiries).to_numpy()
                out[f"{c}_{k}"] = arr[np.arange(len(idx)), pos + k - 1]
        w = pd.DataFrame(out, index=idx)
        w["symbol"] = symbol
        wide_parts.append(w)
    save_clean(pd.concat(wide_parts), FUT, "monthly_wide")

    notes["raw_zero_settle_rows"] = int((raw_prices.settle == 0).sum())
    notes["clean_rows_without_settle"] = int(long.settle.isna().sum())
    notes["rows"] = int(len(long))
    (dataset_dir(FUT) / "clean" / "build_notes.json").write_text(json.dumps(notes, indent=1))
    print(json.dumps(notes, indent=1)[:4000])


# ------------------------------------------------------------------------------ build: indices
# Prints that cannot be right (error: set to NaN) or look wrong but are Cboe's published value
# (suspect: kept and flagged). (symbol, date, column, flag, reason)
BAD_PRINTS = [
    ("VVIX", "2006-09-15", "close", "suspect", "59.52 between 81.93 and 80.97"),
    ("VVIX", "2006-11-13", "close", "suspect", "36.14 between 61.06 and 60.77"),
    ("VXD", "2021-07-13", "close", "error", "2.71 and low 2.67 between 14.86 and 15.51"),
    ("VXD", "2021-07-13", "low", "error", "2.67"),
    ("VXD", "2021-07-14", "open", "error", "2.71, carried from the bad close"),
    ("VXD", "2021-07-14", "low", "error", "2.71"),
    ("DSPX", "2018-02-08", "close", "error", "0.00"),
    ("BXY", "2013-03-11", "close", "error", "-26% and back next day, S&P 500 +0.3%"),
    ("PPUT3M", "2004-05-04", "close", "error", "+11% and back next day, S&P 500 +0.2%"),
    ("VXEEM", "2021-04-22", "close", "suspect", "53.51 between 20.16 and 19.42; FRED agrees"),
    ("VXEEM", "2021-04-22", "high", "suspect", "53.51"),
    ("VIX1Y", "2017-07-03", "close", "suspect", "13.31 between 17.12 and 17.02"),
    ("CLL", "2009-10-16", "close", "suspect", "-19.8% level break, S&P 500 -0.8%"),
    ("CLL", "2020-03-02", "close", "suspect", "+12.3%, S&P 500 +4.6%"),
    ("VIX1Y", "2018-12-03", "high", "suspect", "high 19.16 below low 19.81"),
    ("VIX6M", "2019-07-05", "high", "suspect", "high 15.87 below low 16.50"),
]


# Before these dates the file holds only scattered sample points, not a daily series: dropped, so
# that no one computes a "daily" return across a gap of months. PUT: factsheet "daily closing
# values beginning on January 03, 2007"; VVIX: last gap longer than a week ends 2006-08-16.
DAILY_FROM = {"PUT": "2007-01-03", "VVIX": "2006-08-16"}


def parse_index_csv(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    d["date"] = pd.to_datetime(d.pop("DATE"), format="%m/%d/%Y")
    if "CLOSE" in d.columns:
        d = d.rename(columns=str.lower)
    else:
        d = d.rename(columns={d.columns[0]: "close"})
        d["open"] = d["high"] = d["low"] = np.nan
    return d.set_index("date")[["open", "high", "low", "close"]].astype("float64")


def build_indices() -> None:
    raw = dataset_dir(IDX) / "raw"
    parts = []
    for f in sorted(raw.glob("*_History.csv")):
        d = parse_index_csv(f).sort_index()
        d["symbol"] = f.name.split("_")[0]
        parts.append(d)
    # VXO is not on Cboe's CDN; FRED's copy of Cboe's series (discontinued 2021-09-23)
    vxo = pd.read_csv(raw / "fred" / "VXOCLS.csv", na_values=["."])
    vxo = vxo.set_index(pd.to_datetime(vxo.iloc[:, 0]).rename("date")).iloc[:, [1]].dropna()
    vxo.columns = ["close"]
    vxo = vxo.reindex(columns=["open", "high", "low", "close"]).astype("float64")
    vxo["symbol"] = "VXO"
    parts.append(vxo)
    long = pd.concat(parts)
    weekend = long.index.day_of_week >= 5  # no index is computed on a weekend: dropped
    dropped = [(r.symbol, str(t.date()), "row", "dropped", "weekend date")
               for t, r in long[weekend].iterrows()]
    long = long[~weekend].copy()
    for sym, start in DAILY_FROM.items():
        sparse = (long.symbol == sym) & (long.index < pd.Timestamp(start))
        dropped.append((sym, start, "row", "dropped",
                        f"{int(sparse.sum())} scattered rows before this date"))
        long = long[~sparse]
    long["flag"] = ""
    for sym, date, col, flag, _ in BAD_PRINTS:
        m = (long.symbol == sym) & (long.index == pd.Timestamp(date))
        if not m.any():
            raise ValueError(f"listed bad print not found: {sym} {date}")
        long.loc[m, "flag"] = flag
        if flag == "error":
            long.loc[m, col] = np.nan
    save_clean(long, IDX, "indices")
    save_clean(pd.DataFrame(BAD_PRINTS + dropped,
                            columns=["symbol", "date", "column", "flag", "reason"]),
               IDX, "bad_prints")
    print("indices", len(long), long.symbol.nunique())


# ------------------------------------------------------------------------------ build: ETPs
def parse_yahoo_csv(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    d["date"] = pd.to_datetime(d.pop("Date").str[:10])
    d = d.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close",
                          "Adj Close": "adj_close", "Volume": "volume",
                          "Dividends": "dividend", "Stock Splits": "split"})
    cols = ["open", "high", "low", "close", "adj_close", "volume", "dividend", "split"]
    d = d.set_index("date")[cols].astype("float64").sort_index()
    d = d[d["close"].notna()]
    d["ret"] = (d["close"] + d["dividend"]) / d["close"].shift(1) - 1
    return d


def build_etps() -> None:
    parts = []
    for f in sorted((dataset_dir(ETP) / "raw" / "yahoo").glob("*.csv")):
        d = parse_yahoo_csv(f)
        d["ticker"] = f.stem
        parts.append(d)
    long = pd.concat(parts)
    save_clean(long, ETP, "etps")
    print("etps", len(long), long.ticker.nunique())


def build() -> None:
    build_indices()
    build_etps()
    build_futures()


if __name__ == "__main__":
    steps = sys.argv[1:] or ["download", "build"]
    for step in steps:
        {"download": download, "etps": etps, "build": build, "indices": build_indices,
         "etp_tables": build_etps, "futures": build_futures}[step]()
