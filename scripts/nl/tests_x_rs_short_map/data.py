"""Data of the fourth map: the daily panel of S&P 400 and 600 members with their dead names, and
half-hour prices cut from the minute archive.

``fetch(None, end)`` is what ``bench.guard.dev_panel`` calls. Both it and ``half_hours`` refuse any
end after the development period before a file is opened. Row t of every daily table holds what
was public at that close. Minute bars give returns inside a session only; everything across the
night comes from the daily panel, so no split or dividend can enter through them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from tests_x_rs_smid_map import data as parent

from quantdesk import data_version, minute_store, us_panel
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from .settings import CONFIG, ID

MARKET = "MARKET"
K = CONFIG["minutes"]["half_hours"]
DAILY = ("member", "tradable", "suspect", "sector", "dv", "dollars", "mid", "news", "raw")


class LockedDates(RuntimeError):
    pass


def refuse_locked(end) -> pd.Timestamp:
    if end is None:
        raise LockedDates("an end is required: without one the locked years would be read")
    end = pd.Timestamp(end)
    if pd.isna(end):
        raise LockedDates("an end is required: without one the locked years would be read")
    if end > pd.Timestamp(CONFIG["dev_end"]):
        raise LockedDates(f"{end.date()} lies after the development period")
    return end


@dataclass
class Panel:
    """Arrays day x stock unless said. ``close``: total-return level (NaN without a close).
    ``eligible``: member, one class, above the floor, with a sector, enough closes, not suspect.
    ``third``: liquidity third among the eligible (0 lowest), -1 else. ``pay``: per delisting
    table the return on the day after the last close; ``end_row``: row of that close, or the
    number of rows. ``raw``: the close as traded, on the scale of the minute bars. ``bench``:
    the bench's own panel of the same data (part 3 runs its books on it), None on made-up data.
    ``hp``: day x stock x (K+1) half-hour prices, first price then the
    K ends; ``hv``: day x stock x K volume; ``hn``: half-hours with a bar. All three None without
    minute bars."""

    days: pd.DatetimeIndex
    names: list
    close: np.ndarray
    eligible: np.ndarray
    sector: np.ndarray
    third: np.ndarray
    dollars: np.ndarray
    news: np.ndarray
    mid: np.ndarray
    suspect: np.ndarray
    pay: dict
    end_row: np.ndarray
    hp: np.ndarray | None = None
    hv: np.ndarray | None = None
    hn: np.ndarray | None = None
    notes: dict = field(default_factory=dict)
    bench: object = None
    raw: np.ndarray | None = None


# ------------------------------------------------------------------------------------ daily
def releases(companies: set, end) -> pd.DataFrame:
    """(cik, first session on which an earnings release could be traded), up to ``end``."""
    folder = quant_store.root() / "ext" / "sec_fundamentals" / "raw" / "ZipLime__earnings-calendar"
    t = pd.read_parquet(folder / "data" / "earnings" / "part-00000.parquet",
                        columns=["cik", "first_tradeable_session"])
    t = pd.DataFrame({"cik": pd.to_numeric(t["cik"], errors="coerce"),
                      "day": pd.to_datetime(t["first_tradeable_session"])})
    return t[t["cik"].isin(companies) & (t["day"] <= pd.Timestamp(end))].dropna()


def news_table(rel: pd.DataFrame, company: np.ndarray, days: pd.DatetimeIndex) -> np.ndarray:
    """True on the session a release of the stock's company became tradable."""
    out = np.zeros(company.shape, dtype=bool)
    rows = days.get_indexer(pd.DatetimeIndex(rel["day"]))
    for r, cik in zip(rows, rel["cik"].to_numpy(), strict=True):
        if r >= 0:
            out[r] |= company[r] == cik
    return out


