"""Data of rb_core: what the fetch functions of ``bench.guard`` return. Nothing here computes a
result.

Dates are exchange dates; a value dated t is known at the close of t. Returns are decimals per day.
The loaders return the whole history: the guard cuts at the end of the period.

Replication sets: the panel's prices are levels chained from returns on the reference calendar.
``extra`` holds, per day and leg, what the mixed-cost simulation needs (:data:`LEG_COLUMNS`):

    priced     the market has a price that day (else: return 0 and no order)
    side       cost of one side, fraction of notional, of the contract held after that close
    roll       a roll is booked at this close (the US20 to US10 switch is one)
    roll_old   side cost of the contract closed, roll_new of the one opened
    ratio      price of the new contract over the old one (contracts stay, as in run_futures)
    unlinked   a roll that could not be linked: its return is 0 that day
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

import common
import loaders_factors
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

SPLICE_LAST_US20 = pd.Timestamp("1982-08-31")
MARKET_BPS = 5.0
LEG_COLUMNS = ("priced", "side", "roll", "roll_old", "roll_new", "ratio", "unlinked")


# ------------------------------------------------------------------------------- T-bill
def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def merge_rates(stored: pd.Series, newer: pd.Series) -> pd.Series:
    """``stored`` plus the days of ``newer`` after its end. Both are FRED DTB3 in percent a year
    by observation date; on common dates they must be equal."""
    common_days = stored.index.intersection(newer.index)
    differ = common_days[~np.isclose(stored[common_days], newer[common_days], rtol=0, atol=1e-9)]
    if len(differ):
        raise ValueError(f"the two copies of DTB3 differ on {len(differ)} days, first "
                         f"{differ[0].date()}")
    return pd.concat([stored, newer[newer.index > stored.index[-1]]])


def tbill_rates() -> pd.Series:
    """DTB3 of the store, completed after its end from ``ext/fx_rates``."""
    stored = quant_store.read_rates(store_dir())
    if stored.empty:
        raise RuntimeError("the store holds no T-bill rate")
    newer = xa.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    return merge_rates(stored, newer)


# --------------------------------------------------------------------------------- ETFs
def etf_data(prices: pd.DataFrame, rates: pd.Series) -> dict:
    """``rf[t]``: the rate known at the close before t, actual days over 360."""
    if rates.index[0] > prices.index[0]:
        raise ValueError("the T-bill rate starts after the prices")
    return {"prices": prices, "rf": tbill_daily(rates, prices.index)}


def fetch_etf(start, end) -> dict:
    """Total-return levels (adjusted close) of SPY, IEF, GLD, DBC and the T-bill return."""
    names = rule.ETF.instruments()
    return etf_data(xa.load_etf_panel("adj_close", names)[names], tbill_rates())


# ------------------------------------------------------------------------------ futures
def contract_terms(market: str) -> dict[str, float]:
    """SpreadCost, PerBlock and Pointsize of the Carver configuration."""
    folder = common.dataset_dir("futures_proxies") / "raw" / "carver" / "csvconfig"
    spreads = pd.read_csv(folder / "spreadcosts.csv").set_index("Instrument")
    config = pd.read_csv(folder / "instrumentconfig.csv").set_index("Instrument").loc[market]
    if config["Percentage"] != 0 or config["PerTrade"] != 0:
        raise ValueError(f"{market} has percentage or per-trade fees: not covered")
    return {"spread": float(spreads.loc[market, "SpreadCost"]),
            "per_block": float(config["PerBlock"]), "pointsize": float(config["Pointsize"])}


def market_table(contracts: pd.DataFrame, *, spread: float, per_block: float,
                 pointsize: float) -> pd.DataFrame:
    """One market on its own dates, from the ``price / price_contract / forward`` frame.

    The return is that of the same contract. A roll is made at the close of the last day before
    the source holds the new contract. One side costs (spread + per_block / pointsize) / price of
    the contract traded.
    """
    price = contracts["price"]
    if not (price > 0).all():
        raise ValueError("a price that is not positive: a notional cost is undefined")
    ret = xa.roll_safe_returns(contracts)
    unlinked = ret.isna()
    unlinked.iloc[0] = False
    next_contract = contracts["price_contract"].shift(-1)
    roll = contracts["price_contract"] != next_contract
    roll.iloc[-1] = False
    linked = roll & (contracts["forward_contract"] == next_contract) & (contracts["forward"] > 0)
    # the price of the contract held after the close: the forward on a roll day (the next day's
    # price where the roll cannot be linked)
    held = price.where(~roll, contracts["forward"].where(linked, price.shift(-1)))

    def side(at: pd.Series) -> pd.Series:
        return (spread + per_block / pointsize) / at

    return pd.DataFrame({
        "ret": ret, "unlinked": unlinked, "side": side(held), "roll": roll,
        "roll_old": side(price).where(roll), "roll_new": side(held).where(roll),
        "ratio": (held / price).where(linked, 1.0),
    })


def onto_calendar(table: pd.DataFrame, calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """A :func:`market_table` on the reference calendar.

    The return of a day with a price is the same-contract return compounded over the market's own
    dates since the last calendar day with a price; without a price it is 0 and there is no order.
    NaN up to the first price. A roll on a date outside the calendar, or a day without a price, is
    booked at the next calendar close with one.
    """
    days = calendar[calendar.isin(table.index)]
    if not len(days):
        raise ValueError("the market has no price on any calendar day")
    on_days = (1.0 + table["ret"].fillna(0.0)).cumprod().reindex(calendar)
    previous = on_days.ffill().shift(1)
    priced = pd.Series(calendar.isin(table.index), index=calendar)
    out = pd.DataFrame(index=calendar)
    out["ret"] = (on_days / previous - 1.0).where(priced, 0.0).where(previous.notna())
    out["priced"] = priced
    out["side"] = table["side"].reindex(calendar)
    out["roll"] = False
    out["roll_old"] = np.nan
    out["roll_new"] = np.nan
    out["ratio"] = 1.0
    out["unlinked"] = False
    for day in table.index[table["roll"]]:
        if day < days[0] or day > days[-1]:
            continue  # no position can be held then
        booked = days[days.searchsorted(day)]
        if out.at[booked, "roll"]:
            raise ValueError(f"two rolls are booked on {booked.date()}")
        out.at[booked, "roll"] = True
        for column in ("roll_old", "roll_new", "ratio"):
            out.at[booked, column] = table.at[day, column]
    for day in table.index[table["unlinked"]]:
        if days[0] < day <= days[-1]:
            out.at[days[days.searchsorted(day)], "unlinked"] = True
    return out


def splice(first: pd.DataFrame, second: pd.DataFrame, last_of_first) -> pd.DataFrame:
    """One series: ``first`` up to and including ``last_of_first``, ``second`` after it. The switch
    is a roll at the close of that day that keeps the notional (ratio 1)."""
    last = pd.Timestamp(last_of_first)
    if not (first.at[last, "priced"] and second.at[last, "priced"]):
        raise ValueError(f"both contracts need a price on {last.date()}")
    if first.at[last, "roll"] or second.at[last, "roll"]:
        raise ValueError(f"a roll of its own on the switch day {last.date()}")
    out = pd.concat([first.loc[:last], second.loc[second.index > last]])
    out.at[last, "roll"] = True
    out.at[last, "roll_old"] = first.at[last, "side"]
    out.at[last, "roll_new"] = second.at[last, "side"]
    out.at[last, "side"] = second.at[last, "side"]
    return out


def market_leg(returns: pd.Series, bps: float) -> pd.DataFrame:
    """A published market return on its own calendar: a price every day, no rolls, ``bps`` a
    side."""
    if returns.isna().any():
        raise ValueError("the market return has gaps")
    out = pd.DataFrame({"ret": returns, "priced": True, "side": bps / 1e4, "roll": False,
                        "roll_old": np.nan, "roll_new": np.nan, "ratio": 1.0, "unlinked": False},
                       index=returns.index)
    return out


def replication_data(legs: Mapping[str, pd.DataFrame]) -> dict:
    """What the fetch function of a replication set returns: all legs are excess returns, so the
    T-bill return is 0."""
    names = list(legs)
    calendar = legs[names[0]].index
    if not all(legs[n].index.equals(calendar) for n in names):
        raise ValueError("all legs need the same calendar")
    returns = pd.DataFrame({n: legs[n]["ret"] for n in names})
    extra = {column: pd.DataFrame({n: legs[n][column] for n in names}) for column in LEG_COLUMNS}
    return {"prices": series.levels(returns), "rf": pd.Series(0.0, index=calendar),
            "extra": extra}


def us_legs(market: pd.Series, us20: pd.DataFrame, us10: pd.DataFrame,
            gold: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The legs of ``us_before_etfs`` on the calendar of the French file; ``us20``, ``us10``,
    ``gold``: :func:`market_table`; ``market``: Mkt-RF."""
    calendar = market.index
    bond = splice(onto_calendar(us20, calendar), onto_calendar(us10, calendar), SPLICE_LAST_US20)
    return {"MKT": market_leg(market, MARKET_BPS), "BOND": bond,
            "GOLD": onto_calendar(gold, calendar)}


