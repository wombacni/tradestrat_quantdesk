"""crypto-r06, step 1: load aggregated trades and best bid/offer of the drawn coin-days.

    python -I r06_load.py trial    the first 20 coin-days of the draw, both kinds of file
    python -I r06_load.py all      the other coin-days with quotes; only after `check` passed (b)
    python -I r06_load.py check    the trial limits of the plan, by coin-day; statistics only
    python -I r06_load.py status

Request: docs/research/center/data_requests/cr_binance_trades.yaml. Target:
<store>/ext/cr_binance_trades, data files only. Each zip is checked against its published .CHECKSUM,
reduced to parquet, the parquet read back against the zip, and only then is the zip this loader
fetched deleted. It can be stopped at any point and started again. One connection, at most 4
requests a second; on 403, 418, 429 or 451 it stops and stays stopped. The downloader is that of
scripts/data/crypto_archive.py.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[4]
DRAW = REPO / "docs/research/center/departments/crypto/notes/crypto-r06_draw.csv"
BASE = "https://data.binance.vision"
KINDS = ("aggTrades", "bookTicker")
RPS = 4.0
TRIAL_N, TRIAL_A_THIRD = 20, 6
PAUSE_FROM = dt.datetime(2027, 1, 1, 12, tzinfo=dt.UTC)  # the January fit: the head's word after it
SPARE_GB = 3.0  # above the desk's floor of free disk, for one zip and its table
CHUNK = 1_000_000
SHIFTS = (-250, -100, 0, 100, 250)  # ms added to the quotes' times; positive: the quotes come later

COLUMNS = {  # published names, in published order; older files have no header line
    "aggTrades": [
        "agg_trade_id",
        "price",
        "quantity",
        "first_trade_id",
        "last_trade_id",
        "transact_time",
        "is_buyer_maker",
    ],
    "bookTicker": [
        "update_id",
        "best_bid_price",
        "best_bid_qty",
        "best_ask_price",
        "best_ask_qty",
        "transaction_time",
        "event_time",
    ],
}
QUOTE = ["bid_price", "bid_qty", "ask_price", "ask_qty"]
SCHEMA = {
    "aggTrades": pa.schema(
        [
            ("time", pa.int64()),
            ("price", pa.float64()),
            ("quantity", pa.float64()),
            ("buyer_is_maker", pa.bool_()),
            ("id", pa.int64()),
        ]
    ),
    "bookTicker": pa.schema(
        [(n, pa.int64()) for n in ("transaction_time", "event_time", "update_id")]
        + [(n, pa.float64()) for n in QUOTE]
    ),
}
DAY_MS = 86_400_000


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ca = _module("crypto_archive", REPO / "scripts/data/crypto_archive.py")
rc = _module("research_center", REPO / "scripts/research_center.py")
Stop = ca.Stop


class Http(ca.Http):
    """The desk's downloader; an answer that is no checksum (a check page) also ends the run."""

    def get(self, url: str) -> bytes:
        body = super().get(url)
        if url.endswith(".CHECKSUM") and not re.match(rb"[0-9a-fA-F]{64}(\s|$)", body):
            self.stopped.set()
            raise Stop(f"no checksum in the answer for {url}: stop")
        return body


# ---------------------------------------------------------------- the draw


def wanted(draw: pd.DataFrame) -> pd.DataFrame:
    """The coin-days with quotes, in the draw's order."""
    return draw[draw.quotes.astype(str) == "True"].reset_index(drop=True)


def trial_days(draw: pd.DataFrame, n: int = TRIAL_N, least: int = TRIAL_A_THIRD) -> pd.DataFrame:
    """The first n coin-days in the draw's order, but at least `least` of each third of size."""
    x = wanted(draw)
    need = {t: min(least, int(c)) for t, c in x.third.value_counts().items()}
    take: list[int] = []
    for i, third in enumerate(x.third):
        short = sum(need.values())
        if len(take) >= n:
            break
        if need.get(third, 0) > 0:
            need[third] -= 1
        elif n - len(take) <= short:  # the places left are held for the thirds still short
            continue
        take.append(i)
    return x.iloc[take]


def step_days(draw: pd.DataFrame, step: str) -> pd.DataFrame:
    trial = trial_days(draw)
    return trial if step == "trial" else wanted(draw).drop(trial.index)