def fetch(start, end) -> dict:
    end = refuse_locked(end)
    for code in CONFIG["data_versions"].values():
        data_version.require(code)
    p = us_panel.load(CONFIG["universe"], CONFIG["first_signal"], str(end.date()),
                      CONFIG["lookback"])
    if p.version != CONFIG["data_versions"]["us_panel"]:
        raise data_version.DataChanged(f"the panel is {p.version}")
    if p.close.index[-1] > end:
        raise LockedDates("the panel holds a day after the end asked for")
    days, labels = p.close.index, list(p.close.columns)
    company, sector = parent.company_tables(parent.lists(end), days, labels)
    c = CONFIG["floor"]
    dollars = p.dollar_volume[labels].to_numpy(dtype=float)
    median = pd.DataFrame(dollars).rolling(c["sessions"], min_periods=c["least"]).median()
    dv = median.shift(1).to_numpy()
    price = pd.DataFrame(p.price[labels].to_numpy(dtype=float)).ffill(limit=5).shift(1).to_numpy()
    on = p.member[labels].to_numpy()
    member = parent.one_class(on, company, dv)
    with np.errstate(invalid="ignore"):
        tradable = (price >= c["price"]) & (dv >= c["dollar_volume"])
    mid = us_panel.load(["sp400"], CONFIG["first_signal"], str(end.date()), CONFIG["lookback"],
                        verify=False).member.reindex(columns=labels, fill_value=False).to_numpy()
    companies = set(np.unique(company[np.isfinite(company)]).tolist())
    tables = {"member": member, "tradable": tradable, "suspect": p.suspect[labels].to_numpy(),
              "sector": sector, "dv": dv, "dollars": dollars, "mid": mid,
              "raw": p.price[labels].to_numpy(dtype=float),
              "news": news_table(releases(companies, end), company, days)}
    extra = {k: pd.DataFrame(v, index=days, columns=labels).rename_axis("date")
             for k, v in tables.items()}
    ends = p.ends[p.ends["label"].isin(labels)]
    kinds = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]
    extra["ends"] = pd.DataFrame({
        "label": ends["label"].to_numpy(), "available": ends["last"].to_numpy(),
        "reason": ends["reason"].to_numpy(),
        **{k: ends["label"].map(p.delisting(k)).to_numpy(dtype=float) for k in kinds}})
    prices = p.close[labels].copy()
    with np.errstate(invalid="ignore"):
        step = np.where(pd.DataFrame(member).shift(1, fill_value=False).to_numpy(),
                        prices.pct_change(fill_method=None).to_numpy(), np.nan)
    prices[MARKET] = 100 * np.cumprod(1 + np.nan_to_num(np.nanmean(step, axis=1)))
    rf = tbill_daily(quant_store.read_rates().loc[:end], days).rename("rf")
    rf.index.name = "date"
    return {"prices": prices, "rf": rf, "extra": extra}


def thirds(eligible: np.ndarray, dv: np.ndarray) -> np.ndarray:
    out = np.full(eligible.shape, -1)
    for t in range(len(eligible)):
        cols = np.flatnonzero(eligible[t] & np.isfinite(dv[t]))
        if len(cols) >= 3:
            rank = dv[t, cols].argsort(kind="stable").argsort(kind="stable")
            out[t, cols] = rank * 3 // len(cols)
    return out


def from_panel(prices: pd.DataFrame, extra: dict, minutes: dict | None = None) -> Panel:
    names = [c for c in prices.columns if c != MARKET]
    days = prices.index
    pick = {k: extra[k].reindex(index=days, columns=names).to_numpy() for k in DAILY}
    close = prices[names].to_numpy(dtype=float)
    suspect = pick["suspect"].astype(bool)
    e = CONFIG["eligible"]
    enough = (pd.DataFrame(np.isfinite(close)).rolling(e["window"], min_periods=1).sum()
              .to_numpy() >= e["closes"])
    eligible = (pick["member"].astype(bool) & pick["tradable"].astype(bool) & ~suspect
                & (pick["sector"] >= 0) & enough & np.isfinite(close))
    ends = extra["ends"].drop_duplicates("label").set_index("label").reindex(names)
    row = np.full(len(names), len(days))
    known = ends["available"].notna().to_numpy()
    row[known] = days.get_indexer(pd.DatetimeIndex(ends["available"][known]))
    row[row < 0] = len(days)
    kinds = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]
    pay = {k: ends[k].fillna(0.0).to_numpy(dtype=float) for k in kinds}
    panel = Panel(days, names, close, eligible, pick["sector"].astype(int),
                  thirds(eligible, pick["dv"].astype(float)), pick["dollars"].astype(float),
                  pick["news"].astype(bool), pick["mid"].astype(bool), suspect, pay, row,
                  raw=pick["raw"].astype(float))
    if minutes is not None:
        cols = pd.Index(minutes["names"]).get_indexer(names)
        rows = pd.DatetimeIndex(minutes["days"]).get_indexer(days)
        shape = (len(days), len(names))
        panel.hp = np.full((*shape, K + 1), np.nan, dtype=np.float32)
        panel.hv = np.zeros((*shape, K), dtype=np.float32)
        panel.hn = np.zeros(shape, dtype=np.int8)
        r, c2 = np.flatnonzero(rows >= 0), np.flatnonzero(cols >= 0)
        panel.hp[np.ix_(r, c2)] = minutes["hp"][np.ix_(rows[r], cols[c2])]
        panel.hv[np.ix_(r, c2)] = minutes["hv"][np.ix_(rows[r], cols[c2])]
        panel.hn[np.ix_(r, c2)] = minutes["hn"][np.ix_(rows[r], cols[c2])]
    return panel


