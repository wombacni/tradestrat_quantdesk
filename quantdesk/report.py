"""Writer and reader for the research results file contract (docs/RESULTS.md).

Research code calls :func:`write_record` once per finished run; the dashboard build reads the
folder back (:func:`read_record`) and turns it into a tearsheet (``quantdesk.tearsheet``).

    from quantdesk.report import write_record
    write_record("history/snapshots/local-2026-12-14/my_strategy", summary, returns, meta,
                 trades=trades_df, sensitivity=sens, folds=folds, costs=costs)

Everything is validated before anything is written, so a bad record never leaves a half-written
folder. Only results are accepted: no price columns, no price-derived series. The functions raise
:class:`RecordError` with a message that names the offending file and column.

Files written (``summary.json``, ``returns.csv`` and ``meta.json`` always; the others only when
passed): ``summary.json``, ``returns.csv``, ``meta.json``, ``trades.csv``, ``sensitivity.json``,
``folds.json``, ``costs.json``. An existing ``summary.json`` whose parsed content equals the new
summary is left byte-for-byte untouched.
"""

from __future__ import annotations

import json
import math
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

VERDICTS = ("pass", "inconclusive", "no_edge", "lags_benchmark", "loses")  # most to least credible
METRICS = ("sharpe", "information_ratio")
STAGES = ("idea", "research", "candidate", "paper", "live", "retired")
RETURN_COLUMNS = (
    "date",
    "ret",
    "oos",
    "holdout",
    "exposure",
    "ret_2x",
    "ret_gross",
    "n_pos",
    "bench_ew",
    "rf",
)
TRADE_COLUMNS = (
    "id",
    "symbol",
    "side",
    "entry_date",
    "exit_date",
    "days",
    "ret",
    "r_multiple",
    "exit_reason",
    "setup",
)
# anything that could rebuild a price series is refused (substring match on lower-case names)
_PRICE_WORDS = (
    "price",
    "close",
    "open",
    "high",
    "low",
    "px",
    "adj",
    "ohlc",
    "volume",
    "quote",
    "bid",
    "ask",
    "nav",
    "level",
    "index_value",
    "equity",
    "cum",
    "wealth",
)
_ID = re.compile(r"^[a-z][a-z0-9_]*$")


class RecordError(ValueError):
    """The record breaks the file contract."""


# ------------------------------------------------------------------ small helpers
def _finite(v) -> bool:
    return (
        isinstance(v, (int, float, np.integer, np.floating))
        and not isinstance(v, bool)
        and math.isfinite(float(v))
    )


def _num_or_none(summary: dict, key: str, required: bool = False):
    v = summary.get(key)
    if v is None:
        if required:
            raise RecordError(f"summary.{key} is required")
        return
    if not _finite(v):
        raise RecordError(f"summary.{key} must be a finite number or null, got {v!r}")


def _iso(d, what: str) -> str:
    try:
        return pd.Timestamp(str(d)[:10]).strftime("%Y-%m-%d")
    except (ValueError, TypeError) as exc:
        raise RecordError(f"{what}: {d!r} is not a date (YYYY-MM-DD)") from exc


