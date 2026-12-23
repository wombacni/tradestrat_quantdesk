"""Data of state_switch: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository.

``fetch(start, end) -> {"prices", "rf", "extra"}``, everything cut at ``end``.

* :func:`fetch_main` - development and locked period: the joined Nasdaq-100 member panel
  (``tests_ndx_leaders.stock_join``), adjusted closes of QQQ and SPY from data/store, their
  1-minute bars and daily high, low, close; rows from ``history_from``.
* :func:`fetch_survivors` - set ``survivor_years_2008_2015``: the same member panel, SPY and QQQ
  from ``ext/etf_daily`` (adjusted closes for returns, unadjusted bars for the signal).
* :func:`fetch_published` - set ``published_winners_1972_2007``: the value-weighted top decile of
  the French 12-2 momentum portfolios (daily, less the stated cost a year) chained to a level,
  ^GSPC of ``ext/index_daily`` (price index), the French daily risk-free rate.
"""

from __future__ import annotations

import loaders_factors
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from tests_dip_overlay import data as dip
from tests_ndx_leaders import data as ndx
from tests_ndx_leaders import rule as ndx_rule
from tests_ndx_leaders import stock_join

from quantdesk import store

from . import rule

ID = "state_switch"
SET_SURVIVORS = "survivor_years_2008_2015"
SET_PUBLISHED = "published_winners_1972_2007"
FUNDS = ("QQQ", "SPY")
store_dir = dip.store_dir


def history_from(name: str) -> pd.Timestamp:
    return pd.Timestamp(rule.CONFIG["sets"][name]["history_from"])


def _members(end, first: pd.Timestamp):
    """The joined member panel, rows from ``first``; second share classes dropped."""
    joined = stock_join.joined_panel("ndx100", end, root=store_dir(),
                                     drop_labels=ndx.SECOND_CLASSES)
    days = joined.close.index[joined.close.index >= first]
    return joined, days


def assemble(joined_close, member, close_raw, funds: dict, days: pd.DatetimeIndex) -> tuple:
    """(prices, member, close_raw) with the two funds as further columns; ``funds``: {"adj",
    "raw"} frames (date x fund)."""
    for name in FUNDS:
        if name in joined_close.columns:
            raise ValueError(f"{name} is also a member column")
    prices = pd.concat([joined_close.reindex(days), funds["adj"].reindex(days)], axis=1)
    raw = pd.concat([close_raw.reindex(days), funds["raw"].reindex(days)], axis=1)
    flags = member.reindex(days).fillna(False).astype(bool)
    prices.index.name = raw.index.name = flags.index.name = "date"
    return prices, flags, raw


def fetch_main(start, end) -> dict:
    end = pd.Timestamp(end)
    joined, days = _members(end, history_from("main"))
    own = {s: dip.read_until(store.daily_path(s, store_dir()), end).astype("float64")
           for s in FUNDS}
    wide = {f: pd.DataFrame({s: own[s][f].reindex(days) for s in FUNDS}, index=days)
            for f in ("high", "low", "close", "close_raw")}
    prices, member, raw = assemble(joined.close, joined.member, joined.close_raw,
                                   {"adj": wide["close"], "raw": wide["close_raw"]}, days)
    bars = dip.minute_bars(("SPY", "QQQ"), end)
    bar_days = bars.index.get_level_values("time").normalize().unique().sort_values()
    session_days = days[days >= bar_days[0]].union(bar_days)
    return {"prices": prices, "rf": dip.tbill(end, days),
            "extra": {"member": member, "close_raw": raw, "bars": bars,
                      "closes": dip.us_closes(session_days), "high": wide["high"],
                      "low": wide["low"], "close": wide["close"].copy()}}