# ----------------------------------------------------------------------------------- minutes
def cut_half_hours(bars: pd.DataFrame, days: pd.DatetimeIndex):
    """Regular-session minute bars of one stock -> (prices day x (K+1), volume day x K, bars'
    half-hours day). The price at the end of a half-hour is the close of the last bar at or
    before it in that session; before the first bar of the day it is that bar's open."""
    hp = np.full((len(days), K + 1), np.nan, dtype=np.float32)
    hv = np.zeros((len(days), K), dtype=np.float32)
    hn = np.zeros(len(days), dtype=np.int8)
    if bars.empty:
        return hp, hv, hn
    ts = bars.index
    ts = ts.tz_convert("America/New_York") if ts.tz is not None else ts
    minute = ts.hour * 60 + ts.minute - 570
    ok = (minute >= 0) & (minute < 30 * K)
    day = days.get_indexer(ts.tz_localize(None).normalize())
    ok &= day >= 0
    d, k = day[ok], (minute[ok] // 30).astype(int)
    b = bars[ok]
    frame = pd.DataFrame({"d": d, "k": k, "open": b["open"].to_numpy(),
                          "close": b["close"].to_numpy(), "volume": b["volume"].to_numpy()})
    last = frame.groupby(["d", "k"], sort=True).agg(close=("close", "last"),
                                                    volume=("volume", "sum"))
    dd = last.index.get_level_values(0).to_numpy()
    kk = last.index.get_level_values(1).to_numpy()
    ends = np.full((len(days), K), np.nan)
    ends[dd, kk] = last["close"].to_numpy()
    hv[dd, kk] = last["volume"].to_numpy()
    first = frame.groupby("d", sort=True)["open"].first()
    rows = first.index.to_numpy()
    hp[rows, 0] = first.to_numpy()
    filled = np.column_stack([hp[:, 0].astype(float), ends])
    filled = pd.DataFrame(filled).ffill(axis=1).to_numpy()
    hp[rows] = filled[rows].astype(np.float32)
    hn[rows] = np.isfinite(ends[rows]).sum(axis=1)
    return hp, hv, hn


def cache_dir() -> Path:
    return quant_store.root() / "nl_results" / ID


def build_half_hours(names: list, days: pd.DatetimeIndex, end, say=print) -> dict:
    """Cut every stock's minute bars once and keep the arrays in the store (not in git)."""
    end = refuse_locked(end)
    if days[-1] > end:
        raise LockedDates("a day after the end asked for")
    have = set(minute_store.tickers(source="alpaca"))
    hp = np.full((len(days), len(names), K + 1), np.nan, dtype=np.float32)
    hv = np.zeros((len(days), len(names), K), dtype=np.float32)
    hn = np.zeros((len(days), len(names)), dtype=np.int8)
    missing = []
    for i, name in enumerate(names):
        if name not in have:
            missing.append(name)
            continue
        bars = minute_store.read_bars(name, str(days[0].date()), str(end.date()),
                                      session="regular", adjusted=False, source="alpaca")
        hp[:, i], hv[:, i], hn[:, i] = cut_half_hours(bars, days)
        if i % 200 == 0:
            say(f"  half-hours {i}/{len(names)}")
    out = {"names": list(names), "days": days, "hp": hp, "hv": hv, "hn": hn, "missing": missing}
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "half_hours.npz", hp=hp, hv=hv, hn=hn, names=np.array(names, dtype=object),
             days=days.to_numpy(), missing=np.array(missing, dtype=object),
             version=str(CONFIG["minute_version"]))
    return out


def half_hours(end) -> dict:
    """The stored arrays; refuses if they reach past ``end``."""
    end = refuse_locked(end)
    z = np.load(cache_dir() / "half_hours.npz", allow_pickle=True)
    days = pd.DatetimeIndex(z["days"])
    if days[-1] > end:
        raise LockedDates("the stored half-hours reach past the end asked for")
    if str(z["version"]) != str(CONFIG["minute_version"]):
        raise data_version.DataChanged("the half-hours were cut from another state of the minute "
                                       "archive: run --stage half_hours again")
    return {"names": list(z["names"]), "days": days, "hp": z["hp"], "hv": z["hv"], "hn": z["hn"],
            "missing": list(z["missing"])}
