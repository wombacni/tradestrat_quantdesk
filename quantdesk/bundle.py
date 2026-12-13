"""Pack the store into a few files for a GitHub release, and rebuild a store from them.

Bundle layout (``data/bundle/`` by default)::

    daily.parquet               long table: date, ticker, open..close_raw (float32), zstd,
                                sorted by ticker, date
    intraday_<SYMBOL>.parquet   one per intraday symbol: dt, open..volume (float32)
    meta.tar.gz                 the store's meta/ folder
    bundle.json                 file list with sizes and sha256, created_at, store summary

Any file above ``part_size`` bytes is split into ``<name>.part001``, ``.part002``, ... (GitHub
release assets must stay below 2 GiB). ``unpack`` joins the parts, checks sizes/hashes and
writes the store files; values round-trip exactly because the store itself is float32.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from . import store

log = logging.getLogger(__name__)

GB = 1024 ** 3
DEFAULT_PART = int(1.9 * GB)
FLUSH_ROWS = 2_000_000


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def split_file(path: Path, part_size: int) -> list[Path]:
    """Split ``path`` into numbered parts if it is larger than ``part_size``; return files."""
    if path.stat().st_size <= part_size:
        return [path]
    parts = []
    with path.open("rb") as f:
        i = 1
        while True:
            chunk = f.read(part_size)
            if not chunk:
                break
            p = path.with_name(f"{path.name}.part{i:03d}")
            p.write_bytes(chunk)
            parts.append(p)
            i += 1
    path.unlink()
    return parts


def join_parts(bundle: Path, name: str, tmpdir: Path) -> Path | None:
    """Return the path of ``name`` in ``bundle``, joining ``.partNNN`` files if needed."""
    whole = bundle / name
    if whole.exists():
        return whole
    parts = sorted(bundle.glob(f"{name}.part[0-9][0-9][0-9]"))
    if not parts:
        return None
    out = tmpdir / name
    with out.open("wb") as w:
        for p in parts:
            with p.open("rb") as r:
                shutil.copyfileobj(r, w, 1 << 22)
    return out


# --------------------------------------------------------------------------------- pack
def _daily_schema() -> pa.Schema:
    return pa.schema([("date", pa.timestamp("ns")), ("ticker", pa.string())]
                     + [(c, pa.float32()) for c in store.DAILY_COLS])


def _intraday_schema() -> pa.Schema:
    return pa.schema([("dt", pa.timestamp("ns"))] + [(c, pa.float32())
                                                    for c in store.INTRADAY_COLS])


def pack(store_root=None, out_dir: str | Path = "data/bundle",
         part_size: int = DEFAULT_PART) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.iterdir():          # a bundle dir only ever holds one bundle
        if old.is_file() and (old.name.startswith(("daily.parquet", "intraday_", "meta.tar"))
                              or old.name == "bundle.json"):
            old.unlink()
    files: list[Path] = []

    # daily: stream ticker by ticker (sorted), flushing big row groups
    tickers = store.list_daily(store_root)
    if tickers:
        path = out / "daily.parquet"
        with pq.ParquetWriter(path, _daily_schema(), compression="zstd") as w:
            buf, n = [], 0
            for t in tickers:
                df = pd.read_parquet(store.daily_path(t, store_root))
                part = df.reset_index()
                part = part.rename(columns={part.columns[0]: "date"})
                part.insert(1, "ticker", t)
                buf.append(part)
                n += len(part)
                if n >= FLUSH_ROWS:
                    w.write_table(_daily_table(buf))
                    buf, n = [], 0
            if buf:
                w.write_table(_daily_table(buf))
        files += split_file(path, part_size)
        log.info("packed daily: %d tickers", len(tickers))

    for sym in store.list_intraday(store_root):
        path = out / f"intraday_{store.ticker_to_file(sym)}.parquet"
        with pq.ParquetWriter(path, _intraday_schema(), compression="zstd") as w:
            for y in store.intraday_years(sym, store_root):
                df = pd.read_parquet(store.intraday_dir(sym, store_root) / f"{y}.parquet")
                part = df.reset_index()
                part = part.rename(columns={part.columns[0]: "dt"})
                part["dt"] = part["dt"].astype("datetime64[ns]")
                w.write_table(pa.Table.from_pandas(part[["dt", *store.INTRADAY_COLS]],
                                                   schema=_intraday_schema(),
                                                   preserve_index=False))
        files += split_file(path, part_size)
        log.info("packed intraday %s", sym)

    meta = store.meta_dir(store_root)
    if meta.exists():
        path = out / "meta.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            for f in sorted(meta.iterdir()):
                if f.is_file() and not f.name.startswith("."):
                    tar.add(f, arcname=f"meta/{f.name}")
        files += split_file(path, part_size)

    info = {"created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "format": 1, "store": store.manifest_summary(store_root),
            "files": [{"name": f.name, "bytes": f.stat().st_size, "sha256": _sha256(f)}
                      for f in files]}
    (out / "bundle.json").write_text(json.dumps(info, indent=1, default=str))
    return [*files, out / "bundle.json"]


def _daily_table(frames: list[pd.DataFrame]) -> pa.Table:
    df = pd.concat(frames, ignore_index=True)
    df["date"] = df["date"].astype("datetime64[ns]")
    for c in store.DAILY_COLS:
        df[c] = df[c].astype("float32")
    return pa.Table.from_pandas(df[["date", "ticker", *store.DAILY_COLS]], schema=_daily_schema(),
                                preserve_index=False)


def release_command(out_dir: str | Path, repo: str, tag: str) -> str:
    title = f"QuantDesk data {tag}"
    notes = ("Market data bundle for quantdesk (see docs/DATA.md). Rebuild with: "
             "python scripts/fetch_data.py unpack")
    return (f'gh release create {tag} {Path(out_dir).as_posix()}/* --repo {repo} '
            f'--title "{title}" --notes "{notes}"')


# ------------------------------------------------------------------------------- unpack
def _verify(bundle: Path) -> None:
    info_path = bundle / "bundle.json"
    if not info_path.exists():
        log.warning("no bundle.json in %s; skipping checksum verification", bundle)
        return
    info = json.loads(info_path.read_text())
    for f in info.get("files", []):
        p = bundle / f["name"]
        if not p.exists():
            raise FileNotFoundError(f"bundle file missing: {p}")
        if p.stat().st_size != f["bytes"] or _sha256(p) != f["sha256"]:
            raise ValueError(f"checksum mismatch for {p} (incomplete download?)")


def _safe_extract_meta(tar_path: Path, store_root) -> None:
    target = store.meta_dir(store_root)
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tar:
        for m in tar.getmembers():
            name = Path(m.name)
            if not m.isfile() or name.parent != Path("meta") or name.name.startswith("."):
                log.warning("skipping unexpected archive member %s", m.name)
                continue
            data = tar.extractfile(m).read()
            tmp = target / f".{name.name}.{os.getpid()}.tmp"
            tmp.write_bytes(data)
            os.replace(tmp, target / name.name)


def unpack(bundle_dir: str | Path = "data/bundle", store_root=None, verify: bool = True) -> dict:
    bundle = Path(bundle_dir)
    if verify:
        _verify(bundle)
    counts = {"daily": 0, "intraday": []}
    with tempfile.TemporaryDirectory(dir=bundle) as td:
        tmp = Path(td)
        meta = join_parts(bundle, "meta.tar.gz", tmp)
        if meta is not None:
            _safe_extract_meta(meta, store_root)

        daily = join_parts(bundle, "daily.parquet", tmp)
        if daily is not None:
            counts["daily"] = _unpack_daily(daily, store_root)

        names = {p.name.split(".parquet")[0] for p in bundle.glob("intraday_*.parquet*")}
        for stem in sorted(names):
            path = join_parts(bundle, f"{stem}.parquet", tmp)
            sym = store.file_to_ticker(stem[len("intraday_"):])
            _unpack_intraday(path, sym, store_root)
            counts["intraday"].append(sym)
    return counts


def _write_daily_exact(ticker: str, df: pd.DataFrame, store_root) -> None:
    df = df.set_index("date")[store.DAILY_COLS]
    df.index = pd.DatetimeIndex(df.index, name="date")
    path = store.daily_path(ticker, store_root)
    if path.exists():
        store.write_daily(ticker, df.astype("float64"), store_root)
    else:
        store._atomic_write_parquet(df.astype(store.DTYPE), path)


def _unpack_daily(path: Path, store_root) -> int:
    pf = pq.ParquetFile(path)
    cur, buf, n = None, [], 0
    for batch in pf.iter_batches(batch_size=500_000):
        df = batch.to_pandas()
        for t, g in df.groupby("ticker", sort=False):
            if cur is not None and t != cur:
                _write_daily_exact(cur, pd.concat(buf), store_root)
                n += 1
                buf = []
            cur = t
            buf.append(g.drop(columns="ticker"))
    if cur is not None:
        _write_daily_exact(cur, pd.concat(buf), store_root)
        n += 1
    return n


def _unpack_intraday(path: Path, symbol: str, store_root) -> None:
    df = pd.read_parquet(path).set_index("dt")
    df.index = pd.DatetimeIndex(df.index, name="dt")
    d = store.intraday_dir(symbol, store_root)
    for y, part in df.groupby(df.index.year):
        f = d / f"{y}.parquet"
        if f.exists():
            store.write_intraday(symbol, part.astype("float64"),
                                 store.intraday_market(symbol, store_root), store_root)
        else:
            store._atomic_write_parquet(part[store.INTRADAY_COLS].astype(store.DTYPE), f)
