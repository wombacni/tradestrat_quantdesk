"""The trial registry (protocol section 5): append-only, one row per configuration looked at.

``docs/research/next-level/registry.csv`` under the project root (the worktree this file lives
in, or ``$QUANTDESK_NL_ROOT``). Rows are never edited or removed: a wrong row is named by a later
row with purpose ``invalid``. Writers hold an exclusive ``fcntl`` lock and fsync; every row is one
line of the file.
"""

from __future__ import annotations

import csv
import fcntl
import io
import json
import math
import os
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

HEADER = ["timestamp", "team", "candidate", "hypothesis_id", "params", "dataset", "period",
          "purpose", "result_sharpe", "note"]
PURPOSES = ("dev", "locked", "replication", "robustness")
INVALID = "invalid"  # purpose of a row that marks earlier rows as wrong
_CONFIGURATION = ["candidate", "hypothesis_id", "params", "dataset", "period"]


class RegistryError(ValueError):
    """The row or the file breaks the registry's rules."""


# ------------------------------------------------------------------ where things are
def root() -> Path:
    """Project root: ``$QUANTDESK_NL_ROOT`` if set, else the checkout that holds this file."""
    env = os.environ.get("QUANTDESK_NL_ROOT")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[3]


def research_dir() -> Path:
    return root() / "docs" / "research" / "next-level"


def registry_path() -> Path:
    return research_dir() / "registry.csv"


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------- locked append-only CSV (shared helper)
def _one_line(value) -> str:
    return "" if value is None else " ".join(str(value).splitlines())


def _parse(data: bytes, header: list[str], path: Path) -> list[dict]:
    lines = list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))
    if not lines:
        return []
    if lines[0] != header:
        raise RegistryError(f"{path}: header is {lines[0]}, expected {header}")
    for n, row in enumerate(lines[1:], start=2):
        if len(row) != len(header):
            raise RegistryError(f"{path}: line {n} has {len(row)} fields, expected {len(header)}")
    return [dict(zip(header, row, strict=True)) for row in lines[1:]]


class LockedCsv:
    """An open, exclusively locked CSV: read the rows and append to them in one critical section."""

    def __init__(self, handle, path: Path, header: list[str]):
        self.handle, self.path, self.header = handle, path, header

    def rows(self) -> list[dict]:
        self.handle.seek(0)
        return _parse(self.handle.read(), self.header, self.path)

    def append(self, rows: Iterable[Mapping]) -> None:
        """Append ``rows`` (dicts by column) in one write, then flush and fsync."""
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        self.handle.seek(0, os.SEEK_END)
        size = self.handle.tell()
        if size == 0:
            writer.writerow(self.header)
        else:
            self.handle.seek(size - 1)
            if self.handle.read(1) != b"\n":  # a torn or hand-edited last line: do not glue to it
                out.write("\n")
        for row in rows:
            if set(row) != set(self.header):
                raise RegistryError(f"row columns {sorted(row)} differ from {self.header}")
            writer.writerow([_one_line(row[c]) for c in self.header])
        self.handle.write(out.getvalue().encode("utf-8"))
        self.handle.flush()
        os.fsync(self.handle.fileno())


