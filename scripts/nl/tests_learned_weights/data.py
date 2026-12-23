"""Data of learned_weights: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository
(store, delisted set, Yahoo, French, OSAP: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before anything
is chained or computed.

* :func:`fetch` - development and locked period: S&P 500 members from
  ``tests_ndx_leaders.stock_join.joined_panel`` (store prices with the corrections of ``mom_div``;
  the delisted set for member intervals without a store file; both share classes kept) and SPY
  (adjusted close of ``ext/etf_daily``); rf from DTB3. Extras: ``member``, ``close_raw``,
  ``dollar_volume`` (what changed hands on the day, as ``mom_div`` after clarification C11),
  ``factors`` (the six daily French factors, statistics only) and ``tbill``.
* :func:`fetch_intl` - ``five_foreign_indices_us_weights``: the five indices of ``ext/intl_stocks``
  on the union of their calendars, instruments ``<country>:<ticker>``; rf is the equal mean of
  the five countries' call money returns of the day (each country's own in ``extra["cash"]``).
* :func:`fetch_osap` - ``osap_single_features_long_side``: monthly levels chained from the
  value-weighted deciles of the four signals (long decile, and the mean of the ten).
"""

from __future__ import annotations

import os
from pathlib import Path

import loaders_factors
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series
from tests_mom_div import nyse_calendar, stockpanel
from tests_ndx_leaders import intl_loader, stock_join

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
FOREIGN = rule.CONFIG["foreign"]
OSAP = rule.CONFIG["osap"]
SEP = ":"
JUMP = 0.40            # a daily move of a member above this is counted
#: sessions the planned calendar holds although the exchange stayed closed (unforeseen)
UNFORESEEN = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2012-10-29", "2012-10-30")
#: what the last call of :func:`fetch` knew about its join (sources, listed jumps, missing
#: intervals): dates and counts for the data check, never a price
LAST_JOIN: dict = {}


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def factors(end) -> pd.DataFrame:
    """The six pre-registered factors, decimal daily returns, days with all six."""
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    return table.loc[:pd.Timestamp(end)].dropna()


# ----------------------------------------------------------------------------- the US panel
def traded_dollar_volume(joined: stock_join.Joined, end) -> pd.DataFrame:
    """Close as traded times the shares that changed hands on the day. Store columns: the stored
    volume is on today's share basis, so it is divided by the split ratios the vendor applied
    after the day (``stockpanel.later_split_product``, clarification C11 of ``mom_div``).
    Delisted-set columns: raw close times the day's volume."""
    volume, raw = joined.bars["volume"], joined.close_raw
    out = {}
    for name in raw.columns:
        if stock_join.SUFFIX in name:
            out[name] = raw[name] * volume[name]
        else:
            later = stockpanel.later_split_product(name, end, store_dir()).reindex(raw.index)
            out[name] = raw[name] * volume[name] / later
    return pd.DataFrame(out, index=raw.index)


def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period)."""
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel("sp500", end, root=store_dir(), with_bars=True)
    days = joined.close.index
    bench = rule.CONFIG["bench"]
    fund = xa.load_etf_panel("adj_close", [bench], end=str(end.date())).reindex(days)[bench]
    if bench in joined.close.columns:
        raise ValueError(f"{bench} is also a member column")
    prices = joined.close.copy()
    prices[bench] = fund
    rf = tbill_daily(quant_store.read_rates(store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    LAST_JOIN.clear()
    LAST_JOIN.update(end=end, sources=joined.sources, jumps=joined.jumps, missing=joined.missing)
    return {"prices": prices, "rf": rf,
            "extra": {"member": joined.member, "close_raw": joined.close_raw,
                      "dollar_volume": traded_dollar_volume(joined, end),
                      "factors": factors(end), "tbill": rf.rename("tbill")}}


# ---------------------------------------------------------------------------- foreign panel
def member_frame(spells: pd.DataFrame, days: pd.DatetimeIndex, names: list[str]) -> pd.DataFrame:
    """date x ticker (bool) from membership spells: ``start <= date < end``."""
    flags = pd.DataFrame(False, index=days, columns=names)
    for spell in spells.itertuples():
        if spell.ticker not in flags.columns:
            continue
        live = days >= pd.Timestamp(spell.start)
        if pd.notna(spell.end):
            live &= days < pd.Timestamp(spell.end)
        flags.loc[live, spell.ticker] = True
    return flags


def month_ends(calendar: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The last session of every month of a full exchange calendar (the last, unfinished month of
    the calendar is left out)."""
    days = pd.DatetimeIndex(calendar).sort_values()
    last = pd.Series(days, index=days).groupby([days.year, days.month]).max()
    return pd.DatetimeIndex(last.to_numpy()[:-1])


def cut_holes(holes: pd.DataFrame, end) -> pd.DataFrame:
    """The list of holes as far as data up to ``end`` show it."""
    end = pd.Timestamp(end)
    out = holes[holes["last_bar"].notna() & (holes["last_bar"] <= end)].reset_index(drop=True)
    out.loc[out["first_bar"] > end, "first_bar"] = pd.NaT
    return out[["ticker", "country", "last_bar", "first_bar", "class"]]


