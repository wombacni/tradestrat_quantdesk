"""The combined panel: a parent's own data plus ``us_panel`` prices for members it cannot price.

    old = {"prices", "rf", "extra"}                        # what the parent's own loader returns
    gaps = find_gaps(raw_intervals, pieces, old closes)    # member days without a store price
    table = identify(gaps, sources, index)                 # is the panel's series that company?
    new, names = add_names(old, table, sources)            # one more column per accepted name

Precedence: a member day with a store price keeps it. The panel is asked only for a run of at least
``min_run`` member sessions without one. The two are never spliced: a company priced by both at
different times has two columns, so no return is computed across sources.

Identity. The membership files give a symbol and dates, no company. A symbol names one company on
a given day, so a match needs a panel series with that symbol that covers the member days and is
either on the quarterly fund lists of that time under the symbol or agrees in its daily returns
with a second price source over a long stretch; where a second source has the days, it must agree.
All of it is a check of the data with hindsight, as in the store audit: it decides which series is
used, never what a rule sees on a day.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk import store, us_panel

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "reruns_wave1.yaml").read_text())
SUFFIX = CONFIG["panel"]["suffix"]
IDENTITY = CONFIG["identity"]
TABLE_COLUMNS = ["label", "start", "end", "sessions", "panel_label", "covered", "list_share",
                 "overlap", "median_gap", "agree", "verdict"]

GOOD = ("same", "same, lists only", "same, returns only")


@dataclass(frozen=True)
class Sources:
    """What is read besides the parent's data. ``raw``: index -> membership file as stored
    (label, start, end; end exclusive). ``lists``: label, ticker, date of the quarterly lists.
    ``second(index, label, start, end)``: closes as traded from another source, or None."""

    panel: us_panel.Panel
    symbol: dict[str, str]
    raw: dict[str, pd.DataFrame]
    lists: pd.DataFrame
    second: Callable[[str, str, pd.Timestamp, pd.Timestamp], pd.Series | None]


# ------------------------------------------------------------------------------ real sources
def raw_membership(index: str) -> pd.DataFrame:
    m = pd.read_csv(store.meta_dir() / f"{index}_membership.csv", dtype={"ticker": str},
                    keep_default_na=False)
    return pd.DataFrame({"label": m["ticker"], "start": pd.to_datetime(m["start"]),
                         "end": pd.to_datetime(m["end"].replace("", None))})


def load_sources(end=CONFIG["end"]) -> Sources:
    """The checked panel, its symbols and lists, the raw membership and the delisted set (used
    here only to compare returns)."""
    import loaders_stocks
    from tests_ndx_leaders import stock_join

    c = CONFIG["panel"]
    panel = us_panel.load(c["universes"], start=c["start"], end=end, lookback=0)
    clean = store.root() / "ext" / "us_smid_universe" / "clean"
    symbols = pd.read_csv(clean / "symbols.csv", dtype=str, keep_default_na=False)
    lists = pd.read_parquet(clean / "membership.parquet", columns=["label", "ticker", "date"])
    raw = {i: raw_membership(i) for i in ("sp500", "ndx100")}
    identity = {i: stock_join.identity_table(i) for i in raw}
    wanted = sorted(set().union(*(t["symbol"] for t in identity.values())))
    bars = loaders_stocks.load_prices(wanted, start=c["start"], end=end,
                                      acknowledge_unapproved=True)
    closes = {s: g["close"].dropna().sort_index() for s, g in bars.groupby("symbol")}

    def second(index, label, start, stop):
        symbol = stock_join.symbol_for(identity[index], label, start, stop)
        return closes.get(symbol)

    return Sources(panel, dict(zip(symbols["label"], symbols["symbol"], strict=True)), raw,
                   lists, second)


# --------------------------------------------------------------------------------- the gaps
def live(days: pd.DatetimeIndex, start, end) -> np.ndarray:
    out = np.asarray(days >= start)
    return out if pd.isna(end) else out & np.asarray(days < end)


def find_gaps(raw: pd.DataFrame, pieces: pd.DataFrame, closes: pd.DataFrame,
              drop_labels=()) -> pd.DataFrame:
    """Runs of member days without a price: ``label start end sessions`` (both days inclusive).

    ``raw``: label, start, end as in the membership file. ``pieces``: label, file, start, end, how
    the parent maps a label to a store file. ``closes``: the parent's closes on the days wanted. A
    file with fewer than ``min_run`` closes inside a piece is a stub and prices nothing."""
    days = closes.index
    has = closes.notna()
    priced: dict[str, np.ndarray] = {}
    for p in pieces.itertuples():
        if not isinstance(p.file, str) or p.file not in has.columns:
            continue
        inside = live(days, p.start, p.end) & has[p.file].to_numpy()
        if inside.sum() >= IDENTITY["min_run"]:
            priced[p.label] = priced.get(p.label, np.zeros(len(days), bool)) | inside
    rows = []
    for label, own in raw.groupby("label"):
        if label in drop_labels:
            continue
        member = np.zeros(len(days), bool)
        for r in own.itertuples():
            member |= live(days, r.start, r.end)
        gap = np.flatnonzero(member & ~priced.get(label, np.zeros(len(days), bool)))
        if not len(gap):
            continue
        for run in np.split(gap, np.flatnonzero(np.diff(gap) > 1) + 1):
            rows.append((label, days[run[0]], days[run[-1]], len(run)))
    return pd.DataFrame(rows, columns=["label", "start", "end", "sessions"])


# ----------------------------------------------------------------------------- the identity
def returns_agree(a: pd.Series, b: pd.Series) -> tuple[int, float, float]:
    """(days, median absolute difference, share of days that agree) of the daily returns on the
    days that both series have. Closes as traded: a split falls on the same day in both."""
    both = pd.concat([a, b], axis=1, join="inner").dropna()
    gap = both.pct_change(fill_method=None).dropna()
    gap = (gap.iloc[:, 0] - gap.iloc[:, 1]).abs()
    if not len(gap):
        return 0, np.nan, np.nan
    return len(gap), float(gap.median()), float((gap <= IDENTITY["close_day"]).mean())


def same_returns(overlap: int, gap: float, agree: float) -> bool | None:
    """None: too few days to say."""
    if overlap < IDENTITY["overlap_days"]:
        return None
    return gap <= IDENTITY["median_gap"] and agree >= IDENTITY["agree_share"]


def covers(priced: int, sessions: int) -> bool:
    return sessions - priced <= IDENTITY["max_missing"] \
        or priced >= IDENTITY["min_cover"] * sessions


def identify(gaps: pd.DataFrame, src: Sources, index: str) -> pd.DataFrame:
    """One row per gap with the panel label and a verdict: ``same`` (on the lists, and the returns
    agree with a second source), ``same, returns only`` (a member that sat on none of our four
    lists under this symbol, long overlap), ``same, lists only`` (no second source has the days),
    or why it is left out."""
    price = src.panel.price
    by: dict[str, list[str]] = {}
    for label in price.columns:
        by.setdefault(src.symbol.get(label, label), []).append(label)
    lists = {k: g for k, g in src.lists.groupby("label")}
    dates = pd.DatetimeIndex(sorted(src.lists["date"].unique()))
    rows = []
    for g in gaps.itertuples():
        row = dict.fromkeys(TABLE_COLUMNS, np.nan) | {
            "label": g.label, "start": g.start, "end": g.end, "sessions": g.sessions,
            "panel_label": "", "covered": 0, "overlap": 0}
        rows.append(row)
        if g.sessions < IDENTITY["min_run"]:
            row["verdict"] = "short hole"
            continue
        found = {c: int(price[c].loc[g.start : g.end].notna().sum()) for c in by.get(g.label, [])}
        found = {c: n for c, n in found.items() if n}
        if not found:
            row["verdict"] = "not in the panel"
            continue
        full = [c for c, n in found.items() if covers(n, g.sessions)]
        best = full[0] if len(full) == 1 else max(found, key=found.get)
        row |= {"panel_label": best, "covered": found[best]}
        if len(full) != 1:
            row["verdict"] = "two companies under the symbol" if full \
                else "does not cover the membership"
            continue
        when = dates[(dates >= g.start - pd.Timedelta(days=IDENTITY["list_lead_days"]))
                     & (dates <= g.end)]
        own = lists.get(best)
        named = 0 if own is None else own.loc[
            (own["ticker"] == g.label) & own["date"].isin(when), "date"].nunique()
        row["list_share"] = named / len(when) if len(when) else 0.0
        listed = row["list_share"] >= IDENTITY["min_list_share"]
        other = src.second(index, g.label, g.start, g.end + pd.Timedelta(days=1))
        if other is not None:
            row["overlap"], row["median_gap"], row["agree"] = returns_agree(
                price[best].loc[g.start : g.end], other)
        same = same_returns(row["overlap"], row["median_gap"], row["agree"])
        if same is False:
            row["verdict"] = "returns differ"
        elif same and (listed or row["overlap"] >= IDENTITY["overlap_alone"]):
            row["verdict"] = "same" if listed else "same, returns only"
        else:
            row["verdict"] = "same, lists only" if listed else "not on the lists of the time"
    return pd.DataFrame(rows, columns=TABLE_COLUMNS)


def accepted(table: pd.DataFrame) -> pd.DataFrame:
    return table[table["verdict"].isin(GOOD)]


# --------------------------------------------------------------------------------- the panel
def usable_close(panel: us_panel.Panel, label: str) -> pd.Series:
    """Total-return level without the closes the panel marks (no signal, no fill on them; the next
    good close carries the return). The last close stays: the delisting return starts from it."""
    close = panel.close[label]
    if CONFIG["mask_suspect"] and close.notna().any():
        bad = panel.suspect[label].to_numpy(copy=True)
        bad[close.index.get_loc(close.last_valid_index())] = False
        close = close.mask(bad)
    return close


def add_names(old: dict, table: pd.DataFrame, src: Sources) -> tuple[dict, dict[str, str]]:
    """``old`` with a column ``<label>.up`` per accepted company, and ``{column: panel label}``.
    ``old`` itself is returned when there is nothing to add. The member flag stands on the days of
    the gap on which the panel has a price; earlier prices of the column are look-back only."""
    good = accepted(table)
    if not len(good):
        return old, {}
    days, p = old["prices"].index, src.panel
    names = {f"{label}{SUFFIX}": label for label in sorted(good["panel_label"].unique())}
    if set(names) & set(old["prices"].columns):
        raise ValueError("a panel column has the name of an old one")
    close = pd.DataFrame({c: usable_close(p, k) for c, k in names.items()}).reindex(days)
    fields = {"close_raw": p.price, "dollar_volume": p.dollar_volume,
              "dollar_volume_traded": p.dollar_volume}
    flags = pd.DataFrame(False, index=days, columns=list(names))
    for g in good.itertuples():
        column = f"{g.panel_label}{SUFFIX}"
        flags[column] |= np.asarray((days >= g.start) & (days <= g.end)) \
            & close[column].notna().to_numpy()
    extra = dict(old["extra"])
    extra["member"] = pd.concat([extra["member"], flags], axis=1)
    for field, wide in fields.items():
        if field in extra:
            more = wide[list(names.values())].set_axis(list(names), axis=1).reindex(days)
            extra[field] = pd.concat([extra[field], more], axis=1)
    return {**old, "prices": pd.concat([old["prices"], close], axis=1), "extra": extra}, names


def without_columns(old: dict, columns) -> dict:
    """``old`` without some instruments (the delisted set's columns of ndx_leaders)."""
    out = {**old, "prices": old["prices"].drop(columns=list(columns)), "extra": dict(old["extra"])}
    for field in ("member", "close_raw", "dollar_volume", "dollar_volume_traded"):
        if field in out["extra"]:
            out["extra"][field] = out["extra"][field].drop(columns=list(columns), errors="ignore")
    return out


def delistings(new: dict, names: dict[str, str], src: Sources, table: str,
               store_default: float) -> tuple[dict[str, float], dict[str, str]]:
    """The engine's ``delisting`` and the reason per column. A store series that stops takes the
    panel's entry if the panel holds the same symbol, the same returns and the same end (within
    ``end_days`` sessions); else the parent's own value."""
    paid = src.panel.delisting(table)
    reason = dict(zip(src.panel.ends["label"], src.panel.ends["reason"], strict=True))
    out = {c: float(paid[k]) for c, k in names.items() if k in paid}
    why = {c: reason[k] for c, k in names.items() if k in paid}
    prices = new["prices"]
    member = new["extra"]["member"]
    raw = new["extra"].get("close_raw", prices)
    for column in member.columns:
        last = prices[column].last_valid_index()
        if column in names or last is None or last == prices.index[-1] \
                or last < src.panel.price.index[0]:
            continue
        for label in [k for k in paid if src.symbol.get(k, k) == column]:
            series = src.panel.price[label]
            end = series.last_valid_index()
            apart = abs(prices.index.searchsorted(end) - prices.index.searchsorted(last))
            if apart <= IDENTITY["end_days"] and same_returns(*returns_agree(raw[column], series)):
                out[column], why[column] = float(paid[label]), reason[label]
    out["*"] = float(store_default)
    return out, why


# ----------------------------------------------------------------------------- counts only
def coverage(gaps: pd.DataFrame, table: pd.DataFrame, src: Sources,
             days: pd.DatetimeIndex) -> dict:
    """Unpriced member-days per year before and after, and the verdicts. Counts, no price."""
    good = accepted(table)
    before = pd.Series(0, index=sorted(set(days.year)))
    after = before.copy()
    for g in gaps.itertuples():
        run = days[(days >= g.start) & (days <= g.end)]
        left = run
        hit = good[(good["label"] == g.label) & (good["start"] == g.start)]
        if len(hit):
            series = src.panel.price[hit.iloc[0]["panel_label"]].reindex(run)
            left = run[series.isna().to_numpy()]
        before = before.add(pd.Series(run.year).value_counts(), fill_value=0)
        after = after.add(pd.Series(left.year).value_counts(), fill_value=0)
    long = table[table["sessions"] >= IDENTITY["min_run"]]
    return {
        "unpriced_member_days": {str(y): [int(before[y]), int(after[y])] for y in before.index},
        "unpriced_total": [int(before.sum()), int(after.sum())],
        "gaps": int(len(table)), "names_added": int(good["panel_label"].nunique()),
        "verdicts": table["verdict"].value_counts().to_dict(),
        "verdict_days": table.groupby("verdict")["sessions"].sum().to_dict(),
        "left_out": [f"{r.label} {r.start.date()} to {r.end.date()}: {r.verdict}"
                     for r in long.itertuples() if r.verdict not in GOOD],
        "returns_only": sorted(table.loc[table["verdict"] == "same, returns only", "label"]),
        "lists_only": sorted(table.loc[table["verdict"] == "same, lists only", "label"]),
    }


def twins(new: dict, names: dict[str, str]) -> list[str]:
    """Added columns whose returns equal those of another member on the same days: one company
    under two names, which a rule would count twice."""
    member = new["extra"]["member"]
    days = member.index[member[list(names)].any(axis=1)] if names else member.index[:0]
    if not len(days):
        return []
    r = new["prices"][list(member.columns)].pct_change(fill_method=None).where(member).loc[days]
    out = []
    for c in names:
        own = r[c].dropna()
        gap = r.loc[own.index].drop(columns=c).sub(own, axis=0).abs()
        near = (gap < 1e-4).sum() / gap.notna().sum()
        near = near[(near > 0.9) & (gap.notna().sum() >= IDENTITY["overlap_days"])]
        out += [f"{c} = {k}" for k in near.index]
    return out