def key_of(symbol: str, kind: str, day: str) -> str:
    if not re.fullmatch(r"[A-Z0-9]+", symbol) or not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        raise ValueError("not a symbol or day of the draw")
    return f"data/futures/um/daily/{kind}/{symbol}/{symbol}-{kind}-{day}.zip"


def reduced_path(root: Path, key: str) -> Path:
    return ca.reduced_path(root, key)


# ---------------------------------------------------------------- reading a zip


def header(body: bytes) -> list[str] | None:
    """The first line of the CSV if it is a header line, else None."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        with z.open(z.namelist()[0]) as fh:
            first = fh.readline().decode("ascii").strip().split(",")
    return None if first[0].isdigit() else first


def chunks(body: bytes, kind: str, rows: int = CHUNK):
    """The one CSV of a zip in pieces, under the published names, with or without a header line."""
    names = COLUMNS[kind]
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        if len(z.namelist()) != 1:
            raise ValueError("the zip does not hold exactly one file")
        with z.open(z.namelist()[0]) as fh:
            first = fh.readline().decode("ascii").strip().split(",")
    if len(first) != len(names) or (not first[0].isdigit() and first != names):
        raise ValueError(f"unknown columns in a {kind} file")
    yield from ca.zip_chunks(body, names, rows)


def _ints(f: pd.DataFrame, col: str) -> np.ndarray:
    if f[col].dtype.kind != "i":
        raise ValueError(f"{col}: not all whole numbers")
    return f[col].to_numpy(np.int64)


def _floats(f: pd.DataFrame, col: str) -> np.ndarray:
    v = f[col].to_numpy(np.float64)
    if not np.isfinite(v).all():
        raise ValueError(f"{col}: empty or not finite")
    return v


def normal(f: pd.DataFrame, kind: str) -> dict[str, np.ndarray]:
    """One chunk in the reduced columns, all rows, published order."""
    if kind == "aggTrades":
        side = f["is_buyer_maker"].astype(str).str.lower()
        if not side.isin(["true", "false"]).all():
            raise ValueError("is_buyer_maker: neither true nor false")
        return {
            "time": _ints(f, "transact_time"),
            "price": _floats(f, "price"),
            "quantity": _floats(f, "quantity"),
            "buyer_is_maker": (side == "true").to_numpy(),
            "id": _ints(f, "agg_trade_id"),
        }
    out = {c: _ints(f, c) for c in ("transaction_time", "event_time", "update_id")}
    for new, old in zip(QUOTE, COLUMNS["bookTicker"][1:5], strict=True):
        out[new] = _floats(f, old)
    return out


def changed(v: np.ndarray, before: np.ndarray | None) -> np.ndarray:
    """True where one of the four quote values differs from the row before; v is (rows, 4)."""
    mask = np.ones(len(v), bool)
    mask[1:] = (v[1:] != v[:-1]).any(axis=1)
    if before is not None:
        mask[0] = (v[0] != before).any()
    return mask


# ---------------------------------------------------------------- reduce and verify


def _down(t: np.ndarray, before: int | None) -> int:
    return int((np.diff(t) < 0).sum()) + int(before is not None and t[0] < before)


def write_reduced(kind: str, body: bytes, part: Path, day: str, rows: int = CHUNK) -> dict:
    """Writes the table and returns counts on the rows of the zip (no price among them)."""
    start = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)
    tcol = "time" if kind == "aggTrades" else "transaction_time"
    s = {"rows_zip": 0, "rows": 0, "out_of_order": 0, "outside_day": 0, "not_positive": 0}
    s |= {"id_repeats": 0, "id_down": 0, "id_missing": 0, "header": header(body)}
    if kind == "bookTicker":
        s |= {"crossed": 0, "locked": 0, "event_out_of_order": 0}
    last_t = last_id = last_e = before = None
    times = []
    part.parent.mkdir(parents=True, exist_ok=True)
    with pq.ParquetWriter(part, SCHEMA[kind], compression="zstd") as w:
        for f in chunks(body, kind, rows):
            d = normal(f, kind)
            t = d[tcol]
            if not len(t):
                continue
            s["rows_zip"] += len(t)
            s["out_of_order"] += _down(t, last_t)
            s["outside_day"] += int(((t < start) | (t >= start + DAY_MS)).sum())
            ids = d["id" if kind == "aggTrades" else "update_id"]
            step = np.diff(ids if last_id is None else np.r_[last_id, ids])
            s["id_repeats"] += int((step == 0).sum())
            s["id_down"] += int((step < 0).sum())
            if kind == "aggTrades":  # update ids of the book jump by nature
                s["id_missing"] += int((step[step > 1] - 1).sum())
                s["not_positive"] += int(((d["price"] <= 0) | (d["quantity"] <= 0)).sum())
            else:
                v = np.column_stack([d[c] for c in QUOTE])
                s["not_positive"] += int((v <= 0).any(axis=1).sum())
                s["crossed"] += int((d["bid_price"] > d["ask_price"]).sum())
                s["locked"] += int((d["bid_price"] == d["ask_price"]).sum())
                s["event_out_of_order"] += _down(d["event_time"], last_e)
                last_e = d["event_time"][-1]
                times.append(t.copy())
                mask = changed(v, before)
                before = v[-1].copy()
                d = {k: a[mask] for k, a in d.items()}
            last_t, last_id = t[-1], ids[-1]
            if len(d[tcol]):
                s["rows"] += len(d[tcol])
                w.write_table(pa.table(d, schema=SCHEMA[kind]))
    if not s["rows_zip"]:
        raise ValueError("no rows")
    if s["outside_day"] > s["rows_zip"] / 100:
        raise ValueError("the times do not belong to the day of the file (or are not milliseconds)")
    if kind == "bookTicker":  # longest hole in the published rows, day ends included
        t = np.clip(np.sort(np.concatenate(times)), start, start + DAY_MS)
        s["hole_ms"] = int(np.diff(np.r_[start, t, start + DAY_MS]).max())
    return s


class Window:
    """Rows of a parquet table from front to back, held one piece at a time."""

    def __init__(self, table: Path, rows: int = CHUNK):
        f = pq.ParquetFile(table)
        self.names, self.n = f.schema_arrow.names, f.metadata.num_rows
        self.batches = f.iter_batches(batch_size=rows)
        self.held = {n: np.empty(0, t) for n, t in zip(self.names, self._types(f), strict=True)}
        self.start = 0

    @staticmethod
    def _types(f):
        return [t.to_pandas_dtype() for t in f.schema_arrow.types]

    def get(self, a: int, b: int) -> dict[str, np.ndarray]:
        """Rows a to b - 1; `a` may not go back before the `a` of the call before."""
        parts = {n: [v[a - self.start :]] for n, v in self.held.items()}
        have = len(parts[self.names[0]][0])
        while have < b - a:
            batch = next(self.batches)
            for n in self.names:
                parts[n].append(batch.column(n).to_numpy(zero_copy_only=False))
            have += batch.num_rows
        self.held, self.start = {n: np.concatenate(v) for n, v in parts.items()}, a
        return {n: v[: b - a] for n, v in self.held.items()}


def verify(kind: str, body: bytes, table: Path, rows: int = CHUNK) -> None:
    """Reads the table back against the zip, both in pieces. Trades: rows, sum of quantity, first
    and last row. Quotes: the series rebuilt from the table equals the zip at every row."""
    red = Window(table, rows)
    if red.names != SCHEMA[kind].names:
        raise ValueError("table: unexpected columns")
    lines = ca.count_rows(body)
    seen, used, total, first, last, before = 0, 0, 0.0, None, None, None
    for f in chunks(body, kind, rows):
        d = normal(f, kind)
        n = len(d[next(iter(d))])
        if not n:
            continue
        seen += n
        if kind == "aggTrades":
            total += float(d["quantity"].sum())
            first = first or {k: a[0] for k, a in d.items()}
            last = {k: a[-1] for k, a in d.items()}
            continue
        v = np.column_stack([d[c] for c in QUOTE])
        mask = changed(v, before)
        before = v[-1].copy()
        new = int(mask.sum())
        if used + new > red.n:
            raise ValueError("rebuilt quotes differ from the zip")
        lo = max(used - 1, 0)  # the last row of the piece before still stands at the first rows
        got = red.get(lo, used + new)
        at = used - lo + np.cumsum(mask) - 1  # the row of the table that stands at each row
        used += new
        if any((got[c][at] != d[c]).any() for c in QUOTE):
            raise ValueError("rebuilt quotes differ from the zip")
        if any((got[c][at[mask]] != d[c][mask]).any() for c in d):
            raise ValueError("a row of changed quotes differs from the zip")
    if seen != lines:
        raise ValueError(f"rows read and lines in the zip differ ({seen} against {lines})")
    if kind == "bookTicker":
        if used != red.n:
            raise ValueError("table has rows the zip does not give")
        return
    if red.n != lines:
        raise ValueError(f"row count differs ({red.n} against {lines})")
    whole = Window(table, rows).get(0, red.n)  # trade days are small
    if not np.isclose(whole["quantity"].sum(), total, rtol=1e-9, atol=1e-9):
        raise ValueError("sum of quantity differs")
    for k in SCHEMA[kind].names:
        if whole[k][0] != first[k] or whole[k][-1] != last[k]:
            raise ValueError("first or last row differs")


# ---------------------------------------------------------------- load


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def delete_own_zip(root: Path, key: str, rec: dict) -> None:
    """Only a zip under this loader's own raw folder, recorded as fetched and unchanged since."""
    raw = Path(root) / "raw" / key
    if raw.exists() and rec.get("state") == "done" and reduced_path(root, key).exists():
        if sha(raw) == rec.get("sha256"):
            raw.unlink()


