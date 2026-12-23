"""Data of same_month_stocks: the fetch functions that ``bench.guard`` calls, and the data
checks. Nothing here computes a result of the rule, and no series from here may be written into
the repository (Yahoo, French, OSAP and DoltHub data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end``.

* :func:`fetch` - the stock panel of ``mom_div`` (``stockpanel.fetch``: total-return closes of
  the clean S&P 500 members with its verified corrections, SPY, T-bill), with the extras the rule
  needs (``member``, ``close_raw``, ``dollar_volume_traded``) and, for the statistics only, the
  six daily French factors (``factors``). Beside them, for members whose membership interval
  has no store price, the series of ``ext/us_stocks_delisted`` as columns ``DL:<label>``, with
  ``bad_move`` marking the days whose month has no return for the signal: only the registered
  robustness run (b) uses them (``delisted=True`` in ``rule``); every other book ignores them.
  One panel for both, because the locked period is read once.
* :func:`fetch_store` - the same without the delisted set.
* :func:`fetch_osap` - the monthly decile returns of the three OSAP signals (value-weighted, and
  equal-weighted for the robustness row) as the extra ``returns``; rf = French monthly RF.
* :func:`fetch_industries` - the monthly value-weighted returns of the French 49 industries and,
  as ``I17:<name>``, of the 17 industries of the paper's own sort, as the extra ``returns``.
  Both sets have months without a value inside a series (OSAP: decile 05 of MomSeasonShort in
  June 1933; French: Rubbr from July 1943 to June 1944), which levels cannot carry. The
  ``prices`` of these panels are therefore only a calendar (levels chained with 0 for a missing
  month): the long-history rows are computed from ``returns`` and need the panel for its dates,
  its T-bill rate and the registry rules.
"""

from __future__ import annotations

import os
from pathlib import Path

import loaders_factors
import loaders_stocks
import loaders_store_audit as audit
import numpy as np
import nyse_calendar
import pandas as pd
import stockpanel
from bench import series

from . import rule

CONFIG = rule.CONFIG
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
FACTORS_FROM = pd.Timestamp("2000-01-03")    # the first session of the store
KEPT = ("member", "close_raw", "dollar_volume_traded")
DELISTED_PREFIX = rule.DELISTED_PREFIX
#: what the last :func:`fetch` took from the delisted set (a table for the notes, no prices)
LAST_ADDED: list = []
PAPER_PREFIX = "I17:"
#: NYSE closures that the planned calendar keeps as sessions (nobody could foresee them)
UNFORESEEN = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2012-10-29", "2012-10-30")
#: split ratios the share book recognises in adjusted / traded prices (as ``mom_div``)
_FORWARD = [1.25, 4 / 3, 1.5, 5 / 3, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 15.0,
            20.0, 25.0, 30.0, 40.0, 50.0]
SPLIT_RATIOS = np.array(sorted(_FORWARD + [1 / x for x in _FORWARD] + [2 / 3, 0.75, 0.8]))
SPLIT_TOLERANCE = 0.002
NOISE = 5e-6


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def _slice(data: dict, start) -> dict:
    if start is None:
        return data
    day = pd.Timestamp(start)
    return {"prices": data["prices"].loc[day:], "rf": data["rf"].loc[day:],
            "extra": {k: v.loc[day:] for k, v in data["extra"].items()}}


def factors(end) -> pd.DataFrame:
    """The six pre-registered factors, decimal daily returns, days with all six."""
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    table = table.loc[FACTORS_FROM:pd.Timestamp(end)].dropna()
    table.index.name = "date"
    return table


# ----------------------------------------------------------------------------------- stocks
def _stocks(end) -> dict:
    store_dir()
    data = stockpanel.fetch(None, end)
    return {"prices": data["prices"], "rf": data["rf"].rename("rf"),
            "extra": {name: data["extra"][name] for name in KEPT}}


def fetch_store(start, end) -> dict:
    data = _stocks(end)
    data["extra"]["factors"] = factors(end)
    return _slice(data, start)


