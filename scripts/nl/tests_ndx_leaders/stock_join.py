"""The joined stock panel: index members from the price store, and from the delisted set where
the store has no file for a member (pre-registration ndx_leaders, "Data and periods").

    from tests_ndx_leaders import stock_join
    joined = stock_join.joined_panel("ndx100", "2018-12-31")      # or "sp500"
    joined.close, joined.close_raw, joined.member, joined.sources, joined.jumps, joined.missing

What it does, per membership interval of the index (``meta/<index>_membership.csv`` through the
store audit: ticker changes applied, wrong-company series out, recoveries in):

* **Store.** If the store file of the interval has a close on any day of it, the interval is read
  from the store: ``close`` (split and dividend adjusted, with the frozen single-day corrections
  of ``tests_mom_div/price_corrections.yaml``) and ``close_raw`` (as traded). Column name: the
  store ticker.
* **Delisted set** (``ext/us_stocks_delisted``, raw closes from 3 Jan 2011). Otherwise, if
  ``member_identity`` names a symbol for the label with one of the verdicts in
  ``config/research/ndx_leaders.yaml`` (same, same company on another price basis, not testable)
  and the symbol is not on the never list (GEN, WTW, GOLD): a total-return level is chained from
  the raw closes with the set's splits and dividends. The symbol's rows are cut at every hole of
  more than 20 sessions; a piece is kept only if the member is in the index on one of its days,
  so earlier history comes from the same piece only. Column name: ``<symbol>.dl``
  (``<symbol>.dl#2`` for a later piece).
* **Missing split rows.** In a delisted-set piece a raw day move beyond 40% with no split row
  is listed (``jumps``); if the price ratio lies within 1% of a whole-number split ratio (1:n or
  n:1, n = 2..50) the day's return is set to zero.
* Otherwise the member has no series (``missing``).

Which source an interval takes is decided on the whole files (dates only), so it does not depend
on ``end``; no price, date or return after ``end`` is in the result.

Faults to state with any result (data sheet ``us_stocks_delisted.md``): the set's origin is
doubtful; a symbol is not a company and the identity of "not testable" intervals was not checked
against a second source; split rows are missing before 28 March 2014 and some later; dividend
amounts before 2015 are partly too small; rows before 16 Jan 2018 hold survivors only; there are
no delisting returns (a series simply ends). Nothing from here may be committed or published.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import loaders_stocks
import loaders_store_audit as audit
import numpy as np
import pandas as pd
import yaml
from tests_mom_div import stockpanel

from quantdesk import store as quant_store

RULES = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "ndx_leaders.yaml")
    .read_text())["delisted_set"]
SUFFIX = ".dl"
BARS = ("open", "high", "low", "volume")


@dataclass
class Joined:
    """``close``: total-return levels (date x column, NaN without a close). ``close_raw``: closes
    as traded. ``member``: bool, the column's company is an index member on the day. ``sources``:
    one row per column (source store or delisted, file or symbol, labels, first and last close).
    ``jumps``: the listed day moves of the delisted-set pieces. ``missing``: membership intervals
    without any series. ``bars``: open, high, low on the adjusted basis and volume as stored
    (store: the vendor's share basis of today; delisted set: shares of the day), if asked for."""

    close: pd.DataFrame
    close_raw: pd.DataFrame
    member: pd.DataFrame
    sources: pd.DataFrame
    jumps: pd.DataFrame
    missing: pd.DataFrame
    bars: dict


# ------------------------------------------------------------------------------ membership
def interval_pieces(index: str, root=None) -> pd.DataFrame:
    """Every membership interval as pieces with one store file each: label, file (None: the
    store's series is another company's), start, end (exclusive, NaT: still a member).

    The same reading as ``loaders_store_audit.filter_members`` with ``recover=True``: inside a
    recovery interval the recovered file, inside a wrong-company interval nothing, else the
    interval's ticker."""
    members = audit._membership(index, stockpanel.store_root(root))
    wrong = audit.wrong_company_series()
    wrong = wrong[(wrong["index"] == index) & (wrong["verdict"] == "wrong")]
    recovery = audit.recovery_map()
    recovery = recovery[recovery["index"] == index]
    far = pd.Timestamp.max.normalize()
    out = []
    for row in members.itertuples():
        start, end = row.start, (far if pd.isna(row.end) else row.end)
        cuts = {start, end}
        own_r = recovery[recovery["label"] == row.orig]
        own_w = wrong[wrong["label"] == row.orig]
        for table in (own_r, own_w):
            for t in table.itertuples():
                for day in (t.start, far if pd.isna(t.end) else t.end):
                    if start < day < end:
                        cuts.add(day)
        edges = sorted(cuts)
        for a, b in zip(edges[:-1], edges[1:], strict=True):
            inside_r = own_r[(own_r["start"] <= a) & (own_r["end"].isna() | (own_r["end"] > a))]
            inside_w = own_w[(own_w["start"] <= a) & (own_w["end"] > a)]
            file = (inside_r["file"].iloc[-1] if len(inside_r)
                    else None if len(inside_w) else row.ticker)
            file = file if isinstance(file, str) and file else None
            out.append({"label": row.orig, "file": file, "start": a,
                        "end": pd.NaT if b == far else b})
    return pd.DataFrame(out, columns=["label", "file", "start", "end"])


def _live(days: pd.DatetimeIndex, start, end) -> np.ndarray:
    live = days >= start
    return live if pd.isna(end) else live & (days < end)


def _has_close(dates: pd.DatetimeIndex, start, end) -> bool:
    lo = dates.searchsorted(start, side="left")
    hi = len(dates) if pd.isna(end) else dates.searchsorted(end, side="left")
    return bool(hi > lo)


# ---------------------------------------------------------------------------- delisted set
def identity_table(index: str) -> pd.DataFrame:
    """The usable rows of the set's ``member_identity`` for ``index``: label, symbol, start, end."""
    path = loaders_stocks.dataset_dir(loaders_stocks.DS) / "clean" / "member_identity.parquet"
    table = pd.read_parquet(path)
    keep = ((table["index"] == index) & table["verdict"].isin(RULES["verdicts"])
            & table["symbol"].notna() & ~table["symbol"].isin(RULES["never"])
            & ~table["label"].isin(RULES["never"]))
    return table.loc[keep, ["label", "symbol", "start", "end"]].reset_index(drop=True)


def symbol_for(identity: pd.DataFrame, label: str, start, end) -> str | None:
    """The delisted-set symbol of ``label`` for a piece that overlaps one of its identity rows."""
    rows = identity[identity["label"] == label]
    for row in rows.itertuples():
        after_start = pd.isna(end) or row.start < end
        before_end = pd.isna(row.end) or row.end > start
        if after_start and before_end:
            return str(row.symbol)
    return None


def split_like(ratio: float) -> bool:
    """Is a price ratio within the tolerance of 1/n or n for a whole n from 2 to 50?"""
    tolerance = float(RULES["split_tolerance"])
    if not np.isfinite(ratio) or ratio <= 0:
        return False
    for value in (ratio, 1.0 / ratio):
        n = round(value)
        if 2 <= n <= 50 and abs(value / n - 1.0) <= tolerance:
            return True
    return False


def chain(close: pd.Series, splits: pd.Series, dividends: pd.Series
          ) -> tuple[pd.Series, list[dict]]:
    """Total-return level (first row 100) of one piece of raw closes, and its listed jumps.

    ``splits``: ex-date -> new shares per old share; ``dividends``: ex-date -> cash per share.
    An ex-date without a row counts on the next row (``loaders_stocks.total_returns``)."""
    ret = loaders_stocks.total_returns(close, splits, dividends).to_numpy(copy=True)
    raw = close.to_numpy(dtype=float)
    dates = close.index
    ex = np.zeros(len(dates), dtype=bool)
    if len(splits):
        at = dates.searchsorted(pd.DatetimeIndex(splits.index))
        ex[at[(at > 0) & (at < len(dates))]] = True
    jumps = []
    for t in range(1, len(raw)):
        ratio = raw[t] / raw[t - 1]
        if abs(ratio - 1.0) > float(RULES["jump"]) and not ex[t]:
            repaired = split_like(ratio)
            jumps.append({"date": dates[t], "raw_move": ratio - 1.0, "set_to_zero": repaired})
            if repaired:
                ret[t] = 0.0
    ret[0] = 0.0
    return pd.Series(100.0 * np.cumprod(1.0 + ret), index=dates), jumps


def pieces_of(positions: np.ndarray, hole: int) -> list[tuple[int, int]]:
    """(first, last) index into ``positions`` of every run without a hole above ``hole`` rows."""
    if not len(positions):
        return []
    breaks = np.flatnonzero(np.diff(positions) - 1 > hole)
    starts = np.r_[0, breaks + 1]
    ends = np.r_[breaks, len(positions) - 1]
    return list(zip(starts.tolist(), ends.tolist(), strict=True))


# ----------------------------------------------------------------------------------- the join
def joined_panel(index: str, end, *, root=None, drop_labels=(), with_bars: bool = False,
                 use_delisted: bool = True) -> Joined:
    """The joined panel of the members of ``index`` ("ndx100" or "sp500") up to ``end`` on the
    sessions of the store's SPY file. See the module text.

    ``drop_labels``: membership labels that get no member flag (second share classes).
    ``with_bars``: also open, high, low (adjusted basis) and volume. ``use_delisted=False``: the
    store alone."""
    end = pd.Timestamp(end)
    days = stockpanel.calendar(end, root)
    where = stockpanel.store_root(root)
    corrections = stockpanel.load_corrections()
    pieces = interval_pieces(index, root)
    identity = identity_table(index) if use_delisted else None
    fields = ("close", "close_raw", *(BARS if with_bars else ()))

    files: dict[str, pd.DataFrame | None] = {}
    all_dates: dict[str, pd.DatetimeIndex] = {}

    def store_file(name: str):
        if name not in files:
            full = quant_store.read_daily_one(name, where)
            if len(full) and name in corrections:
                full = stockpanel.apply_corrections(full, corrections[name])
            all_dates[name] = pd.DatetimeIndex(full.index[full["close"].notna()]) \
                if len(full) else pd.DatetimeIndex([])
            files[name] = full.loc[:end] if len(full) else None
        return files[name]

    flags: dict[str, np.ndarray] = {}
    labels: dict[str, set] = {}
    wanted: dict[str, list] = {}      # delisted symbol -> [(label, live mask)]
    missing = []
    for piece in pieces.itertuples():
        live = _live(days, piece.start, piece.end)
        if piece.label in drop_labels:
            continue
        in_store = False
        if isinstance(piece.file, str):      # None (NaN in the table): no store series
            store_file(piece.file)
            in_store = _has_close(all_dates[piece.file], piece.start, piece.end)
        if in_store:
            flags[piece.file] = flags.get(piece.file, np.zeros(len(days), bool)) | live
            labels.setdefault(piece.file, set()).add(piece.label)
            continue
        symbol = None if identity is None else symbol_for(identity, piece.label, piece.start,
                                                          piece.end)
        if symbol is None:
            if live.any():
                missing.append({"label": piece.label, "start": piece.start, "end": piece.end,
                                "sessions": int(live.sum())})
            continue
        wanted.setdefault(symbol, []).append((piece.label, live))

    tables: dict[str, dict[str, pd.Series]] = {f: {} for f in fields}
    sources = []
    for name in sorted(flags):
        data = files[name].reindex(days)
        has = data["close"].dropna()
        if not len(has):          # the file's closes all lie after ``end``
            del flags[name]
            continue
        for f in fields:
            tables[f][name] = data[f]
        sources.append({"column": name, "source": "store", "file": name,
                        "labels": ",".join(sorted(labels[name])),
                        "first": has.index[0], "last": has.index[-1]})

    jumps = []
    if wanted:
        ok = {"acknowledge_unapproved": True}
        rows = loaders_stocks.load_prices(sorted(wanted), end=end, **ok)
        splits = loaders_stocks.load_splits(**ok)
        dividends = loaders_stocks.load_dividends(**ok)
        splits = splits[splits["ex_date"] <= end]
        dividends = dividends[dividends["ex_date"] <= end]
        for symbol in sorted(wanted):
            own = rows[(rows["symbol"] == symbol) & rows["close"].notna()].sort_index()
            own = own[own.index.isin(days)]
            position = days.get_indexer(own.index)
            member = np.zeros(len(days), bool)
            for _, live in wanted[symbol]:
                member |= live
            split_rows = splits[splits["symbol"] == symbol].set_index("ex_date")["ratio"]
            cash_rows = dividends[dividends["symbol"] == symbol].groupby("ex_date")["amount"].sum()
            number = 0
            for first, last in pieces_of(position, int(RULES["hole_sessions"])):
                span = position[first : last + 1]
                if not member[span[0] : span[-1] + 1].any():
                    continue
                number += 1
                name = f"{symbol}{SUFFIX}" if number == 1 else f"{symbol}{SUFFIX}#{number}"
                part = own.iloc[first : last + 1]
                level, listed = chain(part["close"], split_rows, cash_rows)
                jumps += [{"column": name, **j} for j in listed]
                inside = np.zeros(len(days), bool)
                inside[span[0] : span[-1] + 1] = True
                flags[name] = member & inside
                tables["close"][name] = level.reindex(days)
                tables["close_raw"][name] = part["close"].reindex(days)
                if with_bars:
                    factor = level / part["close"]
                    for f in ("open", "high", "low"):
                        tables[f][name] = (part[f] * factor).reindex(days)
                    tables["volume"][name] = part["volume"].reindex(days)
                sources.append({"column": name, "source": "delisted", "file": symbol,
                                "labels": ",".join(sorted({lab for lab, _ in wanted[symbol]})),
                                "first": part.index[0], "last": part.index[-1]})
            if not number:
                for label, live in wanted[symbol]:
                    if live.any():
                        missing.append({"label": label, "start": days[live][0], "end": pd.NaT,
                                        "sessions": int(live.sum())})

    columns = sorted(tables["close"])
    frames = {f: pd.DataFrame({c: tables[f][c] for c in columns}, index=days) for f in fields}
    member = pd.DataFrame({c: flags[c] for c in columns}, index=days)
    for frame in (*frames.values(), member):
        frame.index.name = "date"
    return Joined(
        close=frames["close"], close_raw=frames["close_raw"], member=member,
        sources=pd.DataFrame(sources, columns=["column", "source", "file", "labels", "first",
                                               "last"]).sort_values("column", ignore_index=True),
        jumps=pd.DataFrame(jumps, columns=["column", "date", "raw_move", "set_to_zero"]),
        missing=pd.DataFrame(missing, columns=["label", "start", "end", "sessions"]),
        bars={f: frames[f] for f in fields if f in BARS})


def coverage(joined: Joined, min_closes: int = 505, window: int = 510) -> pd.DataFrame:
    """Per year end: columns flagged as members, with a close on the day, and with ``min_closes``
    closes in the last ``window`` sessions. Counts only."""
    close, member = joined.close, joined.member
    has = close.notna()
    enough = has.rolling(window, min_periods=1).sum() >= min_closes
    last = pd.Series(close.index, index=close.index).groupby(close.index.year).max()
    rows = []
    for year, day in last.items():
        flag = member.loc[day]
        rows.append({"year": int(year), "date": day, "member_columns": int(flag.sum()),
                     "with_close": int((flag & has.loc[day]).sum()),
                     "with_history": int((flag & has.loc[day] & enough.loc[day]).sum()),
                     "from_delisted_set": int((flag & has.loc[day] & enough.loc[day]
                                               & close.columns.str.contains(SUFFIX, regex=False)
                                               ).sum())})
    return pd.DataFrame(rows).set_index("year")
