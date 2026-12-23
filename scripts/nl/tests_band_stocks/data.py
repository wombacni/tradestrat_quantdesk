"""Data of band_stocks: fetch functions for ``bench.guard``. No result of the rule is computed
here. Every read takes ``end``; minute bars come from ``quantdesk.minute_store``.

``fetch(start, end) -> {"prices", "rf", "extra"}``; ``start`` is ignored (the data begins May 2018
and is all warm-up). The per-name features are built once per end date and cached under
``<store>/nl_results/band_stocks/cache``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from tests_dip_overlay import data as dip

from quantdesk import minute_store, universes

from . import features

ID = "band_stocks"
SET_REP = "iwm_dia_2018_2026"
FUNDS = ("IWM", "DIA")
FIRST = features.CONFIG["data_from"]
store_dir = dip.store_dir


def intervals() -> pd.DataFrame:
    """Nasdaq-100 membership with the labels of the minute data."""
    out = universes.intervals("ndx100", store_dir()).copy()
    out["ticker"] = out["ticker"].replace({"VTRS": "MYL"})
    return out


def calendar(end) -> pd.DataFrame:
    s = minute_store.sessions(FIRST, end)
    index = pd.DatetimeIndex(s.index).as_unit("ns").rename("date")
    close = pd.DatetimeIndex(s["close"])
    return pd.DataFrame({"close_min": np.asarray(close.hour * 60 + close.minute)}, index=index)


def closes_of(cal: pd.DataFrame) -> pd.DataFrame:
    """date -> ``close`` as a timestamp, the form the rule code takes."""
    return pd.DataFrame(
        {"close": cal.index + pd.to_timedelta(cal["close_min"].to_numpy(), unit="min")},
        index=cal.index)


def name_inputs(name: str, first, end) -> tuple[pd.DataFrame, pd.Series, dict]:
    """(bars, closing crosses, distribution factors) of one ticker from ``first`` to ``end``."""
    bars = minute_store.read_bars(name, first, end)
    bars.index = pd.DatetimeIndex(bars.index).as_unit("ns")
    cross = minute_store.read_crosses([name], first, end)
    cross = pd.Series(cross["close_cross"].to_numpy(dtype=float),
                      index=pd.DatetimeIndex(cross["date"]).as_unit("ns"))
    events = minute_store.read_events([name], ["distribution"])
    events = events[events["date"] <= pd.Timestamp(end)]
    return bars, cross, {pd.Timestamp(d): float(f) for d, f in
                         zip(events["date"], events["factor"], strict=True)}


def member_table(names, index) -> pd.DataFrame:
    mask = universes.interval_mask(intervals(), index)
    return mask.reindex(columns=sorted(names), fill_value=False).rename_axis("date")


def members_between(first, end) -> list[str]:
    iv = intervals()
    live = iv[(iv["start"] <= pd.Timestamp(end))
              & (iv["end"].isna() | (iv["end"] > pd.Timestamp(first)))]
    return sorted(set(live["ticker"]))


def _build(names, end, cal: pd.DataFrame, member: pd.DataFrame | None) -> tuple:
    closes = closes_of(cal)
    days, checks = [], []
    for name in names:
        bars, cross, events = name_inputs(name, FIRST, end)
        if bars.empty:
            continue
        a, b = features.build_name(bars, cross, closes, events)
        if member is not None:                    # rows of member days are all the book uses
            inside = member[name]
            inside = inside.index[inside]
            a, b = a[a.index.isin(inside)], b[b.index.isin(inside)]
        days.append(a.assign(name=name))
        checks.append(b.assign(name=name))
    return pd.concat(days), pd.concat(checks)


def built(label: str, names, end, cal, member) -> tuple[pd.DataFrame, pd.DataFrame]:
    code = b"".join((Path(__file__).with_name(f)).read_bytes()
                    for f in ("features.py", "data.py"))
    code += (features.ROOT / "config" / "research" / "band_stocks.yaml").read_bytes()
    tag = f"{label}_{pd.Timestamp(end):%Y%m%d}_{hashlib.sha256(code).hexdigest()[:10]}"
    folder = store_dir() / "nl_results" / ID / "cache"
    paths = [folder / f"{tag}_{part}.parquet" for part in ("days", "checks")]
    if all(p.exists() for p in paths):
        return pd.read_parquet(paths[0]), pd.read_parquet(paths[1])
    days, checks = _build(names, end, cal, member)
    folder.mkdir(parents=True, exist_ok=True)
    days.to_parquet(paths[0])
    checks.to_parquet(paths[1])
    return days, checks


def fund_close(name: str, end, sessions: pd.DatetimeIndex) -> pd.Series:
    """Total-return close of a fund (ext/etf_daily); after its last day the price return of the
    minute data (closing cross, else last regular bar) continues it."""
    table = dip.read_until(dip.ext_file("etf_daily", "daily"), end,
                           (("ticker", "in", [name]), ("date", ">=", pd.Timestamp("2018-01-01"))))
    daily = pd.Series(table["adj_close"].to_numpy(dtype=float),
                      index=pd.DatetimeIndex(table.index).as_unit("ns"))
    out = daily.reindex(sessions)
    if out.index[-1] > daily.index[-1]:
        bars, cross, _ = name_inputs(name, daily.index[-1], end)
        last = bars["close"].groupby(bars.index.normalize()).last()
        price = cross.reindex(last.index).fillna(last)
        later = sessions[sessions > daily.index[-1]]
        step = price.reindex(sessions[sessions >= daily.index[-1]]).ffill().pct_change()
        out.loc[later] = daily.iloc[-1] * (1.0 + step.reindex(later)).cumprod()
    if out.isna().any():
        raise ValueError(f"{name}: {int(out.isna().sum())} session(s) without a daily close")
    return out


def fetch_main(start, end) -> dict:
    end = pd.Timestamp(end)
    cal = calendar(end)
    sessions = cal.index
    wanted = members_between(FIRST, end)
    have = set(minute_store.tickers())
    missing = [n for n in wanted if n not in have]
    if missing:
        raise ValueError(f"members without minute bars: {missing}")
    member = member_table(wanted, sessions)
    days, checks = built("main", wanted, end, cal, member)
    qqq = minute_store.read_bars("QQQ", FIRST, end)[["open", "high", "low", "close", "volume"]]
    qqq.index = pd.DatetimeIndex(qqq.index).as_unit("ns")
    prices = pd.DataFrame({"QQQ": fund_close("QQQ", end, sessions)}, index=sessions)
    return {"prices": prices, "rf": dip.tbill(end, sessions),
            "extra": {"days": days, "checks": checks, "member": member, "calendar": cal,
                      "qqq": qqq}}


def fetch_funds(start, end) -> dict:
    end = pd.Timestamp(end)
    cal = calendar(end)
    sessions = cal.index
    member = pd.DataFrame(True, index=sessions, columns=sorted(FUNDS))
    days, checks = built("funds", sorted(FUNDS), end, cal, None)
    prices = pd.DataFrame({n: fund_close(n, end, sessions) for n in FUNDS}, index=sessions)
    return {"prices": prices, "rf": dip.tbill(end, sessions),
            "extra": {"days": days, "checks": checks, "member": member, "calendar": cal}}
