"""Data of the two earnings reruns: which panel series an event's company has, the old panel with
the reused tickers cut (path S), the new panel (path C), and the count of faulty positions.

    old = base.build(first, end)                    path B, the parents' own loader
    cuts = reused(old)                              where a ticker went to another company
    split = build_split(first, end, cuts)           path S: the same loader, those series cut
    pairs, labels = identify(old["extra"]["events"], old, src, lists)
    new = with_panel(old, labels, src)              path C

``base`` is ``tests_earn_reaction.data``, the loader both parents use. For path S four of its
reading functions are wrapped, so that the later company is another ticker (``ABC#1``); all that the
loader does with a series that stops (continuation, deal filings, -55%) then happens by itself. For
path C nothing is patched: the panel's series become columns ``<label>.up`` and the events of a
mapped company carry that name as their ticker, which is how the parents' ``resolve`` finds one.
"""

from __future__ import annotations

import contextlib

import numpy as np
import pandas as pd
from tests_earn_reaction import data as base
from tests_earn_reaction import rule as base_rule
from tests_reruns_wave1 import data as wave1

from .sectors import CONFIG

RULES = CONFIG["events"]
SUFFIX = wave1.SUFFIX
PREFIX = base.PREFIX
CUT = "#"
GOOD = ("same", "same, no second source", "same, returns only")


def ticker_of(column: str) -> str:
    return column[len(PREFIX):] if column.startswith(PREFIX) else column


def plain_cik(values) -> pd.Series:
    """CIKs as plain digits ("0000320193" and 320193 are one company)."""
    return pd.Series(values).astype("string").str.lstrip("0")


# ----------------------------------------------------------------------------- reused tickers
def long_gaps(raw: pd.DataFrame, sessions: int) -> pd.DataFrame:
    """``column last back n``: holes of more than ``sessions`` sessions inside a series."""
    has = raw.notna().to_numpy()
    rows = []
    for j, column in enumerate(raw.columns):
        at = np.flatnonzero(has[:, j])
        for k in np.flatnonzero(np.diff(at) > sessions + 1):
            rows.append((column, raw.index[at[k]], raw.index[at[k + 1]], at[k + 1] - at[k] - 1))
    return pd.DataFrame(rows, columns=["column", "last", "back", "n"])


def reused(old: dict) -> pd.DataFrame:
    """Long gaps after which the ticker is not known to be the same company: ``same_company`` is
    true where the last release under the ticker before the gap and the first one after it have
    one CIK. Uses the parents' own calendar only, not the panel."""
    gaps = long_gaps(old["extra"]["raw"], RULES["long_gap"])
    table = old["extra"]["events"].dropna(subset=["ticker", "cik"])
    by = {t: (g["available"].to_numpy(), g["cik"].to_numpy()) for t, g in
          table.sort_values("available", kind="stable").groupby("ticker")}
    before, after = [], []
    for g in gaps.itertuples():
        days, cik = by.get(ticker_of(g.column), (np.empty(0, "datetime64[ns]"), np.empty(0)))
        a = int(np.searchsorted(days, np.datetime64(g.last), side="right")) - 1
        b = int(np.searchsorted(days, np.datetime64(g.back), side="left"))
        before.append(cik[a] if a >= 0 else None)
        after.append(cik[b] if b < len(cik) else None)
    gaps["before"], gaps["after"] = before, after
    known = gaps["before"].notna() & gaps["after"].notna()
    gaps["same_company"] = known & (gaps["before"] == gaps["after"])
    return gaps


