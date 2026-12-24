"""Private overlay: daily files of records whose public snapshot holds only finished statistics.

The public repository never holds these files. They live in a second, private repository, laid out
as ``records/<run>/<strategy_id>/`` beside ``history/snapshots/<run>/<strategy_id>/``
(docs/HOSTING.md, "Private data"). Two environment variables, both optional:

- ``QUANTDESK_PRIVATE``: root of a checkout, READ by the site build. Unset or missing: the build is
  exactly the public one. The workflow sets it only while the site is private.
- ``QUANTDESK_PRIVATE_REPO``: root of the local clone, WRITTEN when a withheld record is made.

Files of a record: ``returns.csv`` (docs/RESULTS.md, cost columns included), and where they exist
``trades.csv`` (with prices), ``bench.csv`` (daily returns of the record's own benchmark) and
``meta.json`` (keys that replace those of the public meta.json). Never log a value from these
files: the build log is public. Ids and counts only.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import pandas as pd

from . import report

log = logging.getLogger("quantdesk.private_overlay")

READ_ENV, WRITE_ENV = "QUANTDESK_PRIVATE", "QUANTDESK_PRIVATE_REPO"
ROOT = Path(__file__).resolve().parents[1]


class OverlayError(ValueError):
    """The overlay cannot be written there."""


def root() -> Path | None:
    """Root of the overlay the build reads, or None."""
    value = os.environ.get(READ_ENV, "").strip()
    path = Path(value) if value else None
    return path if path is not None and (path / "records").is_dir() else None


def folder_of(base: Path, record: Path | str) -> Path:
    """``<base>/records/<run>/<id>`` for a record folder ``.../<run>/<id>``."""
    record = Path(record)
    return base / "records" / record.parent.name / record.name


def read_record(folder: Path | str) -> dict:
    """``report.read_record``, completed from the overlay when the snapshot has no daily file.

    A completed record has ``private: True`` and keeps the public ``tearsheet``. An overlay file
    that cannot be read leaves the record as it is in public.
    """
    rec = report.read_record(folder)
    base = root()
    if base is None or (Path(folder) / "returns.csv").exists() or "tearsheet" not in rec:
        return rec
    extra_folder = folder_of(base, folder)
    if not (extra_folder / "returns.csv").is_file():
        return rec
    extra = report.read_record(extra_folder)
    try:
        returns = report.validate_returns(extra["returns"])
        bench = _read_series(extra_folder / "bench.csv")
    except Exception as exc:  # the message could hold a value: only its type is logged
        log.warning("private overlay of %s is not usable (%s)", Path(folder).name,
                    type(exc).__name__)
        return rec
    out = {**rec, "returns": returns, "private": True}
    if "trades" in extra:
        out["trades"] = extra["trades"]
    if isinstance(extra.get("meta"), dict):
        out["meta"] = {**(rec.get("meta") or {}), **extra["meta"]}
    if bench is not None:
        out["bench"] = bench
    return out


def _read_series(path: Path) -> pd.Series | None:
    if not path.is_file():
        return None
    return pd.read_csv(path, index_col="date", parse_dates=["date"])["ret"].sort_index()


# ------------------------------------------------------------------------------------- writing
def write_root() -> Path | None:
    """The local clone new overlay files go to, or None when ``QUANTDESK_PRIVATE_REPO`` is unset.
    Raises where the files could end up in the public repository."""
    value = os.environ.get(WRITE_ENV, "").strip()
    if not value:
        return None
    path = Path(value).resolve()
    if not (path / ".git").exists():
        raise OverlayError(f"{WRITE_ENV} must be the root of the clone of the private repository")
    if path == ROOT or (path / "quantdesk").exists():
        raise OverlayError(f"{WRITE_ENV} points to the public repository")
    return path


def is_snapshot(folder: Path | str) -> bool:
    """True for ``.../history/snapshots/<run>/<id>``: only real records get overlay files."""
    parts = Path(folder).resolve().parts
    return len(parts) > 4 and parts[-4:-2] == ("history", "snapshots")


def save(base: Path, record: Path | str, returns: pd.DataFrame, *,
         trades: pd.DataFrame | None = None, bench: pd.Series | None = None,
         meta: dict | None = None) -> Path:
    """Write the overlay files of one record and return their folder."""
    table = report.validate_returns(returns)
    if trades is not None:
        missing = {"entry_date", "exit_date", "ret"} - set(trades.columns)
        if missing:
            raise OverlayError(f"trade log without {sorted(missing)}")
    out = folder_of(Path(base), record)
    out.mkdir(parents=True, exist_ok=True)
    _to_csv(table, out / "returns.csv")
    if bench is not None:
        _to_csv(bench.dropna().rename("ret").to_frame(), out / "bench.csv")
    if trades is not None:
        trades.to_csv(out / "trades.csv", index=False, float_format="%.6g")
    if meta:
        (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    return out


def _to_csv(frame: pd.DataFrame, path: Path) -> None:
    # full precision: a day on which book and benchmark are equal must stay a tie
    frame.set_axis(frame.index.strftime("%Y-%m-%d")).to_csv(path, index_label="date")