def _jsonable(obj, what: str):
    try:
        json.dumps(obj, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise RecordError(f"{what} is not JSON-serialisable without NaN/inf: {exc}") from exc


# ------------------------------------------------------------------------ summary
def validate_summary(summary: dict, folder_name: str | None = None) -> dict:
    """Check ``summary.json`` content; returns it unchanged."""
    if not isinstance(summary, dict):
        raise RecordError("summary must be a dict")
    sid = summary.get("id")
    if not isinstance(sid, str) or not _ID.match(sid):
        raise RecordError(f"summary.id must be lower-case snake_case, got {sid!r}")
    if folder_name is not None and folder_name != sid:
        raise RecordError(f"folder name {folder_name!r} must equal summary.id {sid!r}")
    for k in ("name", "verdict_text"):
        if not isinstance(summary.get(k), str) or not summary[k].strip():
            raise RecordError(f"summary.{k} is required (non-empty string)")
    if summary.get("verdict") not in VERDICTS:
        raise RecordError(
            f"summary.verdict must be one of {VERDICTS}, got {summary.get('verdict')!r}"
        )
    if summary.get("metric") not in METRICS:
        raise RecordError(f"summary.metric must be one of {METRICS}, got {summary.get('metric')!r}")
    _num_or_none(summary, "point", required=True)
    for k in ("lo", "hi", "double_cost", "deflated_sharpe"):
        _num_or_none(summary, k)
    if (
        summary.get("lo") is not None
        and summary.get("hi") is not None
        and summary["lo"] > summary["hi"]
    ):
        raise RecordError("summary.lo must not exceed summary.hi")
    n = summary.get("n_trials")
    if n is not None and (not _finite(n) or n < 0):
        raise RecordError("summary.n_trials must be a non-negative number or null")
    p = summary.get("period")
    if not (isinstance(p, (list, tuple)) and len(p) == 2):
        raise RecordError("summary.period must be [start, end]")
    if _iso(p[0], "summary.period[0]") > _iso(p[1], "summary.period[1]"):
        raise RecordError("summary.period start is after its end")
    _iso(summary.get("run_date"), "summary.run_date")
    if "stage" in summary and summary["stage"] not in STAGES:
        raise RecordError(f"summary.stage must be one of {STAGES}")
    if summary.get("benchmark") is not None and not isinstance(summary["benchmark"], str):
        raise RecordError("summary.benchmark must be a string or null")
    if "caveats" in summary and not (
        isinstance(summary["caveats"], list) and all(isinstance(c, str) for c in summary["caveats"])
    ):
        raise RecordError("summary.caveats must be a list of strings")
    h = summary.get("holdout")
    if h is not None:
        if not (
            isinstance(h, dict) and isinstance(h.get("period"), list) and len(h["period"]) == 2
        ):
            raise RecordError("summary.holdout must be {period: [start, end], point, lo, hi, ...}")
        for k in ("point", "lo", "hi"):
            _num_or_none(h, k)
    _jsonable(summary, "summary")
    return summary


# ------------------------------------------------------------------------ returns
def _looks_like_price(name: str) -> bool:
    n = name.lower()
    return any(w in n for w in _PRICE_WORDS)


def validate_returns(returns: pd.DataFrame | pd.Series) -> pd.DataFrame:
    """Validate and normalise the returns table: DatetimeIndex named ``date``, contract columns
    in contract order. Raises :class:`RecordError` on any violation."""
    if isinstance(returns, pd.Series):
        returns = returns.rename("ret").to_frame()
    if not isinstance(returns, pd.DataFrame):
        raise RecordError("returns must be a DataFrame (or a Series of daily returns)")
    df = returns.copy()
    if "date" in df.columns:
        df = df.set_index("date")
    try:
        idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    except (ValueError, TypeError) as exc:
        raise RecordError(f"returns: dates are not parseable: {exc}") from exc
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    if idx.isna().any():
        raise RecordError("returns: missing dates")
    if idx.normalize().to_numpy().tolist() != idx.to_numpy().tolist():
        raise RecordError("returns: dates must be days, without a time of day")
    if not idx.is_monotonic_increasing:
        raise RecordError("returns: dates must be sorted ascending")
    if idx.has_duplicates:
        raise RecordError("returns: dates must be unique")
    df.index = idx.rename("date")
    for c in df.columns:
        if c not in RETURN_COLUMNS:
            why = " (price-like columns are never accepted)" if _looks_like_price(str(c)) else ""
            raise RecordError(
                f"returns: column {c!r} is not in the contract {RETURN_COLUMNS[1:]}{why}"
            )
    if "ret" not in df.columns:
        raise RecordError("returns: column 'ret' is required")
    if len(df) < 2:
        raise RecordError("returns: need at least 2 rows")
    df = df[[c for c in RETURN_COLUMNS[1:] if c in df.columns]].apply(pd.to_numeric, errors="raise")
    if df["ret"].isna().any():
        raise RecordError("returns: 'ret' must not contain NaN (use 0 for a flat day)")
    if not np.isfinite(df.to_numpy(dtype=float)[~df.isna().to_numpy()]).all():
        raise RecordError("returns: values must be finite")
    for c in ("ret", "ret_2x", "ret_gross", "bench_ew"):
        if c in df.columns:
            x = df[c].dropna()
            if (x.abs() >= 1.0).any():
                raise RecordError(
                    f"returns: {c!r} has |daily return| >= 1 on {x.index[x.abs() >= 1.0][0].date()}"
                    "; returns must be decimals (0.0123 = +1.23%), not percent or a price level"
                )
    if df["ret"].abs().max() > 0.5 and df["ret"].abs().median() > 0.05:
        raise RecordError(
            "returns: 'ret' looks like percent or a level, not a daily decimal return"
        )
    for c in ("oos", "holdout"):
        if c in df.columns:
            if df[c].isna().any() or not df[c].isin([0, 1]).all():
                raise RecordError(f"returns: {c!r} must be 0 or 1 on every row")
            df[c] = df[c].astype(int)
    if (
        "oos" in df.columns
        and "holdout" in df.columns
        and ((df["holdout"] == 1) & (df["oos"] == 0)).any()
    ):
        raise RecordError("returns: holdout days must also be out of sample (oos = 1)")
    for c in ("exposure", "n_pos"):
        if c in df.columns and (df[c].dropna() < 0).any():
            raise RecordError(f"returns: {c!r} must not be negative")
    return df


# ------------------------------------------------------------------------- trades
def validate_trades(trades: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(trades, pd.DataFrame):
        raise RecordError("trades must be a DataFrame")
    df = trades.copy()
    for c in df.columns:
        if c not in TRADE_COLUMNS:
            why = " (no entry or exit prices in the repo)" if _looks_like_price(str(c)) else ""
            raise RecordError(f"trades: column {c!r} is not in the contract {TRADE_COLUMNS}{why}")
    for c in ("entry_date", "exit_date"):
        if c not in df.columns:
            raise RecordError(f"trades: column {c!r} is required")
    if "ret" not in df.columns and "r_multiple" not in df.columns:
        raise RecordError("trades: need 'ret' and/or 'r_multiple'")
    for c in ("entry_date", "exit_date"):
        try:
            df[c] = pd.to_datetime(df[c]).dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError) as exc:
            raise RecordError(f"trades: {c} is not a date: {exc}") from exc
    if (df["exit_date"] < df["entry_date"]).any():
        raise RecordError("trades: exit_date before entry_date")
    for c in ("ret", "r_multiple", "days"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="raise")
            if np.isinf(df[c].to_numpy(dtype=float)).any():
                raise RecordError(f"trades: {c!r} must be finite or empty")
    if "ret" in df.columns and (df["ret"].abs() > 20).any():
        raise RecordError("trades: 'ret' must be a decimal return on the trade's own capital")
    if "id" not in df.columns:
        df.insert(0, "id", range(1, len(df) + 1))
    return df[[c for c in TRADE_COLUMNS if c in df.columns]]


# ----------------------------------------------------------- sensitivity/folds/costs
def validate_sensitivity(s: dict) -> dict:
    if (
        not isinstance(s, dict)
        or not isinstance(s.get("axes"), dict)
        or not isinstance(s.get("rows"), list)
    ):
        raise RecordError("sensitivity must be {metric, axes: {name: [values]}, rows: [...]}")
    if not isinstance(s.get("metric"), str):
        raise RecordError("sensitivity.metric is required")
    if len(s["rows"]) > 2000:
        raise RecordError("sensitivity.rows: at most a few hundred rows (limit 2000)")
    for i, r in enumerate(s["rows"]):
        if not isinstance(r, dict) or not isinstance(r.get("params"), dict):
            raise RecordError(f"sensitivity.rows[{i}] needs a params dict")
        if "is" not in r or (r["is"] is not None and not _finite(r["is"])):
            raise RecordError(f"sensitivity.rows[{i}].is must be a finite number or null")
        if r.get("oos") is not None and not _finite(r["oos"]):
            raise RecordError(f"sensitivity.rows[{i}].oos must be a finite number or null")
    _jsonable(s, "sensitivity")
    return s


def validate_folds(folds: list) -> list:
    if not isinstance(folds, list):
        raise RecordError("folds must be a list")
    for i, f in enumerate(folds):
        for k in ("train", "test"):
            v = f.get(k) if isinstance(f, dict) else None
            if not (isinstance(v, list) and len(v) == 2):
                raise RecordError(f"folds[{i}].{k} must be [start, end]")
            _iso(v[0], f"folds[{i}].{k}[0]")
            _iso(v[1], f"folds[{i}].{k}[1]")
        for k in ("train_metric", "test_metric"):
            if f.get(k) is not None and not _finite(f[k]):
                raise RecordError(f"folds[{i}].{k} must be a finite number or null")
    _jsonable(folds, "folds")
    return folds


def validate_costs(costs: list) -> list:
    if not isinstance(costs, list) or not costs:
        raise RecordError("costs must be a non-empty list")
    for i, c in enumerate(costs):
        if not isinstance(c, dict):
            raise RecordError(f"costs[{i}] must be a dict")
        if not (_finite(c.get("bps_per_side")) or _finite(c.get("cost_mult"))):
            raise RecordError(
                f"costs[{i}] needs 'bps_per_side' (or 'cost_mult' where costs are "
                "not in basis points)"
            )
        for k in ("sharpe", "cagr"):
            if c.get(k) is not None and not _finite(c[k]):
                raise RecordError(f"costs[{i}].{k} must be a finite number or null")
    _jsonable(costs, "costs")
    return costs


# ------------------------------------------------------------------------ writing
def _dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, allow_nan=False) + "\n")


