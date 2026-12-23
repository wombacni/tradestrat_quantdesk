"""Data of ndx_leaders: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository
(store, delisted set, Yahoo, French, OSAP: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before anything
is chained or computed.

* :func:`fetch_ndx` - the main test and ``ndx_survivors_2007_2012``: Nasdaq-100 members from
  ``stock_join.joined_panel`` (second share classes dropped), QQQ and SPMO (adjusted closes of
  ``ext/etf_daily``); rf from DTB3; extras ``member``, ``close_raw``, ``factors`` (the six daily
  French factors, statistics only) and ``tbill``.
* :func:`fetch_sp500` - ``sp500_members_2002_2026``: the same with S&P 500 members and SPY.
* :func:`fetch_intl` - ``large_stocks_five_countries``: the five indices of ``ext/intl_stocks``
  on the union of their calendars, instruments ``<country>:<ticker>``; rf is zero, each country
  has its own cash in ``extra["cash"]``.
* :func:`fetch_osap` - ``osap_residual_momentum_1930_2025``: monthly levels chained from the
  value-weighted top deciles of ResidualMomentum and Mom12m and from the market (Mkt-RF plus RF);
  rf = RF.
"""

from __future__ import annotations

import os
from pathlib import Path

import loaders_factors
import loaders_stocks
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series
from tests_mom_div import nyse_calendar

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import intl_loader, rule, stock_join

SETS = rule.CONFIG["sets"]
SECOND_CLASSES = tuple(pair[1] for pair in rule.CONFIG["share_classes"])
SHOWN = rule.CONFIG["comparisons"]["shown_fund"]
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
INTL = SETS["large_stocks_five_countries"]
OSAP = SETS["osap_residual_momentum_1930_2025"]
SEP = ":"
JUMP = 0.40            # a daily move of a member above this is counted
STALE = 5              # equal closes in a row
#: sessions the planned calendar holds although the exchange stayed closed (unforeseen)
UNFORESEEN = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2012-10-29", "2012-10-30")


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def factors(end) -> pd.DataFrame:
    """The six pre-registered factors, decimal daily returns, days with all six."""
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    return table.loc[:pd.Timestamp(end)].dropna()


