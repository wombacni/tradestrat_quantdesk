"""Data of ath_trend: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository
(store, delisted set, Yahoo: no redistribution).

* :func:`fetch` - development and locked period. S&P 500 members from
  ``tests_ndx_leaders.stock_join.joined_panel`` (imported: store prices with the corrections of
  ``mom_div``, the delisted set for member intervals without a store file, second share classes
  without a member flag), with open, high and low on the adjusted basis; then rule R2 of
  ``learned_weights_v2`` (imported), whose factor is applied to the bars as well. SPY from
  ``ext/etf_daily``; rf from DTB3. Extras: ``member``, ``close_raw``, ``open``, ``high``, ``low``,
  ``factors`` (statistics only).
* :func:`fetch_intl` - ``five_foreign_indices``: the five indices of ``ext/intl_stocks`` on the
  union of their calendars, instruments ``<country>:<ticker>``, a hole of more than 20 sessions
  starts a new series (as in ``tech_momentum``); extras: bars, ``member``, ``session`` (is the
  country's exchange open), ``month_end``, ``cash`` (local call money).
"""

from __future__ import annotations

import loaders_xasset as xa
import numpy as np
import pandas as pd
import yaml
from tests_learned_weights import data as lw
from tests_learned_weights_v2 import data as lw2
from tests_mom_div import nyse_calendar
from tests_ndx_leaders import intl_loader, stock_join

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

store_dir = lw.store_dir
SEP = lw.SEP
FOREIGN = rule.CONFIG["foreign"]
SECOND_CLASSES = tuple(pair[1] for pair in yaml.safe_load(
    (rule.ROOT / "config" / "research" / "ndx_leaders.yaml").read_text())["share_classes"])
#: what the last call of :func:`fetch` knew about its join: dates and counts, never a price
LAST_JOIN: dict = {}


def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period)."""
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel("sp500", end, root=store_dir(), with_bars=True,
                                     drop_labels=SECOND_CLASSES)
    days = joined.close.index
    dollar = lw.traded_dollar_volume(joined, end)
    prices, listed = lw2.apply_r2(joined.close, dollar, joined.jumps)
    factor = (prices / joined.close).where(joined.close.notna(), 1.0)
    bars = {key: joined.bars[key] * factor for key in ("open", "high", "low")}
    fund = xa.load_etf_panel("adj_close", [rule.BENCH], end=str(end.date())).reindex(days)
    if rule.BENCH in prices.columns:
        raise ValueError(f"{rule.BENCH} is also a member column")
    prices = prices.copy()
    prices[rule.BENCH] = fund[rule.BENCH]
    rf = tbill_daily(quant_store.read_rates(store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    LAST_JOIN.clear()
    LAST_JOIN.update(end=end, sources=joined.sources, jumps=joined.jumps,
                     missing=joined.missing, r2=listed)
    return {"prices": prices, "rf": rf,
            "extra": {"member": joined.member, "close_raw": joined.close_raw, **bars,
                      "factors": lw.factors(end)}}


def planned_calendar(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The NYSE's planned sessions over the data and two months beyond (dates only)."""
    return nyse_calendar.planned_sessions(days[0], days[-1] + pd.Timedelta(days=62))


# ----------------------------------------------------------------------------- foreign panel
def assemble_intl(parts: dict, holes: pd.DataFrame, end) -> dict:
    """``{country: {close, open, high, low, spells, calendar, full_calendar, cash}}`` to one
    guard dict on the union of the calendars."""
    end = pd.Timestamp(end)
    days = pd.DatetimeIndex(sorted(set().union(*[set(p["calendar"]) for p in parts.values()])),
                            name="date")
    days = days[days <= end]
    frames: dict[str, list] = {k: [] for k in ("close", "open", "high", "low", "member")}
    session, last, cash, country = {}, {}, {}, {}
    for code, part in parts.items():
        own = pd.DatetimeIndex(part["calendar"])
        own = own[own <= end]
        names = list(part["close"].columns)
        flags = lw.member_frame(part["spells"], own, names)
        close = part["close"].reindex(index=own, columns=names)
        pieces = {}
        for key in ("open", "high", "low"):
            c, bar, member = lw.split_at_holes(
                close, part[key].reindex(index=own, columns=names), flags,
                int(FOREIGN["hole_sessions"]))
            pieces[key] = bar
        labels = [f"{code}{SEP}{t}" for t in c.columns]
        country |= dict.fromkeys(labels, code)
        for key, table in (("close", c), ("member", member), *pieces.items()):
            fill = {"fill_value": False} if key == "member" else {}
            frames[key].append(table.reindex(days, **fill).set_axis(labels, axis=1))
        session[code] = pd.Series(days.isin(own), index=days)
        ends = rule.month_end_rows(days, pd.DatetimeIndex(part["full_calendar"]))
        last[code] = pd.Series(np.isin(np.arange(len(days)), ends), index=days)
        cash[code] = part["cash"].reindex(days)
    wide = {k: pd.concat(v, axis=1) for k, v in frames.items()}
    for table in wide.values():
        table.index.name = "date"
    money = pd.DataFrame(cash, index=days)
    rf = money.mean(axis=1).fillna(0.0).rename("rf")      # equal mean of the local call money
    rf.index.name = "date"
    return {"prices": wide["close"], "rf": rf,
            "extra": {"open": wide["open"], "high": wide["high"], "low": wide["low"],
                      "member": wide["member"], "session": pd.DataFrame(session, index=days),
                      "month_end": pd.DataFrame(last, index=days), "cash": money,
                      "country": pd.Series(country, name="country"), "holes": holes},
            "static": ["country", "holes"]}