def done(root: Path, key: str, ledger) -> bool:
    return ledger.seen.get(key, {}).get("state") == "done" and reduced_path(root, key).exists()


def load_one(root: Path, key: str, day: str, kind: str, http, ledger) -> str:
    if done(root, key, ledger):
        delete_own_zip(root, key, ledger.seen[key])  # what a stop between the two left behind
        return "kept"
    raw = Path(root) / "raw" / key
    if raw.exists() and key not in ledger.seen:
        raise Stop(f"{raw.name} lies in raw/ but this loader has no record of fetching it: look")
    if not raw.exists():
        ledger.add({"key": key, "state": "fetching"})
    t0 = time.monotonic()
    try:
        state = ca.download(
            root, BASE, {"key": key, "kind": "zip"}, http, ledger, {"tiers": {"C": {}}}
        )
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        ledger.add({"key": key, "state": "missing"})
        return "missing"
    if state == "bad_checksum":
        return state
    rec, t1 = dict(ledger.seen[key]), time.monotonic()
    body = raw.read_bytes()
    out = reduced_path(root, key)
    part = out.with_suffix(".part")
    try:
        stats = write_reduced(kind, body, part, day)
        verify(kind, body, part)
    except Exception as e:  # the zip stays; no table is left that could be taken for good
        part.unlink(missing_ok=True)
        ledger.add({**rec, "state": "failed", "why": type(e).__name__ + ": " + str(e)[:200]})
        return "failed"
    part.replace(out)
    rec |= {"state": "done", "reduced": True, "stats": stats}
    rec |= {"fetch_s": round(t1 - t0, 2), "reduce_s": round(time.monotonic() - t1, 2)}
    ledger.add(rec)
    delete_own_zip(root, key, rec)
    return "new"


