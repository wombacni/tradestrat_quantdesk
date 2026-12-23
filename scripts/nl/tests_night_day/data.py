"""Data of night_day: fetch functions for ``bench.guard`` and the data check. Nothing here
computes a result of the rule. Licensed prices stay in memory and in the private folder
``data/store/nl_results/night_day/``.

``fetch_main``: Nasdaq-100 members (``tests_ndx_leaders.stock_join``, second share classes dropped)
under the labels of ``quantdesk.minute_store``; ranking on the daily store, fills from the crosses
and minute bars, every reader cut at ``end``. ``fetch_opens``: the replication set on the daily
store's open and close. Extras: the fields of ``rule.Market`` plus ``qqq`` (open and close
fill, dividend factor, close-to-close total return).
"""

from __future__ import annotations

import loaders_xasset as xa
import numpy as np
import pandas as pd
from tests_ndx_leaders import data as ndx
from tests_ndx_leaders import stock_join

from quantdesk import minute_store
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

ID = "night_day"
SET_OPENS = "ndx_daily_opens_2008_2018"
CONFIG = rule.CONFIG
store_dir = ndx.store_dir
FUND = "QQQ"
FILL_COLUMNS = ("at_open", "later", "last", "known")


def private_dir():
    return store_dir() / "nl_results" / ID


# --------------------------------------------------------------------- one day's fill prices
def _minute(clock: str) -> int:
    hours, mins = clock.split(":")
    return 60 * int(hours) + int(mins)


def day_fills(bars: pd.DataFrame, early: pd.Series) -> pd.DataFrame:
    """Per session of one ticker's regular bars: ``at_open`` close of the 09:31 bar, ``later`` the
    first close from 09:31 on, ``last`` close of the last bar, ``known`` last close stamped up to
    15:48 (12:48 on an early close). ``first``: open of the first bar (the fund only)."""
    clock = CONFIG["clock"]
    day = bars.index.normalize()
    stamp = np.asarray(bars.index.hour * 60 + bars.index.minute)
    limit = np.where(early.reindex(day).to_numpy(dtype=bool), _minute(clock["known_early"]),
                     _minute(clock["known"]))
    start = _minute(clock["fallback_open"])
    close = bars["close"]

    def pick(mask, how):
        return getattr(close[mask].groupby(day[mask]), how)()
    out = pd.DataFrame({"at_open": pick(stamp == start, "first"),
                        "later": pick(stamp >= start, "first"),
                        "last": close.groupby(day).last(), "known": pick(stamp <= limit, "last"),
                        "first": bars["open"].groupby(day).first()})
    out.index.name = "date"
    return out


def fills_table(labels, end) -> pd.DataFrame:
    """:func:`day_fills` of every label up to ``end``, long format; cached per ``end``."""
    path = private_dir() / f"fills_{pd.Timestamp(end).date()}.parquet"
    if path.exists():
        table = pd.read_parquet(path)
        if set(labels) <= set(table["ticker"]):
            return table
    early = minute_store.sessions(None, end, store_dir())["early_close"]
    parts = []
    for label in labels:
        bars = minute_store.read_bars(label, None, end, store=store_dir())
        parts.append(day_fills(bars, early).assign(ticker=label).reset_index())
    table = pd.concat(parts, ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path)
    return table


