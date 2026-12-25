"""Data of pairs_range: Russell 1000, S&P 400 and S&P 600 members with their dead names, the hedge
funds, and three prices a session from the minute archive.

``fetch(None, end)`` is what ``bench.guard.dev_panel`` calls. It and ``minute_prices`` refuse any
end after the development period before a file is opened. Row t of every daily table holds what was
public at that close; floors and size use data to t-1. Minute bars give prices inside a session
only: everything across the night comes from the daily panel.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import alpaca_daily, data_version, minute_store, us_panel
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from .settings import CONFIG, ID

TABLES = ("member", "suspect", "sic", "sector", "company", "price", "dollars")
SECTORS = list(CONFIG["hedge"]["sector"])
FUNDS = sorted({*CONFIG["hedge"]["sic"].values(), *CONFIG["hedge"]["sector"].values()})
KINDS = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]


class LockedDates(RuntimeError):
    """The years from 2022 on are locked for this test; nothing here opens them."""


def refuse_locked(end) -> pd.Timestamp:
    if end is None or pd.isna(pd.Timestamp(end)):
        raise LockedDates("an end is required: without one the locked years would be read")
    end = pd.Timestamp(end)
    if end > pd.Timestamp(CONFIG["dev_end"]):
        raise LockedDates(f"{end.date()} lies after the development period")
    return end


@dataclass
class Panel:
    """Arrays day x instrument; the first ``n`` instruments are stocks, the rest hedge funds.
    ``close``: total-return level. ``member``: on a public list (stocks only). ``tradable``: above
    the floors on data to t-1, not suspect. ``short_ok``: above the floor of the leg sold short.
    ``pinned``: its last closes sit still. ``fine``: narrow industry code, -1 without one;
    ``sector``: code, -1 without a dated one. ``fund``: per day and stock the column of its hedge
    fund, -1 without one. ``classes``: column pairs. ``dv``: median dollar volume to t-1.
    ``end_row``: row of the last close, ``len(days)`` for a live series; ``pay``: per delisting
    table the return on the day after it. ``market``: the index fund's own long series.
    ``first``, ``p1530``, ``last``: session prices as traded from minute bars, or None."""

    days: pd.DatetimeIndex
    names: list
    n: int
    close: np.ndarray
    raw: np.ndarray
    member: np.ndarray
    tradable: np.ndarray
    short_ok: np.ndarray
    pinned: np.ndarray
    fine: np.ndarray
    sector: np.ndarray
    company: np.ndarray
    fund: np.ndarray
    dv: np.ndarray
    classes: list
    pay: dict
    end_row: np.ndarray
    market: pd.Series
    rf: pd.Series
    first: np.ndarray | None = None
    p1530: np.ndarray | None = None
    last: np.ndarray | None = None
    bench: object = None
    notes: dict = field(default_factory=dict)


# ----------------------------------------------------------------------------- lists and labels
def lists(end) -> pd.DataFrame:
    names = us_panel.load_config()["indexes"]
    path = quant_store.root() / alpaca_daily.load_config()["universe"] / "membership.parquet"
    m = pd.read_parquet(path, columns=["index", "date", "label", "known_from", "cik", "sic",
                                       "sector", "sector_basis"])
    m = m[m["index"].isin([names[k] for k in CONFIG["universe"]])
          & (m["known_from"] <= pd.Timestamp(end))]
    return m.sort_values(["known_from", "date"], kind="stable")


def stepwise(rows, columns, values: np.ndarray, shape: tuple) -> np.ndarray:
    """day x column: the last value whose row has come, NaN before the first one."""
    out = np.full(shape, np.nan)
    ok = (rows < shape[0]) & (columns >= 0)
    out[rows[ok], columns[ok]] = values[ok]
    return pd.DataFrame(out).ffill().to_numpy()


def label_tables(m: pd.DataFrame, days: pd.DatetimeIndex, labels: list) -> dict:
    """SIC code, sector code (both only from a filing dated by then, else -1) and company number
    per day and stock. A list counts from the session after it was public."""
    rows = days.searchsorted(pd.DatetimeIndex(m["known_from"]), side="right")
    columns = pd.Index(labels).get_indexer(m["label"])
    shape, dated = (len(days), len(labels)), m["sector_basis"] == "dated"
    sic = pd.to_numeric(m["sic"], errors="coerce").where(dated).fillna(-1.0)
    code = m["sector"].map({s: k for k, s in enumerate(SECTORS)}).where(dated).fillna(-1.0)
    company = m["cik"].astype("float64").fillna(-1.0)
    out = {}
    for name, v in (("sic", sic), ("sector", code), ("company", company)):
        table = stepwise(rows, columns, v.to_numpy(dtype=float), shape)
        out[name] = np.where(np.isfinite(table), table, -1).astype(int)
    return out


def as_frames(tables: dict, days: pd.DatetimeIndex, labels: list) -> dict:
    """The tables as the bench's guard takes them. It reads a column of whole numbers that look
    like a date as one (company number 200406 of JNJ: June 2004), but never a column of floats;
    codes and company numbers fit into a float exactly, and ``from_panel`` turns them back."""
    out = {}
    for k, v in tables.items():
        v = v if v.dtype == bool else v.astype(float)
        out[k] = pd.DataFrame(v, index=days, columns=labels).rename_axis("date")
    return out


def fetch(start, end) -> dict:
    end = refuse_locked(end)
    for code in CONFIG["data_versions"].values():
        data_version.require(code)
    p = us_panel.load(CONFIG["universe"], CONFIG["first_signal"], str(end.date()),
                      CONFIG["lookback"])
    if p.version != CONFIG["data_versions"]["us_panel"]:
        raise data_version.DataChanged(f"the panel is {p.version}")
    days, labels = p.close.index, list(p.close.columns)
    if days[-1] > end:
        raise LockedDates("the panel holds a day after the end asked for")
    funds = pd.read_parquet(quant_store.root() / "ext/etf_daily/clean/daily.parquet",
                            columns=["ticker", "adj_close"],
                            filters=[("ticker", "in", [*FUNDS, CONFIG["market"]])])
    funds = funds[funds.index <= end].pivot_table(index=funds.index[funds.index <= end],
                                                  columns="ticker", values="adj_close",
                                                  observed=True)
    if set(FUNDS) & set(labels):
        raise ValueError("a fund carries the label of a stock")
    prices = pd.concat([p.close[labels], funds[FUNDS].reindex(days)], axis=1)
    prices.index.name = "date"
    tables = {"member": p.member[labels].to_numpy(), "suspect": p.suspect[labels].to_numpy(),
              "price": p.price[labels].to_numpy(dtype=float),
              "dollars": p.dollar_volume[labels].to_numpy(dtype=float),
              **label_tables(lists(end), days, labels)}
    extra = as_frames(tables, days, labels)
    e = p.ends[p.ends["label"].isin(labels)]
    extra["ends"] = pd.DataFrame({
        "label": e["label"].to_numpy(), "available": e["last"].to_numpy(),
        "reason": e["reason"].to_numpy(),
        **{k: e["label"].map(p.delisting(k)).to_numpy(dtype=float) for k in KINDS}})
    extra["market"] = funds[[CONFIG["market"]]].dropna().rename_axis("date")
    rf = tbill_daily(quant_store.read_rates().loc[:end], days).rename("rf")
    rf.index.name = "date"
    return {"prices": prices, "rf": rf, "extra": extra}


# --------------------------------------------------------------------------------- the panel
def pinned(close: np.ndarray) -> np.ndarray:
    c = CONFIG["pinned"]
    r = pd.DataFrame(close).rolling(c["sessions"], min_periods=c["sessions"])
    with np.errstate(invalid="ignore"):
        return (r.max() / r.min() - 1).to_numpy() < c["range"]


def narrow(sic: np.ndarray) -> np.ndarray:
    """The narrow industry: the four-digit code, without catch-alls and codes ending in 00 (those
    name a whole major group)."""
    bad = (sic <= 0) | (sic % 100 == 0) | np.isin(sic, CONFIG["industry"]["catch_all"])
    return np.where(bad, -1, sic)


def one_class(member: np.ndarray, dv: np.ndarray, classes: list) -> np.ndarray:
    """``member`` without the less traded share class: for every family but the classes'."""
    out = member.copy()
    for a, b in classes:
        both = member[:, a] & member[:, b]
        less = np.nan_to_num(dv[:, a]) < np.nan_to_num(dv[:, b])
        out[both & less, a] = False
        out[both & ~less, b] = False
    return out