def room(root: Path) -> None:
    free = shutil.disk_usage(root).free / 1e9
    if free < rc.MIN_FREE_GB + SPARE_GB:
        raise Stop(f"{free:.1f} GB free: the disk rule would be broken")


def load(
    root: Path, draw: pd.DataFrame, step: str, http=None, say=print, after_fit=False, limit=None
) -> dict:
    root = Path(ca.check_root(root))
    existing = root if root.exists() else root.parent.parent
    if not rc.disk(10, existing)["ok"]:
        raise Stop("research_center disk 10: not enough room")
    root.mkdir(parents=True, exist_ok=True)
    if (root / "refused.txt").exists():
        raise Stop("the server refused an earlier run (refused.txt): not tried again")
    if step == "all":
        gate = root / "check.json"
        passed = json.loads(gate.read_text()).get("trial", {}) if gate.exists() else {}
        if not all(passed.get(k) for k in ("passed_b", "passed_c", "passed_d")):
            raise Stop("`all` only after the trial is loaded and `check` passed tests (b) to (d)")
    http = http or Http(RPS)
    counts = dict.fromkeys(("new", "kept", "missing", "bad_checksum", "failed"), 0)
    with open(root / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # one loader, one connection
        ledger = ca.Ledger(root)
        days, bad = step_days(draw, step).iloc[:limit], 0
        for n, x in enumerate(days.itertuples(), 1):
            for kind in KINDS:
                key = key_of(x.symbol, kind, str(x.day))
                if not done(root, key, ledger):
                    if not after_fit and dt.datetime.now(dt.UTC) >= PAUSE_FROM:
                        raise Stop(
                            "paused from 1 January noon UTC (--after-fit on the head's word)"
                        )
                    room(root)
                try:
                    state = load_one(root, key, str(x.day), kind, http, ledger)
                except Stop as e:
                    if "HTTP " in str(e) or "no checksum" in str(e):
                        (root / "refused.txt").write_text(f"{dt.datetime.now(dt.UTC):%F %T} {e}\n")
                    raise
                counts[state] += 1
                bad = bad + 1 if state in ("failed", "bad_checksum") else 0
                say(f"{n}/{len(days)} {x.day} {x.symbol} {kind}: {state}")
                if bad >= 3:
                    raise Stop("three files in a row failed: look before going on")
    say(f"{step}: {counts}")
    return counts


# ---------------------------------------------------------------- check


class Bars:
    """The five-minute high and low of the store; the last bar ends 2025-01-01 00:00."""

    def __init__(self, store: Path):
        d = Path(store) / "nl_results/crypto_base/dev/um_5"
        self.hi, self.lo = (np.load(d / f"{n}.npy", mmap_mode="r") for n in ("high", "low"))
        meta = json.loads((d / "done.json").read_text())
        self.row = {n: i for i, n in enumerate(meta["names"])}
        self.spans = meta["from"]
        self.grid = pd.date_range(end="2025-01-01", periods=self.hi.shape[1], freq="5min")
        p = d / "quote.npy"
        self.quote = np.load(p, mmap_mode="r") if p.exists() else None

    def value(self, symbol: str, day: str):
        """Traded value of the 288 bars in the store, or None."""
        at = self._at(symbol, day)
        return None if at is None or self.quote is None else np.array(self.quote[at])

    def day(self, symbol: str, day: str):
        """(high, low) of the 288 bars that end from 00:05 to 24:00, or None."""
        at = self._at(symbol, day)
        return None if at is None else (np.array(self.hi[at]), np.array(self.lo[at]))

    def _at(self, symbol: str, day: str):
        a = pd.Timestamp(day)
        for name, first, last in self.spans.get(symbol, [0, []])[1]:
            if pd.Timestamp(first) <= a + pd.Timedelta("1D") and pd.Timestamp(last) >= a:
                i = self.grid.get_indexer([a + pd.Timedelta("5min")])[0]
                if i >= 0 and name in self.row:
                    return self.row[name], slice(i, i + 288)
        return None


def in_time_order(quotes: pd.DataFrame) -> pd.DataFrame:
    """The quotes by transaction time, published order kept within a millisecond; no copy when the
    file is already in that order (the largest days hold tens of millions of rows)."""
    if quotes.transaction_time.is_monotonic_increasing:
        return quotes
    return quotes.sort_values("transaction_time", kind="stable")


def unit_of_quoted(trades: pd.DataFrame, quotes: pd.DataFrame) -> dict:
    """Unit of the quoted quantity. A case: a sellers' trade at the best bid shown just before, the
    first quote of its millisecond or later shows a lower bid, and no other sellers' trade lies
    between those two quotes (both ends included); buyers mirrored. Share of cases whose quantity
    is the quantity that was shown, and the middle of trade over shown."""
    q = in_time_order(quotes)
    tt = q.transaction_time.to_numpy()
    sold = trades.buyer_is_maker.to_numpy()
    out = {}
    for name, mine, px, size, sign in (
        ("sellers", sold, "bid_price", "bid_qty", 1),
        ("buyers", ~sold, "ask_price", "ask_qty", -1),
    ):
        t = trades.time.to_numpy()[mine]
        price, qty = trades.price.to_numpy()[mine], trades.quantity.to_numpy()[mine]
        order = np.argsort(t, kind="stable")
        t, price, qty = t[order], price[order], qty[order]
        nxt = np.searchsorted(tt, t, side="left")
        i = np.flatnonzero((nxt > 0) & (nxt < len(tt)))
        before, after = nxt[i] - 1, nxt[i]
        best, shown = q[px].to_numpy(), q[size].to_numpy()
        alone = (
            np.searchsorted(t, tt[after], side="right") - np.searchsorted(t, tt[before], "left")
        ) == 1
        hit = np.isclose(price[i], best[before], rtol=1e-9, atol=0)
        gone = sign * (best[after] - best[before]) < 0
        case = alone & hit & gone
        ratio = qty[i][case] / shown[before][case]
        out[f"{name}_cases"] = int(case.sum())
        equal = np.isclose(ratio, 1, rtol=1e-9, atol=0)
        out[f"{name}_qty_equal"] = float(equal.mean()) if len(ratio) else float("nan")
        out[f"{name}_qty_ratio"] = float(np.median(ratio)) if len(ratio) else float("nan")
    return out


def bar_equality(trades: pd.DataFrame, day: str, stored) -> dict:
    """Share of the 288 bars whose high and low agree; a bar empty in both agrees."""
    start = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)
    k = (trades.time.to_numpy() - start) // 300_000
    g = trades.price[(k >= 0) & (k < 288)].groupby(k[(k >= 0) & (k < 288)])
    mine = [g.max().reindex(range(288)).to_numpy(), g.min().reindex(range(288)).to_numpy()]
    same = np.ones(288, bool)
    for a, b in zip(mine, stored, strict=True):
        a, b = a.astype(np.float32), np.asarray(b, np.float32)
        same &= np.isclose(a, b, rtol=2e-7, atol=0, equal_nan=True)
    none_a, none_b = np.isnan(mine[0]), np.isnan(stored[0])
    return {
        "bars_equal": float(same.mean()),
        "bars_only_files": int((~none_a & none_b).sum()),
        "bars_only_store": int((none_a & ~none_b).sum()),
    }