# --------------------------------------------------------------------------------- factors
def dividend_factors(close: pd.DataFrame, raw: pd.DataFrame, split: pd.DataFrame,
                     events: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """``g`` on the days of ``split`` from the daily store's total return factor (close / raw), and
    the refused steps: above ``factor_step`` without a line in the event list."""
    factor = (close / raw).reindex(split.index).ffill() * split
    g = (factor / factor.shift(1)).fillna(1.0)
    listed = {(e.ticker, e.date) for e in events.itertuples() if e.kind == "distribution"}
    refused = []
    rows, cols = np.nonzero(((g - 1.0).abs() > CONFIG["factor_step"]).to_numpy())
    for i, j in zip(rows, cols, strict=True):
        name, day = g.columns[j], g.index[i]
        if (name, day) not in listed:
            refused.append({"ticker": name, "date": day, "factor": float(g.iloc[i, j])})
            g.iloc[i, j] = 1.0
    return g.clip(lower=1.0), refused


def early_refusals(close: pd.DataFrame, raw: pd.DataFrame, before) -> list[dict]:
    """The same for days before the minute data: a step of the store's factor above the limit
    that the raw price does not mirror."""
    factor = close / raw
    step = factor / factor.shift(1)
    left = (raw / raw.shift(1) * step - 1.0).abs()
    bad = (((step - 1.0).abs() > CONFIG["factor_step"]) & (left > CONFIG["raw_step_tolerance"])
           ).loc[: pd.Timestamp(before) - pd.Timedelta(days=1)]
    return [{"ticker": name, "date": day, "factor": float(step.loc[day, name])}
            for name in bad for day in bad.index[bad[name]]]


def undo(close: pd.DataFrame, refused: list[dict]) -> pd.DataFrame:
    """Ranking closes without the refused steps: earlier closes are multiplied back."""
    close = close.copy()
    for r in refused:
        close.loc[close.index < r["date"], r["ticker"]] *= r["factor"]
    return close


# ----------------------------------------------------------------------------------- panels
def member_table(end, *, delisted: bool, bars: bool = False):
    """The joined daily panel from ``daily_from`` on, only names that are ever members in it."""
    return stock_join.joined_panel("ndx100", pd.Timestamp(end), root=store_dir(),
                                   drop_labels=ndx.SECOND_CLASSES, use_delisted=delisted,
                                   with_bars=bars)


def minute_labels(sources: pd.DataFrame, known) -> dict[str, str]:
    """Column of the joined panel -> label of the minute data."""
    out = {}
    for row in sources.itertuples():
        hits = [x for x in str(row.labels).split(",") if x in known]
        if hits:
            out[row.column] = hits[0]
    if len(set(out.values())) != len(out):
        raise ValueError("two columns claim one minute label")
    return out


def tbill(end, days) -> pd.Series:
    rf = tbill_daily(quant_store.read_rates(store_dir()).loc[: pd.Timestamp(end)], days)
    rf.index.name = "date"
    return rf.rename("rf")


def fund_daily(end, days) -> pd.DataFrame:
    return pd.DataFrame({f: xa.load_etf_panel(f, [FUND], end=str(pd.Timestamp(end).date()))[FUND]
                         for f in ("open", "close", "adj_close")}).reindex(days)


def ended_flags(days, names, segment: pd.DataFrame, last: pd.Series, end) -> pd.DataFrame:
    """True from the session after a series' last bar on (if it stopped before ``end``), and on
    the first day of a new company under the label."""
    out = pd.DataFrame(False, index=days, columns=names)
    for name in names:
        if last[name] < pd.Timestamp(end):
            out.loc[out.index > last[name], name] = True
        s = segment[name].dropna()
        out.loc[s.index[(s != s.shift(1)) & s.shift(1).notna()], name] = True
    return out


def fetch_main(start, end) -> dict:
    end = pd.Timestamp(end)
    root = store_dir()
    joined = member_table(end, delisted=True)
    label = minute_labels(joined.sources, set(minute_store.tickers(root)))
    begin = pd.Timestamp(CONFIG["bars_from"])
    days = joined.close.index[joined.close.index >= pd.Timestamp(CONFIG["daily_from"])]
    member = joined.member.loc[days]
    ever = [c for c in member if member.loc[begin:, c].any()]
    lost = sorted(set(ever) - set(label))
    if lost:
        raise ValueError(f"members without minute data: {lost}")
    label = {c: label[c] for c in ever}
    names = sorted(label.values())

    def take(frame):
        return frame.loc[days, ever].rename(columns=label)[names]
    close, raw = take(joined.close), take(joined.close_raw)
    calendar = minute_store.sessions(None, end, root)
    crosses = minute_store.read_crosses(names, None, end, store=root)
    wide = {f: crosses.pivot(index="date", columns="ticker", values=f).reindex(
        index=calendar.index, columns=names) for f in
        ("open_cross", "close_cross", "split_factor", "segment")}
    table = fills_table([*names, FUND], end)
    bar = {f: table.pivot(index="date", columns="ticker", values=f).reindex(
        index=calendar.index, columns=[*names, FUND]) for f in (*FILL_COLUMNS, "first")}
    split = wide["split_factor"].ffill().bfill()
    g, refused = dividend_factors(close, raw, split, minute_store.read_events(names, store=root))
    early = early_refusals(close, raw, begin)
    c = wide["close_cross"].fillna(bar["last"][names])
    o_in = wide["open_cross"].fillna(bar["at_open"][names])
    o_out = o_in.fillna(bar["later"][names])
    known = bar["known"][names].fillna(wide["open_cross"]).fillna(c.ffill().shift(1))
    last = minute_store.coverage(root)["last"].reindex(names)
    fields = {"o_in": o_in, "o_out": o_out, "c_in": c, "c_out": c, "kc": known, "g": g,
              "sf": split, "ended": ended_flags(calendar.index, names, wide["segment"], last,
                                                end)}
    fund = fund_daily(end, days)
    qqq = pd.DataFrame({"open": bar["first"][FUND].fillna(fund["open"]),
                        "close": bar["last"][FUND].fillna(fund["close"])}, index=calendar.index)
    factor = fund["adj_close"] / fund["close"]
    qqq["g"] = (factor / factor.shift(1)).reindex(calendar.index).fillna(1.0)
    qqq["held"] = fund["adj_close"].pct_change(fill_method=None).reindex(calendar.index)
    prices = undo(undo(close, refused), early)
    prices[FUND] = fund["adj_close"]
    notes = pd.DataFrame([*refused, *early], columns=["ticker", "date", "factor"])
    return {"prices": prices, "rf": tbill(end, days),
            "extra": {"member": take(joined.member), "close_raw": raw, "qqq": qqq,
                      "open_cross": wide["open_cross"], "close_cross": wide["close_cross"],
                      "refused": notes.set_index("date").sort_index(), **fields}}


def fetch_opens(start, end) -> dict:
    """``ndx_daily_opens_2008_2018``: adjusted daily open and close of the store alone."""
    end = pd.Timestamp(end)
    joined = member_table(end, delisted=False, bars=True)
    names = list(joined.close.columns)
    days = joined.close.index[joined.close.index >= pd.Timestamp(start or "2007-01-03")]
    close = joined.close.loc[days]
    opens = joined.bars["open"].loc[days].where(lambda x: x > 0)
    ones = pd.DataFrame(1.0, index=days, columns=names)
    last = joined.sources.set_index("column")["last"].reindex(names)
    early = early_refusals(close, joined.close_raw.loc[days], end + pd.Timedelta(days=1))
    factor_ok = undo(close, early)
    scale = factor_ok / close
    close, opens = factor_ok, opens * scale
    flags = ended_flags(days, names, ones, last, end - pd.Timedelta(days=7))
    fund = fund_daily(end, days)
    factor = fund["adj_close"] / fund["close"]
    qqq = pd.DataFrame({"open": fund["open"], "close": fund["close"],
                        "g": (factor / factor.shift(1)).fillna(1.0),
                        "held": fund["adj_close"].pct_change(fill_method=None)})
    prices = close.copy()
    prices[FUND] = fund["adj_close"]
    notes = pd.DataFrame(early, columns=["ticker", "date", "factor"]).set_index("date")
    return {"prices": prices, "rf": tbill(end, days),
            "extra": {"member": joined.member.loc[days], "close_raw": joined.close_raw.loc[days],
                      "qqq": qqq, "open_cross": opens, "close_cross": close,
                      "refused": notes.sort_index(), "o_in": opens, "o_out": opens,
                      "c_in": close, "c_out": close, "kc": close, "g": ones, "sf": ones,
                      "ended": flags}}


# --------------------------------------------------------------------------------- the check
def check(panel, *, crosses: bool = True) -> dict:
    """Coverage only: no return of the rule or of any price series."""
    x = panel.extra
    inside = (panel.prices.index >= panel.eval_start) & (panel.prices.index <= panel.eval_end)
    days = panel.prices.index[inside]
    member = x["member"].loc[days]
    both = (x["open_cross"].notna() & x["close_cross"].notna()).reindex(days).fillna(False)
    m = rule.market_of(panel)
    lists = rule.rankings(m, panel.eval_start, panel.eval_end)
    year = days.year
    own = member.sum(axis=1).groupby(year).sum()
    have = (member & both).sum(axis=1).groupby(year).sum()
    size = [len(v) for v in lists.values()]
    out = {"window": [str(days[0].date()), str(days[-1].date())], "sessions": len(days),
           "sessions_without_fills": len(days.difference(x["c_out"].dropna(how="all").index)),
           "member_days": int(own.sum()),
           "share_with_both_prices": {str(y): round(float(have[y] / own[y]), 5) for y in own.index},
           "share_lacking": float(1.0 - have.sum() / own.sum()),
           "decisions": len(lists), "eligible": [min(size), float(np.median(size)), max(size)],
           "refused_factor_steps": [
               {"ticker": r.ticker, "date": str(d.date()), "factor": round(r.factor, 4)}
               for d, r in zip(x["refused"].index, x["refused"].itertuples(), strict=True)],
           "qqq_days_missing": int(x["qqq"].reindex(days).isna().any(axis=1).sum())}
    if crosses:
        cross_raw = (x["close_cross"] * x["sf"]).reindex(days)
        gap = (cross_raw / x["close_raw"].loc[days] - 1.0).abs().where(member)
        limit = CONFIG["data_check"]["close_gap"]
        out["close_gap_median_bp"] = float(np.nanmedian(gap.to_numpy()) * 1e4)
        out["close_gap_above_limit"] = int((gap > limit).sum().sum())
        out["share_above_limit"] = float((gap > limit).sum().sum() / own.sum())
        out["names_above_limit"] = {k: int(v) for k, v in (gap > limit).sum().items() if v}
    out["problems"] = problems(out, crosses)
    return out


def problems(checked: dict, crosses: bool) -> list[str]:
    found = []
    limit = CONFIG["data_check"]["max_share"]
    if checked["sessions_without_fills"]:
        found.append("sessions without any fill price")
    if checked["qqq_days_missing"]:
        found.append("QQQ has holes")
    if checked["eligible"][0] < 20:
        found.append("a decision has fewer than 20 eligible names")
    if crosses and checked["share_lacking"] > limit:
        found.append(f"{checked['share_lacking']:.2%} of member-days lack a cross")
    if crosses and checked["share_above_limit"] > limit:
        found.append(f"{checked['share_above_limit']:.2%} of closing crosses off the daily close")
    return found
