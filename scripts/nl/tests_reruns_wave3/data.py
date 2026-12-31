# ruff: noqa: E501
"""The bought prices in the form the parents' rules take, and nothing about a rule.

    b = load_bought()                         # wide tables of every line that was ever a member
    new_dict(b, "sp500", "SPY", ...)          # {"prices", "rf", "extra"} for bench.guard

A line is a permanent number; its column is the vendor's last symbol plus ``.sh`` (one to one). S&P 500 membership is
the panel's (additions and removals by effective day, 96 of 96 quarterly lists met); Nasdaq-100 membership is the
desk's own file, each label matched to the line that carried the symbol on that day. Endings are the panel's own
function with its own settings, also for lines the panel leaves out (receipts of foreign companies). Statistics only
leave the programs (licence, docs/research/next-level/data/sharadar.md).
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk import store

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "reruns_wave3.yaml").read_text())
END = pd.Timestamp(CONFIG["end"])
SUFFIX = CONFIG["new"]["suffix"]
if str(ROOT / "scripts/research/sharadar") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts/research/sharadar"))

FIELDS = ("open", "high", "low", "close", "closeadj", "closeunadj", "volume")


@dataclass
class Bought:
    """Wide tables, day x column. ``level`` total return; ``open``, ``high``, ``low`` on the same scale; ``raw`` as
    traded; ``usd`` dollars traded. ``member``: index -> flags. ``ends``: one row a line that ended."""

    level: pd.DataFrame
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    raw: pd.DataFrame
    usd: pd.DataFrame
    member: dict[str, pd.DataFrame]
    ends: pd.DataFrame
    sector: pd.Series
    second: list[str]
    ndx_table: pd.DataFrame

    @property
    def days(self) -> pd.DatetimeIndex:
        return self.level.index


# ------------------------------------------------------------------------------------ versions
def sha(path: Path, digits: int) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:digits]


def require_versions() -> dict:
    """Stop unless the store holds exactly what the plan names."""
    import panel

    from quantdesk import data_version

    out = {n: data_version.require(code).code for n, code in CONFIG["data_versions"].items()}
    got = sha(panel.store() / "panel/meta.json", 12)
    if got != CONFIG["panel_meta"]:
        raise SystemExit(f"the panel is {got}, not the one the plan names")
    for name, code in json.loads((panel.store() / "panel/meta.json").read_text())["source"].items():
        if panel.sha(panel.store() / "clean" / name) != code:
            raise SystemExit(f"{name} is not the file the panel was built from")
    for name, code in CONFIG["pinned_files"].items():
        now = sha(store.root() / name, 16)
        if now != code:
            raise SystemExit(f"{name} is {now}, not {code}")
        out[name] = now
    return {**out, "panel": got}


# ------------------------------------------------------------------------------------ labels to lines
def bare(symbol: str) -> str:
    """The vendor adds a number to a symbol that was used before; a class stands behind a dot there, a dash here."""
    return re.sub(r"\d+$", "", str(symbol)).replace(".", "-")


def symbol_spells(tickers: pd.DataFrame, changes: pd.DataFrame) -> pd.DataFrame:
    """``line symbol start end`` (end exclusive): the symbol a line carried, from its changes of symbol."""
    by = {k: list(zip(g.day, g.contraticker, strict=True))
          for k, g in changes.sort_values("day", kind="stable").groupby("ticker")}
    rows = []
    for t in tickers.itertuples():
        since = t.first
        for day, before in by.get(t.ticker, []):
            rows.append((t.ticker, bare(before), since, day))
            since = day
        rows.append((t.ticker, bare(t.ticker), since, t.last + pd.Timedelta(days=1)))
    return pd.DataFrame(rows, columns=["line", "symbol", "start", "end"])


def match_labels(spells: pd.DataFrame, members: pd.DataFrame, by_hand: dict) -> pd.DataFrame:
    """One row per interval and line: ``label start end line since until how``. First the line that carried the label on
    those days; if none did, the line whose last symbol it is; two at once or a hand entry: ``by_hand`` decides."""
    lines = spells.groupby("line").agg(start=("start", "min"), end=("end", "max"))
    last = spells.groupby("line").tail(1).set_index("symbol")["line"]
    rows = []
    for m in members.itertuples():
        def cut(line, a, b, how, m=m):
            a, b = max(a, m.start), min(b, m.end)
            if a < b:
                rows.append((m.label, m.start, m.end, line, a, b, how))

        if m.label in by_hand:
            since = m.start
            for line in by_hand[m.label]:
                cut(line, max(since, lines.start[line]), lines.end[line], "by hand")
                since = max(since, lines.end[line])
            continue
        own = spells[(spells.symbol == m.label) & (spells.start < m.end) & (spells.end > m.start)]
        today = last[last.index == m.label]
        whole = [x for x in today if lines.start[x] < m.end and lines.end[x] > m.start]
        covered = sum((min(r.end, m.end) - max(r.start, m.start)).days for r in own.itertuples())
        if len(whole) == 1 and covered < 0.98 * (m.end - m.start).days:
            cut(whole[0], lines.start[whole[0]], lines.end[whole[0]], "last symbol")
            continue
        for r in own.itertuples():
            cut(r.line, r.start, r.end, "symbol of the day")
    return pd.DataFrame(rows, columns=["label", "start", "end", "line", "since", "until", "how"])


def ndx_members() -> pd.DataFrame:
    m = pd.read_csv(store.meta_dir() / "ndx100_membership.csv", dtype={"ticker": str}, keep_default_na=False)
    out = pd.DataFrame({"label": m["ticker"], "start": pd.to_datetime(m["start"]),
                        "end": pd.to_datetime(m["end"].replace("", None))})
    out["end"] = out["end"].fillna(END + pd.Timedelta(days=1)).clip(upper=END + pd.Timedelta(days=1))
    return out[out["start"] <= END].reset_index(drop=True)


# ------------------------------------------------------------------------------------ the prices
def _raw(lines: list[str]) -> pd.DataFrame:
    import panel
    import pyarrow.parquet as pq

    x = pq.read_table(panel.store() / "clean/stocks.parquet", columns=["ticker", "date", *FIELDS],
                      filters=[("date", "<=", END.date()), ("ticker", "in", lines)]).to_pandas(ignore_metadata=True)
    x["date"] = pd.to_datetime(x["date"])
    if x["date"].max() > END:
        raise ValueError("a day after the end")
    return x


def load_bought() -> Bought:
    import panel

    cfg = panel.config()
    actions, sp500, tickers, cal = panel.read_inputs(cfg, END)
    stocks = tickers[tickers.table == "stocks"].copy()
    if stocks.ticker.duplicated().any() or stocks.permaticker.duplicated().any():
        raise ValueError("a symbol or a permanent number stands twice")
    stocks["first"], stocks["last"] = pd.to_datetime(stocks.firstpricedate), pd.to_datetime(stocks.lastpricedate)
    # a change of symbol names the past, as the exchange moves do: all of them, also later ones (no price)
    every = pd.read_parquet(panel.store() / "clean/actions.parquet")
    changes = every[every.action == "tickerchangefrom"].assign(day=lambda x: pd.to_datetime(x.date))
    table = match_labels(symbol_spells(stocks[stocks["first"] <= END], changes), ndx_members(),
                         CONFIG["ndx100"]["by_hand"])

    days = pd.DatetimeIndex(cal, name="date")
    spells, checks = panel.members(sp500, cal)
    if any(c["only_ours"] or c["only_list"] for c in checks.values()):
        raise ValueError("a quarterly list of the S&P 500 is not met")
    spells = {k: [(a, b) for a, b in v if a < b] for k, v in spells.items()}
    spells = {k: v for k, v in spells.items() if v}
    lines = sorted(set(spells) | set(table.line))
    x = _raw(lines)
    scale = x["closeadj"] / x["close"]
    x = x.assign(level=x["closeadj"], usd=x["close"] * x["volume"], raw=x["closeunadj"],
                 open=x["open"] * scale, high=x["high"] * scale, low=x["low"] * scale)
    wide = {}
    for field in ("level", "open", "high", "low", "raw", "usd"):
        w = x.pivot(index="date", columns="ticker", values=field).reindex(index=days, columns=lines)
        wide[field] = w.where(w > 0) if field != "usd" else w
    flags = {"sp500": pd.DataFrame(False, index=days, columns=lines),
             "ndx100": pd.DataFrame(False, index=days, columns=lines)}
    for k, v in spells.items():
        for a, b in v:
            flags["sp500"].iloc[a:b, flags["sp500"].columns.get_loc(k)] = True
    for r in table.itertuples():
        flags["ndx100"].loc[(days >= r.since) & (days < r.until), r.line] = True

    # endings: the panel's own function on just these lines, whatever their kind
    own = {**cfg, "category_starts": ""}
    raw = panel.read_raw(own, END, set(lines), actions)
    _, _, ends, _ = panel.compute(raw, actions, sp500, tickers, own, cal, set(lines))
    symbol = dict(zip(stocks.permaticker, stocks.ticker, strict=True))
    ends = ends.assign(line=ends["sec"].map(symbol))
    known = pd.read_parquet(panel.store() / "panel/ends.parquet").set_index("sec")
    both = ends[ends["sec"].isin(known.index)].set_index("sec")
    for name in CONFIG["new"]["delisting"].values():
        if not np.allclose(both[name], known.loc[both.index, name]):
            raise ValueError(f"{name}: an ending differs from the panel's")

    kind = stocks.set_index("ticker")["sector"].reindex(lines)
    rename = {k: k + SUFFIX for k in lines}
    second = [k + SUFFIX for k in CONFIG["second_classes"] if k in lines]
    return Bought(**{k: v.rename(columns=rename).rename_axis(columns=None) for k, v in wide.items()},
                  member={k: v.rename(columns=rename).rename_axis(columns=None) for k, v in flags.items()},
                  ends=ends.assign(column=ends["line"] + SUFFIX), sector=kind.rename(index=rename),
                  second=second, ndx_table=table)


# ------------------------------------------------------------------------------------ dicts for the guard
def funds(names: list[str], days: pd.DatetimeIndex) -> pd.DataFrame:
    """Adjusted closes from the store, the parents' own source, for old and new paths alike."""
    import loaders_xasset as xa

    out = xa.load_etf_panel("adj_close", names, end=str(END.date())).reindex(days)[names]
    out.columns.name, out.index.name = None, "date"
    return out


