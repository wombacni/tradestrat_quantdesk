"""Data of orb_in_play: fetch functions for ``bench.guard`` and the data check.

The minute bars of 180 names do not fit a panel. ``fetch_*`` therefore reads one name at a time
(``quantdesk.minute_store``, never past ``end``), runs ``rule.name_days`` and hands the guard one
row per name and session (``extra["names"]``); no return of a book is computed here.

``prices``: total-return levels of SPY (ext/etf_daily, the last days from the Arca closing
cross) and MEMBERS, the equal-weighted index members of the day, close to close. A member's daily
return is that of the daily store (dividends included) where it lies within ``max_store_gap`` of
the closing-cross return, else the closing-cross return, both with spin-offs added back.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_dip_overlay import data as dip

from quantdesk import minute_store, universes
from quantdesk import store as quant_store

from . import rule

ID = "orb_in_play"
SET_FUNDS = "funds_iwm_dia"
FUNDS = ("IWM", "DIA")
RENAMED = {"VTRS": "MYL"}       # label of the membership -> label of the minute store
store_dir = dip.store_dir


def members(days: pd.DatetimeIndex) -> pd.DataFrame:
    """date x ticker, point in time, WITHOUT the price condition of ``universes.membership``
    (which would drop members that have no file in the daily store)."""
    ivs = universes.intervals("ndx100", store_dir()).replace({"ticker": RENAMED})
    mask = universes.interval_mask(ivs, days)
    mask = mask.loc[:, mask.any()]
    lost = sorted(set(mask.columns) - set(minute_store.tickers(store_dir())))
    if lost:
        raise ValueError(f"members without minute bars: {lost}")
    return mask


def distributions(ticker: str, end) -> dict:
    x = minute_store.read_events([ticker], ["distribution"], store_dir())
    return {d: float(f) for d, f in zip(x["date"], x["factor"], strict=True)
            if d <= pd.Timestamp(end)}


def raw_name(ticker: str, begin, end) -> tuple[pd.DataFrame, pd.Series]:
    bars = minute_store.read_bars(ticker, begin, end, store=store_dir())
    x = minute_store.read_crosses([ticker], begin, end, store=store_dir())
    return bars, x.set_index("date")["close_cross"].astype(float)


def cross_returns(ticker: str, crosses: pd.DataFrame, end) -> pd.Series:
    """Close-to-close return from the adjusted closing crosses, spin-offs added back; none across
    a change of company."""
    x = crosses[crosses["ticker"] == ticker].set_index("date")
    price = x["close_cross"].astype(float)
    r = price / price.shift(1) - 1.0
    for day, factor in distributions(ticker, end).items():
        if day in r.index:
            r[day] = (1.0 + r[day]) * factor - 1.0
    return r.where(x["segment"] == x["segment"].shift(1))


def member_returns(mask: pd.DataFrame, begin, end) -> tuple[pd.DataFrame, dict]:
    days = mask.index
    crosses = minute_store.read_crosses(list(mask.columns), begin, end, store=store_dir())
    crossed = pd.DataFrame({t: cross_returns(t, crosses, end) for t in mask}).reindex(days)
    have = [t for t in mask if t in set(quant_store.list_daily(store_dir()))]
    close = quant_store.read_daily(have, start=begin or days[0], fields=("close",),
                                   store=store_dir())["close"].loc[:pd.Timestamp(end)]
    daily = close.reindex(days).pct_change(fill_method=None).reindex(columns=mask.columns)
    near = (daily - crossed).abs() <= rule.CONFIG["members"]["max_store_gap"]
    out = daily.where(near, crossed)
    inside = mask & crossed.notna()
    return out.where(mask), {
        "member_days": int(mask.sum().sum()),
        "from_daily_store": int((near & mask).sum().sum()),
        "from_cross_only": int((~near & inside).sum().sum()),
        "store_return_rejected": int((daily.notna() & ~near & inside).sum().sum()),
        "without_return": int((mask & out.isna()).sum().sum())}


def fund_levels(names, days: pd.DatetimeIndex, end) -> pd.DataFrame:
    table = dip.read_until(dip.ext_file("etf_daily", "daily"), end,
                           (("ticker", "in", list(names)), ("date", ">=", days[0])))
    table["ticker"] = table["ticker"].astype(str)
    daily = dip._wide(table, "ticker", names, "adj_close", days).pct_change(fill_method=None)
    crosses = minute_store.read_crosses(list(names), days[0], end, store=store_dir())
    crossed = pd.DataFrame({n: cross_returns(n, crosses, end) for n in names}).reindex(days)
    r = daily.where(daily.notna(), crossed)
    if r.iloc[1:].isna().any().any():
        raise ValueError(f"fund without a daily return: {r.iloc[1:].isna().sum().to_dict()}")
    return (1.0 + r.fillna(0.0)).cumprod() * 100.0


def _names(tickers, sessions, begin, end, mask=None) -> pd.DataFrame:
    parts = []
    for t in tickers:
        bars, crosses = raw_name(t, begin, end)
        if bars.empty:
            continue
        x = rule.name_days(bars, sessions, crosses, distributions(t, end))
        x.insert(1, "ticker", t)
        x["member"] = True if mask is None else mask[t].reindex(x["date"]).to_numpy()
        parts.append(x)
    return pd.concat(parts, ignore_index=True).sort_values(["date", "ticker"], ignore_index=True)


def _calendar(begin, end) -> pd.DataFrame:
    sessions = minute_store.sessions(begin, end, store_dir())
    sessions.index = pd.DatetimeIndex(sessions.index).as_unit("ns")
    return sessions


def _fetch_members(begin, end) -> dict:
    end = pd.Timestamp(end)
    sessions = _calendar(begin, end)
    days = sessions.index
    mask = members(days)
    returns, counts = member_returns(mask, begin, end)
    prices = fund_levels(("SPY",), days, end)
    prices["MEMBERS"] = (1.0 + returns.mean(axis=1).fillna(0.0)).cumprod() * 100.0
    names = _names(mask.columns, sessions, begin, end, mask)
    return {"prices": prices, "rf": dip.tbill(end, days),
            "extra": {"names": names, "counts": pd.DataFrame([counts])}, "static": ("counts",)}


def fetch_dev(start, end) -> dict:
    return _fetch_members(None, end)


def fetch_locked(start, end) -> dict:
    return _fetch_members(rule.CONFIG["locked_load_from"], end)


def fetch_funds(start, end) -> dict:
    end = pd.Timestamp(end)
    sessions = _calendar(None, end)
    prices = fund_levels(("SPY", *FUNDS), sessions.index, end)
    return {"prices": prices, "rf": dip.tbill(end, sessions.index),
            "extra": {"names": _names(FUNDS, sessions, None, end)}}


def probe_raw(names, begin, end) -> dict:
    return {t: raw_name(t, begin, end) for t in names}


# -------------------------------------------------------------------------------- data check
def check(panel) -> dict:
    """Coverage inside the window: no number of the rule."""
    x = panel.extra["names"]
    x = x[(x["date"] >= panel.eval_start) & (x["date"] <= panel.eval_end) & x["member"]]
    start = first_day(panel)
    y = x[x["date"] >= start]
    days = panel.prices.loc[start:panel.eval_end].index
    ok = rule.eligible(y)
    split = y.groupby("ticker")["split_factor"].diff().fillna(0.0) != 0
    out = {"window": [str(days[0].date()), str(days[-1].date())], "sessions": len(days),
           "member_days_with_bars": len(y), "members_a_day": float(len(y) / len(days)),
           "ready_share": float(y["ready"].mean()), "eligible_share": float(ok.mean()),
           "fewest_eligible_a_day": int(ok.groupby(y["date"]).sum().reindex(days).min()),
           "sessions_without_names": len(days.difference(pd.DatetimeIndex(y["date"].unique()))),
           "closing_cross_missing": int(y["cross_missing"].sum()),
           "rel_volume_median": float(y.loc[ok, "rel_volume"].median()),
           "rel_volume_above_1": float((y.loc[ok, "rel_volume"] >= 1).mean()),
           "rel_volume_above_2": float((y.loc[ok, "rel_volume"] >= 2).mean()),
           "rel_volume_on_split_days": sorted(
               round(float(v), 2) for v in y.loc[split & ok, "rel_volume"]),
           "atr_share_of_price_median": float((y["atr_raw"] / y["prev_close_raw"]).median())}
    if "counts" in panel.extra:
        out["member_returns"] = {k: int(v) for k, v in panel.extra["counts"].iloc[0].items()}
    return out


def first_day(panel) -> pd.Timestamp:
    """The first session of the window with a ready member (14 earlier sessions exist)."""
    x = panel.extra["names"]
    return x.loc[x["ready"] & x["member"] & (x["date"] >= panel.eval_start), "date"].min()


def problems(checked: dict) -> list[str]:
    found = []
    if checked["sessions_without_names"]:
        found.append("sessions without any name")
    if checked["ready_share"] < 0.95:
        found.append(f"only {checked['ready_share']:.3f} of the name-days are ready")
    if any(v > 8 for v in checked["rel_volume_on_split_days"]):
        found.append("relative volume above 8 on a split day: is the volume split-adjusted?")
    if checked.get("member_returns", {}).get("without_return", 0) > 200:
        found.append("many member-days without a return")
    if not np.isfinite(checked["rel_volume_median"]):
        found.append("no relative volume")
    return found