def write_record(
    folder,
    summary: dict,
    returns,
    meta: dict,
    trades: pd.DataFrame | None = None,
    sensitivity: dict | None = None,
    folds: list | None = None,
    costs: list | None = None,
    trials: dict | None = None,
    publish_daily: bool = True,
    bench: pd.Series | None = None,
    bench_id: str | None = None,
    withheld_note: str | None = None,
    private: dict | None = None,
) -> Path:
    """Validate and write one result record into ``folder`` (``.../<run>/<strategy_id>``).

    ``returns``: DataFrame (``date`` index or column) with at least ``ret``; see docs/RESULTS.md.
    ``meta``: dict with source, dates, universe, costs, run date, command, known biases.
    Raises :class:`RecordError` before writing anything when something breaks the contract.
    ``trials``: every configuration looked at with its headline metric (``trials.json``).
    ``publish_daily=False``: the daily returns would reveal a single instrument's prices, so no
    ``returns.csv`` is written; the finished statistics go into ``tearsheet.json`` instead, without
    curves or monthly figures (``bench``: daily benchmark returns they are measured against).
    With ``QUANTDESK_PRIVATE_REPO`` set, a record under ``history/snapshots`` without a public daily
    file also gets its files in the private clone (``quantdesk.private_overlay``). ``private``: what
    only that clone may hold: ``returns`` (the table with the cost columns the public record
    leaves out), ``trades`` (with prices), ``meta`` (keys replacing those of meta.json).
    Returns the folder path.
    """
    folder = Path(folder)
    validate_summary(summary, folder.name)
    ret = validate_returns(returns)
    if not isinstance(meta, dict) or not meta:
        raise RecordError(
            "meta must be a non-empty dict (source, dates, universe, costs, "
            "run date, command, known biases)"
        )
    _jsonable(meta, "meta")
    tr = validate_trades(trades) if trades is not None else None
    sens = validate_sensitivity(sensitivity) if sensitivity is not None else None
    fl = validate_folds(folds) if folds is not None else None
    co = validate_costs(costs) if costs is not None else None
    if trials is not None:
        _jsonable(trials, "trials")
    withheld = clone = None
    if not publish_daily:
        from . import private_overlay, tearsheet

        clone = private_overlay.write_root() if private_overlay.is_snapshot(folder) else None

        parts = {"summary": summary, "returns": ret, "meta": meta, "sensitivity": sens,
                 "folds": fl, "costs": co}
        withheld = tearsheet.without_daily(tearsheet.build_tearsheet(
            {k: v for k, v in parts.items() if v is not None}, bench,
            {"id": bench_id, "label": bench_id, "source": "local store"}), withheld_note)

    folder.mkdir(parents=True, exist_ok=True)
    sp = folder / "summary.json"
    try:
        same = sp.exists() and json.loads(sp.read_text()) == json.loads(json.dumps(summary))
    except ValueError:
        same = False
    if not same:
        _dump(sp, summary)
    if withheld is None:
        out = ret.copy()
        out.index = out.index.strftime("%Y-%m-%d")
        out.to_csv(folder / "returns.csv", index_label="date", float_format="%.8g")
        (folder / "tearsheet.json").unlink(missing_ok=True)
    else:
        (folder / "returns.csv").unlink(missing_ok=True)
        _dump(folder / "tearsheet.json", withheld)
    if trials is not None:
        _dump(folder / "trials.json", trials)
    _dump(folder / "meta.json", meta)
    if tr is not None:
        tr.to_csv(folder / "trades.csv", index=False, float_format="%.6g")
    if sens is not None:
        _dump(folder / "sensitivity.json", sens)
    if fl is not None:
        _dump(folder / "folds.json", fl)
    if co is not None:
        _dump(folder / "costs.json", co)
    if clone is not None:
        extra = private or {}
        private_overlay.save(clone, folder, extra.get("returns", ret), trades=extra.get("trades"),
                             bench=bench, meta=extra.get("meta"))
    return folder


