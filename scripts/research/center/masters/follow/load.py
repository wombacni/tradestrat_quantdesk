"""From the files of the store to two objects: the position changes and the market.

This is "the loading part" of the plan (section 6). It opens files only through `lock.may_open` and
looks at the rows of every table (`lock.refuse_late`). Nothing here knows of gains or of choices.
"""

from __future__ import annotations

import csv
import hashlib
import io
import zipfile
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from lock import may_open, refuse_late
from rules import BEGIN, DAY, STEP, ZERO, Calendar, half_spread, markets, store

COLUMNS = ["account", "block", "timestamp", "market", "isLong", "type", "sizeDeltaUsd"]
UNKNOWN = 10_000  # numbers of markets that are not in markets.csv start here


# ------------------------------------------------------------------ position changes


@dataclass
class Changes:
    """Changes of a size above zero, one entry a row. `account` numbers the private numbers in
    rising order, `market` the frozen list in the order of its addresses."""

    ids: np.ndarray
    account: np.ndarray
    block: np.ndarray
    time: np.ndarray
    market: np.ndarray
    long: np.ndarray
    up: np.ndarray
    usd: np.ndarray
    counts: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.time)

    def keep(self, mask: np.ndarray) -> None:
        for name in ("account", "block", "time", "market", "long", "up", "usd"):
            setattr(self, name, getattr(self, name)[mask])

    def clear(self) -> None:
        self.keep(np.zeros(len(self), bool))


def changes_from(tables) -> Changes:
    """Changes from an iterable of tables with the columns of the files, one table a month."""
    listed = {m: i for i, m in enumerate(markets().market)}
    parts, sent, months = [], 0, 0
    for t in tables:
        sent, months = sent + len(t), months + 1
        code, names = pd.factorize(t.market)
        for name in names:
            listed.setdefault(name, UNKNOWN + len(listed))
        usd = t.sizeDeltaUsd.to_numpy(float)
        if not np.isfinite(usd).all() or (usd < 0).any():
            raise SystemExit("a change of negative or unknown size")
        kind = t.type.to_numpy()
        up = np.asarray(kind == "increase", bool)
        if not (up | np.asarray(kind == "decrease", bool)).all():
            raise SystemExit("a change that is neither increase nor decrease")
        ok = usd > 0
        number = np.array([listed[n] for n in names], np.int16)[code]
        parts.append(
            [
                t.account.to_numpy(np.int64)[ok],
                t.block.to_numpy(np.int64)[ok],
                t.timestamp.to_numpy(np.int64)[ok],
                number[ok],
                t.isLong.to_numpy(bool)[ok],
                up[ok],
                usd[ok],
            ]
        )
    joined = []
    for i in range(7):
        joined.append(np.concatenate([p[i] for p in parts]))
        for p in parts:
            p[i] = None
    ids, account = np.unique(joined[0], return_inverse=True)
    out = Changes(ids, account.astype(np.int32), *joined[1:])
    known = out.market < UNKNOWN
    out.counts = {
        "months": months,
        "rows": sent,
        "changes above zero": len(out),
        "accounts": len(ids),
        "size in markets not in the list": float(out.usd[~known].sum() / out.usd.sum()),
    }
    return out


def change_files(cal: Calendar):
    return [store() / f"ext/ma_gmx_accounts/changes_{m}.parquet" for m in cal.months.astype(str)]


def load_changes(cal: Calendar) -> Changes:
    def tables():
        for path in change_files(cal):
            t = pd.read_parquet(may_open(path), columns=COLUMNS)
            refuse_late(t.timestamp, path)
            yield t

    return changes_from(tables())


# ------------------------------------------------------------------ the market


@dataclass
class Market:
    """Close, funding and time integral of every contract; bar k closes at ZERO + k * STEP.

    close   last close, carried on where there is no bar; nan before the first
    paid    funding paid by one coin held long, summed up to and with the stamp at bar k
    level   sum of the closes of the bars before k: difference / DAY is a day's mean price
    bar     there is a bar that can be traded
    ends    last bar of a contract that ended, else a bar beyond the data
    """

    cal: Calendar
    names: list[str]
    close: np.ndarray
    paid: np.ndarray
    level: np.ndarray
    bar: np.ndarray
    ends: np.ndarray
    counts: dict = field(default_factory=dict)

    def __post_init__(self):
        self.rate = np.array(half_spread(self.names))
        edge = np.arange(self.cal.days + 1) * DAY
        first, last = self.close[edge[:-1]], self.close[edge[1:]]
        with np.errstate(invalid="ignore", divide="ignore"):
            r = (last - first - (self.paid[edge[1:]] - self.paid[edge[:-1]])) / first
        self.move = np.nan_to_num(r)  # day x coin: change and funding of one dollar held long
        self.bitcoin = self.names.index("BTCUSDT")

    @property
    def last(self) -> int:
        return self.cal.last_bar