def value_ratio(trades: pd.DataFrame, stored) -> dict:
    """Price times quantity of the day's trades over the store's traded value: 1 when the quantity
    is in coins of the contract's name."""
    total = np.nansum(stored) if stored is not None else 0
    mine = float((trades.price * trades.quantity).sum())
    return {"value_ratio": mine / float(total) if total else float("nan")}


def at_best(trades: pd.DataFrame, quotes: pd.DataFrame) -> dict:
    """By quantity: sellers' trades at or below the best bid shown just before (strictly earlier
    transaction time), buyers' at or above the best offer."""
    q = in_time_order(quotes)
    at = np.searchsorted(q.transaction_time.to_numpy(), trades.time.to_numpy(), side="left") - 1
    seen = at >= 0
    price, qty = trades.price.to_numpy()[seen], trades.quantity.to_numpy()[seen]
    sold = trades.buyer_is_maker.to_numpy()[seen]
    bid, ask = q.bid_price.to_numpy()[at[seen]], q.ask_price.to_numpy()[at[seen]]
    out = {"trades_without_quote": int((~seen).sum())}
    for name, side, hit in (("sellers", sold, price <= bid), ("buyers", ~sold, price >= ask)):
        total = qty[side].sum()
        out[name] = float(qty[side & hit].sum() / total) if total else float("nan")
    return out