def split_at_holes(close: pd.DataFrame, volume: pd.DataFrame, member: pd.DataFrame,
                   hole: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """A hole of more than ``hole`` sessions (rows of the exchange's own calendar) starts a new
    series, as in ``tech_momentum``: the later piece is the column ``<ticker>#2`` (``#3`` ...), so
    that no window looks across the hole and a position held into it ends there."""
    out_c, out_v, out_m = {}, {}, {}
    for name in close.columns:
        at = np.flatnonzero(close[name].notna().to_numpy())
        pieces = stock_join.pieces_of(at, hole)
        if not pieces:
            out_c[name], out_v[name], out_m[name] = close[name], volume[name], member[name]
            continue
        for number, (first, last) in enumerate(pieces, start=1):
            label = name if number == 1 else f"{name}#{number}"
            inside = np.zeros(len(close), dtype=bool)
            inside[at[first] : at[last] + 1] = True
            out_c[label] = close[name].where(inside)
            out_v[label] = volume[name].where(inside)
            out_m[label] = member[name] & inside
    index = close.index
    return (pd.DataFrame(out_c, index=index), pd.DataFrame(out_v, index=index),
            pd.DataFrame(out_m, index=index))


def assemble_intl(parts: dict, holes: pd.DataFrame, end) -> dict:
    """``{country: {close, volume, spells, calendar, full_calendar, cash}}`` and the list of holes
    to one guard dict. ``full_calendar`` is the exchange calendar beyond ``end`` (dates only): it
    says which session is the last of its month, as a trader knows in advance."""
    end = pd.Timestamp(end)
    days = pd.DatetimeIndex(sorted(set().union(*[set(p["calendar"]) for p in parts.values()])),
                            name="date")
    days = days[days <= end]
    frames: dict[str, list] = {"close": [], "volume": [], "member": []}
    open_, last, cash, country = {}, {}, {}, {}
    for code, part in parts.items():
        own = pd.DatetimeIndex(part["calendar"])
        own = own[own <= end]
        names = list(part["close"].columns)
        close, volume, member = split_at_holes(
            part["close"].reindex(index=own, columns=names),
            part["volume"].reindex(index=own, columns=names),
            member_frame(part["spells"], own, names), int(FOREIGN["hole_sessions"]))
        labels = [f"{code}{SEP}{t}" for t in close.columns]
        country |= dict.fromkeys(labels, code)
        frames["close"].append(close.reindex(days).set_axis(labels, axis=1))
        frames["volume"].append(volume.reindex(days).set_axis(labels, axis=1))
        frames["member"].append(member.reindex(days, fill_value=False).set_axis(labels, axis=1))
        open_[code] = pd.Series(days.isin(part["calendar"]), index=days)
        last[code] = pd.Series(days.isin(month_ends(part["full_calendar"])), index=days)
        cash[code] = part["cash"].reindex(days)
    wide = {k: pd.concat(v, axis=1) for k, v in frames.items()}
    for table in wide.values():
        table.index.name = "date"
    money = pd.DataFrame(cash, index=days)
    rf = money.mean(axis=1).fillna(0.0).rename("rf")      # equal mean of the local call money
    rf.index.name = "date"
    return {"prices": wide["close"], "rf": rf,
            "extra": {"volume": wide["volume"], "member": wide["member"],
                      "open": pd.DataFrame(open_, index=days),
                      "month_end": pd.DataFrame(last, index=days),
                      "cash": money,
                      "country": pd.Series(country, name="country"), "holes": holes},
            "static": ["country", "holes"]}


def fetch_intl(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    stop = str(pd.Timestamp(end).date())
    parts = {}
    for code in FOREIGN["countries"]:
        parts[code] = {"close": intl_loader.load_intl_panel("close", code, None, stop),
                       "volume": intl_loader.load_intl_panel("volume", code, None, stop),
                       "spells": intl_loader.load_intl_membership(code),
                       "calendar": intl_loader.load_intl_calendar(code, None, stop),
                       "full_calendar": intl_loader.load_intl_calendar(code),
                       "cash": intl_loader.load_intl_cash(code, None, stop)}
    return assemble_intl(parts, cut_holes(intl_loader.load_intl_holes(), end), end)


# --------------------------------------------------------------------------------- OSAP
def osap_returns(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Monthly returns per signal: ``<signal>`` = its long decile (by the published sign) and
    ``<signal>_mean`` = the equal mean of the ten deciles; ``long`` and ``mean`` are the equal
    means over the signals. Months on which every signal has all ten deciles."""
    ports = [f"{i:02d}" for i in range(1, 11)]
    out = {}
    for signal, (port, _) in OSAP["signals"].items():
        table = tables[signal]
        out[signal] = table[str(port)]
        out[f"{signal}_mean"] = table[ports].mean(axis=1, skipna=False)
    frame = pd.DataFrame(out).dropna()
    frame["long"] = frame[list(OSAP["signals"])].mean(axis=1)
    frame["mean"] = frame[[f"{s}_mean" for s in OSAP["signals"]]].mean(axis=1)
    return frame


def osap_levels(returns: pd.DataFrame) -> pd.DataFrame:
    """Levels chained from monthly returns, with a row of 100 one month before the first."""
    first = returns.index[0] - pd.offsets.MonthEnd(1)
    return series.levels(returns.reindex(returns.index.insert(0, first)))


def fetch_osap(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader). rf is zero: the reading is
    a difference of two portfolios of the same sort."""
    end = pd.Timestamp(end)
    tables = {s: loaders_factors.load_osap_ports(s, variant=OSAP["table"]).loc[:end]
              for s in OSAP["signals"]}
    prices = osap_levels(osap_returns(tables))
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"), "extra": {}}


# ------------------------------------------------------------------------------ data check
def session_check(days: pd.DatetimeIndex) -> dict:
    """The panel's dates against the planned NYSE sessions."""
    planned = nyse_calendar.planned_sessions(days[0], days[-1])
    missing = [str(d.date()) for d in planned.difference(days)]
    return {"first": str(days[0].date()), "last": str(days[-1].date()), "sessions": len(days),
            "planned_but_absent": [d for d in missing if d not in UNFORESEEN],
            "unforeseen_closures": [d for d in missing if d in UNFORESEEN],
            "dates_outside_calendar": [str(d.date()) for d in days.difference(planned)],
            "duplicates": int(days.duplicated().sum())}


def member_check(panel) -> dict:
    """Counts on the member-days and at the decision months. No return leaves this function
    except the number of large day moves."""
    market = rule.us_market(panel)
    close = market.close
    has = np.isfinite(close)
    member = market.member
    dl = np.array([stock_join.SUFFIX in n for n in market.names])
    with np.errstate(invalid="ignore", divide="ignore"):
        step = np.abs(close[1:] / close[:-1] - 1.0)
    big = (step > JUMP) & member[1:]
    months = [c for c in rule.cross_sections(market)
              if market.days[c.row] >= rule.FIRST_TRAINING]     # the months the rule uses
    counts = [len(c.cols) for c in months]
    from_dl = [int(dl[c.cols].sum()) for c in months]
    years: dict[str, dict] = {}
    for c in months:
        day = market.days[c.row]
        if day.month == 12:
            years[str(day.year)] = {
                "member_columns": int(member[c.row].sum()),
                "with_close": int((member[c.row] & has[c.row]).sum()),
                "eligible": len(c.cols), "eligible_from_delisted_set": int(dl[c.cols].sum())}
    return {
        "decision_months": len(months),
        "first_month": str(market.days[months[0].row].date()) if months else None,
        "eligible_min": int(min(counts)) if counts else 0,
        "eligible_median": float(np.median(counts)) if counts else 0.0,
        "eligible_max": int(max(counts)) if counts else 0,
        "months_with_names_from_the_delisted_set": int(sum(n > 0 for n in from_dl)),
        "most_names_from_the_delisted_set": int(max(from_dl)) if from_dl else 0,
        "year_ends": years,
        "member_days_with_close": int((member & has).sum()),
        "member_days_without_close": int((member & ~has).sum()),
        "day_moves_above_40_percent": int(big.sum()),
        "non_positive_prices": int((close <= 0).sum()),
        "bench_missing_days": int((~np.isfinite(market.bench)).sum()),
        "columns": {"store": int((~dl).sum()), "delisted_set": int(dl.sum())},
    }


def check(panel, join: dict | None = None) -> dict:
    """The data check of the US panel (protocol section 7, as far as it is this test's to make:
    the store audit and the data sheet of the delisted set hold the checks of the sources)."""
    out = {"sessions": session_check(panel.prices.index), "members": member_check(panel),
           "rf_mean_a_year": float(panel.rf.mean() * 252)}
    if join:
        jumps = join["jumps"]
        out["listed_jumps_delisted_set"] = [
            {"column": j.column, "date": str(pd.Timestamp(j.date).date()),
             "raw_move": round(float(j.raw_move), 4), "set_to_zero": bool(j.set_to_zero)}
            for j in jumps.itertuples()]
        out["member_labels_without_series"] = int(join["missing"]["label"].nunique())
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    s, m = checked["sessions"], checked["members"]
    for key in ("planned_but_absent", "dates_outside_calendar"):
        if s[key]:
            out.append(f"sessions: {key} {s[key][:5]}")
    if s["duplicates"]:
        out.append("duplicate dates")
    if not m["decision_months"]:
        return [*out, "no decision month in the panel"]
    if m["bench_missing_days"]:
        out.append(f"the index fund has no price on {m['bench_missing_days']} days")
    if m["non_positive_prices"]:
        out.append(f"{m['non_positive_prices']} prices are zero or negative")
    if m["eligible_min"] < rule.CONFIG["book"]["keep"]:
        out.append(f"a decision month has only {m['eligible_min']} eligible names")
    return out
