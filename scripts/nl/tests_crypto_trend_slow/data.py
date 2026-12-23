"""Fetch functions of ``crypto_trend_slow``. Loading, day-stamp check, calendar and T-bill are the
parent's (``tests_crypto_trend.data``)."""

from __future__ import annotations

import pandas as pd
from tests_crypto_trend import data as parent

from tests_crypto_trend_slow import rule

WARMUP_DAYS = int(rule.SETTINGS["warmup_days"])
OTHER = rule.SETTINGS["other_coins"]
PARENT_COINS = ("BTC", "XBT", "ETH", *parent.OLD_COINS)


def cut_warmup(data: dict, dev_start, days: int = WARMUP_DAYS) -> dict:
    """``data`` from ``days`` calendar days before ``dev_start`` (the parent's development
    warm-up)."""
    first = pd.Timestamp(dev_start) - pd.Timedelta(days=days)
    return {"prices": data["prices"].loc[first:], "rf": data["rf"].loc[first:],
            "extra": {k: v.loc[first:] for k, v in data["extra"].items()}}


def dev_fetch(dev_start, *, report: dict | None = None):
    base = parent.make_fetch("main", report=report)

    def fetch(start, end) -> dict:
        return cut_warmup(base(start, end), dev_start)

    return fetch


def locked_fetch(*, report: dict | None = None):
    return parent.make_fetch("main", report=report)


def load_table() -> pd.DataFrame:
    """Kraken daily rows of every coin (date, coin, kind, dollar volume)."""
    return parent.loader_module("common").read_clean(
        "crypto", "kraken_daily")[["date", "coin", "kind", "dollar_volume"]]


def other_coins(table: pd.DataFrame) -> list[str]:
    """Coins outside the parent's ten with a first bar by ``listed_by`` and a median daily dollar
    volume in ``volume_year`` (calendar days, a missing day is 0) of at least the threshold.
    Reads nothing after ``volume_year``."""
    year = int(OTHER["volume_year"])
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    d = table[(table["kind"] == "coin") & ~table["coin"].isin(PARENT_COINS)
              & (table["date"] <= days[-1])]
    first = d.groupby("coin")["date"].min()
    listed = set(first[first <= pd.Timestamp(OTHER["listed_by"])].index)
    out = []
    for coin, g in d[(d["date"] >= days[0]) & d["coin"].isin(listed)].groupby("coin"):
        volume = g.set_index("date")["dollar_volume"].reindex(days).fillna(0.0)
        if volume.median() >= float(OTHER["min_median_dollar_volume"]):
            out.append(str(coin))
    return sorted(out)


def other_fetch(*, report: dict | None = None, table=None, daily=None, hourly=None, rates=None):
    """Fetch of ``other_kraken_coins``: all history from listing, day stamps checked per coin."""

    def fetch(start, end) -> dict:
        end = pd.Timestamp(end)
        coins = other_coins(load_table() if table is None else table)
        frames = {}
        for coin in coins:
            d = (daily or parent.load_daily)(coin, "kraken")
            d = d[d.index <= end]
            h = (hourly or parent.load_hourly)(coin, "kraken")
            h = h[parent._naive_utc(h.index) <= end + parent.DAY]
            checked = parent.assert_day_stamps(d, h)
            gap = d.index.to_series().diff().max()
            if report is not None:
                report[coin] = {"source": "kraken", **checked, "longest_gap_days": int(gap.days)}
            frames[coin] = d
        prices = parent.calendar_table(frames, "close")
        return {"prices": prices,
                "rf": parent.daily_rf((rates or parent.load_rates)(), prices.index),
                "extra": {"dollar_volume": parent.calendar_table(frames, "dollar_volume")}}

    return fetch
