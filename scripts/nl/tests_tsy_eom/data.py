"""Data of tsy_eom for the bench's guard. A daily bar of date t is known at the close of t.

:func:`etf_fetch` returns the ``fetch(start, end)`` that ``guard.dev_panel`` and
``guard.locked_panel`` call:

``prices``  total-return levels (Yahoo adj_close) of IEF and TLT
``rf``      T-bill return of a session: DTB3 by observation date, the rate known at the previous
            session, actual days / 360 (quantdesk ``tbill_daily``)
``extra``   ``spy``: SPY total-return level on every date with a SPY price (the session calendar
            and the SPY side of the benchmark); ``close``, ``dividend``, ``split`` of IEF and TLT
            (price as traded, cash per share on the ex-date, split ratio) for the whole-share run
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
import loaders_xasset  # noqa: E402

from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

ETFS = ["IEF", "TLT"]
BENCHMARK = "SPY"


def store_dir() -> Path:
    """The data store of the main checkout; ``QUANTDESK_STORE`` must be set."""
    where = os.environ.get("QUANTDESK_STORE")
    if not where:
        raise RuntimeError("set QUANTDESK_STORE to the data store")
    return Path(where)


def rates_file() -> Path:
    return store_dir() / "meta" / "rates.csv"


def read_rates(path: Path, end: pd.Timestamp) -> pd.Series:
    """DTB3 (percent a year) by observation date, up to ``end``."""
    table = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    return table["dtb3"].loc[:end].dropna()


def check_one_store() -> None:
    """The loaders find the external data on their own: it must be the same store as the rates."""
    ext, store = loaders_xasset.common.ext_root(), store_dir()
    if ext.resolve() != (store / "ext").resolve():
        raise RuntimeError("the loaders read another store than QUANTDESK_STORE")


def _wide(load_panel: Callable, field: str, names: list[str], start, end) -> pd.DataFrame:
    """date x ticker of one field, columns in the order of ``names``."""
    out = load_panel(field, names, start, end)[names]
    out.columns.name = None
    return out


def etf_fetch(load_panel: Callable | None = None, rates: Path | None = None) -> Callable:
    """The ``fetch`` of the guard. ``load_panel``, ``rates``: replacements for tests."""

    def fetch(start, end) -> dict:
        end = pd.Timestamp(end)
        if load_panel is None:
            check_one_store()
        load = loaders_xasset.load_etf_panel if load_panel is None else load_panel
        prices = _wide(load, "adj_close", ETFS, start, end)
        spy = _wide(load, "adj_close", [BENCHMARK], start, end)[BENCHMARK].dropna()
        split = _wide(load, "split", ETFS, start, end)
        if (~split.fillna(0.0).isin([0.0, 1.0])).to_numpy().any():
            raise ValueError("IEF or TLT has a split: 'close' is split adjusted, so it is not the "
                             "price as traded and the whole-share run would count it twice")
        rf = tbill_daily(read_rates(rates or rates_file(), end), prices.index).rename("rf")
        extra = {
            "spy": spy,
            "close": _wide(load, "close", ETFS, start, end),
            "dividend": _wide(load, "dividend", ETFS, start, end),
            "split": split,
        }
        return {"prices": prices, "rf": rf, "extra": extra}

    return fetch