def from_panel(prices: pd.DataFrame, extra: dict, rf: pd.Series, minutes: dict | None = None,
               hedge: dict | None = None, classes: list | None = None) -> Panel:
    names = [c for c in prices.columns if c in extra["member"].columns]
    funds = [c for c in prices.columns if c not in extra["member"].columns]
    days, n, order = prices.index, len(names), [*names, *funds]
    pick = {k: extra[k].reindex(index=days, columns=names).to_numpy() for k in TABLES}
    close = prices[order].to_numpy(dtype=float)
    c, s = CONFIG["floor"], CONFIG["short_floor"]
    dv = (pd.DataFrame(pick["dollars"].astype(float))
          .rolling(c["sessions"], min_periods=c["least"]).median().shift(1).to_numpy())
    last = pd.DataFrame(pick["price"].astype(float)).ffill(limit=5).shift(1).to_numpy()
    clean = np.isfinite(close[:, :n]) & ~pick["suspect"].astype(bool)
    with np.errstate(invalid="ignore"):
        tradable = clean & (last >= c["price"]) & (dv >= c["dollar_volume"])
        short_ok = clean & (last >= s["price"]) & (dv >= s["dollar_volume"])
    fund_ok = np.isfinite(close[:, n:])
    ends = extra["ends"].drop_duplicates("label").set_index("label").reindex(names)
    row = np.full(len(order), len(days))
    known = ends["available"].notna().to_numpy()
    at = days.get_indexer(pd.DatetimeIndex(ends["available"][known]))
    row[np.flatnonzero(known)] = np.where(at < 0, len(days), at)
    zeros = np.zeros(len(funds))
    pay = {k: np.r_[ends[k].fillna(0.0).to_numpy(dtype=float), zeros] for k in KINDS}
    col = {x: i for i, x in enumerate(order)}
    pairs = CONFIG["classes"] if classes is None else classes
    pairs = [(col[a], col[b]) for a, b in pairs if a in col and b in col]
    hedge = CONFIG["hedge"] if hedge is None else hedge
    sic, sector = pick["sic"].astype(int), pick["sector"].astype(int)
    fund = np.full(sic.shape, -1)
    for k, name in enumerate(hedge["sector"]):
        if hedge["sector"][name] in col:
            fund[sector == k] = col[hedge["sector"][name]]
    for code, name in hedge["sic"].items():
        if name in col:
            fund[sic == int(code)] = col[name]
    member = pick["member"].astype(bool)
    panel = Panel(
        days=days, names=order, n=n, close=close, raw=pick["price"].astype(float),
        member=member, tradable=np.column_stack([tradable, fund_ok]),
        short_ok=np.column_stack([short_ok, fund_ok]),
        pinned=np.column_stack([pinned(close[:, :n]), np.zeros_like(fund_ok)]),
        fine=narrow(sic), sector=sector, company=pick["company"].astype(int), fund=fund, dv=dv,
        classes=pairs, pay=pay, end_row=row, market=extra["market"].iloc[:, 0],
        rf=rf.reindex(days))
    if minutes is not None:
        for key in ("first", "p1530", "last"):
            full = np.full(close.shape, np.nan)
            r = pd.DatetimeIndex(minutes["days"]).get_indexer(days)
            k = pd.Index(minutes["names"]).get_indexer(order)
            a, b = np.flatnonzero(r >= 0), np.flatnonzero(k >= 0)
            full[np.ix_(a, b)] = minutes[key][np.ix_(r[a], k[b])]
            setattr(panel, key, full)
    return panel


