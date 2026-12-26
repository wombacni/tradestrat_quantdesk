"""Constants of the shared base (``config/research/crypto_base.yaml``) and the locked period."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "crypto_base.yaml").read_text())
DEV_END = pd.Timestamp(CONFIG["dev_end"])
LOCKED_FROM = pd.Timestamp(CONFIG["locked_from"])
DAY = pd.Timedelta(days=1)


class LockedDates(RuntimeError):
    """The read would touch the locked period."""


def refuse_locked(end) -> pd.Timestamp:
    """``end`` as a timestamp; refuses None and every day after the development period."""
    end = pd.NaT if end is None else pd.Timestamp(end)
    if pd.isna(end):
        raise LockedDates("an end is required: without one the locked years would be read")
    if end > DEV_END:
        raise LockedDates(f"{end.date()} lies after the development period")
    return end


def code_hash(paths: list[Path], *configs: dict) -> str:
    """Hash of code files and settings. Data versions are left out: they are written in later and
    made-up data does not use them."""
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode() + p.read_bytes())
    for c in configs:
        kept = {k: v for k, v in c.items() if k != "data_version"}
        h.update(json.dumps(kept, sort_keys=True, default=str).encode())
    return h.hexdigest()


def own_files() -> list[Path]:
    here = Path(__file__).resolve().parent
    return [p for p in here.glob("*.py") if not p.name.startswith("test_")]