def reference_calendar(sp500_dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The dates of the SP500 futures file without Saturdays and Sundays."""
    return sp500_dates[sp500_dates.dayofweek < 5]


def futures_table(market: str) -> pd.DataFrame:
    return market_table(xa.load_futures_contracts(market), **contract_terms(market))


def fetch_us_before_etfs(start, end) -> dict:
    """French Mkt-RF, US20 then US10, GOLD."""
    market = loaders_factors.french_us_factors("daily", "ff3")["mkt_rf"]
    return replication_data(us_legs(market, futures_table("US20"), futures_table("US10"),
                                    futures_table("GOLD")))


def fetch_uk(start, end) -> dict:
    """FTSE100, GILT and GOLD on the reference calendar."""
    calendar = reference_calendar(xa.load_futures_contracts("SP500").index)
    return replication_data({name: onto_calendar(futures_table(name), calendar)
                             for name in rule.UK.instruments()})


# ------------------------------------------------------------- before a one-time read is logged
def require_tables(*tables: tuple[str, str]) -> None:
    """Every (dataset, clean table) must be on disk. Nothing is read."""
    paths = [common.dataset_dir(dataset) / "clean" / f"{name}.parquet"
             for dataset, name in tables]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        raise RuntimeError(f"missing data files: {missing}")


def ready_etf() -> None:
    """What :func:`fetch_etf` needs. Only the T-bill rate is loaded: it needs QUANTDESK_STORE and
    two copies that agree."""
    require_tables(("etf_daily", "daily"))
    tbill_rates()


def ready_replication() -> None:
    """What the replication fetch functions need. Only the cost terms are loaded."""
    require_tables(("french", "f-f_research_data_factors_daily__factors_daily"),
                   ("french", "_tables"), ("futures_proxies", "carver_multiple"))
    for market in ("US20", "US10", "GOLD", "FTSE100", "GILT"):
        contract_terms(market)


# --------------------------------------------------------------------------- mechanical checks
def month_end_disagreements(dates: pd.DatetimeIndex, first_fill) -> list[str]:
    """Dates (from about a month before ``first_fill``, without the last) where the NYSE rules and
    the data do not agree whether the session ends a month."""
    days = dates[dates >= pd.Timestamp(first_fill) - pd.Timedelta(days=45)]
    by_rule = rule.nyse_following(days[:-1]).to_period("M") != days[:-1].to_period("M")
    by_data = days[1:].to_period("M") != days[:-1].to_period("M")
    return [str(d.date()) for d in days[:-1][np.asarray(by_rule != by_data)]]