@contextmanager
def locked_csv(path: Path, header: list[str]):
    """Open ``path`` for appending under an exclusive lock; the header is checked."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            table = LockedCsv(handle, path, header)
            table.rows()  # verifies the header and every line before anything is added
            yield table
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def read_csv_rows(path: Path, header: list[str]) -> list[dict]:
    """All rows of an append-only CSV under a shared lock ([] if it does not exist)."""
    if not path.exists():
        return []
    with open(path, "rb") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_SH)
        try:
            return _parse(handle.read(), header, path)
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


# -------------------------------------------------------------------------------- writing
def _plain(value):
    """numpy scalars and dates inside params, as JSON types."""
    if hasattr(value, "item"):
        return value.item()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise RegistryError(f"params value {value!r} is not JSON-serialisable")


def params_json(params: Mapping) -> str:
    """Sorted JSON, the same text as ``quantdesk.validation.combo_key`` for plain values."""
    try:
        return json.dumps(dict(params), sort_keys=True, default=_plain, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise RegistryError(f"params {params!r}: {exc}") from exc


def period_text(period) -> str:
    """``(start, end)`` as ``YYYY-MM-DD:YYYY-MM-DD`` (the engines pass that string ready made)."""
    if isinstance(period, str):
        text = period.strip()
    else:
        start, end = period
        text = f"{str(start)[:10]}:{str(end)[:10]}"
    if not text:
        raise RegistryError("period must not be empty")
    return text


def _sharpe_text(sharpe) -> str:
    """Six decimals; empty when there is no number (a failed or undefined run)."""
    if sharpe is None or not math.isfinite(float(sharpe)):
        return ""
    return f"{float(sharpe):.6f}"


def _row(info, dataset: str, period, sharpe, note: str = "") -> dict:
    for name in ("team", "candidate", "hypothesis_id"):
        if not str(getattr(info, name) or "").strip():
            raise RegistryError(f"info.{name} is required")
    if info.purpose not in PURPOSES:
        raise RegistryError(f"info.purpose must be one of {PURPOSES}, got {info.purpose!r}")
    if not dataset or str(dataset).lower().startswith("synthetic"):
        raise RegistryError(f"dataset {dataset!r}: synthetic runs are not registered")
    notes = [n for n in (getattr(info, "note", ""), note) if n]
    return {
        "timestamp": utc_now(), "team": info.team, "candidate": info.candidate,
        "hypothesis_id": info.hypothesis_id, "params": params_json(info.params),
        "dataset": dataset, "period": period_text(period), "purpose": info.purpose,
        "result_sharpe": _sharpe_text(sharpe), "note": "; ".join(notes),
    }


def record_run(info, dataset: str, period, sharpe: float | None, note: str = "") -> dict:
    """Add one row. ``info``: a ``RunInfo`` (team, candidate, hypothesis_id, purpose, params,
    note). ``period``: ``(first, last)`` evaluated day. ``sharpe``: annualised, on excess
    returns; None or NaN for a run that failed. Returns the row written."""
    row = _row(info, dataset, period, sharpe, note)
    with locked_csv(registry_path(), HEADER) as table:
        table.append([row])
    return row


def record_many(rows: Iterable) -> list[dict]:
    """Add many rows (a grid) under one lock. Each item is ``(info, dataset, period, sharpe)``
    or ``(info, dataset, period, sharpe, note)``; all are checked before any is written."""
    built = [_row(*item) for item in rows]
    if built:
        with locked_csv(registry_path(), HEADER) as table:
            table.append(built)
    return built


# -------------------------------------------------------------------------------- reading
def _invalid_rows(rows: list[dict]) -> set[int]:
    """1-based data row numbers named by an ``invalid`` marker row."""
    named: set[int] = set()
    for row in rows:
        if row["purpose"] == INVALID:
            named.update(json.loads(row["params"])["invalidates"])
    return named


def read():
    """The registry as a DataFrame of strings, plus ``result_sharpe`` as float, ``row`` (1-based)
    and ``invalid`` (True where a later marker row names the row)."""
    import pandas as pd

    rows = read_csv_rows(registry_path(), HEADER)
    bad = _invalid_rows(rows)
    frame = pd.DataFrame(rows, columns=HEADER)
    frame["result_sharpe"] = pd.to_numeric(frame["result_sharpe"].replace("", None)).astype(float)
    frame["row"] = range(1, len(rows) + 1)
    frame["invalid"] = frame["row"].isin(bad)
    return frame


def _matches(row: dict, selector: Mapping) -> bool:
    for key, want in selector.items():
        if key == "params":
            want = params_json(want)
        elif key == "period":
            want = period_text(want)
        if row[key] != str(want):
            return False
    return True


def mark_invalid(selector: Mapping, reason: str, team: str = "") -> int:
    """Name all rows matching ``selector`` (column -> value) as invalid, by appending one marker
    row with the ``reason``. Nothing is edited. Returns the number of rows named."""
    if not selector or set(selector) - set(HEADER):
        raise RegistryError(f"selector needs registry columns, got {sorted(selector)}")
    if not reason.strip():
        raise RegistryError("a reason is required")
    with locked_csv(registry_path(), HEADER) as table:
        rows = table.rows()
        done = _invalid_rows(rows)
        hits = [n for n, row in enumerate(rows, start=1)
                if row["purpose"] != INVALID and n not in done and _matches(row, selector)]
        if not hits:
            raise RegistryError(f"no valid row matches {dict(selector)}")
        named = [rows[n - 1] for n in hits]
        one = {c: {r[c] for r in named} for c in ("team", "candidate", "dataset")}
        table.append([{
            "timestamp": utc_now(),
            "team": team or (one["team"].pop() if len(one["team"]) == 1 else "several"),
            "candidate": one["candidate"].pop() if len(one["candidate"]) == 1 else "several",
            "hypothesis_id": "", "period": "", "purpose": INVALID, "result_sharpe": "",
            "params": json.dumps({"invalidates": hits}),
            "dataset": one["dataset"].pop() if len(one["dataset"]) == 1 else "several",
            "note": reason,
        }])
    return len(hits)


def _trials(candidate: str | None):
    frame = read()
    frame = frame[frame["purpose"] != INVALID]
    return frame if candidate is None else frame[frame["candidate"] == candidate]


def count_trials(candidate: str | None = None) -> int:
    """Distinct configurations (candidate, hypothesis_id, params, dataset, period) looked at, all
    purposes, invalid ones included."""
    return int(len(_trials(candidate).drop_duplicates(_CONFIGURATION)))


def own_trials(candidate: str) -> int | None:
    """Distinct (hypothesis, parameters) among the candidate's development and robustness runs:
    the N of its deflated Sharpe. Reading the locked or replication data is no new trial. None if
    there are none."""
    frame = _trials(candidate)
    frame = frame[frame["purpose"].isin(("dev", "robustness"))]
    return int(len(frame.drop_duplicates(["hypothesis_id", "params"]))) or None


def own_trial_sharpes(candidate: str) -> list[float]:
    """Latest valid Sharpe of each configuration counted by :func:`own_trials`."""
    frame = _trials(candidate)
    frame = frame[frame["purpose"].isin(("dev", "robustness")) & ~frame["invalid"]
                  & frame["result_sharpe"].notna()]
    return [float(x) for x in
            frame.drop_duplicates(["hypothesis_id", "params"], keep="last")["result_sharpe"]]


def trial_sharpes(candidate: str | None = None) -> list[float]:
    """One Sharpe per distinct configuration: the latest row that is not marked invalid and has a
    number. Configurations without such a row are counted by :func:`count_trials` but have no
    Sharpe here."""
    frame = _trials(candidate)
    frame = frame[~frame["invalid"] & frame["result_sharpe"].notna()]
    return [float(x) for x in
            frame.drop_duplicates(_CONFIGURATION, keep="last")["result_sharpe"]]
