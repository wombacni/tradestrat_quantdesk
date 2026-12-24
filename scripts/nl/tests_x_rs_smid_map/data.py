"""Data of the third map: S&P 400 and 600 members with their dead names, from ``us_panel`` only.

``fetch(None, end)`` is what ``bench.guard.dev_panel`` calls. It refuses any end after the
development period before a file is opened, and stops if the store no longer holds the three data
versions named in the config. Every table's row t holds what was public at that close:

* ``member``    on a public list and priced (``us_panel``); of two share classes of a company only
                the one with more trading in the 63 sessions to t-1
* ``tradable``  price and median dollar volume above the floor, both on data to t-1
* ``mid``       on the S&P 400 list
* ``suspect``   closes on which nothing is signalled or filled
* ``sector``    code of the list's SIC label if a filing before the list's date states it, else -1
* ``sales_change``  as in the second map (acceptance day, known from the next session)
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from tests_x_rs_filter_map import data as second_map
from tests_x_rs_filter_map import inputs
from tests_x_rs_onset_map import core

from quantdesk import alpaca_daily, data_version, us_panel
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from .settings import CONFIG

MARKET = "MARKET"
TABLES = ("suspect", "sales_growth", "sales_change", "dv")


class LockedDates(RuntimeError):
    """The years from 2022 on are locked for this map; nothing here opens them."""


def refuse_locked(end) -> pd.Timestamp:
    if end is None or pd.isna(pd.Timestamp(end)):
        raise LockedDates("an end is required: without one the locked years would be read")
    end = pd.Timestamp(end)
    if end > pd.Timestamp(CONFIG["dev_end"]):
        raise LockedDates(f"{end.date()} is after {CONFIG['dev_end']}: locked, not opened by "
                          "this map")
    return end


@dataclass
class Panel:
    """``data``: what the first map's code reads (``member`` there means: member, tradable and not
    suspect; ``spy`` holds the market level). ``pay``: per delisting table the return on the day
    after the last close; ``end_row``: row of that last close, or beyond the data."""

    data: core.Data
    suspect: np.ndarray
    sales_change: np.ndarray
    pay: dict[str, np.ndarray]
    end_row: np.ndarray
    dv: np.ndarray                          # median dollar volume of 63 sessions to t-1
    sales_growth: np.ndarray | None = None
    notes: dict = field(default_factory=dict)

    def cut(self, cutoff) -> Panel:
        n = int(self.data.days.searchsorted(pd.Timestamp(cutoff), side="right"))
        keep = np.isfinite(self.data.close[:n]).any(axis=0)
        ended = self.end_row[keep] < n
        tables = {k: None if getattr(self, k) is None else getattr(self, k)[:n][:, keep]
                  for k in TABLES}
        return replace(self, data=self.data.cut(cutoff), end_row=self.end_row[keep],
                       pay={k: np.where(ended, v[keep], 0.0) for k, v in self.pay.items()},
                       **tables)


# ------------------------------------------------------------------------------------- pieces
def lists(end) -> pd.DataFrame:
    """The quarterly lists of both indexes that were public by ``end``."""
    names = us_panel.load_config()["indexes"]
    path = quant_store.root() / alpaca_daily.load_config()["universe"] / "membership.parquet"
    m = pd.read_parquet(path, columns=["index", "date", "label", "known_from", "cik", "sector",
                                       "sector_basis"])
    m = m[m["index"].isin([names[k] for k in CONFIG["universe"]])
          & (m["known_from"] <= pd.Timestamp(end))]
    return m.sort_values(["known_from", "date"], kind="stable")


def stepwise(rows, columns, values: np.ndarray, shape: tuple) -> np.ndarray:
    """day x column: the last value whose row has come; before a column's first value, that one
    (these are days before the stock was a member: no signal is given on them, and the signals
    that look back over them come after the value was public)."""
    out = np.full(shape, np.nan)
    ok = (rows < shape[0]) & (columns >= 0)
    out[rows[ok], columns[ok]] = values[ok]
    return pd.DataFrame(out).ffill().bfill().to_numpy()


def company_tables(m: pd.DataFrame, days: pd.DatetimeIndex, labels):
    """(company number, sector code or -1) per day and label. Only labels from a filing dated by
    then count; a label that rests on a later filing (``nearest``) counts as none."""
    rows = days.searchsorted(pd.DatetimeIndex(m["known_from"]), side="right")
    columns = pd.Index(labels).get_indexer(m["label"])
    shape = (len(days), len(labels))
    company = stepwise(rows, columns, m["cik"].astype("float64").to_numpy(dtype=float,
                                                                      na_value=np.nan), shape)
    code = m["sector"].map({s: k for k, s in enumerate(CONFIG["sectors"])})
    unknown = set(m["sector"].dropna()) - set(CONFIG["sectors"])
    if unknown:
        raise ValueError(f"sectors not in the config: {sorted(unknown)}")
    code = code.where(m["sector_basis"] == "dated").fillna(-1.0).to_numpy(dtype=float)
    sector = stepwise(rows, columns, code, shape)
    return company, np.where(np.isfinite(sector), sector, -1).astype(int)


def trailing(price: np.ndarray, dollars: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(last price, median dollar volume of the last sessions), both known at the close of t-1."""
    c = CONFIG["floor"]
    median = pd.DataFrame(dollars).rolling(c["sessions"], min_periods=c["least"]).median()
    last = pd.DataFrame(price).ffill(limit=5)
    return core.lag(last.to_numpy(), 1), core.lag(median.to_numpy(), 1)