# ------------------------------------------------------------------------ reading
def read_record(folder) -> dict:
    """Read whatever contract files exist in ``folder``.

    Returns a dict with the keys ``summary`` (dict), ``returns`` (DataFrame, DatetimeIndex
    ``date``), ``meta`` (dict), ``trades`` (DataFrame), ``sensitivity`` (dict), ``folds`` (list),
    ``costs`` (list), each present only when its file exists and parses. Unreadable files are
    listed under ``errors`` ({file: message}); this function does not raise on bad content.
    """
    folder = Path(folder)
    rec: dict = {"folder": str(folder)}
    errors: dict[str, str] = {}
    for key, name in (
        ("summary", "summary.json"),
        ("meta", "meta.json"),
        ("sensitivity", "sensitivity.json"),
        ("folds", "folds.json"),
        ("costs", "costs.json"),
        ("trials", "trials.json"),
        ("tearsheet", "tearsheet.json"),
    ):
        p = folder / name
        if p.exists():
            try:
                rec[key] = json.loads(p.read_text())
            except (OSError, ValueError) as exc:
                errors[name] = str(exc)
    p = folder / "returns.csv"
    if p.exists():
        try:
            df = pd.read_csv(p, index_col="date", parse_dates=["date"])
            rec["returns"] = df.sort_index()
        except (OSError, ValueError, KeyError) as exc:
            errors["returns.csv"] = str(exc)
    p = folder / "trades.csv"
    if p.exists():
        try:
            rec["trades"] = pd.read_csv(p)
        except (OSError, ValueError) as exc:
            errors["trades.csv"] = str(exc)
    if errors:
        rec["errors"] = errors
    return rec


def run_date_of(summary: dict) -> str:
    """``summary.run_date`` as ``YYYY-MM-DD`` ('' when missing)."""
    v = summary.get("run_date") if isinstance(summary, dict) else None
    try:
        return date.fromisoformat(str(v)[:10]).isoformat()
    except (ValueError, TypeError):
        return ""