# ------------------------------------------------------------------------------- US panels
def us_data(index: str, bench: str, end, shown: tuple[str, ...] = ()) -> dict:
    """The guard dict of one US index: joined member panel, the index fund, T-bills."""
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel(index, end, root=store_dir(), drop_labels=SECOND_CLASSES)
    days = joined.close.index
    funds = xa.load_etf_panel("adj_close", [bench, *shown], end=str(end.date()))
    funds = funds.reindex(index=days, columns=[bench, *shown])   # a fund not yet listed: NaN
    prices = joined.close.copy()
    for name in (bench, *shown):
        if name in prices.columns:
            raise ValueError(f"{name} is also a member column")
        prices[name] = funds[name]
    rf = tbill_daily(quant_store.read_rates(store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    return {"prices": prices, "rf": rf,
            "extra": {"member": joined.member, "close_raw": joined.close_raw,
                      "factors": factors(end), "tbill": rf.rename("tbill")}}


def fetch_ndx(start, end) -> dict:
    return us_data(SETS["ndx"]["index"], SETS["ndx"]["bench"], end, shown=(SHOWN,))


def fetch_sp500(start, end) -> dict:
    one = SETS["sp500_members_2002_2026"]
    return us_data(one["index"], one["bench"], end)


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


def cut_holes(holes: pd.DataFrame, end) -> pd.DataFrame:
    """The list of holes as far as data up to ``end`` show it."""
    end = pd.Timestamp(end)
    out = holes[holes["last_bar"].notna() & (holes["last_bar"] <= end)].reset_index(drop=True)
    out.loc[out["first_bar"] > end, "first_bar"] = pd.NaT
    return out[["ticker", "country", "last_bar", "first_bar", "class"]]


def assemble_intl(parts: dict, holes: pd.DataFrame) -> dict:
    """``{country: {close, volume, spells, calendar, cash}}`` and the list of holes to one guard
    dict (the layout of tech_momentum's foreign panel)."""
    days = pd.DatetimeIndex(sorted(set().union(*[set(p["calendar"]) for p in parts.values()])),
                            name="date")
    frames: dict[str, list] = {"close": [], "volume": [], "member": []}
    calendar, cash, country = {}, {}, {}
    for code, part in parts.items():
        names = list(part["close"].columns)
        labels = [f"{code}{SEP}{t}" for t in names]
        country |= dict.fromkeys(labels, code)
        for key in ("close", "volume"):
            frames[key].append(part[key].reindex(index=days, columns=names).set_axis(
                labels, axis=1))
        frames["member"].append(member_frame(part["spells"], days, names).set_axis(labels, axis=1))
        calendar[code] = pd.Series(days.isin(part["calendar"]), index=days)
        cash[code] = part["cash"].reindex(days)
    wide = {k: pd.concat(v, axis=1) for k, v in frames.items()}
    for table in wide.values():
        table.index.name = "date"
    return {"prices": wide["close"], "rf": pd.Series(0.0, index=days, name="rf"),
            "extra": {"volume": wide["volume"], "member": wide["member"],
                      "calendar": pd.DataFrame(calendar, index=days),
                      "cash": pd.DataFrame(cash, index=days),
                      "country": pd.Series(country, name="country"), "holes": holes},
            "static": ["country", "holes"]}


def fetch_intl(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    stop = str(pd.Timestamp(end).date())
    parts = {}
    for code in INTL["countries"]:
        parts[code] = {"close": intl_loader.load_intl_panel("close", code, None, stop),
                       "volume": intl_loader.load_intl_panel("volume", code, None, stop),
                       "spells": intl_loader.load_intl_membership(code),
                       "calendar": intl_loader.load_intl_calendar(code, None, stop),
                       "cash": intl_loader.load_intl_cash(code, None, stop)}
    return assemble_intl(parts, cut_holes(intl_loader.load_intl_holes(), end))


# --------------------------------------------------------------------------------- OSAP
def osap_levels(returns: pd.DataFrame) -> pd.DataFrame:
    """Levels chained from monthly returns, with a row of 100 one month before the first."""
    first = returns.index[0] - pd.offsets.MonthEnd(1)
    return series.levels(returns.reindex(returns.index.insert(0, first)))


def fetch_osap(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    end = pd.Timestamp(end)
    variant, port = OSAP["table"], str(OSAP["port"])
    columns = {}
    for signal in (OSAP["signal"], OSAP["beside"]):
        columns[signal] = loaders_factors.load_osap_ports(signal, variant=variant)[port]
    returns = pd.DataFrame(columns).loc[:end].dropna()
    ff3 = loaders_factors.french_us_factors("monthly", "ff3").loc[:end]
    if not returns.index.isin(ff3.index).all():
        raise ValueError("the monthly factor file misses months of the OSAP portfolios")
    ff3 = ff3.loc[returns.index]
    returns = returns.assign(Mkt=ff3["mkt_rf"] + ff3["rf"])
    prices = osap_levels(returns)
    rf = ff3["rf"].reindex(prices.index)
    rf.iloc[0] = 0.0                       # the added first row: nothing is held before it
    return {"prices": prices, "rf": rf.rename("rf"), "extra": {}}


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


def _longest_equal_run(values: np.ndarray) -> int:
    best = run = 1
    for a, b in zip(values[:-1], values[1:], strict=True):
        run = run + 1 if a == b else 1
        best = max(best, run)
    return best


def member_check(panel, bench: str, first_fill) -> dict:
    """Counts on the member-days from the first decision on: no return leaves this function
    except the number of large day moves."""
    market = rule.market_of(panel, bench)
    rows = rule.schedule(market.days, 1, market.next_session, first_fill)
    rows = [i for i in rows if market.days[i] >= panel.prices.index[0]]
    if not rows:
        return {"decisions": 0}
    start = rows[0]
    has = np.isfinite(market.logp)
    member = market.member
    inside = member[start:] & has[start:]
    step = np.abs(np.expm1(np.diff(market.filled, axis=0)))
    big = (step[start:] > JUMP) & member[start + 1 :] if start + 1 < len(member) else np.zeros(0)
    dl = np.array([stock_join.SUFFIX in n for n in market.names])
    eligible, from_dl = [], []
    for i in rows:
        cols, _ = rule.eligible_scores(market, i)
        eligible.append(len(cols))
        from_dl.append(int(dl[cols].sum()))
    years: dict[str, dict] = {}
    for i, n, d in zip(rows, eligible, from_dl, strict=True):
        if market.days[i].month == 12:
            years[str(market.days[i].year)] = {
                "member_columns": int(member[i].sum()),
                "with_close": int((member[i] & has[i]).sum()),
                "eligible": n, "eligible_from_delisted_set": d}
    stale = 0
    holes = 0
    for j in range(len(market.names)):
        days_in = np.flatnonzero(member[start:, j]) + start
        if not len(days_in):
            continue
        closes = market.logp[days_in, j]
        seen = closes[np.isfinite(closes)]
        if len(seen) > STALE and _longest_equal_run(seen) >= STALE:
            stale += 1
        gap = np.diff(np.flatnonzero(np.isfinite(closes)))
        holes += int((gap - 1 > int(stock_join.RULES["hole_sessions"])).sum())
    return {
        "decisions": len(rows), "first_decision": str(market.days[start].date()),
        "eligible_min": int(min(eligible)), "eligible_median": float(np.median(eligible)),
        "eligible_max": int(max(eligible)),
        "decisions_with_fewer_than_25_eligible": int(sum(n < rule.LISTS["watch"]
                                                         for n in eligible)),
        "year_ends": years,
        "member_days_with_close": int(inside.sum()),
        "member_days_without_close": int((member[start:] & ~has[start:]).sum()),
        "day_moves_above_40_percent": int(np.sum(big)),
        "names_with_5_equal_closes_in_a_row": stale,
        "holes_above_20_sessions_inside_membership": holes,
        "index_fund_missing_days": int((~np.isfinite(market.bench[start:])).sum()),
        "columns": {"store": int((~dl).sum()), "delisted_set": int(dl.sum())},
    }


def delisted_agreement(panel) -> dict:
    """Second source: for liquid names that both sources hold, the total return chained from the
    delisted set's raw closes, splits and dividends against the store's adjusted close, on the
    panel's days from 2011. Share of name-days within ``agreement_bp`` basis points."""
    names = [n for n in stock_join.RULES["agreement_names"] if n in panel.prices.columns]
    end = panel.prices.index[-1]
    ok = {"acknowledge_unapproved": True}
    rows = loaders_stocks.load_prices(names, end=end, **ok)
    splits = loaders_stocks.load_splits(**ok)
    cash = loaders_stocks.load_dividends(**ok)
    gaps = []
    for name in names:
        own = rows[(rows["symbol"] == name) & rows["close"].notna()].sort_index()
        own = own[own.index.isin(panel.prices.index)]
        if len(own) < 2:
            continue
        s = splits[(splits["symbol"] == name) & (splits["ex_date"] <= end)]
        c = cash[(cash["symbol"] == name) & (cash["ex_date"] <= end)]
        level, _ = stock_join.chain(own["close"], s.set_index("ex_date")["ratio"],
                                    c.groupby("ex_date")["amount"].sum())
        store = panel.prices[name].reindex(level.index)
        gap = (level.pct_change(fill_method=None) - store.pct_change(fill_method=None)).dropna()
        gaps.append(gap.abs())
    if not gaps:
        return {"names": 0, "name_days": 0, "share_within": None}
    every = pd.concat(gaps)
    limit = float(stock_join.RULES["agreement_bp"]) / 1e4
    return {"names": len(gaps), "name_days": int(len(every)),
            "share_within": float((every <= limit).mean()),
            "days_above_1_percent": int((every > 0.01).sum()), "limit_bp": limit * 1e4}


def check_us(panel, bench: str, first_fill, joined: stock_join.Joined | None = None) -> dict:
    """The data check of a US panel (protocol section 7, as far as it is this test's to make:
    the store audit and the data sheet of the delisted set hold the checks of the sources)."""
    out = {"sessions": session_check(panel.prices.index),
           "members": member_check(panel, bench, first_fill),
           "delisted_set_agreement": delisted_agreement(panel),
           "rf_mean_a_year": float(panel.rf.mean() * 252)}
    if joined is not None:
        out["listed_jumps_delisted_set"] = [
            {"column": j.column, "date": str(pd.Timestamp(j.date).date()),
             "raw_move": round(float(j.raw_move), 4), "set_to_zero": bool(j.set_to_zero)}
            for j in joined.jumps.itertuples()]
        out["member_intervals_without_series"] = int(joined.missing["label"].nunique())
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    s, m, a = checked["sessions"], checked["members"], checked["delisted_set_agreement"]
    for key in ("planned_but_absent", "dates_outside_calendar"):
        if s[key]:
            out.append(f"sessions: {key} {s[key][:5]}")
    if s["duplicates"]:
        out.append("duplicate dates")
    if not m.get("decisions"):
        out.append("no decision in the panel")
        return out
    if m["index_fund_missing_days"]:
        out.append(f"the index fund has no price on {m['index_fund_missing_days']} days")
    if m["eligible_min"] < rule.LISTS["held"]:
        out.append(f"a decision has only {m['eligible_min']} eligible names")
    if a["share_within"] is not None and a["share_within"] < 0.95:
        out.append(f"delisted set and store agree on {a['share_within']:.1%} of name-days only")
    return out
