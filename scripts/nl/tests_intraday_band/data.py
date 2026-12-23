"""Data of intraday_band: fetch functions for ``bench.guard`` and the data check. No result of
the rule is computed here. Minute bars go through ``quantdesk.store.read_intraday_1min`` with
``end`` (no later year file is opened); daily files are filtered in the read.

``fetch(start, end) -> {"prices", "rf", "extra": {"bars", "closes"}}``; ``start`` is ignored.
US: ``prices`` are total-return closes of SPY and QQQ (ext/etf_daily) from ``daily_from``.
DAX: ``prices`` are the closes of the last minute bar of each session.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_dip_overlay import data as dip

from quantdesk import store

from . import rule

ID = "intraday_band"
SET_DAX = "dax_cfd_2013_2026"
US = ("SPY", "QQQ")
DAX = "^GDAXI"
store_dir = dip.store_dir


def minute_bars(symbols, end) -> pd.DataFrame:
    parts = {}
    for symbol in symbols:
        x = store.read_intraday_1min(symbol, end=end, store=store_dir())
        if x.empty:
            raise ValueError(f"no minute bars for {symbol}")
        x = x[list(rule.FIELDS)]
        x.index = pd.DatetimeIndex(x.index).as_unit("ns")
        parts[symbol] = x
    return pd.concat(parts, names=["symbol", "time"]).sort_index()


def session_days(bars: pd.DataFrame) -> pd.DatetimeIndex:
    return bars.index.get_level_values("time").normalize().unique().sort_values()


def fetch_main(start, end) -> dict:
    end = pd.Timestamp(end)
    table = dip.read_until(dip.ext_file("etf_daily", "daily"), end,
                           (("ticker", "in", list(US)),
                            ("date", ">=", pd.Timestamp(rule.CONFIG["daily_from"]))))
    table["ticker"] = table["ticker"].astype(str)
    sessions = pd.DatetimeIndex(sorted(set(table.index)))
    prices = dip._wide(table, "ticker", US, "adj_close", sessions)
    bars = minute_bars(US, end)
    days = session_days(bars)
    if len(days.difference(sessions)):
        raise ValueError(f"minute sessions without a daily close: {days.difference(sessions)[:5]}")
    return {"prices": prices, "rf": dip.tbill(end, sessions),
            "extra": {"bars": bars, "closes": dip.us_closes(days)}}


def fetch_dax(start, end) -> dict:
    end = pd.Timestamp(end)
    bars = minute_bars((DAX,), end)
    days = session_days(bars)
    last = bars.loc[DAX]["close"].groupby(bars.loc[DAX].index.normalize()).last()
    prices = pd.DataFrame({DAX: last.to_numpy()}, index=days)
    closes = pd.Series(days + pd.Timedelta(rule.CONFIG["dax"]["close"] + ":00"), index=days,
                       name="close")
    return {"prices": prices, "rf": dip.tbill(end, days),
            "extra": {"bars": bars, "closes": closes}}


def check(panel, names, opening: str) -> dict:
    """Coverage and consistency of the minute bars inside the window: no number of the rule."""
    bars, closes = panel.extra["bars"], panel.extra["closes"]
    out = {"window": [str(panel.eval_start.date()), str(panel.eval_end.date())]}
    start = rule.minutes_of(opening)
    shared = None
    for name in names:
        x = bars.loc[name]
        x = x[(x.index >= panel.eval_start) & (x.index < panel.eval_end + pd.Timedelta(days=1))]
        day = x.index.normalize()
        size = x.groupby(day).size()
        close = closes.reindex(size.index)
        expected = (close.dt.hour * 60 + close.dt.minute - start).astype(int)
        first = x.groupby(day).head(1).index
        inside = panel.prices.loc[panel.eval_start:panel.eval_end].index
        out[name] = {
            "sessions": len(size),
            "early_closes": int((expected < expected.max()).sum()),
            "full_sessions_with_every_minute": int((size == expected).sum()),
            "missing_minutes": int((expected - size).clip(lower=0).sum()),
            "fewest_bars_on_a_full_day": int(size[expected == expected.max()].min()),
            "bars_after_the_scheduled_close": int(
                (x.index + pd.Timedelta(minutes=1) > pd.DatetimeIndex(closes.reindex(day))).sum()),
            "sessions_without_the_opening_bar": int(
                (np.asarray(first.hour * 60 + first.minute) != start).sum()),
            "non_positive_prices": int((x[["open", "high", "low", "close"]] <= 0).sum().sum()),
            "nan_values": int(x.isna().sum().sum()),
            "zero_volume_bars": int((x["volume"] == 0).sum()),
            "zero_volume_share_by_year": {str(k): round(float(s), 4) for k, s in
                                          (x["volume"] == 0).groupby(x.index.year).mean().items()},
            "daily_sessions_without_minute_bars": len(inside.difference(size.index)),
        }
        shared = size.index if shared is None else shared
        out["same_sessions"] = bool(shared.equals(size.index))
    return out


def raw_close_gap(panel, end) -> dict:
    """Median absolute difference between the last minute bar and the official close, bp."""
    table = dip.read_until(dip.ext_file("etf_daily", "daily"), end, (("ticker", "in", list(US)),))
    table["ticker"] = table["ticker"].astype(str)
    out = {}
    for name in US:
        last = panel.extra["bars"].loc[name]["close"]
        last = last.groupby(last.index.normalize()).last()
        daily = table.loc[table["ticker"] == name, "close"].reindex(last.index)
        out[name] = float((last / daily - 1.0).abs().median() * 1e4)
    return out


def problems(checked: dict, names) -> list[str]:
    found = []
    for name in names:
        row = checked[name]
        for key in ("bars_after_the_scheduled_close", "non_positive_prices", "nan_values"):
            if row[key]:
                found.append(f"{name}: {key} = {row[key]}")
    if not checked.get("same_sessions", True):
        found.append("the instruments have different sessions")
    return found