def level_1530(panel: Panel) -> np.ndarray:
    """The total-return level at 15:30: the close times the traded price at 15:30 over the traded
    close, so no later move is left in it. NaN without a bar or with an absurd ratio."""
    lo, hi = CONFIG["minutes"]["ratio"]
    out = np.full(panel.close.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = panel.p1530[:, : panel.n] / panel.raw
        out[:, : panel.n] = np.where((ratio >= lo) & (ratio <= hi),
                                     panel.close[:, : panel.n] * ratio, np.nan)
    return out


# --------------------------------------------------------------------------------- minute bars
def three_prices(bars: pd.DataFrame, days: pd.DatetimeIndex, cut: np.ndarray) -> np.ndarray:
    """days x 3: open of the first regular bar, close of the last bar that ended by the cut-off
    minute (15:30; 30 minutes before an early close), close of the last bar. ``cut``: that minute
    per day, counted from midnight. A bar is stamped with its first minute."""
    out = np.full((len(days), 3), np.nan)
    if bars.empty:
        return out
    ts = bars.index
    ts = ts.tz_convert("America/New_York").tz_localize(None) if ts.tz is not None else ts
    row = days.get_indexer(ts.normalize())
    ok = row >= 0
    f = pd.DataFrame({"row": row[ok], "minute": (ts.hour * 60 + ts.minute).to_numpy()[ok],
                      "open": bars["open"].to_numpy()[ok], "close": bars["close"].to_numpy()[ok]})
    g = f.groupby("row", sort=True)
    out[g["open"].first().index, 0] = g["open"].first()
    out[g["close"].last().index, 2] = g["close"].last()
    early = f[f["minute"] < cut[f["row"].to_numpy()]].groupby("row", sort=True)["close"].last()
    out[early.index, 1] = early
    return out


def cache_dir() -> Path:
    return quant_store.root() / "nl_results" / ID


def build_minutes(names: list, days: pd.DatetimeIndex, end, say=print) -> dict:
    """Cut the three prices of every stock once and keep them in the store (not in git)."""
    end = refuse_locked(end)
    if days[-1] > end:
        raise LockedDates("a day after the end asked for")
    cal = minute_store.sessions(source="alpaca")["close"].reindex(days)
    cut = (cal.dt.hour * 60 + cal.dt.minute - 30).fillna(15 * 60 + 30).to_numpy()
    have, got, missing = set(minute_store.tickers(source="alpaca")), {}, []
    for i, name in enumerate(names):
        if name not in have:
            missing.append(name)
            continue
        bars = minute_store.read_bars(name, str(days[0].date()), str(end.date()),
                                      session="regular", adjusted=False, source="alpaca")
        got[name] = three_prices(bars, days, cut)
        if i % 200 == 0:
            say(f"  minute bars {i}/{len(names)}")
    cube = np.stack(list(got.values()), axis=1)
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "three_prices.npz", cube=cube, names=np.array(list(got), dtype=object),
             days=days.to_numpy(), version=str(CONFIG["minute_version"]))
    return {"missing": missing, "stocks": len(got)}


def minute_prices(end) -> dict:
    end = refuse_locked(end)
    z = np.load(cache_dir() / "three_prices.npz", allow_pickle=True)
    days = pd.DatetimeIndex(z["days"])
    if days[-1] > end:
        raise LockedDates("the stored minute prices reach past the end asked for")
    if str(z["version"]) != str(CONFIG["minute_version"]):
        raise data_version.DataChanged("the minute prices were cut from another state of the "
                                       "archive: run --stage minutes again")
    cube = z["cube"]
    return {"names": list(z["names"]), "days": days, "first": cube[:, :, 0],
            "p1530": cube[:, :, 1], "last": cube[:, :, 2]}
