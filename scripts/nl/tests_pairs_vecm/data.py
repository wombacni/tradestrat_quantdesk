"""Data of ``pairs_vecm`` as ``bench.guard`` wants it.

``fetch_stocks(start, end)`` is ``tests_mom_div.stockpanel.fetch`` plus the sector of every
ticker (``meta/universe.csv``; **today's** labels, used for every date) as a static extra.

``fetch_funds(start, end)`` is the replication set ``etf_pairs``: the funds of the frozen groups
from ``ext/etf_daily``, on the sessions of SPY, with

prices    total-return levels (``adj_close``); SPY is one of the funds and the benchmark
rf        daily T-bill return (``tbill_daily`` on DTB3 by observation date)
extra     ``close_raw`` (close, adjusted for splits only), ``dollar_volume_traded``
          (close x volume on the same basis, Q14), ``member`` (all True: no membership),
          ``sector`` (ticker -> group, static)

Nothing dated after ``end`` is in either result.
"""

from __future__ import annotations

import re

import loaders_store_audit as audit
import loaders_xasset
import pandas as pd
from tests_mom_div import stockpanel

from quantdesk import store
from quantdesk.strategies.momentum_rotation import tbill_daily
from tests_pairs_vecm.rule import RULE

SECTOR = "sector"
BENCH = "SPY"
#: share classes of one company that ``meta/universe.csv`` carries without a name
UNNAMED_TWINS = ({"DISCA", "DISCK"}, {"CMCSA", "CMCSK"})


def fund_groups() -> dict[str, str]:
    """Ticker -> frozen group."""
    groups = RULE["funds"]["groups"]
    out = {t: name for name, members in groups.items() for t in members}
    if len(out) != sum(len(m) for m in groups.values()):
        raise ValueError("a fund stands in two groups")
    return out


def sector_map(tickers, root=None) -> pd.Series:
    """Ticker -> sector label of today; "" where the store has none."""
    path = stockpanel.store_root(root) / "meta" / "universe.csv"
    table = pd.read_csv(path, usecols=["ticker", SECTOR]).set_index("ticker")[SECTOR]
    out = table.reindex(list(tickers)).fillna("").astype(str)
    out.index.name = "ticker"
    return out


def fetch_stocks(start, end, root=None) -> dict:
    data = stockpanel.fetch(start, end, root=root)
    data["extra"][SECTOR] = sector_map(data["extra"]["member"].columns, root)
    data["static"] = (SECTOR,)
    return data


def fetch_funds(start, end, root=None) -> dict:
    groups = fund_groups()
    names = sorted(groups)
    end = pd.Timestamp(end)
    long = loaders_xasset.load_etf_daily(names, end=str(end.date()))

    def wide(field: str) -> pd.DataFrame:
        table = long.pivot(columns="ticker", values=field).sort_index()
        table.columns = table.columns.astype(str)
        table.columns.name = None
        return table

    adjusted = wide("adj_close")
    days = adjusted.index[adjusted[BENCH].notna()]
    if start is not None:
        days = days[days >= pd.Timestamp(start)]
    days = pd.DatetimeIndex(days, name="date")

    def table(field: str) -> pd.DataFrame:
        return wide(field).reindex(index=days, columns=names)

    close = table("close")
    rates = store.read_rates(stockpanel.store_root(root)).loc[:end]
    rf = tbill_daily(rates, days)
    rf.index.name = "date"
    return {
        "prices": adjusted.reindex(index=days, columns=names),
        "rf": rf,
        "extra": {
            "member": pd.DataFrame(True, index=days, columns=names),
            "close_raw": close,
            "dollar_volume_traded": close * table("volume"),
            SECTOR: pd.Series(groups, name=SECTOR).reindex(names).rename_axis("ticker"),
        },
        "static": (SECTOR,),
    }


# ------------------------------------------------------------------ facts about the data
def company_names(root=None) -> pd.Series:
    """Ticker -> company name of ``meta/universe.csv`` without the share class."""
    path = stockpanel.store_root(root) / "meta" / "universe.csv"
    names = pd.read_csv(path, usecols=["ticker", "name"]).set_index("ticker")["name"]

    def base(name) -> str:
        text = re.sub(r"\s+CLASS\s+[A-Z]\b.*$", "", str(name).upper())
        return re.sub(r"\s+[A-Z]$", "", text).strip()

    return names.dropna().map(base)


def same_company(x: str, y: str, names: pd.Series) -> bool:
    """Two share classes of one company (Q6: they count as a pair; their number is reported)."""
    if {x, y} in UNNAMED_TWINS:
        return True
    return x in names.index and y in names.index and names[x] == names[y]


def open_bad_days(days: pd.DatetimeIndex) -> dict[str, pd.DatetimeIndex]:
    """Ticker -> the sessions inside an "exclude" range of ``bad_price_ranges`` that no
    single-day correction of ``stockpanel`` repairs. Wrong-company ranges are among them: clean
    membership keeps such a name out on the day, but its file still holds those sessions."""
    corrections = stockpanel.load_corrections()
    out: dict[str, pd.DatetimeIndex] = {}
    for row in audit.bad_price_ranges("exclude").itertuples():
        inside = days[(days >= pd.Timestamp(row.start)) & (days <= pd.Timestamp(row.end))]
        repaired = pd.DatetimeIndex([c["date"] for c in corrections.get(row.ticker, [])])
        left = inside.difference(repaired)
        if len(left):
            out[row.ticker] = out.get(row.ticker, left).union(left)
    return out