# ----------------------------------------------------------------------- the delisted set
def _label_map(members: pd.DataFrame, day, wrong: pd.DataFrame, recovery: pd.DataFrame) -> dict:
    """{label: store ticker} of the members on ``day`` (``audit.filter_members`` with the label
    kept): wrong-company series out, recovered files in."""
    d = pd.Timestamp(day)
    live = members[(members["start"] <= d) & (members["end"].isna() | (members["end"] > d))]
    pairs = dict(zip(live["orig"], live["ticker"], strict=True))
    w = wrong[(wrong["index"] == "sp500") & (wrong["verdict"] == "wrong")
              & (wrong["start"] <= d) & (wrong["end"] > d)]
    out = {label: t for label, t in pairs.items() if label not in set(w["label"])}
    r = recovery[(recovery["index"] == "sp500") & (recovery["start"] <= d)
                 & (recovery["end"].isna() | (recovery["end"] > d))]
    out.update({x.label: x.file for x in r.itertuples() if x.label in pairs})
    return out


def identity_rows() -> pd.DataFrame:
    """Member intervals of the S&P 500 whose series in the delisted set may be used: the
    verdicts the pre-registration names, with a symbol."""
    path = store_dir() / "ext" / "us_stocks_delisted" / "clean" / "member_identity.parquet"
    table = pd.read_parquet(path)
    keep = ((table["index"] == "sp500") & table["symbol"].notna()
            & table["verdict"].isin(CONFIG["delisted_run"]["verdicts"]))
    return table.loc[keep, ["label", "start", "end", "symbol", "verdict"]].reset_index(drop=True)


def intervals_without_store_price(prices: pd.DataFrame, identity: pd.DataFrame) -> pd.DataFrame:
    """The rows of ``identity`` whose member has no store close on any member day up to the end
    of ``prices``: columns label, symbol, first and last (member days in the data)."""
    days = prices.index
    members = audit._membership("sp500", stockpanel.store_root())
    wrong, recovery = audit.wrong_company_series(), audit.recovery_map()
    rows = []
    for one in identity.itertuples():
        inside = days[(days >= one.start) & (days < (one.end if pd.notna(one.end)
                                                    else pd.Timestamp.max))]
        if not len(inside):
            continue
        first, last = inside[0], inside[-1]
        tickers = {_label_map(members, day, wrong, recovery).get(one.label)
                   for day in (first, last)}
        in_store = [t for t in tickers if t is not None and t in prices.columns]
        if in_store and prices.loc[first:last, in_store].notna().to_numpy().any():
            continue
        rows.append({"label": one.label, "symbol": one.symbol, "first": first, "last": last,
                     "verdict": one.verdict})
    return pd.DataFrame(rows, columns=["label", "symbol", "first", "last", "verdict"])


def last_stretch(positions: np.ndarray, max_hole: int) -> int:
    """Index of the first row of the last stretch without a hole of more than ``max_hole``
    sessions (``positions``: the rows' places in the session calendar)."""
    holes = np.flatnonzero(np.diff(positions) - 1 > max_hole)
    return int(holes[-1]) + 1 if len(holes) else 0


def set_series(rows: pd.DataFrame, days: pd.DatetimeIndex, last, splits: pd.Series,
               dividends: pd.Series) -> pd.DataFrame | None:
    """One symbol of the delisted set up to the member's last day ``last``, on the sessions
    ``days``: columns ``level`` (total return, 100 on the first row), ``close`` (as traded),
    ``dollar`` (traded dollar volume) and ``bad`` (a raw move outside the allowed band without a
    split row). None without a usable row.

    The build of the set has nulled the close on eleven dates on which the source repeated the
    close of the day before (data sheet). Such a row has no ``level`` and no ``close``; its
    ``dollar`` is the last close before times the day's volume, so that the 60-session filter
    (which needs every value) does not drop every name of the set for 60 sessions after each of
    those dates."""
    cfg = CONFIG["delisted_run"]
    every = rows[rows.index.isin(days) & (rows.index <= last)].sort_index()
    rows = every[every["close"].notna()]
    if not len(rows):
        return None
    rows = rows.iloc[last_stretch(days.get_indexer(rows.index), cfg["max_hole_sessions"]):]
    span = (rows.index[0], rows.index[-1])
    every = every.loc[span[0]:span[1]]
    splits = splits[(splits.index > span[0]) & (splits.index <= span[1])]
    dividends = dividends[(dividends.index > span[0]) & (dividends.index <= span[1])]
    total = loaders_stocks.total_returns(rows["close"], splits, dividends).fillna(0.0)
    raw = rows["close"].pct_change(fill_method=None)
    split_day = np.zeros(len(rows), dtype=bool)
    at = rows.index.searchsorted(pd.DatetimeIndex(splits.index))
    split_day[at[at < len(rows)]] = True
    low, high = cfg["bad_move"]
    bad = ((raw < low) | (raw > high)).to_numpy() & ~split_day
    out = pd.DataFrame({"level": 100.0 * (1.0 + total).cumprod(), "close": rows["close"],
                        "bad": bad}, index=rows.index).reindex(every.index)
    out["bad"] = out["bad"].fillna(0.0).astype(bool)
    out["dollar"] = every["close"].ffill() * every["volume"]
    return out[["level", "close", "dollar", "bad"]]


