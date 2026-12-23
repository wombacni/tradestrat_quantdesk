"""Data of mom_fill: the parent's daily panel (same loader and membership as
``scripts/research_momentum_rotation.py``), the Nasdaq crosses and three prices of each day from
the minute bars. ``fetch`` is what ``bench.guard`` calls. Nothing here computes a return.

Minute and cross prices are as traded; they are compared with ``close_raw`` of the same day only.
The raw bars never leave the store; the per-day extract is cached under ``nl_results``."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

from . import rule

sys.path.insert(0, str(rule.ROOT / "scripts"))

import research_momentum_rotation as RM  # noqa: E402

from quantdesk import minute_store, store  # noqa: E402

ID = "mom_fill"
TEAM = "wave4 mom_fill developer"
MINUTE_FIELDS = ("first_open", "px_signal", "px_fill")


def store_dir() -> Path:
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def day_prices(bars: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    """Per day from regular-session bars: ``first_open`` (open of the first bar), ``px_signal``
    (close of the last bar stamped up to close - 20 minutes, 15:40), ``px_fill`` (close of the
    first bar stamped close - 19 minutes or later, 15:41)."""
    day = bars.index.normalize()
    close = pd.Series(day, index=bars.index).map(sessions["close"])
    left = (close - bars.index.to_series()).dt.total_seconds() / 60.0
    early = bars[left >= rule.CONFIG["signal_minutes_before_close"]]
    late = bars[left <= rule.CONFIG["fill_minutes_before_close"]]
    return pd.DataFrame({
        "first_open": bars["open"].groupby(day).first(),
        "px_signal": early["close"].groupby(early.index.normalize()).last(),
        "px_fill": late["close"].groupby(late.index.normalize()).first(),
    })


def _relabel(frame: pd.DataFrame, columns) -> pd.DataFrame:
    """Store columns from minute-store labels (VTRS also from MYL)."""
    for mine, theirs in rule.CONFIG["store_label_to_minute_label"].items():
        if theirs in frame.columns:
            frame[mine] = frame[mine].combine_first(frame[theirs]) if mine in frame else \
                frame[theirs]
    return frame.reindex(columns=columns)


def minute_fields(columns, days: pd.DatetimeIndex, end) -> dict[str, pd.DataFrame]:
    cache = store_dir() / "nl_results" / ID / f"minute_days_{pd.Timestamp(end):%Y%m%d}.parquet"
    if cache.exists():
        long = pd.read_parquet(cache)
    else:
        sessions = minute_store.sessions(end=end)
        have = set(minute_store.tickers())
        back = rule.CONFIG["store_label_to_minute_label"]
        parts = []
        for label in sorted(({*columns} | {back.get(c, c) for c in columns}) & have):
            bars = minute_store.read_bars(label, end=end, adjusted=False)
            parts.append(day_prices(bars, sessions).rename_axis("date").reset_index()
                         .assign(ticker=label))
        long = pd.concat(parts, ignore_index=True)
        cache.parent.mkdir(parents=True, exist_ok=True)
        long.to_parquet(cache)
    return {f: _relabel(long.pivot(index="date", columns="ticker", values=f).reindex(days),
                        columns) for f in MINUTE_FIELDS}


def fetch(start, end) -> dict:
    """``{"prices", "rf", "extra"}`` up to ``end`` (the daily store's last day at most).
    ``prices``: adjusted closes of every member column of the period, and QQQ."""
    end = min(pd.Timestamp(end), pd.Timestamp(rule.CONFIG["data_end"]))
    d = RM.Data(rule.PARENT["strategies"][rule.CONFIG["book"]], rule.PARENT,
                str(end.date()))
    days = d.index
    columns = list(d.member.columns[d.member.loc["2018-04-01":].any()])
    member = d.member[columns]
    daily = store.read_daily(columns, fields=("open", "close_raw"))
    prices = d.close[columns].copy()
    prices["QQQ"] = d.bench_close["QQQ"]
    prices.index.name = "date"
    extra = {"member": member, "close_raw": daily["close_raw"].reindex(index=days,
                                                                      columns=columns),
             "store_open": daily["open"].reindex(index=days, columns=columns)}
    back = rule.CONFIG["store_label_to_minute_label"]
    wanted = sorted({*columns} | {back.get(c, c) for c in columns})
    crosses = minute_store.read_crosses(wanted, end=end, adjusted=False)
    for side in ("open", "close"):
        wide = crosses.pivot(index="date", columns="ticker", values=f"{side}_cross")
        extra[f"{side}_cross"] = _relabel(wide.reindex(days), columns)
    extra |= minute_fields(columns, days, end)
    for frame in extra.values():
        frame.index.name = "date"
    return {"prices": prices, "rf": d.rf.rename("rf"), "extra": extra}


def columns_of(panel) -> list[str]:
    return [c for c in panel.prices.columns if c != "QQQ"]


def check(panel) -> dict:
    """Coverage counts on member-days from the first rebalance on. Counts only."""
    cols = columns_of(panel)
    first = pd.Timestamp(rule.CONFIG["first_rebalance"])
    member = panel.extra["member"][cols].loc[first:].astype(bool)
    have = {k: panel.extra[k].loc[first:].notna() for k in
            ("close_raw", "close_cross", "open_cross", "first_open", "px_signal", "px_fill")}
    days = panel.prices.index
    reb = rule.schedule(days, last=min(pd.Timestamp(rule.CONFIG["last_rebalance"]), days[-1]))
    return {"first": str(days[0].date()), "last": str(days[-1].date()),
            "rebalances": int(len(reb)), "member_columns": len(cols),
            "member_days": int(member.to_numpy().sum()),
            "member_days_without": {k: int((member & ~v).to_numpy().sum())
                                    for k, v in have.items()},
            "duplicate_days": int(days.duplicated().sum()),
            "qqq_missing": int(panel.prices["QQQ"].loc[first:].isna().sum())}


def problems(checked: dict) -> list[str]:
    out = []
    if checked["duplicate_days"] or checked["qqq_missing"]:
        out.append("duplicate days or QQQ holes")
    for key, n in checked["member_days_without"].items():
        if n > 0.01 * checked["member_days"]:
            out.append(f"{key}: missing on {n} of {checked['member_days']} member-days")
    return out
