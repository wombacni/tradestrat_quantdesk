"""Shared helpers for the external research datasets (``data/store/ext/<dataset>/``).

Every download goes through :func:`fetch`, which records URL, time, size and SHA-256 in
``<dataset>/provenance.jsonl``. :func:`check_series` runs the mechanical part of the section 7
checks of the research protocol. Nothing here computes strategy performance.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import requests

GENERIC_UA = "research-data-client/1.0"
# Hosts we do not request: they refuse automated access or their terms are with the owner
# (rulings of 22 Dec 2026). Files already on disk stay readable; ``fetch`` raises for new requests.
ON_HOLD = ("cboe.com", "stockanalysis.com", "sec.gov", "bls.gov")
DEFAULT_EXT = "data/store/ext"


def ext_root() -> Path:
    """Root of the external datasets (env ``QUANTDESK_EXT`` overrides the main checkout)."""
    if os.environ.get("QUANTDESK_EXT"):
        return Path(os.environ["QUANTDESK_EXT"])
    here = Path(__file__).resolve()
    for p in here.parents:  # a worktree lives inside the main checkout, which holds data/store
        if (p / "data" / "store" / "daily").is_dir():
            return p / "data" / "store" / "ext"
    return Path(DEFAULT_EXT)


def dataset_dir(dataset: str) -> Path:
    return ext_root() / dataset


def check_host(url: str) -> None:
    """Raise ``PermissionError`` for a host on hold (see ``ON_HOLD``)."""
    host = (urlsplit(url).hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in ON_HOLD):
        raise PermissionError(f"no automated requests to {host} (on hold, see INDEX.md)")


def fetch(url: str, dataset: str, name: str, *, subdir: str = "raw", ua: str | None = GENERIC_UA,
          pause: float = 1.0, timeout: int = 120, retries: int = 3, overwrite: bool = False
          ) -> Path:
    """Download ``url`` to ``<ext>/<dataset>/<subdir>/<name>``, log its provenance.

    An existing file is kept unless ``overwrite``. ``ua=None`` sends requests' own default agent
    (FRED needs it). 4xx answers other than 429 raise at once: a refusal is reported, not evaded.
    """
    out = dataset_dir(dataset) / subdir / name
    if out.exists() and out.stat().st_size and not overwrite:
        return out
    check_host(url)
    out.parent.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": ua} if ua else {}
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            if attempt == retries - 1:
                r.raise_for_status()
            time.sleep(15 * (attempt + 1))
            continue
        r.raise_for_status()
        tmp = out.with_name(out.name + ".part")
        tmp.write_bytes(r.content)
        os.replace(tmp, out)
        rec = {"url": url, "file": f"{subdir}/{name}", "bytes": len(r.content),
               "sha256": hashlib.sha256(r.content).hexdigest(),
               "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "last_modified": r.headers.get("Last-Modified")}
        with open(dataset_dir(dataset) / "provenance.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        time.sleep(pause)
        return out
    raise RuntimeError(f"no answer from {url}")


def save_clean(df: pd.DataFrame, dataset: str, name: str) -> Path:
    """Write a cleaned table atomically to ``<ext>/<dataset>/clean/<name>.parquet``."""
    out = dataset_dir(dataset) / "clean" / f"{name}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    df.to_parquet(tmp, compression="zstd")
    os.replace(tmp, out)
    return out


def read_clean(dataset: str, name: str) -> pd.DataFrame:
    p = dataset_dir(dataset) / "clean" / f"{name}.parquet"
    if not p.exists():
        raise FileNotFoundError(f"{p} is missing: run the build script of {dataset} first")
    return pd.read_parquet(p)


def check_series(s: pd.Series, *, kind: str, calendar: pd.DatetimeIndex | None = None,
                 jump: float = 0.25, stale: int = 5) -> dict:
    """Mechanical checks of one series. ``kind`` is ``price`` or ``return`` (decimal returns)."""
    if kind not in ("price", "return"):
        raise ValueError("kind must be 'price' or 'return'")
    idx = pd.DatetimeIndex(s.index)
    v = s.dropna()
    r = v.pct_change(fill_method=None).dropna() if kind == "price" else v
    same = (v.diff() == 0) if kind == "price" else (v == 0)
    runs = same.groupby((~same).cumsum()).sum()
    longest = int(runs.max()) if len(runs) else 0
    out = {
        "rows": int(len(v)),
        "first": None if v.empty else str(pd.Timestamp(v.index[0]).date()),
        "last": None if v.empty else str(pd.Timestamp(v.index[-1]).date()),
        "duplicates": int(idx.duplicated().sum()),
        "unsorted": bool(not idx.is_monotonic_increasing),
        "nan": int(s.isna().sum()),
        "inf": int(np.isinf(s.astype(float)).sum()),
        "nonpositive": int((v <= 0).sum()) if kind == "price" else 0,
        "jumps": int((r.abs() > jump).sum()),
        "longest_stale_run": longest,
        "stale": bool(longest >= stale),
    }
    if calendar is not None and len(v):
        cal = calendar[(calendar >= v.index[0]) & (calendar <= v.index[-1])]
        out["missing_vs_calendar"] = int(len(cal.difference(pd.DatetimeIndex(v.index))))
        out["not_in_calendar"] = int(len(pd.DatetimeIndex(v.index).difference(cal)))
    return out