def clock(trades: pd.DataFrame, quotes: pd.DataFrame) -> dict:
    """Test (d): the quotes' times shifted by SHIFTS ms (positive: the quotes come later). By
    quantity, the share of the sellers' trades at the best bid shown just before (exact), and at or
    below it (beyond); buyers' at the offer. All shifts are counted on the same trades. Also: how
    often a millisecond with a trade also holds a change of the quotes."""
    q = in_time_order(quotes)
    tt, t = q.transaction_time.to_numpy(), trades.time.to_numpy()
    seen = t - max(SHIFTS) > tt[0]
    price, qty = trades.price.to_numpy()[seen], trades.quantity.to_numpy()[seen]
    sold = trades.buyer_is_maker.to_numpy()[seen]
    bid, ask = q.bid_price.to_numpy(), q.ask_price.to_numpy()
    out = {}
    for s in SHIFTS:
        at = np.searchsorted(tt, t[seen] - s, side="left") - 1
        for name, side, best, sign in (
            ("sellers", sold, bid[at], -1),
            ("buyers", ~sold, ask[at], 1),
        ):
            exact = np.isclose(price, best, rtol=1e-9, atol=0)
            total = qty[side].sum()
            for how, hit in (("exact", exact), ("beyond", exact | (sign * (price - best) > 0))):
                v = float(qty[side & hit].sum() / total) if total else float("nan")
                out[f"{name}_{how}_{s}"] = v
    both = np.isin(t, tt)
    out["ms_with_both"] = float(np.isin(np.unique(t), tt).mean())
    out["qty_in_such_ms"] = float(trades.quantity.to_numpy()[both].sum() / trades.quantity.sum())
    return out


