"""Fast copy of the daily store: one Parquet file per field, one column per ticker.

``store.read_daily`` opens one file per ticker, which takes seconds for thousands of tickers. The
copy under ``daily_wide/`` holds the same stored numbers and is read in a fraction of that. It is
only a copy: ``daily/`` stays the store, the copy can be deleted at any time and is rebuilt with
``python scripts/fetch_data.py wide`` (the ``daily`` command does it after every download).

It is used only if it is exactly the state of ``daily/``: ``fingerprint`` compares name, size and
time of change of every file, so a file changed by any route sends readers back to ``daily/``.
Corrections are not in it; ``store.read_daily`` applies them after reading, as always.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from . import store

log = logging.getLogger(__name__)

MIN_TICKERS = 50          # below this the single files are at least as fast


def folder(store_root=None) -> Path:
    return store.root(store_root) / "daily_wide"


def fingerprint(store_root=None) -> str:
    h = hashlib.sha256()
    d = store.root(store_root) / "daily"
    with os.scandir(d) as it:
        rows = sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns) for e in it
                      if e.name.endswith(".parquet") and not e.name.startswith("."))
    for r in rows:
        h.update(repr(r).encode())
    return h.hexdigest()


def build(store_root=None) -> int:
    """Write the copy; returns the number of tickers."""
    tickers = store.list_daily(store_root)
    if not tickers:
        return 0
    before = fingerprint(store_root)

    def one(t):
        df = pd.read_parquet(store.daily_path(t, store_root), engine="pyarrow")
        return pd.DatetimeIndex(df.index).as_unit("ns"), df[store.DAILY_COLS].to_numpy("float32")

    with ThreadPoolExecutor(6) as ex:
        parts = list(ex.map(one, tickers))
    days = pd.DatetimeIndex(np.unique(np.concatenate([i.to_numpy() for i, _ in parts])),
                            name="date")
    where = [days.get_indexer(i) for i, _ in parts]
    out = folder(store_root)
    out.mkdir(parents=True, exist_ok=True)
    state = out / "state.json"
    state.unlink(missing_ok=True)                    # no reader trusts a half-written copy
    for k, field in enumerate(store.DAILY_COLS):
        x = np.full((len(days), len(tickers)), np.nan, dtype="float32")
        for j, ((_, v), pos) in enumerate(zip(parts, where, strict=True)):
            x[pos, j] = v[:, k]
        store._atomic_write_parquet(pd.DataFrame(x, index=days, columns=tickers),
                                    out / f"{field}.parquet")
    if fingerprint(store_root) != before:
        log.warning("daily files changed while the wide copy was written: not used")
        return 0
    store.atomic_write_text(state, json.dumps({"fingerprint": before, "tickers": len(tickers)}))
    return len(tickers)


def is_current(store_root=None) -> bool:
    p = folder(store_root) / "state.json"
    return p.exists() and json.loads(p.read_text())["fingerprint"] == fingerprint(store_root)


def read(tickers: list[str], fields: Iterable[str], store_root=None) -> dict[str, pd.DataFrame]:
    """The stored numbers (float32) of tickers that are in the copy, on all its days."""
    return {f: pq.read_table(folder(store_root) / f"{f}.parquet",
                             columns=[*tickers, "date"]).to_pandas()[tickers] for f in fields}