def fetch_intl(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    stop = str(pd.Timestamp(end).date())
    parts = {}
    for code in FOREIGN["countries"]:
        parts[code] = {key: intl_loader.load_intl_panel(key, code, None, stop)
                       for key in ("close", "open", "high", "low")}
        parts[code] |= {"spells": intl_loader.load_intl_membership(code),
                        "calendar": intl_loader.load_intl_calendar(code, None, stop),
                        "full_calendar": intl_loader.load_intl_calendar(code),
                        "cash": intl_loader.load_intl_cash(code, None, stop)}
    return assemble_intl(parts, lw.cut_holes(intl_loader.load_intl_holes(), end), end)


# --------------------------------------------------------------------------------- data check
def bar_check(market: rule.Market, prep: rule.Prep) -> dict:
    """Counts on the member days: bars present and in order, what R1 carries, who can signal.
    No price and no return leaves this function."""
    has, member = prep.has, market.member
    live = has & member
    high, low, close = market.high, market.low, market.close
    with np.errstate(invalid="ignore"):
        both = live & np.isfinite(high) & np.isfinite(low)
        inverted = both & (high < low * (1 - 1e-9))
        outside = both & ((close > high * (1 + 1e-4)) | (close < low * (1 - 1e-4)))
        step = np.abs(close[1:] / close[:-1] - 1.0)
    years = {}
    for year in sorted(set(market.days.year)):
        rows = np.flatnonzero(market.days.year == year)
        t = rows[-1]
        years[str(year)] = {
            "member_columns": int(member[t].sum()), "with_close": int(live[t].sum()),
            "can_signal": int(prep.drawable[t].sum()),
            "can_signal_from_delisted_set": int((prep.drawable[t] & market.carried).sum()),
            "signals_in_year": int(prep.signal[rows].sum())}
    first = np.flatnonzero(prep.signal.any(axis=1))
    return {
        "member_days_with_close": int(live.sum()),
        "member_days_without_close": int((member & ~has).sum()),
        "without_high_or_low": int((live & ~both).sum()),
        "high_below_low": int(inverted.sum()), "close_outside_high_low": int(outside.sum()),
        "eligible_days_without_atr": int((prep.eligible & ~prep.drawable).sum()),
        "day_moves_above_40_percent_on_member_days": int(((step > 0.40) & member[1:]).sum()),
        "non_positive_prices": int((np.nan_to_num(close, nan=1.0) <= 0).sum()),
        "first_signal": None if not len(first) else str(market.days[first[0]].date()),
        "signal_days_total": int(prep.signal.sum()),
        "columns": {"store": int((~market.carried).sum()),
                    "delisted_set": int(market.carried.sum())},
        "year_ends": years}


def check(panel, join: dict | None = None) -> dict:
    """The data check of the US panel (protocol section 7, as far as it is this test's to make:
    the store audit and the data sheet of the delisted set hold the checks of the sources)."""
    market = rule.us_market(panel)
    prep = rule.prepare(market)
    bench = panel.prices[rule.fund(panel.prices.columns)]
    out = {"sessions": lw.session_check(panel.prices.index), "bars": bar_check(market, prep),
           "bench_missing_days": int(bench.isna().sum()),
           "rf_mean_a_year": float(panel.rf.mean() * 252)}
    if join:
        out["rule_r2"] = [{**one, "date": str(pd.Timestamp(one["date"]).date())}
                          for one in join.get("r2", [])]
        out["member_labels_without_series"] = int(join["missing"]["label"].nunique())
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    s, b = checked["sessions"], checked["bars"]
    for key in ("planned_but_absent", "dates_outside_calendar"):
        if s[key]:
            out.append(f"sessions: {key} {s[key][:5]}")
    if s["duplicates"]:
        out.append("duplicate dates")
    if checked["bench_missing_days"]:
        out.append(f"the index fund has no price on {checked['bench_missing_days']} days")
    if b["high_below_low"] or b["non_positive_prices"]:
        out.append("bars: high below low, or a price that is not positive")
    if b["without_high_or_low"] > 0.001 * max(b["member_days_with_close"], 1):
        out.append(f"bars: {b['without_high_or_low']} member days without high or low")
    if not b["signal_days_total"]:
        out.append("no signal in the panel")
    return out