def _by_symbol(table: pd.DataFrame, value: str) -> dict:
    return {symbol: group.set_index("ex_date")[value].sort_index()
            for symbol, group in table.groupby("symbol")}


def add_delisted(data: dict, end) -> tuple[dict, pd.DataFrame]:
    """``data`` of :func:`_stocks` with the usable series of the delisted set as new columns,
    and the list of what was added."""
    prices, days = data["prices"], data["prices"].index
    wanted = intervals_without_store_price(prices, identity_rows())
    empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    ok = {"acknowledge_unapproved": True}   # the hold was lifted for local research (INDEX.md)
    table = loaders_stocks.load_prices(sorted(set(wanted["symbol"])), end=pd.Timestamp(end), **ok)
    splits = _by_symbol(loaders_stocks.load_splits(**ok), "ratio")
    dividends = _by_symbol(loaders_stocks.load_dividends(**ok), "amount")
    level, close, dollar, bad, member, added = {}, {}, {}, {}, {}, []
    for label, group in wanted.groupby("label"):
        symbol, last = group["symbol"].iloc[0], group["last"].max()
        got = set_series(table[table["symbol"] == symbol], days, last,
                         splits.get(symbol, empty), dividends.get(symbol, empty))
        if got is None or got.index[-1] < group["first"].min():
            continue
        name = DELISTED_PREFIX + label
        level[name], close[name], dollar[name] = got["level"], got["close"], got["dollar"]
        bad[name] = got["bad"]
        flag = pd.Series(False, index=days)
        for one in group.itertuples():
            flag.loc[one.first:one.last] = True
        member[name] = flag
        added.append({"label": label, "symbol": symbol, "first_row": got.index[0],
                      "last_row": got.index[-1], "member_from": group["first"].min(),
                      "member_to": last, "rows": len(got), "marked_days": int(got["bad"].sum()),
                      "verdict": group["verdict"].iloc[0]})

    def joined(base: pd.DataFrame, new: dict, flags: bool = False) -> pd.DataFrame:
        if not new:
            return base
        more = pd.DataFrame(new)
        more = more.astype(bool).reindex(days, fill_value=False) if flags else more.reindex(days)
        return pd.concat([base, more], axis=1)

    extra = data["extra"]
    marks = joined(pd.DataFrame(index=days), bad, True)
    marks.index.name = "date"
    out = {"prices": joined(prices, level), "rf": data["rf"],
           "extra": {**extra, "member": joined(extra["member"], member, True),
                     "close_raw": joined(extra["close_raw"], close),
                     "dollar_volume_traded": joined(extra["dollar_volume_traded"], dollar),
                     "bad_move": marks}}
    return out, pd.DataFrame(added)


def fetch(start, end) -> dict:
    data, added = add_delisted(_stocks(end), end)
    LAST_ADDED[:] = [added]
    data["extra"]["factors"] = factors(end)
    return _slice(data, start)