def fetch_survivors(start, end) -> dict:
    end = pd.Timestamp(end)
    joined, days = _members(end, history_from(SET_SURVIVORS))
    table = dip.read_until(dip.ext_file("etf_daily", "daily"), end,
                           (("ticker", "in", list(FUNDS)),))
    table["ticker"] = table["ticker"].astype(str)
    wide = {f: dip._wide(table, "ticker", FUNDS, f, days)
            for f in ("high", "low", "close", "adj_close")}
    prices, member, raw = assemble(joined.close, joined.member, joined.close_raw,
                                   {"adj": wide["adj_close"], "raw": wide["close"]}, days)
    return {"prices": prices, "rf": dip.tbill(end, days),
            "extra": {"member": member, "close_raw": raw, "high": wide["high"],
                      "low": wide["low"], "close": wide["close"].copy()}}


def published_panel(winners: pd.Series, index_bars: pd.DataFrame, rf: pd.Series,
                    cost_a_year: float) -> dict:
    """The guard dict of the published set. ``winners``: the decile's daily returns; ``index_bars``
    (date x high, low, close) of the index, whose dates are the sessions; ``rf`` daily. The level
    of the winners is chained on its own dates first, so a day the index does not have is kept
    inside the next return."""
    days = index_bars.index
    level = (1.0 + winners - cost_a_year / 252.0).cumprod() * 100.0
    on_days = level.reindex(level.index.union(days)).ffill().reindex(days)
    prices = pd.DataFrame({rule.WINNERS: on_days, "^GSPC": index_bars["close"]}, index=days)
    safe = rf.reindex(rf.index.union(days)).ffill().reindex(days)
    if safe.isna().any() or prices.isna().any().any():
        raise ValueError("the winners' series or the T-bill does not cover every session")
    prices.index.name = "date"
    safe.index = prices.index
    bars = {k: index_bars[[k]].rename(columns={k: "^GSPC"}) for k in ("high", "low", "close")}
    for frame in bars.values():
        frame.index.name = "date"
    return {"prices": prices, "rf": safe.rename("rf"), "extra": bars}


def winners_file() -> tuple:
    one = rule.CONFIG["sets"][SET_PUBLISHED]["winners"]
    return dip.ext_file("french", f"{one['file']}__{one['table']}"), one


def fetch_published(start, end) -> dict:
    end = pd.Timestamp(end)
    first = history_from(SET_PUBLISHED)
    path, one = winners_file()
    table = dip.read_until(path, end, (("series", "in", [one["series"]]),
                                       ("date", ">=", first)))
    winners = table["value"].astype(float)
    bars = dip.read_until(dip.ext_file("index_daily", "daily"), end,
                          (("symbol", "in", ["^GSPC"]), ("date", ">=", first)))
    bars = bars[["high", "low", "close"]].astype(float)
    ff = loaders_factors.french_us_factors("daily", "ff3")["rf"]
    ff.index = pd.DatetimeIndex(ff.index).as_unit("ns")
    return published_panel(winners, bars, ff.loc[first:end], float(one["cost_a_year"]))


# ------------------------------------------------------------------------------ data check
def check_members(panel, spec) -> dict:
    """Counts at the parent's decisions from the first evaluation day: no return leaves here
    except the number of large day moves."""
    market = ndx_rule.market_of(panel, "QQQ")
    rows = ndx_rule.parent_weights(market, spec.start - rule.LIST_LEAD)
    eligible = []
    for day in rows.index:
        i = panel.prices.index.get_loc(day)
        cols = np.flatnonzero(market.member[i])
        score = ndx_rule.trailing_return(market, i, cols, int(ndx_rule.PARENT["lookback"]),
                                         int(ndx_rule.PARENT["skip"]), carried=False)
        eligible.append(int(np.isfinite(score).sum()))
    inside = slice(market.days.searchsorted(spec.start), None)
    has = np.isfinite(market.logp)[inside]
    member = market.member[inside]
    moves = np.abs(np.expm1(np.diff(market.filled, axis=0)))[market.days.searchsorted(spec.start):]
    short = int(((rows > 0).sum(axis=1) < 5).sum())
    return {"decisions": len(rows), "eligible_min": min(eligible),
            "eligible_median": float(np.median(eligible)), "eligible_max": max(eligible),
            "decisions_with_fewer_than_5_names": short,
            "member_days_with_close": int((member & has).sum()),
            "member_days_without_close": int((member & ~has).sum()),
            "day_moves_above_40_percent": int(((moves > 0.40) & member[1:]).sum())}