def one_class(member: np.ndarray, company: np.ndarray, dv: np.ndarray) -> np.ndarray:
    """``member`` without the less traded share classes of a company."""
    out = member.copy()
    for t in range(len(member)):
        cols = np.flatnonzero(member[t] & np.isfinite(company[t]))
        own = company[t, cols]
        order = np.lexsort((cols, -np.nan_to_num(dv[t, cols], nan=-1.0), own))
        later = np.r_[False, own[order][1:] == own[order][:-1]]
        out[t, cols[order][later]] = False
    return out


def market_level(funds: pd.DataFrame) -> pd.Series:
    """The two funds at fixed weights, reset daily."""
    step = funds.pct_change(fill_method=None)
    mix = sum(step[k] * w for k, w in CONFIG["market"].items())
    return 100 * (1 + mix.fillna(0.0)).cumprod()


# -------------------------------------------------------------------------------------- fetch
def fetch(start, end) -> dict:
    end = refuse_locked(end)
    for code in CONFIG["data_versions"].values():
        data_version.require(code)
    funds = list(CONFIG["market"])
    p = us_panel.load(CONFIG["universe"], CONFIG["first_signal"], str(end.date()),
                      CONFIG["lookback"], extra=funds)
    if p.version != CONFIG["data_versions"]["us_panel"]:
        raise data_version.DataChanged(f"the panel is {p.version}")
    if p.close.index[-1] > end:
        raise LockedDates("the panel holds a day after the end asked for")
    days = p.close.index
    labels = [c for c in p.close.columns if c not in funds]
    if not np.isfinite(p.close[funds].to_numpy()).all():
        raise ValueError("a market fund has a session without a close")
    company, sector = company_tables(lists(end), days, labels)
    price, dv = trailing(p.price[labels].to_numpy(), p.dollar_volume[labels].to_numpy())
    on = p.member[labels].to_numpy()
    member = one_class(on, company, dv)
    with np.errstate(invalid="ignore"):
        tradable = (price >= CONFIG["floor"]["price"]) & (dv >= CONFIG["floor"]["dollar_volume"])
    companies = set(np.unique(company[np.isfinite(company)]).tolist())
    sales = inputs.sales_tables(second_map.filed_sales(companies, end), days)
    mid = us_panel.load(["sp400"], CONFIG["first_signal"], str(end.date()), CONFIG["lookback"],
                        verify=False).member.reindex(columns=labels, fill_value=False).to_numpy()
    tables = {"listed": on, "member": member, "tradable": tradable, "mid": mid,
              "suspect": p.suspect[labels].to_numpy(), "sector": sector, "company": company,
              "dv": dv, **{k: inputs.spread(sales[k], company)
                           for k in ("sales_growth", "sales_change")}}
    extra = {k: pd.DataFrame(v, index=days, columns=labels).rename_axis("date")
             for k, v in tables.items()}
    ends = p.ends[p.ends["label"].isin(labels)]
    kinds = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]
    extra["ends"] = pd.DataFrame({
        "label": ends["label"].to_numpy(), "available": ends["last"].to_numpy(),
        "reason": ends["reason"].to_numpy(),
        **{k: ends["label"].map(p.delisting(k)).to_numpy(dtype=float) for k in kinds}})
    prices = p.close[labels].copy()
    prices[MARKET] = market_level(p.close[funds])
    rf = tbill_daily(quant_store.read_rates().loc[:end], days).rename("rf")
    rf.index.name = "date"
    return {"prices": prices, "rf": rf, "extra": extra}


def from_panel(prices: pd.DataFrame, extra: dict, floor: bool = True) -> Panel:
    names = [c for c in prices.columns if c != MARKET]
    days = prices.index
    pick = {k: extra[k].reindex(index=days, columns=names).to_numpy()
            for k in ("member", "tradable", "suspect", "sector", "sales_growth", "sales_change",
                      "dv")}
    suspect = pick["suspect"].astype(bool)
    close = prices[names].to_numpy(dtype=float)
    member = pick["member"].astype(bool) & ~suspect
    if floor:
        member &= pick["tradable"].astype(bool)
    ends = extra["ends"].drop_duplicates("label").set_index("label").reindex(names)
    row = np.full(len(names), len(days))
    known = ends["available"].notna().to_numpy()
    row[known] = days.get_indexer(pd.DatetimeIndex(ends["available"][known]))
    kinds = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]
    pay = {k: ends[k].fillna(0.0).to_numpy(dtype=float) for k in kinds}
    data = core.Data(days, names, close, close.copy(), member, pick["sector"].astype(int),
                     prices[MARKET].to_numpy(dtype=float))
    return Panel(data, suspect, pick["sales_change"].astype(float), pay, row,
                 pick["dv"].astype(float), pick["sales_growth"].astype(float))
