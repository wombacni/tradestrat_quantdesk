"""Which data was a result computed on? A short code per dataset state, e.g. ``daily@3f2a91bc``.

The code is the start of a SHA-256 over the content of every file the dataset is read from,
including the corrections applied while reading. Same code = same bytes; any change of a file,
a correction or a membership list gives another code. Nothing is stored twice: a code proves which
state was used, it does not bring an old state back.

- ``config/datasets.yaml`` says which files belong to a dataset.
- ``docs/research/next-level/data/data_versions.csv`` lists every recorded state (checksums, no
  prices, so it is public). Append-only; ``record`` adds a line.
- A run writes the code into the free text of the trial register's ``dataset`` column:
  ``ext/alpaca_daily [alpaca_daily@3f2a91bc]``. The register's columns stay as they are.
  ``tests/test_data_version.py`` fails when a code in the register was never recorded.

CLI: ``python scripts/data_version.py show | record | check``.
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path

import pandas as pd
import yaml

from . import store

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "datasets.yaml"
VERSIONS = ROOT / "docs/research/next-level/data/data_versions.csv"
COLS = ["code", "dataset", "files", "bytes", "sha256", "recorded", "note"]
CODE = re.compile(r"\b([a-z][a-z0-9_]*)@([0-9a-f]{8})\b")


class DataChanged(RuntimeError):
    """The store no longer holds the state a code stands for."""


@dataclass(frozen=True)
class Version:
    dataset: str
    files: int
    bytes: int
    sha256: str

    @property
    def code(self) -> str:
        return f"{self.dataset}@{self.sha256[:8]}"


def datasets() -> dict[str, dict]:
    return yaml.safe_load(CONFIG.read_text())["datasets"]


def files_of(dataset: str, store_root=None) -> list[tuple[str, Path]]:
    """``(name, path)`` of every file of a dataset, sorted by name."""
    cfg = datasets()
    if dataset not in cfg:
        raise KeyError(f"{dataset} is not in {CONFIG.name}; known: {', '.join(cfg)}")
    c, base = cfg[dataset], store.root(store_root)
    out = {}
    for pattern in c["files"]:
        for p in base.glob(pattern):
            name = p.relative_to(base).as_posix()
            if p.is_file() and not p.name.startswith(".") \
                    and not any(fnmatch(name, x) for x in c.get("except", [])):
                out[name] = p
    if not out:
        raise FileNotFoundError(f"no file of dataset {dataset} under {base}")
    out |= {f"config/{n}": ROOT / "config" / n for n in c.get("config", [])}
    return sorted(out.items())


def _sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _hashes(files: list[tuple[str, Path]], store_root=None) -> list[str]:
    """Checksums; a file whose size and time of change are known is not read again."""
    cache = store.meta_dir(store_root) / "file_hashes.parquet"
    known = {}
    if cache.exists():
        x = pd.read_parquet(cache)
        known = dict(zip(x["path"], zip(x["size"], x["mtime_ns"], x["sha256"], strict=True),
                         strict=True))
    stats = {p: p.stat() for _, p in files}
    keys = {p: str(p.resolve()) for _, p in files}

    def fresh(p):
        k = known.get(keys[p])
        return k is not None and k[:2] == (stats[p].st_size, stats[p].st_mtime_ns)

    todo = [p for _, p in files if not fresh(p)]
    with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as ex:
        new = dict(zip(todo, ex.map(_sha, todo), strict=True))
    if new:
        known |= {keys[p]: (stats[p].st_size, stats[p].st_mtime_ns, h) for p, h in new.items()}
        store.atomic_write_parquet_plain(pd.DataFrame(
            [(k, *v) for k, v in known.items()], columns=["path", "size", "mtime_ns", "sha256"]),
            cache)
    return [known[keys[p]][2] for _, p in files]


def current(dataset: str, store_root=None) -> Version:
    """The state the store holds now."""
    files = files_of(dataset, store_root)
    h = hashlib.sha256()
    for (name, _), digest in zip(files, _hashes(files, store_root), strict=True):
        h.update(f"{name}\0{digest}\n".encode())
    return Version(dataset, len(files), sum(p.stat().st_size for _, p in files), h.hexdigest())


def recorded(path: Path | None = None) -> list[dict]:
    path = path or VERSIONS
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def record(dataset: str, note: str = "", store_root=None, path: Path | None = None) -> Version:
    """The current state, listed in ``data_versions.csv`` (once per state)."""
    path = path or VERSIONS
    v = current(dataset, store_root)
    rows = recorded(path)
    if v.code in {r["code"] for r in rows}:
        return v
    head = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if head:
            w.writerow(COLS)
        w.writerow([v.code, v.dataset, v.files, v.bytes, v.sha256,
                    datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), note])
    return v


def require(code: str, store_root=None) -> Version:
    """Pass if the store still holds the state of ``code``, else ``DataChanged``. For the start of
    a locked run or a repeat of an old one."""
    m = CODE.fullmatch(code)
    if not m:
        raise ValueError(f"{code!r} is not a data version code")
    v = current(m[1], store_root)
    if v.code != code:
        raise DataChanged(f"the run was made on {code}, the store now holds {v.code}")
    return v


def codes_in(texts: Iterable[str]) -> set[str]:
    """Every version code of a known dataset named in the texts."""
    known = datasets()
    return {m[0] for t in texts for m in CODE.finditer(t) if m[1] in known}