def bills(days: pd.DatetimeIndex) -> pd.Series:
    from quantdesk.strategies.momentum_rotation import tbill_daily

    before = pd.DatetimeIndex([days[0] - pd.offsets.BDay(1)])
    rf = tbill_daily(store.read_rates().loc[:END], before.append(days)).iloc[1:].rename("rf")
    rf.index.name = "date"
    return rf


def sector_codes(b: Bought, columns: list[str], names: list[str]) -> pd.DataFrame:
    code = {s: float(k) for k, s in enumerate(names)}
    own = b.sector.reindex(columns).map(CONFIG["sectors"]).map(code).fillna(-1.0).to_numpy()
    return pd.DataFrame(np.tile(own, (len(b.days), 1)), index=b.days, columns=columns)


def new_dict(b: Bought, index: str, bench: str, *, kind: str, tables: dict, keep: pd.DataFrame | None = None) -> dict:
    """The dict the parent of ``kind`` takes. ``tables``: funds, rf, trend, sector names. ``keep``: day x column, the
    member days that stay (path C cut)."""
    flags = b.member[index]
    drop = set(b.second) if kind in ("ndx_leaders", "slope_rank") else set()
    cols = [c for c in flags.columns if flags[c].any() and c not in drop]
    member = flags[cols] & b.level[cols].notna()
    if keep is not None:
        member &= keep.reindex(index=member.index, columns=cols, fill_value=False)
    prices = b.level[cols].copy()
    prices[bench] = tables["funds"][bench]
    extra = {"member": member}
    if kind != "rotation":
        extra["close_raw"] = b.raw[cols]
    if kind == "mom_div":
        extra |= {"dollar_volume": b.usd[cols], "dollar_volume_traded": b.usd[cols], "factors": tables["factors"],
                  "tbill": tables["rf"].rename("tbill")}
    if kind == "ndx_leaders":
        extra["tbill"] = tables["rf"].rename("tbill")
    if kind == "slope_rank":
        extra |= {"high": b.high[cols], "low": b.low[cols], "trend": tables["trend"]}
    if kind == "sector":
        extra |= {"dollar_volume": b.usd[cols], "open": b.open[cols],
                  "sector": sector_codes(b, cols, tables["sector_names"])}
    return {"prices": prices, "rf": tables["rf"], "extra": extra}