class _Cuts:
    """The cut dates per ticker. A piece ``ABC#k`` starts with the k-th first day after a gap of
    either source. A source is cut only at its own gaps: for a piece it gives its own unbroken
    stretch that has rows in the piece's days."""

    def __init__(self, gaps: pd.DataFrame):
        cut = gaps[~gaps["same_company"].astype(bool)]
        self.own = {c: np.sort(g["back"].to_numpy("datetime64[ns]"))
                    for c, g in cut.groupby("column")}
        self.all: dict[str, np.ndarray] = {}
        for column, days in self.own.items():
            t = ticker_of(column)
            self.all[t] = np.union1d(self.all.get(t, np.empty(0, "datetime64[ns]")), days)

    def rename(self, table: pd.DataFrame) -> pd.DataFrame:
        """Releases with the name of the piece their day lies in."""
        out = table.copy()
        hit = out["ticker"].isin(list(self.all)).to_numpy()
        names = out["ticker"].to_numpy(dtype=object).copy()
        days = out["available"].to_numpy("datetime64[ns]")
        for i in np.flatnonzero(hit):
            k = int(np.searchsorted(self.all[names[i]], days[i], side="right"))
            names[i] = f"{names[i]}{CUT}{k}" if k else names[i]
        out["ticker"] = names
        return out

    def stretch(self, name: str, days: np.ndarray, column: str) -> np.ndarray:
        """Which of a source's rows (``days``, sorted) belong to the piece ``name``."""
        t, _, k = name.partition(CUT)
        k, cuts = int(k or 0), self.all.get(t)
        if cuts is None:
            return np.ones(len(days), bool)
        lo = cuts[k - 1] if k else np.datetime64("1900-01-01", "ns")
        hi = cuts[k] if k < len(cuts) else np.datetime64("2200-01-01", "ns")
        inside = np.flatnonzero((days >= lo) & (days < hi))
        if not len(inside):
            return np.zeros(len(days), bool)
        part = np.searchsorted(self.own.get(column, np.empty(0, "datetime64[ns]")), days,
                               side="right")
        return part == part[inside[0]]


@contextlib.contextmanager
def patched(**functions):
    """``tests_earn_reaction.data`` with some of its reading functions replaced."""
    old = {k: getattr(base, k) for k in functions}
    try:
        for k, f in functions.items():
            setattr(base, k, f)
        yield
    finally:
        for k, f in old.items():
            setattr(base, k, f)


def build_split(first, end, gaps: pd.DataFrame) -> dict:
    """Path S: the parents' loader on the same files, with every reused ticker cut in two."""
    cuts = _Cuts(gaps)
    releases, read_store = base.releases, base.read_store
    read_set, set_actions = base.read_set, base.set_actions

    def my_releases(a, b):
        table, counts = releases(a, b)
        return cuts.rename(table), counts

    def my_store(ticker, stop):
        frame = read_store(ticker.partition(CUT)[0], stop)
        if frame is None or ticker.partition(CUT)[0] not in cuts.all:
            return frame
        # gaps were measured from the first day of the build on
        frame = frame.loc[pd.Timestamp(first):]
        return frame[cuts.stretch(ticker, frame.index.to_numpy("datetime64[ns]"),
                                  ticker.partition(CUT)[0])]

    def my_set(symbols, a, b):
        symbols = set(symbols)
        rows = read_set(sorted({s.partition(CUT)[0] for s in symbols}), a, b)
        whole = rows[~rows["symbol"].isin(list(cuts.all))]
        parts = [whole]
        groups = {s: g for s, g in rows[rows["symbol"].isin(list(cuts.all))].groupby("symbol")}
        for name in sorted(symbols):
            t = name.partition(CUT)[0]
            if t in groups:
                g = groups[t]
                keep = cuts.stretch(name, g["date"].to_numpy("datetime64[ns]"), PREFIX + t)
                parts.append(g[keep].assign(symbol=name))
        return pd.concat(parts, ignore_index=True).sort_values(["symbol", "date"], kind="stable") \
            .reset_index(drop=True)

    def my_actions(stop):
        out = []
        for table in set_actions(stop):
            more = {f"{t}{CUT}{k + 1}": table[t] for t, c in cuts.all.items() if t in table
                    for k in range(len(c))}
            out.append({**table, **more})
        return tuple(out)

    with patched(releases=my_releases, read_store=my_store, read_set=my_set,
                 set_actions=my_actions):
        return base.build(first, end)


