"""Small sleeves typed by hand. With the same zigzag return every sleeve has the same sigma, so
at the first decision c = budget / sum of budgets: rb_core 0.4, xa_trend 0.4, mom_div 0.2
(crypto_trend starts too late to be there)."""

import numpy as np
import pandas as pd
from bench.panel import synthetic_panel

from tests_multi_premium import inputs, toy

DAYS = toy.sessions("2007-10-01", "2009-06-30")
FIRST_FILL = pd.Timestamp("2009-01-02")
DECIDED = pd.Timestamp("2008-12-31")  # the session whose close decides the first order
HOLDS = {"rb_core": "SYNA", "xa_trend": "SYNB", "mom_div": "SYNC", "crypto_trend": "SYND",
         "tsy_eom": "SYNO", "muni_cef_january": "SYNP"}


def zigzag(amp: float, days: pd.DatetimeIndex = DAYS) -> pd.Series:
    """+amp, -amp, ...; over 252 (an even number) the mean is 0 and sigma is the same for both
    phases."""
    return pd.Series(amp * (-1.0) ** np.arange(len(days)), index=days)


def constant(weights: dict, days: pd.DatetimeIndex = DAYS) -> pd.DataFrame:
    return pd.DataFrame({k: np.full(len(days), float(v)) for k, v in weights.items()}, index=days)


def rows(table: dict) -> pd.DataFrame:
    """``{date: {instrument: weight}}`` as order rows."""
    out = pd.DataFrame.from_dict(table, orient="index").fillna(0.0).astype(float)
    out.index = pd.DatetimeIndex(out.index)
    return out


def sleeve(held, net: pd.Series, orders=None, price: float = 100.0) -> inputs.SleeveInput:
    """One or several cells (``held``: a frame or a list). Every instrument costs ``price``."""
    cells = [held] if isinstance(held, pd.DataFrame) else list(held)
    if orders is None:
        orders = [pd.DataFrame(index=pd.DatetimeIndex([]))] * len(cells)
    elif isinstance(orders, pd.DataFrame):
        orders = [orders]
    names = list(dict.fromkeys(c for frame in [*cells, *orders] for c in frame.columns))
    days = cells[0].index
    full = [frame.reindex(columns=names, fill_value=0.0) for frame in cells]
    return inputs.SleeveInput(orders, full, net, net, pd.DataFrame(price, index=days,
                                                                   columns=names))


def roster_inputs(**changes) -> dict:
    """Every input of the book: sleeve x holds 100% of its instrument, the overlays nothing, all
    with the same zigzag; crypto_trend's returns start in 2009. ``changes`` replace inputs."""
    out = {}
    for name, instrument in HOLDS.items():
        days = DAYS[DAYS >= "2008-12-01"] if name == "crypto_trend" else DAYS
        weight = 0.0 if name in ("tsy_eom", "muni_cef_january") else 1.0
        out[name] = sleeve(constant({instrument: weight}), zigzag(0.01, days))
    return out | changes


def panel(built: dict, rf: float = 0.0):
    days = pd.DatetimeIndex([])
    for one in built.values():
        days = days.union(one.prices.index)
    data = inputs.assemble(built, pd.Series(rf, index=days), days[-1])
    return synthetic_panel(data["prices"], data["rf"], data["extra"])


def row(book: pd.DataFrame, day) -> dict:
    """The non-zero weights of one row."""
    values = book.loc[pd.Timestamp(day)]
    return {k: float(v) for k, v in values.items() if v != 0}