def check(panel, spec, minute: bool = True) -> dict:
    days = panel.prices.index
    window = panel.prices.loc[panel.eval_start:panel.eval_end]
    state = panel.prices["QQQ"].loc[spec.walk_from:]
    out = {"window": [panel.eval_start, panel.eval_end],
           "duplicate_dates": int(days.duplicated().sum()),
           "sessions": ndx.session_check(days), "members": check_members(panel, spec),
           "closes_before_walk_from": int(panel.prices["QQQ"].loc[:spec.walk_from].notna().sum()),
           "state_index_missing_days": int(state.isna().sum()),
           "delisted_set_agreement": ndx.delisted_agreement(panel),
           "daily": dip.check_daily(panel, FUNDS),
           "tbill": {"mean_a_year": float(panel.rf.loc[window.index].mean() * 252),
                     "days_without_rate": int((panel.rf.loc[window.index] == 0).sum())}}
    out["minute"] = dip.check_minute(panel, FUNDS) if minute else {
        "bars_after_the_scheduled_close": 0}
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = dip.problems(checked)
    s, m, a = checked["sessions"], checked["members"], checked["delisted_set_agreement"]
    for key in ("planned_but_absent", "dates_outside_calendar"):
        if s[key]:
            out.append(f"sessions: {key} {s[key][:5]}")
    if checked["closes_before_walk_from"] < rule.WINDOW:
        out.append("too few closes before the start of the state")
    if checked["state_index_missing_days"]:
        out.append("the state index has missing days")
    if m["eligible_min"] < 5:
        out.append(f"a decision has only {m['eligible_min']} eligible names")
    if a["share_within"] is not None and a["share_within"] < 0.95:
        out.append(f"delisted set and store agree on {a['share_within']:.1%} of name-days only")
    return out


# ------------------------------------------------------------------------------ preflight
def preflight(name: str) -> None:
    """Before a one-time read: the files exist with their columns and take the date filter.
    Reads schemas and empty selections only."""
    nothing = pd.Timestamp("1700-01-01")
    if name == "locked":
        need = [(store.daily_path(s, store_dir()), {"high", "low", "close", "close_raw", "date"},
                 ()) for s in FUNDS]
        for symbol in FUNDS:
            for year in range(2016, 2027):
                path = store.intraday_dir(symbol, store_dir()) / f"{year}.parquet"
                missing = {*dip.MINUTE_FIELDS, "dt"} - set(pq.read_schema(path).names)
                if missing:
                    raise ValueError(f"{path} lacks {sorted(missing)}")
    elif name == SET_SURVIVORS:
        need = [(dip.ext_file("etf_daily", "daily"),
                 {"high", "low", "close", "adj_close", "ticker", "date"},
                 (("ticker", "in", list(FUNDS)),))]
    else:
        path, _ = winners_file()
        need = [(path, {"date", "series", "value"}, ()),
                (dip.ext_file("index_daily", "daily"), {"high", "low", "close", "symbol", "date"},
                 (("symbol", "in", ["^GSPC"]),))]
    for path, columns, filters in need:
        missing = columns - set(pq.read_schema(path).names)
        if missing:
            raise ValueError(f"{path} lacks {sorted(missing)}")
        if len(dip.read_until(path, nothing, filters)):
            raise AssertionError(f"{path}: the date filter does not filter")
    if not (store.meta_dir(store_dir()) / "rates.csv").exists():
        raise ValueError("no T-bill rates file")
