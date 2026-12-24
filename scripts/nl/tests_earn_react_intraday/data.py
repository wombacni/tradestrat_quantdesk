"""Data of earn_react_intraday: the fetch function for ``bench.guard``. Every read takes ``end``
and keeps only events whose day 1 is on or before it. No result of the rule is computed here.

``fetch(start, end) -> {"prices", "rf", "extra"}``. ``extra``:

    events   one row per event the parent bought (``date`` = day 1), with the identity inputs
    bars     regular-session minute bars of day 1 of the events (``date``, event, minute, close)
    spy      SPY regular-session minute closes of the days 1 (``date``, minute, close)
    taken    the parent's trades (``date`` = entry day, cell, event)
    book     the parent's daily books, averaged and per hold (excess, excess_2x)
    path_missing  the files of the event windows that are not there
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_dip_overlay import data as dip
from tests_earn_reaction import data as parent

from quantdesk import minute_store

from . import rule

ID = "earn_react_intraday"
FIRST = "2018-05-01"
COLS = ["ts_event", "close", "volume", "symbol"]


def store_dir():
    return dip.store_dir()


def parent_dir():
    return store_dir() / "nl_results" / "earn_reaction"


def raw_dir():
    return store_dir() / "ext" / "databento" / "raw" / "earn_events"


def parts(end) -> list[str]:
    """The parent's files by period: development to 2018, the locked read from 2019."""
    return ["dev"] if pd.Timestamp(end) < pd.Timestamp("2019-01-01") else ["dev", "locked"]


def taken_trades(end) -> pd.DataFrame:
    """The parent's taken trades with day 0 from FIRST and entry (day 1) on or before ``end``.
    No return column is read."""
    out = []
    for part in parts(end):
        t = pd.read_parquet(parent_dir() / f"{part}_cells_trades.parquet",
                            columns=["cell", "id", "symbol", "entry_date"],
                            filters=[("entry_date", "<=", f"{pd.Timestamp(end):%Y-%m-%d}~")])
        t["date"] = pd.to_datetime(t["entry_date"]).astype("datetime64[ns]")
        if part == "dev":
            t = t[t["date"] < "2019-01-01"]
        else:
            t = t[t["date"] >= "2019-01-01"]
        out.append(t)
    t = pd.concat(out, ignore_index=True)
    t["cik"] = t["id"].str.split(":").str[0]
    t["day0"] = pd.to_datetime(t["id"].str.split(":").str[1]).astype("datetime64[ns]")
    keep = (t["day0"] >= FIRST) & (t["date"] <= pd.Timestamp(end))
    return t[keep].drop(columns="entry_date").reset_index(drop=True)


def releases_of(events: pd.DataFrame, end) -> pd.DataFrame:
    """Accession and announcement session of each event."""
    out = []
    for part in parts(end):
        out.append(pd.read_parquet(parent_dir() / f"{part}_features.parquet",
                                   columns=["available", "cik", "accession"],
                                   filters=[("available", "<=", pd.Timestamp(end))]))
    f = pd.concat(out).drop_duplicates(["cik", "available"], keep="last")
    cal = parent._calendar_all()[["accession", "session"]].drop_duplicates("accession")
    f = f.merge(cal, on="accession", how="left")
    return events.merge(f, left_on=["cik", "day0"], right_on=["cik", "available"], how="left",
                        validate="1:1").drop(columns="available")


def raw_closes(events: pd.DataFrame, end) -> pd.DataFrame:
    """raw0, raw1 (the parent's series, prices as traded) and whether a split of the set is
    recorded on day 1."""
    prefix = "S:"
    series = events["symbol"].to_numpy(dtype=object)
    in_set = sorted({s[len(prefix):] for s in series if s.startswith(prefix)})
    frames = {}
    if in_set:
        rows = parent.read_set(in_set, FIRST, end)
        for name, group in rows.groupby("symbol"):
            frames[prefix + name] = group.set_index("date")["close"]
    for name in sorted({s for s in series if not s.startswith(prefix)}):
        table = parent.read_store(name, end)
        if table is not None:
            frames[name] = table["close_raw"]
    splits, _ = parent.set_actions(end) if in_set else ({}, {})
    raw = np.full((len(events), 2), np.nan)
    split = np.zeros(len(events), bool)
    for i, row in enumerate(events.itertuples()):
        s = frames.get(row.symbol)
        if s is not None:
            s = s[~s.index.duplicated()]
            raw[i] = [s.get(row.day0, np.nan), s.get(row.date, np.nan)]
        if row.symbol.startswith(prefix):
            table = splits.get(row.symbol[len(prefix):])
            split[i] = table is not None and row.date in table.index
    return events.assign(raw0=raw[:, 0], raw1=raw[:, 1], split=split)


def calendar(end) -> pd.DataFrame:
    s = minute_store.sessions(FIRST, end)
    index = pd.DatetimeIndex(s.index).as_unit("ns").rename("date")
    close = pd.DatetimeIndex(s["close"])
    return pd.DataFrame({"close_min": np.asarray(close.hour * 60 + close.minute)}, index=index)