def clock_verdict(x: pd.DataFrame) -> dict:
    """The middle coin-day of each shift; fail if a shift other than 0 is over 2 points better."""
    out, passed = {}, len(x) > 0
    for name in ("sellers", "buyers"):
        for how in ("exact", "beyond"):
            v = {s: float(x[f"{name}_{how}_{s}"].median()) if len(x) else np.nan for s in SHIFTS}
            out[f"{name}_{how}"] = v
        v = out[f"{name}_exact"]
        passed &= bool(max(v[s] for s in SHIFTS if s) - v[0] <= 0.02)
    return out | {"passed": passed}


def verdict(rows: list[dict]) -> dict:
    """The limits of the plan over a set of coin-days. (b) and (d) are taken over the coin-days that
    pass (a) and (c)."""
    x = pd.DataFrame(rows)
    out_a = [f"{r['day']} {r['symbol']}" for r in rows if not r["bars_equal"] >= 0.99]
    holes = [f"{r['day']} {r['symbol']}" for r in rows if r["hole_s"] > 600]
    kept = x[(x.bars_equal >= 0.99) & (x.hole_s <= 600)]
    sellers, buyers = float(kept.sellers.median()), float(kept.buyers.median())
    d = clock_verdict(kept)
    return {
        "clock_median": d,
        "passed_d": d["passed"],
        "median_unit": {
            c: float(kept[c].median())
            for c in kept
            if c.endswith(("_cases", "_qty_equal", "_qty_ratio"))
        },
        "coin_days": len(rows),
        "median_sellers_at_bid": sellers,
        "median_buyers_at_ask": buyers,
        "passed_b": bool(sellers >= 0.90 and buyers >= 0.90),
        "fail_a": out_a,
        "hole_over_10_min": holes,
        "passed_c": len(holes) <= len(rows) / 10,
        "fall_out": sorted(set(out_a) | set(holes)),
    }


def read_columns(path: Path, names: list[str] | None = None) -> pd.DataFrame:
    """A table read a column at a time and not copied together: the largest quote day would
    otherwise stand in memory more than twice."""
    names = names or pq.read_schema(path).names
    cols = {n: pq.read_table(path, columns=[n]).column(0).to_numpy() for n in names}
    pa.default_memory_pool().release_unused()
    return pd.DataFrame(cols, copy=False)


def check(root: Path, store: Path, draw: pd.DataFrame, say=print) -> dict:
    root = Path(root)
    ledger, bars = ca.Ledger(root), Bars(store)
    trial = set(trial_days(draw).index)
    rows, open_ = [], []
    for i, x in wanted(draw).iterrows():
        day = str(x.day)
        keys = {k: key_of(x.symbol, k, day) for k in KINDS}
        if not all(done(root, k, ledger) for k in keys.values()):
            open_.append(i)
            continue
        t = q = None  # the day before goes first
        t = read_columns(reduced_path(root, keys["aggTrades"]))
        q = read_columns(reduced_path(root, keys["bookTicker"]), ["transaction_time", *QUOTE])
        st, sq = (ledger.seen[keys[k]]["stats"] for k in KINDS)
        stored = bars.day(x.symbol, day)
        r = {"day": day, "symbol": x.symbol, "third": x.third, "trial": i in trial}
        r |= bar_equality(t, day, stored) if stored else {"bars_equal": float("nan")}
        r |= at_best(t, q) | clock(t, q) | value_ratio(t, bars.value(x.symbol, day))
        r |= unit_of_quoted(t, q)
        r |= {"update_id_repeats": sq["id_repeats"], "update_id_down": sq["id_down"]}
        r |= {"trade_id_down": st["id_down"], "outside_day": st["outside_day"] + sq["outside_day"]}
        r |= {"rows_trades": st["rows_zip"], "rows_quotes": sq["rows_zip"], "changes": sq["rows"]}
        r |= {"hole_s": sq["hole_ms"] / 1000, "crossed": sq["crossed"], "locked": sq["locked"]}
        r |= {"late_trades": st["out_of_order"], "late_quotes": sq["out_of_order"]}
        r |= {"late_events": sq["event_out_of_order"], "id_missing": st["id_missing"]}
        r["id_repeats"] = st["id_repeats"]
        r["not_positive"] = st["not_positive"] + sq["not_positive"]
        rows.append(r)
    if not rows:
        say("no coin-day with both files")
        return {}
    show(rows, say)
    out = {"not_loaded": len(open_), "rows": rows, "all": verdict(rows)}
    first = [r for r in rows if r["trial"]]
    if first:
        out["trial"] = verdict(first) | {"complete": len(first) == len(trial)}
        out["trial"]["passed_b"] &= out["trial"]["complete"]
    for name in ("trial", "all"):
        if name in out:
            say(f"{name}: {json.dumps(out[name])}")
    part = root / "check.part"
    part.write_text(json.dumps(out, indent=1), encoding="utf-8")
    part.replace(root / "check.json")
    return out