def market_from(cal: Calendar, names: list[str], column) -> Market:
    """`column(name)` gives bars (number, close, volume) and funding (number of the bar, rate)."""
    shape = (cal.last_bar + 1, len(names))
    close, paid, level = (np.empty(shape, order="F") for _ in range(3))
    bar = np.zeros(shape, bool, order="F")
    ends = np.full(len(names), cal.last_bar + DAY)
    silent = gaps = 0
    for c, name in enumerate(names):
        k, price, volume, at, rate = column(name)
        ok = (k >= 0) & (k <= cal.last_bar)
        k, price, volume = k[ok], price[ok], volume[ok]
        raw = np.full(shape[0], np.nan)
        traded = np.flatnonzero(volume > 0)
        if len(traded):
            # flat bars before the first and after the last trade are no bars
            first, last = k[traded[0]], k[traded[-1]]
            inside = (k >= first) & (k <= last)
            raw[k[inside]] = price[inside]
            silent += int((volume[inside] == 0).sum())
            gaps += int(last - first + 1 - inside.sum())
            bar[:, c] = np.isfinite(raw)
            if last < cal.last_bar - DAY:
                ends[c] = last
            else:  # silent for the last hours of the data only: it goes on
                bar[last:, c] = True
        full = pd.Series(raw).ffill().to_numpy()
        close[:, c] = full
        held = np.nan_to_num(full)
        level[0, c] = 0.0
        np.cumsum(held[:-1], out=level[1:, c])
        cost = np.zeros(shape[0])
        ok = (at >= 0) & (at <= cal.last_bar)
        np.add.at(cost, at[ok], rate[ok])
        np.cumsum(cost * held, out=paid[:, c])
    counts = {
        "contracts": len(names),
        "bars": int(bar.sum()),
        "silent bars inside": silent,
        "missing bars inside": gaps,
        "contracts that ended": int((ends <= cal.last_bar).sum()),
    }
    return Market(cal, list(names), close, paid, level, bar, ends, counts)


def listing(cal: Calendar) -> dict[tuple[str, str], list]:
    """Files of the archive's own list, by kind and contract. One that is not on the disk stops the
    program: a hole would look like the end of a contract."""
    out: dict[tuple[str, str], list] = {}
    first, last = str(cal.months[0]), str(cal.months[-1])
    wanted = set(markets().contract)
    root = store() / "ext/crypto_archive"
    for tier, kind in (("B", "klines"), ("A", "fundingRate")):
        f = pd.read_csv(root / f"plan/files_{tier}.csv.gz", dtype=str, keep_default_na=False)
        f = f[(f.market == "um") & (f.kind == kind) & f.symbol.isin(wanted)]
        f = f[(f.date.str.len() == 7) & (f.date >= first) & (f.date <= last)]
        if kind == "klines":
            f = f[f.interval == f"{STEP // 60}m"]
        for r in f.sort_values(["symbol", "date"]).itertuples():
            path = root / "raw" / r.key
            if not path.exists():
                raise SystemExit(f"{path.name} is in the archive's list and not on the disk")
            out.setdefault((kind, r.symbol), []).append(path)
    return out


def table(path, columns: list[int]) -> np.ndarray:
    with zipfile.ZipFile(may_open(path)) as z:
        raw = z.read(z.namelist()[0])
    head = 0 if raw[:1].isalpha() else None
    t = pd.read_csv(io.BytesIO(raw), header=head, usecols=columns).to_numpy(float)
    refuse_late(t[:, 0] / 1000, path)
    return t


def load_market(cal: Calendar) -> Market:
    files = listing(cal)

    def column(name):
        k = [table(p, [0, 4, 5]) for p in files.get(("klines", name), [])]
        f = [table(p, [0, 2]) for p in files.get(("fundingRate", name), [])]
        k = np.concatenate(k) if k else np.empty((0, 3))
        f = np.concatenate(f) if f else np.empty((0, 2))
        if not np.isfinite(k).all() or not np.isfinite(f).all():
            raise SystemExit(f"{name}: a price or a rate that is no number")
        number = np.rint((k[:, 0] / 1000 - ZERO) / STEP).astype(int) + 1  # from open to close
        stamp = np.rint((f[:, 0] / 1000 - ZERO) / STEP).astype(int)
        return number, k[:, 1], k[:, 2], stamp, f[:, 1]

    return market_from(cal, sorted(set(markets().contract)), column)


# ------------------------------------------------------------------ T-bills, state of the data


def load_bills(cal: Calendar) -> np.ndarray:
    """T-bill return of each day from the rate known the day before (days / 360), as on the desk."""
    rates = {}
    with (store() / "meta/rates.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if pd.Timestamp(r["date"]) > cal.end:
                break
            if r["dtb3"]:
                rates[pd.Timestamp(r["date"])] = float(r["dtb3"])
    s = pd.Series(rates)
    days = pd.date_range(BEGIN - pd.Timedelta(days=1), cal.end)
    s = s.reindex(days.union(s.index)).ffill().reindex(days).shift(1)
    return (s / 100 / 360).to_numpy()[1:]


def state(cal: Calendar) -> dict:
    """Which files were read: a sum over the content of the changes, over names and sizes of the
    rest (a gigabyte of zips)."""
    h, g = hashlib.sha256(), hashlib.sha256()
    for path in change_files(cal):
        h.update(may_open(path).read_bytes())
    files = [p for v in listing(cal).values() for p in v]
    for p in sorted(files):
        g.update(f"{p.name} {p.stat().st_size}\n".encode())
    return {
        "changes, content": h.hexdigest()[:16],
        "archive, names and sizes": g.hexdigest()[:16],
        "archive files": len(files),
    }