def regular(frame: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Raw vendor rows (``ts_event`` UTC) -> regular session bars: date, minute, symbol, close."""
    local = pd.DatetimeIndex(pd.to_datetime(frame["ts_event"], utc=True)) \
        .tz_convert("America/New_York").tz_localize(None).as_unit("ns")
    out = pd.DataFrame({"date": local.normalize(),
                        "minute": np.asarray(local.hour * 60 + local.minute),
                        "symbol": frame["symbol"].to_numpy(),
                        "close": frame["close"].to_numpy(dtype=float)})
    close_min = cal["close_min"].reindex(out["date"]).to_numpy(dtype=float)
    keep = (out["minute"].to_numpy() >= 9 * 60 + 30) & (out["minute"].to_numpy() < close_min)
    return out[keep].sort_values(["date", "symbol", "minute"], kind="stable") \
        .reset_index(drop=True)


def event_bars(events: pd.DataFrame, cal: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, list]:
    """(day-1 bars with the event's number, last regular close of day 0 per event, days without
    a file)."""
    bars, last0, missing = [], pd.Series(np.nan, index=events.index), []
    for day0, group in events.groupby("day0"):
        path = raw_dir() / f"{day0:%Y-%m-%d}.csv"
        if not path.exists():
            missing.append(str(day0.date()))
            continue
        raw = pd.read_csv(path, usecols=COLS, dtype={"symbol": str}, keep_default_na=False)
        table = regular(raw[raw["symbol"].isin(set(group["ticker"]))], cal)
        by = {key: part for key, part in table.groupby(["date", "symbol"])}
        for i, row in group.iterrows():
            first = by.get((day0, row["ticker"]))
            if first is not None:
                last0.loc[i] = first["close"].iloc[-1]
            second = by.get((row["date"], row["ticker"]))
            if second is not None:
                bars.append(second.assign(event=i))
    table = pd.concat(bars, ignore_index=True) if bars else pd.DataFrame(
        columns=["date", "minute", "symbol", "close", "event"])
    return table[["date", "event", "minute", "close"]], last0, missing


def spy_bars(days: pd.DatetimeIndex, end) -> pd.DataFrame:
    bars = minute_store.read_bars("SPY", FIRST, end)
    index = pd.DatetimeIndex(bars.index).as_unit("ns")
    out = pd.DataFrame({"date": index.normalize(),
                        "minute": np.asarray(index.hour * 60 + index.minute),
                        "close": bars["close"].to_numpy(dtype=float)})
    return out[out["date"].isin(days)].reset_index(drop=True)


def parent_books(end) -> pd.DataFrame:
    """The parent's daily books: date x (book, column) with excess and excess_2x."""
    out = []
    for part in parts(end):
        table = pd.read_parquet(parent_dir() / f"{part}_cells_daily.parquet",
                                filters=[("date", "<=", pd.Timestamp(end))])
        early = table.index < pd.Timestamp("2019-01-01")
        out.append(table[early if part == "dev" else ~early])
    table = pd.concat(out)
    table = table[table.index >= pd.Timestamp(FIRST)]
    keep = table.columns.get_level_values(1).isin(["excess", "excess_2x"])
    table = table.loc[:, keep]
    table.columns = [f"{a}|{b}" for a, b in table.columns]
    table.index = pd.DatetimeIndex(table.index).as_unit("ns")
    table.index.name = "date"
    return table


def fetch(start, end) -> dict:
    """``start`` is ignored: events begin in May 2018."""
    end = pd.Timestamp(end)
    cal = calendar(end)
    sessions = cal.index
    taken = taken_trades(end)
    events = taken.drop_duplicates("id")[["id", "cik", "day0", "date", "symbol"]] \
        .sort_values(["day0", "id"]).reset_index(drop=True)
    events = releases_of(events, end)
    events["ticker"] = events["symbol"].str.removeprefix("S:")
    events = raw_closes(events, end)
    events["close_min"] = cal["close_min"].reindex(events["date"]).to_numpy()
    after = dict(zip(sessions[:-1], sessions[1:], strict=True))
    events["next_session"] = [after.get(d) == e for d, e in
                              zip(events["day0"], events["date"], strict=True)]
    bars, events["last0"], missing = event_bars(events, cal)
    number = dict(zip(events["id"], events.index, strict=True))
    taken = taken.assign(event=taken["id"].map(number))[["date", "cell", "event"]]
    spy_daily = parent.read_store("SPY", end)["close"]
    spy_daily.index = pd.DatetimeIndex(spy_daily.index).as_unit("ns")
    prices = pd.DataFrame({"SPY": spy_daily.reindex(sessions)}, index=sessions)
    if prices["SPY"].isna().any():
        raise ValueError(f"SPY: {int(prices['SPY'].isna().sum())} session(s) without a close")
    days1 = pd.DatetimeIndex(sorted(events["date"].unique()))
    keep = ["date", "id", "day0", "symbol", "ticker", "session", "close_min", "raw0", "raw1",
            "split", "last0", "next_session"]
    return {"prices": prices, "rf": dip.tbill(end, sessions),
            "extra": {"events": events[keep].set_index("date"),
                      "bars": bars.set_index("date"),
                      "spy": spy_bars(days1, end).set_index("date"),
                      "taken": taken.set_index("date"),
                      "book": parent_books(end),
                      "missing_files": pd.DataFrame(
                          {"date": pd.to_datetime(missing).astype("datetime64[ns]")})}}


__all__ = ["ID", "FIRST", "fetch", "rule"]