# ------------------------------------------------------------------------- whole shares
def derive_actions(adjusted: pd.DataFrame,
                   traded: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(dividends per share, split ratios)`` from adjusted and as-traded closes, for the
    whole-share book (the store has no such table). The method of ``mom_div``
    (``tests_mom_div/books.py``): a step of adjusted / traded at a common split ratio is that
    split, the rest of the total return is a cash dividend; where that would be negative the
    step is booked as a split ratio. The total return is kept either way."""
    if not (adjusted.index.equals(traded.index) and adjusted.columns.equals(traded.columns)):
        raise ValueError("adjusted and traded prices need the same dates and names")
    dividends = np.zeros(adjusted.shape)
    splits = np.ones(adjusted.shape)
    a, p = adjusted.to_numpy(dtype=float), traded.to_numpy(dtype=float)
    for j in range(a.shape[1]):
        rows = np.flatnonzero(np.isfinite(a[:, j]) & np.isfinite(p[:, j]))
        if len(rows) < 2:
            continue
        now, before = rows[1:], rows[:-1]
        g = a[now, j] / a[before, j]
        k = g / (p[now, j] / p[before, j])
        event = np.abs(k - 1.0) > NOISE
        near = SPLIT_RATIOS[np.argmin(np.abs(k[:, None] / SPLIT_RATIOS - 1.0), axis=1)]
        ratio = np.where(event & (np.abs(k / near - 1.0) <= SPLIT_TOLERANCE), near, 1.0)
        cash = p[before, j] * g - ratio * p[now, j]
        cash = np.where(np.abs(cash) <= NOISE * p[before, j], 0.0, cash)
        cash = np.where(event, cash, 0.0)
        negative = cash < 0
        ratio = np.where(negative, g * p[before, j] / p[now, j], ratio)
        dividends[now, j] = np.where(negative, 0.0, cash)
        splits[now, j] = ratio
    frame = dict(index=adjusted.index, columns=adjusted.columns)
    return pd.DataFrame(dividends, **frame), pd.DataFrame(splits, **frame)


# ------------------------------------------------------------------------- long history
def long_panel(returns: pd.DataFrame, rf: pd.Series) -> dict:
    """The parts of a long-history panel: ``returns`` as an extra, and as ``prices`` a calendar
    with one row before the first return (levels chained with 0 where a month has no value)."""
    returns = returns.sort_index()
    returns.index.name = "date"
    first = returns.index[0] - pd.offsets.MonthEnd(1)
    filled = returns.fillna(0.0)
    prices = series.levels(filled.reindex(filled.index.insert(0, first)))
    prices.index.name = "date"
    rf = rf.reindex(prices.index)
    rf.iloc[0] = 0.0 if np.isnan(rf.iloc[0]) else rf.iloc[0]   # the added base row
    if rf.isna().any():
        raise ValueError("the T-bill series misses months of the portfolio file")
    return {"prices": prices, "rf": rf.rename("rf").rename_axis("date"),
            "extra": {"returns": returns}}


def _monthly_rf(end) -> pd.Series:
    return loaders_factors.french_us_factors("monthly", "ff3").loc[:pd.Timestamp(end), "rf"]


def osap_column(variant: str, signal: str, port: str) -> str:
    return f"{variant}|{signal}|{port}"


def fetch_osap(start, end) -> dict:
    cfg = CONFIG["long_history"]["osap"]
    end = pd.Timestamp(end)
    parts = {}
    for variant in (cfg["variant"], cfg["robustness_variant"]):
        for signal in cfg["signals"]:
            wide = loaders_factors.load_osap_ports(signal, variant=variant).loc[:end]
            for port in cfg["deciles"]:
                parts[osap_column(variant, signal, port)] = wide[port]
    return _slice(long_panel(pd.DataFrame(parts), _monthly_rf(end)), start)


def fetch_industries(start, end) -> dict:
    cfg = CONFIG["long_history"]
    end = pd.Timestamp(end)
    main = loaders_factors.load_french(cfg["industries"]["file"],
                                       cfg["industries"]["table"]).loc[:end]
    paper = loaders_factors.load_french(cfg["paper_sort"]["file"],
                                        cfg["paper_sort"]["table"]).loc[:end]
    paper = paper.rename(columns=lambda c: PAPER_PREFIX + str(c))
    returns = pd.concat([main, paper.reindex(main.index)], axis=1)
    return _slice(long_panel(returns, _monthly_rf(end)), start)


def monthly_returns(panel) -> pd.DataFrame:
    """The monthly returns of a long-history panel (its extra ``returns``). A made-up panel
    names its series ``SYN_<name>``: the prefix is taken off."""
    out = panel.extra["returns"].copy()
    if panel.kind == "synthetic":
        out.columns = [str(c).removeprefix("SYN_") for c in out.columns]
    return out


# ------------------------------------------------------------------------------ data checks
def check(panel, delisted: bool = False) -> dict:
    """The data check of a stock panel: calendar, month ends, the size of the eligible set at
    every decision, the share of members with a price, extreme monthly returns. ``delisted``:
    with the series of the delisted set."""
    m = rule.prepared(panel, delisted)
    days = m.days
    planned = nyse_calendar.planned_sessions(days[0], days[-1])
    known = {pd.Timestamp(d) for d in UNFORESEEN}
    months = m.months
    month_ends = [str(days[months.last[k]].date()) for k in range(len(months.last))
                  if months.complete[k]
                  and days[months.last[k]] != nyse_calendar.last_session_of_month(
                      days[months.last[k]])]
    sizes = pd.Series({days[d.row]: len(d.stocks) for d in m.decisions})
    priced = pd.Series({days[d.row]: float(np.isfinite(m.close[d.row][m.member[d.row]]).mean())
                        for d in m.decisions})
    listed = pd.Series({days[d.row]: int(m.member[d.row].sum()) for d in m.decisions})
    r = m.month_return
    by_year = {str(y): {"decisions": int(len(g)), "eligible_min": int(g.min()),
                        "eligible_median": float(g.median()),
                        "members_with_a_file": int(listed[g.index].median()),
                        "share_of_them_priced": float(priced[g.index].mean())}
               for y, g in sizes.groupby(sizes.index.year)}
    gaps = [(d.row, days[d.row + 1] if d.row + 1 < len(days) else None) for d in m.decisions]
    return {
        "window": [str(days[0].date()), str(days[-1].date())], "sessions": len(days),
        "stocks": len(m.names), "index_sorted_and_unique": bool(
            days.is_unique and days.is_monotonic_increasing),
        "sessions_not_in_planned_calendar": [str(d.date()) for d in days.difference(planned)],
        "planned_sessions_without_data": [str(d.date()) for d in planned.difference(days)
                                          if d not in known],
        "month_ends_not_the_planned_last_session": month_ends,
        "decisions": len(m.decisions),
        "first_decision": str(days[m.decisions[0].row].date()) if m.decisions else None,
        "last_decision": str(days[m.decisions[-1].row].date()) if m.decisions else None,
        "fill_days_that_end_a_month": int(sum(
            f is not None and f == nyse_calendar.last_session_of_month(f) for _, f in gaps)),
        "eligible_min": int(sizes.min()) if len(sizes) else 0,
        "eligible_by_year": by_year,
        "benchmark_missing_days": int(panel.prices[rule.benchmark_name(panel)]
                                      .loc[panel.eval_start:].isna().sum()),
        "monthly_returns_above_100_percent": int(np.nansum(r > 1.0)),
        "monthly_returns_below_minus_70_percent": int(np.nansum(r < -0.7)),
        "rf_mean_a_year": float(panel.rf.loc[panel.eval_start:].mean() * panel.ppy),
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    if not checked["index_sorted_and_unique"]:
        out.append("the session index is not sorted and unique")
    for key in ("sessions_not_in_planned_calendar", "planned_sessions_without_data",
                "month_ends_not_the_planned_last_session"):
        if checked[key]:
            out.append(f"{key}: {checked[key][:5]}")
    if not checked["decisions"]:
        out.append("no decision")
    elif checked["eligible_min"] < CONFIG["rule_a"]["names"]:
        out.append(f"a decision has only {checked['eligible_min']} eligible stocks")
    if checked["benchmark_missing_days"]:
        out.append("the benchmark has days without a price")
    return out


def check_monthly(panel) -> dict:
    """The shape of a long-history panel: calendar months without a gap, where each series
    starts, and the months without a value inside a series."""
    returns = panel.extra["returns"]
    months = returns.index.to_period("M")
    has = returns.notna()
    starts = returns.apply(lambda s: s.first_valid_index())
    inside = ~has & has.cummax() & has[::-1].cummax()[::-1]
    return {"first_return": str(returns.index[0].date()), "last": str(returns.index[-1].date()),
            "months": len(returns),
            "missing_months": int(len(pd.period_range(months[0], months[-1], freq="M"))
                                  - len(months)),
            "duplicates": int(returns.index.duplicated().sum()), "series": returns.shape[1],
            "series_starting_later": {str(k): str(v.date()) for k, v in starts.items()
                                      if v is not None and v > returns.index[0]},
            "months_without_a_value_inside_a_series": {
                str(c): [str(d.date()) for d in inside.index[inside[c]]]
                for c in inside.columns[inside.any()]},
            "returns_above_50_percent": int((returns.abs() > 0.5).to_numpy().sum())}
