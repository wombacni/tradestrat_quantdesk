"""True funding, by the month: the archive has it early in the month after. Until then the day files
hold the estimate from the premium index (``coin_demand.tables.provisional``).

``<month>.npz``: the contracts, the hours between their last payments, and every payment as (hour of
the month, contract, rate). A stamp of 00:00 on the first belongs to the month that begins.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

H = pd.Timedelta(hours=1)


@dataclass
class Month:
    symbols: list
    every: np.ndarray
    rate: np.ndarray                                   # hour of the month x contract


def hours(month: str) -> pd.DatetimeIndex:
    a = pd.Timestamp(month)
    return pd.date_range(a, a + pd.offsets.MonthBegin(1), freq="h", inclusive="left")


def write(folder: Path, month: str, got: dict[str, tuple[int, pd.Series]]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{month}.npz"
    if out.exists():
        raise FileExistsError(out.name)
    names, grid = sorted(got), hours(month)
    at, of, rate = [], [], []
    for i, s in enumerate(names):
        r = got[s][1]
        k = grid.get_indexer(r.index)
        at += k[k >= 0].tolist()
        of += [i] * int((k >= 0).sum())
        rate += r.to_numpy()[k >= 0].tolist()
    part = out.with_suffix(".part.npz")
    np.savez_compressed(part, symbols=np.array(names, dtype=str), at=np.array(at, np.int16),
                        every=np.array([got[s][0] for s in names], np.int16),
                        of=np.array(of, np.int16), rate=np.array(rate, np.float32))
    part.replace(out)
    return out


def there(folder: Path) -> list[str]:
    return sorted(f.stem for f in folder.glob("????-??.npz"))


def read(folder: Path, month: str) -> Month:
    with np.load(folder / f"{month}.npz", allow_pickle=False) as f:
        names = [str(s) for s in f["symbols"]]
        rate = np.zeros((len(hours(month)), len(names)), dtype=np.float32)
        rate[f["at"], f["of"]] = f["rate"]
        return Month(names, f["every"], rate)


def every(folder: Path) -> dict[str, int]:
    """Hours between two payments, by the newest month that names a contract."""
    out = {}
    for m in there(folder):
        with np.load(folder / f"{m}.npz", allow_pickle=False) as f:
            out |= {str(s): int(e) for s, e in zip(f["symbols"], f["every"], strict=True) if e}
    return out


def lay_over(funding: np.ndarray, times: pd.DatetimeIndex, symbols: list, folder: Path,
             only: list[str] | None = None) -> np.ndarray:
    """``funding`` (hour x coin) with the true payments of the months that are there. A contract
    without a file keeps the estimate."""
    out, own = funding.copy(), pd.Index(times.strftime("%Y-%m"))
    for m in there(folder) if only is None else only:
        rows = np.flatnonzero(own == m)
        if not len(rows):
            continue
        month = read(folder, m)
        at = pd.Series(np.arange(len(month.symbols)), month.symbols).reindex(symbols).to_numpy()
        k = np.flatnonzero(np.isfinite(at))
        hour = ((times[rows] - pd.Timestamp(m)) / H).to_numpy().astype(int)
        out[np.ix_(rows, k)] = month.rate[np.ix_(hour, at[k].astype(int))]
    return out