def show(rows: list[dict], say=print) -> None:
    x = pd.DataFrame(rows)
    x["coin_day"] = x.day + " " + x.symbol
    pd.set_option("display.width", 250)
    tables = {
        "(a) to (c)": [
            "third",
            "trial",
            "bars_equal",
            "bars_only_files",
            "bars_only_store",
            "sellers",
            "buyers",
            "hole_s",
        ],
        "data": ["rows_trades", "rows_quotes", "changes", "value_ratio", "trades_without_quote"],
        "faults": ["id_missing", "id_repeats", "trade_id_down", "update_id_repeats"],
        "faults, more": [
            "update_id_down",
            "late_trades",
            "late_quotes",
            "late_events",
            "outside_day",
            "not_positive",
            "crossed",
            "locked",
        ],
        "one millisecond": ["ms_with_both", "qty_in_such_ms"],
        "unit of the quoted quantity": [
            f"{n}_{c}" for n in ("sellers", "buyers") for c in ("cases", "qty_equal", "qty_ratio")
        ],
    }
    for name, cols in tables.items():
        say(f"\n{name}")
        say(x[["coin_day", *cols]].round(4).to_string(index=False))
    for name in ("sellers", "buyers"):
        for how in ("exact", "beyond"):
            say(f"\n(d) {name}, {how}: quotes shifted in ms (positive = the quotes come LATER)")
            cols = {f"{name}_{how}_{s}": f"{s:+d}" for s in SHIFTS}
            say(x[["coin_day", *cols]].rename(columns=cols).round(4).to_string(index=False))


def status(root: Path, draw: pd.DataFrame, say=print) -> None:
    root = Path(root)
    ledger = ca.Ledger(root)
    for step in ("trial", "all"):
        days = step_days(draw, step)
        states: dict[str, int] = {}
        recs = []
        for x in days.itertuples():
            for kind in KINDS:
                key = key_of(x.symbol, kind, str(x.day))
                rec = ledger.seen.get(key, {})
                state = "done" if done(root, key, ledger) else rec.get("state", "not started")
                states[state] = states.get(state, 0) + 1
                if state == "done":
                    recs.append(rec)
        gb = sum(r["bytes"] for r in recs) / 1e9
        secs = sum(r["fetch_s"] + r["reduce_s"] for r in recs)
        say(f"{step}: {len(days)} coin-days; files {states}; {gb:.3f} GB zip done in {secs:.0f} s")
    for name in ("raw", "reduced"):
        size = sum(p.stat().st_size for p in (root / name).rglob("*") if p.is_file())
        say(f"{name}/: {size / 1e9:.3f} GB")
    if (root / "refused.txt").exists():
        say("REFUSED: " + (root / "refused.txt").read_text().strip())


def default_store() -> Path:
    env = os.environ.get("QUANTDESK_STORE")
    if not env:
        raise SystemExit("set QUANTDESK_STORE to the store of the main checkout")
    return Path(env)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=["trial", "all", "check", "status"])
    ap.add_argument("--after-fit", action="store_true", help="on the head's word after 1 January")
    ap.add_argument("--limit", type=int, help="only the first N coin-days of the step")
    a = ap.parse_args(argv)
    store, draw = default_store(), pd.read_csv(DRAW)
    root = store / "ext" / "cr_binance_trades"
    try:
        if a.step == "check":
            check(root, store, draw)
        elif a.step == "status":
            status(root, draw)
        else:
            load(root, draw, a.step, after_fit=a.after_fit, limit=a.limit)
    except Stop as e:
        print(f"STOP: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
