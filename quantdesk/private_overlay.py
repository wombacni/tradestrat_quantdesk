"""Private overlay: daily files of records whose public snapshot holds only finished statistics,
and the switch for everything else that only a private build shows.

The public repository never holds these files. They live in a second, private repository, laid out
as ``records/<run>/<strategy_id>/`` beside ``history/snapshots/<run>/<strategy_id>/``
(docs/HOSTING.md, "Private data"). Two environment variables, both optional:

- ``QUANTDESK_PRIVATE``: root of a checkout, READ by the site build. Unset or missing: the build is
  exactly the public one. The workflow sets it only while the site is private.
- ``QUANTDESK_PRIVATE_REPO``: root of the local clone, WRITTEN when a withheld record is made.

Files of a record: ``returns.csv`` (docs/RESULTS.md, cost columns included), and where they exist
``trades.csv`` (with prices), ``bench.csv`` (daily returns of the record's own benchmark) and
``meta.json`` (keys that replace those of the public meta.json). A record whose daily file IS public
can have them too: the cost columns and the trade prices its public files leave out. Never log a
value from these files: the build log is public. Ids and counts only.

:func:`is_private` is the one condition for showing more than the public site does (daily points,
all trades, prices; ``quantdesk.full_data``). It is true only with a readable overlay.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
from pathlib import Path

import numpy as np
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


def is_private() -> bool:
    """True when this build is for the private site, so nothing has to be left out."""
    return root() is not None


def displayable(flag) -> bool:
    """Whether a source marked ``display: <flag>`` may be the value shown: always in private."""
    return bool(flag) or is_private()


MARKER = "private_build.json"
PRIVATE_FOLDERS = ("lab/trades", "strategies/full", "radar/prices")


def begin_site(out: Path | str) -> bool:
    """Prepare the output folder: remove what an earlier private build left there, and on a private
    build write the marker that the later steps (paper book) and the page read."""
    out = Path(out)
    for name in PRIVATE_FOLDERS:
        shutil.rmtree(out / name, ignore_errors=True)
    (out / MARKER).unlink(missing_ok=True)
    if not is_private():
        return False
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text('{"private":true}')
    return True


def site_is_private(out: Path | str) -> bool:
    """Whether ``out`` was begun by a private build (for steps that do not see the overlay)."""
    return (Path(out) / MARKER).is_file()


def folder_of(base: Path, record: Path | str) -> Path:
    """``<base>/records/<run>/<id>`` for a record folder ``.../<run>/<id>``."""
    record = Path(record)
    return base / "records" / record.parent.name / record.name


def read_record(folder: Path | str) -> dict:
    """``report.read_record``, completed from the overlay.

    - No public daily file: the overlay's daily file, trades, benchmark and meta keys are used and
      the public ``tearsheet`` is kept.
    - A public daily file: it stays as it is. Cost columns it lacks are added when the overlay's
      net returns are the same, and the overlay's trade log (with prices) replaces the public one.

    A completed record has ``private: True``. An overlay file that cannot be read, or that does not
    belong to the public record, leaves the record as it is in public.
    """
    rec = report.read_record(folder)
    base = root()
    if base is None or ("returns" not in rec and "tearsheet" not in rec):
        return rec
    extra_folder = folder_of(base, folder)
    if not (extra_folder / "returns.csv").is_file():
        return rec
    extra = report.read_record(extra_folder)
    try:
        returns = report.validate_returns(extra["returns"])
        bench = _read_series(extra_folder / "bench.csv")
        if "returns" in rec:
            returns = _add_cost_columns(rec["returns"], returns)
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


def _add_cost_columns(public: pd.DataFrame, extra: pd.DataFrame) -> pd.DataFrame:
    """The public table plus the overlay's columns it lacks. Raises when the net returns differ by
    more than the public file's rounding (8 significant digits)."""
    if not public.index.equals(extra.index) or not np.allclose(
            public["ret"], extra["ret"], rtol=1e-6, atol=1e-9):
        raise OverlayError("another path than the public one")
    return public.assign(**{c: extra[c] for c in extra.columns if c not in public.columns})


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