# ------------------------------------------------------------------------ event -> panel label
def identify(events: pd.DataFrame, old: dict, src: wave1.Sources,
             lists: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """``(pairs, labels)``: one row per ticker, CIK and panel label with a verdict, and per event
    the label that is used, or None.

    A candidate has a price span that covers day 0. It is the event's company if
    1. the quarterly lists give it the event's CIK **and** the event's ticker is its symbol or its
       ticker on a list, and it is the only such series; returns must agree with the old series of
       that ticker where both have ``overlap_days`` days between the pair's first and last
       release (plus ``overlap_after`` days); or
    2. only one of CIK and ticker matches, it is the only such series, and the returns agree over
       at least ``overlap_alone`` days.
    Else the event keeps the old data. Tolerances are wave 1's (``returns_agree``)."""
    price, days = src.panel.price, src.panel.price.index
    has = price.notna().to_numpy()
    first = dict(zip(price.columns, days[has.argmax(axis=0)], strict=True))
    last = dict(zip(price.columns, days[len(days) - 1 - has[::-1].argmax(axis=0)], strict=True))
    own = lists[lists["label"].isin(price.columns)]
    known = own.dropna(subset=["cik"])
    by_cik = known.groupby(plain_cik(known["cik"].astype("Int64")).to_numpy())["label"] \
        .agg(lambda s: sorted(set(s))).to_dict()
    named = own.groupby("label")["ticker"].agg(set).to_dict()
    by_ticker: dict[str, list[str]] = {}
    for label in price.columns:
        for t in {src.symbol.get(label, label)} | named.get(label, set()):
            by_ticker.setdefault(t, []).append(label)

    table = events[["ticker", "cik", "available"]].copy()
    table["key"] = plain_cik(table["cik"].to_numpy()).to_numpy()
    table["how"], table["label"] = "no ticker or CIK", None
    how, label = table["how"].to_numpy(dtype=object).copy(), np.full(len(table), None, object)
    usable = table["ticker"].notna().to_numpy() & table["cik"].notna().to_numpy()
    for i, (t, k, day) in enumerate(zip(table["ticker"], table["key"], table["available"],
                                        strict=True)):
        if not usable[i]:
            continue
        a = [x for x in by_cik.get(k, ()) if first[x] <= day <= last[x]]
        b = [x for x in by_ticker.get(t, ()) if first[x] <= day <= last[x]]
        both = [x for x in a if x in b]
        if both:
            how[i], found = "CIK and ticker", both
        elif a and b:
            how[i], found = "CIK and ticker point to different series", []
        elif a or b:
            how[i], found = ("CIK only", a) if a else ("ticker only", b)
        else:
            how[i], found = ("company in the panel at other times" if k in by_cik
                             else "company not in the panel"), []
        if len(found) > 1:
            how[i], found = "two series fit", []
        label[i] = found[0] if found else None
    table["how"], table["label"] = how, label

    raw = old["extra"]["raw"]
    rows = []
    for (t, k, x, h), g in table.dropna(subset=["label"]).groupby(
            ["ticker", "key", "label", "how"], sort=True):
        best = (0, np.nan, np.nan)
        # only while the company reports under this ticker: before and after, the old series of
        # the ticker may be another company, which is the fault this rerun measures
        a = max(first[x], g["available"].min())
        b = min(last[x], g["available"].max() + pd.Timedelta(days=RULES["overlap_after"]))
        agree: list = []
        for column in (t, PREFIX + t):
            if column in raw.columns:
                got = wave1.returns_agree(price[x].loc[a:b], raw[column])
                verdict = wave1.same_returns(*got)
                agree.append(verdict)
                if verdict or (got[0] > best[0] and True not in agree):
                    best = got
        same = True if True in agree else False if False in agree else None
        if h == "CIK and ticker":
            word = {True: "same", None: "same, no second source", False: "returns differ"}[same]
        else:
            word = "same, returns only" if same and best[0] >= RULES["overlap_alone"] \
                else f"{h}, not confirmed"
        rows.append((t, k, x, h, len(g), g["available"].min(), g["available"].max(), *best, word))
    pairs = pd.DataFrame(rows, columns=["ticker", "key", "label", "how", "events", "from", "to",
                                        "overlap", "median_gap", "agree", "verdict"])
    good = {(r.ticker, r.key, r.label, r.how): r.verdict for r in pairs.itertuples()}
    table["verdict"] = [good.get((t, k, x, h), h) for t, k, x, h in zip(
        table["ticker"], table["key"], table["label"], table["how"], strict=True)]
    table["label"] = table["label"].where(table["verdict"].isin(GOOD), None)
    return pairs, table[["label", "verdict"]]


# ----------------------------------------------------------------------------------- path C
def split_basis(price: pd.DataFrame, level: pd.DataFrame, volume: pd.DataFrame) -> pd.DataFrame:
    """Volume on one split basis (that of the last day), as the store's: the steps of level over
    price larger than ``split_step`` are splits, smaller ones dividends."""
    step = np.log(level.ffill() / price.ffill()).diff().fillna(0.0)
    step = step.where(step.abs() > np.log1p(RULES["split_step"]), 0.0).to_numpy()
    later = step.sum(axis=0) - np.cumsum(step, axis=0)
    return volume * np.exp(later)


def with_panel(old: dict, labels: pd.DataFrame, src: wave1.Sources, table: str,
               since=None) -> dict:
    """The parents' dict with a column ``<label>.up`` per mapped company. An old series that no
    release from ``since`` on uses any more is left out (memory; ``since`` lies before everything
    a decision of the window looks up). ``table``: the delisting table of the new columns."""
    p, extra = src.panel, old["extra"]
    days = old["prices"].index
    events = extra["events"].copy()
    mapped = labels["label"].notna().to_numpy()
    names = events["ticker"].to_numpy(dtype=object).copy()
    names[mapped] = labels["label"].to_numpy(dtype=object)[mapped] + SUFFIX
    events["ticker"] = names
    use = sorted(set(labels["label"].dropna()))
    columns = [x + SUFFIX for x in use]
    level = pd.DataFrame({x: wave1.usable_close(p, x) for x in use})
    good = level.notna()
    tables = {"raw": p.price[use].where(good), "dollar": p.dollar_volume[use].where(good),
              "volume": split_basis(p.price[use], p.close[use], p.volume[use]).where(good)}
    late = events["available"] >= pd.Timestamp(since or "1900-01-01")
    left = set(events.loc[late, "ticker"].dropna())
    keep = [c for c in extra["raw"].columns if ticker_of(c) in left]
    funds = [c for c in old["prices"].columns if c not in extra["raw"].columns]

    def joined(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
        more = b.set_axis(columns, axis=1).reindex(days)
        return pd.concat([a, more], axis=1).rename_axis("date")

    out = {k: v for k, v in extra.items() if k not in ("raw", "volume", "dollar")}
    out |= {k: joined(extra[k][keep], v) for k, v in tables.items()}
    paid, end = p.delisting(table), p.ends.set_index("label")
    gone = [x for x in use if x in paid and end.at[x, "last"] in days]
    ours = pd.DataFrame({"date": [end.at[x, "last"] for x in gone],
                         "symbol": [x + SUFFIX for x in gone],
                         "ret": [float(paid[x]) for x in gone],
                         "reason": [end.at[x, "reason"] for x in gone]})
    theirs = extra["delisting"]
    theirs = theirs[theirs["symbol"].isin(keep)]
    out["delisting"] = pd.concat([x for x in (theirs, ours) if len(x)], ignore_index=True) \
        if len(theirs) or len(ours) else theirs
    if "stitches" in out:
        out["stitches"] = out["stitches"][out["stitches"]["symbol"].isin(keep)]
    if "mismatch" in out:
        out["mismatch"] = out["mismatch"][out["mismatch"]["symbol"].isin(keep)]
    out["events"] = events
    return {**old, "prices": joined(old["prices"][[*funds, *keep]], level), "extra": out}


def without_factors(values: dict) -> dict:
    """The parents' dict without what no path here reads."""
    drop = ("factors", "unrowed")
    return {**values, "extra": {k: v for k, v in values["extra"].items() if k not in drop}}


# --------------------------------------------------------------------------- faulty positions
def spells(held: pd.DataFrame) -> list[tuple[str, int, int]]:
    """``(column, first, last)`` row of every unbroken stretch with a position."""
    out = []
    for column in held.columns:
        on = held[column].to_numpy() > 1e-12
        if on.any():
            edge = np.flatnonzero(np.diff(np.r_[False, on, False]))
            out += [(column, int(a), int(b) - 1)
                    for a, b in zip(edge[::2], edge[1::2], strict=True)]
    return out


def faulty(result, values: dict, gaps: pd.DataFrame, labels: pd.DataFrame | None,
           src: wave1.Sources | None, start) -> dict:
    """Positions of one run that the reused-ticker fault or a stopped series touched, from
    ``start`` on, and what they booked (sum of weight x return, before cost).

    * ``frozen``: ``frozen`` or more sessions in a row without a price while held, after which the
      price comes back; split into another company under the ticker and a hole of the same one;
    * ``wrong_company``: the position was opened on a release whose CIK and ticker name a panel
      series, but the old prices are not that company's (verdict ``returns differ``);
    * ``past_the_last_trade``: the panel's series of the company has ended and the old series goes
      on giving prices to the position (a dead share carried on, or the next company at once)."""
    prices = values["prices"]
    held = result.held.loc[pd.Timestamp(start):]
    held = held.loc[:, (held != 0).any()]
    prices = prices[list(held.columns)]
    at = prices.index.get_indexer(held.index)
    filled = prices.ffill()
    moves = filled.pct_change(fill_method=None)
    cut = {(g.column, g.last) for g in gaps[~gaps["same_company"].astype(bool)].itertuples()}
    kinds = {k: {"positions": [], "sessions": 0, "booked": 0.0} for k in (
        "frozen_other_company", "frozen_same_company", "wrong_company", "past_the_last_trade")}
    if labels is not None:
        table = values["extra"]["events"].assign(label=labels["label"].to_numpy(),
                                                 verdict=labels["verdict"].to_numpy())
        table = table.dropna(subset=["ticker"]).sort_values("available", kind="stable")
        by = {t: g for t, g in table.groupby("ticker")}
        ends = src.panel.ends.set_index("label")
    every = spells(held)
    for column, a, b in every:
        own = prices[column].to_numpy()
        gone = ~np.isfinite(own[at[a]:at[b] + 1])
        edge = np.flatnonzero(np.diff(np.r_[False, gone, False]))
        hit = None
        for x, y in zip(edge[::2], edge[1::2], strict=True):
            back = np.isfinite(own[at[a] + y:]).any()
            if y - x >= RULES["frozen"] and back:
                # the last price may lie before the position's first full day
                before = np.flatnonzero(np.isfinite(own[:at[a] + x]))
                last = prices.index[before[-1]] if len(before) else None
                hit = ("frozen_other_company" if (column, last) in cut
                       else "frozen_same_company", a + x)
                break
        if hit is None and labels is not None and not column.endswith(SUFFIX):
            g = by.get(ticker_of(column))
            seen = None if g is None else g[g["available"] <= held.index[a]]
            label = None if seen is None or seen.empty else seen["label"].iloc[-1]
            if seen is not None and len(seen) and seen["verdict"].iloc[-1] == "returns differ":
                hit = ("wrong_company", a)
            elif label is not None and label in ends.index:
                stop = ends.at[label, "last"]
                past = a + int(np.searchsorted(held.index[a:b + 1], stop, side="right")) + 1
                if past <= b and stop >= held.index[a] and np.isfinite(
                        own[at[past]:at[b] + 1]).any():
                    hit = ("past_the_last_trade", past)
        if hit is None:
            continue
        kind, row = hit
        days = held.index[row:b + 1]
        got = kinds[kind]
        got["positions"].append(f"{column} {held.index[a].date()} to {held.index[b].date()}")
        got["sessions"] += len(days)
        got["booked"] += float((held.loc[days, column] * moves.loc[days, column].fillna(0.0)).sum())
    years = len(held) / 252
    return {"positions": len(every), **{k: {
        "positions": len(v["positions"]), "which": v["positions"][:40], "sessions": v["sessions"],
        "booked_points_a_year": v["booked"] / years} for k, v in kinds.items()}}


# --------------------------------------------------------------------------------- counts only
def coverage(old: dict, labels: pd.DataFrame, pairs: pd.DataFrame, gaps: pd.DataFrame,
             new: dict, src: wave1.Sources, start) -> dict:
    """Counts of the mapping; no signal and no return."""
    events = old["extra"]["events"]
    inside = (events["available"] >= pd.Timestamp(start)).to_numpy()
    verdict = labels["verdict"][inside]
    raw = new["extra"]["raw"]
    ours = [c for c in raw.columns if c.endswith(SUFFIX)]
    last = raw[ours].apply(pd.Series.last_valid_index)
    stopped = last[last < raw.index[-7]].index
    named = set(new["extra"]["delisting"]["symbol"])
    differ = pairs[pairs["verdict"] == "returns differ"]
    cut = gaps[~gaps["same_company"].astype(bool)]
    late = gaps["back"] >= pd.Timestamp(start)
    return {
        "releases": int(inside.sum()), "by_verdict": verdict.value_counts().to_dict(),
        "mapped": int(labels["label"][inside].notna().sum()),
        "mapped_by_year": {int(y): [int(g.notna().sum()), len(g)] for y, g in
                           labels["label"][inside].groupby(
                               pd.DatetimeIndex(events["available"][inside]).year)},
        "companies_mapped": int(labels["label"].nunique()),
        "pairs": pairs["verdict"].value_counts().to_dict(),
        "returns_differ": [f"{r.ticker} {r.label}: {r.overlap} days, {r.agree:.1%} agree"
                           for r in differ.itertuples()],
        "columns_old": old["prices"].shape[1], "columns_new": new["prices"].shape[1],
        "old_series_kept": sum(not c.endswith(SUFFIX) for c in raw.columns),
        "panel_series_that_end": len(stopped),
        "panel_ends_without_a_delisting_entry": sorted(set(stopped) - named),
        "ends_by_reason": src.panel.ends.set_index("label")["reason"].reindex(
            [c[:-len(SUFFIX)] for c in stopped]).value_counts().to_dict(),
        "long_gaps": int(late.sum()), "of_these_same_company": int(
            (late & gaps["same_company"].astype(bool)).sum()),
        "tickers_cut": int(cut["column"].map(ticker_of).nunique()),
    }


def eligible_counts(panels: dict, start) -> dict:
    """Events that pass the parents' floors (price, traded dollars, history) per path. The same
    call as the parents' data check; neither a cut-off nor a return after the event is used."""
    out = {}
    for name, values in panels.items():
        feat = base_rule.features(_Tables(values))
        ok = base_rule.eligible(feat) & (feat["available"] >= pd.Timestamp(start)).to_numpy()
        col = feat.loc[ok, "col"].astype(str)
        out[name] = {"eligible": int(ok.sum()),
                     "on_panel_series": int(col.str.endswith(SUFFIX).sum()),
                     "on_the_delisted_set": int(col.str.startswith(PREFIX).sum())}
    return out


class _Tables:
    def __init__(self, values: dict):
        self.prices, self.extra = values["prices"], values["extra"]