def delisting(b: Bought, columns, table: str) -> dict[str, float]:
    """The engine's ``delisting``: every line that ended before the last day has its own entry."""
    e = b.ends[b.ends["column"].isin(set(columns))]
    out = dict(zip(e["column"], e[table].astype(float), strict=True))
    last = b.level[[c for c in columns if c in b.level.columns]].apply(pd.Series.last_valid_index)
    absent = [c for c, d in last.items() if d < b.days[-1] and c not in out]
    if absent:
        raise KeyError(f"{len(absent)} lines end and stand in no table of endings")
    return out


# ------------------------------------------------------------------------------------ the same company in both sources
def pairs(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """``new old share`` per calendar year: the old column whose daily returns are the line's. Identity only."""
    p = CONFIG["pairs"]
    days = new.index.intersection(old.index)
    a, b = (np.vstack([np.full((1, x.shape[1]), np.nan), np.diff(np.log(x.loc[days].to_numpy(float)), axis=0)])
            for x in (new, old))
    rows = []
    for y in np.unique(days.year):
        at = np.flatnonzero(days.year == y)
        A, B = a[at], b[at]
        near_b = np.flatnonzero(np.isfinite(B).sum(axis=0) >= p["min_days"])
        for i in np.flatnonzero(np.isfinite(A).sum(axis=0) >= p["min_days"]):
            both = np.isfinite(A[:, [i]]) & np.isfinite(B[:, near_b])
            n = both.sum(axis=0)
            with np.errstate(invalid="ignore"):
                eq = ((np.abs(A[:, [i]] - B[:, near_b]) < p["same_day"]) & both).sum(axis=0) / np.maximum(n, 1)
            eq[n < p["min_days"]] = 0
            if not len(eq):
                continue
            u, v = np.where(both, A[:, [i]], 0.0), np.where(both, B[:, near_b], 0.0)
            m = np.maximum(n, 1)
            u, v = np.where(both, u - u.sum(0) / m, 0.0), np.where(both, v - v.sum(0) / m, 0.0)
            with np.errstate(all="ignore"):
                c = np.nan_to_num(np.where(n >= p["min_days"], (u * v).sum(0)
                                           / np.sqrt((u**2).sum(0) * (v**2).sum(0)), 0))
            eq[c < p["also_corr"]] = 0
            k = int(eq.argmax())
            good = eq[k] >= p["same_share"]
            if not good:
                k = int(c.argmax())
                good = c[k] >= p["same_corr"]
            if good:
                rows.append((int(y), new.columns[i], old.columns[near_b[k]], float(eq[k])))
    out = pd.DataFrame(rows, columns=["year", "new", "old", "share"])
    # two lines that claim one old series (classes of one company): the better match stays
    return out.sort_values(["share", "new"], ascending=[False, True]).drop_duplicates(["year", "old"]).sort_index()


def priced_by_old(b: Bought, old: dict, found: pd.DataFrame) -> pd.DataFrame:
    """Day x line: the old source had a close of this company that day (year by year)."""
    prices, days = old["prices"], b.days
    out = pd.DataFrame(False, index=days, columns=b.level.columns)
    has = prices.notna().reindex(days, fill_value=False)
    for r in found.itertuples():
        at = days.year == r.year
        out.loc[at, r.new] |= has.loc[at, r.old].to_numpy()
    return out
