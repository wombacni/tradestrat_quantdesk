"""Research results for the site: normalised summaries, an append-only log, and lab.json.

Each finished research run writes ``summary.json`` next to its other result files, in
``history/snapshots/<run>/<strategy_id>/``. ``python -m quantdesk.lab record`` appends a row to
``history/lab_log.csv`` whenever a strategy's summary is new or its numbers or verdict changed,
and the pipeline calls :func:`write_lab_json` to publish ``site/data/lab.json``. Only committed
files under ``history/`` are read, so the Pages build needs no local data store. The contract is
described in docs/DASHBOARD.md ("Research results") and docs/RESULTS.md.

Since schema 2 the build writes ``lab.json`` (an index with one row per strategy, the correlation
matrix, the risk/return scatter, stage counts and the research log) and ``lab/<id>.json`` (the
full tearsheet, see ``quantdesk.tearsheet``). Per strategy id the record with the latest
``run_date`` across all run folders is shown; older runs feed the ``runs`` list.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from . import compare, full_data, passed, private_overlay, report, tearsheet

log = logging.getLogger("quantdesk.lab")

SNAP_DIR = Path("history/snapshots")
LOG_PATH = Path("history/lab_log.csv")
LOG_COLS = ["date", "id", "metric", "point", "lo", "hi", "double_cost", "verdict", "source", "note"]
VERDICTS = report.VERDICTS  # most to least credible
METRICS = report.METRICS
STAGES = report.STAGES
DEFAULT_BENCHMARK = "SPY"
SCHEMA_VERSION = tearsheet.SCHEMA_VERSION
_NUM = ("point", "lo", "hi", "double_cost", "deflated_sharpe")


def _num(v):
    """A finite float, or None."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def normalise(raw: object) -> dict | None:
    """Validate one summary.json payload; None when it is unusable (never raises)."""
    if not isinstance(raw, dict) or not raw.get("id") or raw.get("metric") not in METRICS:
        return None
    s = {k: _num(raw.get(k)) for k in _NUM}
    if s["point"] is None:
        return None
    period = raw.get("period")
    n_trials = _num(raw.get("n_trials"))
    return {
        "id": str(raw["id"]),
        "name": str(raw.get("name") or raw["id"]),
        "family": str(raw.get("family") or ""),
        "verdict": raw.get("verdict") if raw.get("verdict") in VERDICTS else "inconclusive",
        "verdict_text": str(raw.get("verdict_text") or ""),
        "metric": raw["metric"],
        "benchmark": raw.get("benchmark") or None,
        "point": s["point"],
        "lo": s["lo"],
        "hi": s["hi"],
        "double_cost": s["double_cost"],
        "deflated_sharpe": s["deflated_sharpe"],
        "n_trials": int(n_trials) if n_trials is not None else None,
        "period": [str(p) for p in period[:2]]
        if isinstance(period, list) and len(period) >= 2
        else None,
        "source": str(raw.get("source") or ""),
        "run_date": str(raw.get("run_date") or "")[:10],
        "stage": raw.get("stage") if raw.get("stage") in STAGES else "research",
        "universe": str(raw.get("universe") or ""),
        "holdout": raw["holdout"] if isinstance(raw.get("holdout"), dict) else None,
        "caveats": [str(c) for c in raw["caveats"]] if isinstance(raw.get("caveats"), list) else [],
        **{k: raw.get(k) for k in tearsheet.SUMMARY_EXTRA},
    }


def scan_runs(snap_dir: Path | str = SNAP_DIR) -> dict[str, list[dict]]:
    """Every usable record folder per strategy id, oldest first (by run_date, then folder name).

    Each entry: ``{"run", "run_date", "folder", "summary"}`` with ``summary`` the normalised
    summary. Folders without a valid summary.json are skipped.
    """
    found: dict[str, list[dict]] = {}
    for p in sorted(Path(snap_dir).glob("*/*/summary.json")):
        try:
            s = normalise(json.loads(p.read_text()))
        except (OSError, ValueError):
            s = None
        if s is None:
            continue
        found.setdefault(s["id"], []).append(
            {
                "run": p.parent.parent.name,
                "run_date": s["run_date"],
                "folder": p.parent,
                "summary": s,
            }
        )
    for runs in found.values():
        runs.sort(key=lambda x: (x["run_date"], x["run"]))  # newest last; later folder wins a tie
    return found


def load_summaries(snap_dir: Path | str = SNAP_DIR) -> list[dict]:
    """Latest usable summary per strategy id (the newest ``run_date`` wins, then the later run
    folder). Folders without a (valid) summary.json are skipped."""
    return [runs[-1]["summary"] for runs in scan_runs(snap_dir).values()]


# ------------------------------------------------------------------------ log
def read_log(path: Path | str = LOG_PATH) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def _fmt(v) -> str:
    return "" if v is None else f"{v:.4f}"


def _row(s: dict, note: str) -> dict:
    return {
        "date": s["run_date"] or datetime.now(UTC).strftime("%Y-%m-%d"),
        "id": s["id"],
        "metric": s["metric"],
        "point": _fmt(s["point"]),
        "lo": _fmt(s["lo"]),
        "hi": _fmt(s["hi"]),
        "double_cost": _fmt(s["double_cost"]),
        "verdict": s["verdict"],
        "source": s["source"],
        "note": note,
    }


_SAME = ("metric", "point", "lo", "hi", "double_cost", "verdict")


def record(snap_dir: Path | str = SNAP_DIR, log_path: Path | str = LOG_PATH) -> list[dict]:
    """Append a row per summary that is new or changed since its last row; return the new rows."""
    old = read_log(log_path)
    last = {
        r["id"]: r for r in old
    }  # the log is chronological, so the last row per id is the latest
    new = []
    for s in sorted(load_summaries(snap_dir), key=lambda x: x["id"]):
        row = _row(
            s,
            s.get("correction")
            or ("first result" if s["id"] not in last else "numbers or verdict changed"),
        )
        if s["id"] in last and all(row[k] == last[s["id"]][k] for k in _SAME):
            continue
        new.append(row)
    if new:
        p = Path(log_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        fresh = not old
        with p.open("w" if fresh else "a", newline="") as f:
            w = csv.DictWriter(f, LOG_COLS, lineterminator="\n")
            if fresh:
                w.writeheader()
            w.writerows(new)
    return new


# ------------------------------------------------------------------- lab.json
def _history(rows: list[dict]) -> list[dict]:
    return [
        {
            "date": r["date"],
            "point": _num(r["point"]),
            "lo": _num(r["lo"]),
            "hi": _num(r["hi"]),
            "double_cost": _num(r["double_cost"]),
            "verdict": r["verdict"],
            "note": r.get("note", ""),
        }
        for r in rows
    ]


def _log_rows(rows: list[dict]) -> list[dict]:
    return [
        {
            "date": r["date"],
            "id": r["id"],
            "metric": r["metric"],
            **{k: _num(r[k]) for k in ("point", "lo", "hi", "double_cost")},
            "verdict": r["verdict"],
            "source": r.get("source", ""),
            "note": r.get("note", ""),
        }
        for r in rows
    ]


def _last_change(hist: list[dict]) -> dict | None:
    if not hist:
        return None
    last = hist[-1]
    prev = hist[-2] if len(hist) > 1 else None
    return {
        "date": last["date"],
        "note": last["note"],
        "verdict": last["verdict"],
        "previous_verdict": prev["verdict"] if prev else None,
        "verdict_changed": bool(prev and prev["verdict"] != last["verdict"]),
        "point": last["point"],
        "previous_point": prev["point"] if prev else None,
    }


def _runs_list(runs: list[dict]) -> list[dict]:
    last = len(runs) - 1
    return [
        {
            "run": r["run"],
            "run_date": r["run_date"],
            "point": r["summary"]["point"],
            "lo": r["summary"]["lo"],
            "hi": r["summary"]["hi"],
            "verdict": r["summary"]["verdict"],
            "is_latest": i == last,
            "metric": r["summary"]["metric"],
            "lag": r["summary"].get("lag"),
            "sharpe_basis": r["summary"].get("sharpe_basis") or "total",
            "correction": r["summary"].get("correction"),
        }
        for i, r in enumerate(runs)
    ]


def _row_returns_fields(ts: dict | None) -> dict:
    """Leaderboard fields taken from a tearsheet's headline (out-of-sample) block."""
    keys = (
        "oos_cagr",
        "oos_vol_ann",
        "oos_sharpe",
        "oos_sharpe_excess",
        "oos_max_drawdown",
        "oos_excess_cagr",
        "oos_information_ratio",
        "oos_days",
        "benchmark_oos_cagr",
    )
    out = dict.fromkeys(keys)
    if not ts:
        return out
    blk = ts["periods"].get(ts["headline_block"]) or {}
    st = blk.get("strategy") or {}
    rel = blk.get("relative") or {}
    bst = blk.get("benchmark") or {}
    out.update(
        oos_cagr=st.get("cagr"),
        oos_vol_ann=st.get("vol_ann"),
        oos_sharpe=st.get("sharpe"),
        oos_sharpe_excess=st.get("sharpe_excess"),
        oos_max_drawdown=st.get("max_drawdown"),
        oos_excess_cagr=rel.get("excess_cagr"),
        oos_information_ratio=rel.get("information_ratio"),
        oos_days=st.get("n_days"),
        benchmark_oos_cagr=bst.get("cagr"),
    )
    return out


def trials_counted_once(path: Path | str = "config/audit_verdicts.yaml") -> int | None:
    """Configurations tried, each research programme counted once. ``total_trials`` adds the
    records' own counters and so counts shared pools several times."""
    p = Path(path)
    if not p.exists():
        return None
    return int(sum((yaml.safe_load(p.read_text()).get("trial_programmes") or {}).values()))


_OVERLAY_ID = re.compile(r"^(?P<parent>.+)__ov_(?P<rule>o[123])$")
_OVERLAY_RULE = {"o1": "VIX term structure", "o2": "VIX percentile", "o3": "volatility targeting"}
_OVERLAY_PARENT = {
    "mom_rot_ndx100": "Nasdaq-100 momentum",
    "mom_rot_sp500": "S&P 500 momentum",
    "mom_rot_sectors": "Sector rotation",
    "dual_momentum_etf": "Dual momentum",
    "meanrev_etf_opt": "Index ETF reversal",
    "portfolio_core": "Core book",
}


def variant_fields(sid: str, name: str) -> dict:
    """``variant_of`` (the strategy an overlay test modifies, else None) and a readable name.

    Overlay records are tests of a change to another strategy; the desk lists them apart so the
    leaderboard shows strategies."""
    m = _OVERLAY_ID.match(sid)
    if not m:
        return {"variant_of": None, "name": name}
    parent = m["parent"]
    label = _OVERLAY_PARENT.get(parent, parent)
    return {"variant_of": parent, "name": f"{label} with {_OVERLAY_RULE[m['rule']]}"}


def _private_tearsheet(rec, s, bench, binfo, n_boot) -> dict | None:
    """The full tearsheet of a record completed from the private overlay, or None. The record's own
    benchmark series is used where the build does not load it."""
    if bench is None and rec.get("bench") is not None:
        bench = rec["bench"]
        binfo = {**binfo, "source": "private overlay", "synthetic": False, "reason": None}
    try:
        ts = tearsheet.build_tearsheet(
            {**rec, "summary": {**s, "daily_file": True}}, bench, binfo, n_boot=n_boot, full=True)
    except Exception as exc:  # the message could hold a value: the build log is public
        log.warning("private tearsheet of %s failed (%s)", s["id"], type(exc).__name__)
        return None
    ts["private"] = True
    return ts


_WORD = ("verdict", "measured", "passed", "not_passed")


def _set_word(row: dict, sheet: dict | None, folder: Path) -> None:
    """The word the site shows: a strategy of ``config/passed.yaml`` is ``pass``, every other keeps
    what the numbers say. That mechanical result stays beside it as ``measured``."""
    entry = passed.for_site(row["id"])
    row.update(measured=row["verdict"], passed=entry, not_passed=passed.why_not(row, folder))
    if entry:
        row["verdict"] = "pass"
        row["runs"][-1] = {**row["runs"][-1], "verdict": "pass"}
    if sheet is not None:
        sheet["info"] = {**sheet["info"], **{k: row[k] for k in _WORD}}
        sheet["runs"] = row["runs"]


def build_all(
    snap_dir: Path | str = SNAP_DIR,
    log_path: Path | str = LOG_PATH,
    benchmarks: dict | None = None,
    n_boot: int = 1000,
) -> tuple[dict, dict[str, dict]]:
    """``(index, tearsheets)``: the lab.json payload and ``{id: tearsheet}`` (see module docstring).

    ``benchmarks``: ``{"series": {"SPY": daily returns, "QQQ": ...}, "source": "local",
    "synthetic": False}`` or None (the relative blocks are then null).
    """
    bsrc = benchmarks or {}
    bseries = bsrc.get("series") or {}
    full = private_overlay.is_private()
    log_rows = read_log(log_path)
    runs_by_id = scan_runs(snap_dir)
    rows, sheets, oos_ret, stats_only, rfs, private_ids = [], {}, {}, {}, [], []
    for sid, runs in runs_by_id.items():
        latest = runs[-1]
        s = {**latest["summary"], **variant_fields(sid, latest["summary"]["name"])}
        hist = _history([r for r in log_rows if r["id"] == sid])
        bid = s["benchmark"] or DEFAULT_BENCHMARK
        bench = bseries.get(bid)
        reason = None
        if bench is None:
            reason = (
                f"benchmark {bid} is not an index series the build loads (SPY, QQQ)"
                if bid not in ("SPY", "QQQ")
                else "benchmark prices were not loaded"
            )
        binfo = {
            "id": bid,
            "label": bid,
            "source": bsrc.get("source"),
            "synthetic": bool(bsrc.get("synthetic")),
            "is_default": s["benchmark"] is None,
            "reason": reason,
        }
        row = {
            **s,
            "history": hist,
            "run": latest["run"],
            "runs": _runs_list(runs),
            "n_runs": len(runs),
            "benchmark_id": bid,
            "benchmark_is_default": s["benchmark"] is None,
            "last_change": _last_change(hist),
            "has_tearsheet": False,
            "tearsheet_error": None,
            "spark_oos_growth": None,
            **_row_returns_fields(None),
        }
        rec = private_overlay.read_record(latest["folder"])
        private = bool(rec.get("private"))
        ts = None
        if private:
            ts = _private_tearsheet(rec, s, bench, binfo, n_boot)
            if ts is None:  # as in public: finished statistics only, or the public daily file
                rec = report.read_record(latest["folder"])
                private = False
            else:
                private_ids.append(sid)
                s = {**s, "daily_file": True}
                row.update(daily_file=True, private=True)
        if "returns" in rec:
            try:
                rec["summary"] = s
                if ts is None:
                    ts = tearsheet.build_tearsheet(rec, bench, binfo, n_boot=n_boot, full=full)
                ts["runs"] = row["runs"]
                ts["history"] = hist
                ts["last_change"] = row["last_change"]
                sheets[sid] = ts
                x = tearsheet.oos_series(rec)
                if "rf" in rec["returns"]:
                    rfs.append(rec["returns"]["rf"])
                if x is not None:
                    oos_ret[sid] = x
                row.update(
                    has_tearsheet=True,
                    spark_oos_growth=tearsheet.sparkline(x),
                    **_row_returns_fields(ts),
                )
            except Exception as exc:  # one bad record must not stop the others
                log.warning("tearsheet for %s failed: %s", sid,
                            type(exc).__name__ if private else exc)
                row["tearsheet_error"] = str(exc)
        elif isinstance(rec.get("tearsheet"), dict):  # finished statistics, no daily file
            ts = {**rec["tearsheet"], "runs": row["runs"], "history": hist}
            if full:        # nothing is held back here: the file has not been stored yet
                ts["daily_missing"] = True
            ts["info"] = {**ts["info"], "name": s["name"]}
            ts["last_change"] = row["last_change"]
            sheets[sid] = ts
            fields = _row_returns_fields(ts)
            row.update(has_tearsheet=True, **fields)
            blk = ts["periods"][ts["headline_block"]]
            stats_only[sid] = blk["strategy"]
        elif rec.get("errors", {}).get("returns.csv"):
            row["tearsheet_error"] = "returns.csv: " + rec["errors"]["returns.csv"]
        _set_word(row, sheets.get(sid), latest["folder"])
        rows.append(row)
    rows.sort(
        key=lambda s: (
            VERDICTS.index(s["verdict"]),
            (s.get("audit") or {}).get("verdict") == "retire",  # closed ones after the others
            -(s["lo"] if s["lo"] is not None else s["point"]),
            s["id"],
        )
    )
    if full:
        log.info("private overlay: %d record(s) shown in full: %s", len(private_ids),
                 ", ".join(sorted(private_ids)))
    names = {r["id"]: r["name"] for r in rows}
    rf = pd.concat(rfs).groupby(level=0).first() if rfs else None  # one T-bill series
    cross = tearsheet.cross_strategy(oos_ret, names, bseries, stats_only=stats_only, rf=rf)
    stage_counts = {st: sum(1 for r in rows if r["stage"] == st) for st in STAGES}
    verdict_counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in VERDICTS}
    index = tearsheet.json_safe(
        {
            "schema_version": SCHEMA_VERSION,
            "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "benchmark_source": bsrc.get("source"),
            "benchmark_synthetic": bool(bsrc.get("synthetic")),
            "strategies": rows,
            **({"private_build": True} if full else {}),
            **cross,
            "stage_counts": stage_counts,
            "verdict_counts": verdict_counts,
            "passed_note": passed.note(),
            "total_trials": int(sum(r["n_trials"] or 0 for r in rows)),
            "trials_counted_once": trials_counted_once(),
            "log": _log_rows(log_rows),
        }
    )
    return index, sheets


def build_lab(
    snap_dir: Path | str = SNAP_DIR, log_path: Path | str = LOG_PATH, benchmarks: dict | None = None
) -> dict:
    """Payload for lab.json (index only): latest record and log rows per strategy, most credible
    first."""
    return build_all(snap_dir, log_path, benchmarks)[0]


def _dump(path: Path, obj) -> int:
    text = json.dumps(obj, separators=(",", ":"), allow_nan=False)
    path.write_text(text)
    return len(text.encode())


def _write_full(out: Path, sheets: dict[str, dict], folders: dict[str, Path]) -> int:
    """Private build: the whole trade log of every record that has one; the other records say that
    none was stored. Returns the number of logs."""
    done = 0
    for sid, ts in sheets.items():
        trades = private_overlay.read_record(folders[sid]).get("trades")
        if not ts.get("trades") or trades is None:
            ts["no_trade_log"] = True
            continue
        ts["trades"] = {**ts["trades"], "all": full_data.trade_log(out, sid, trades)}
        done += 1
    return done


def write_lab_json(
    out_dir: Path | str,
    snap_dir: Path | str = SNAP_DIR,
    log_path: Path | str = LOG_PATH,
    benchmarks: dict | None = None,
) -> dict:
    """Write ``<out_dir>/lab.json``, ``<out_dir>/lab/<id>.json`` and ``<out_dir>/compare.json``
    (see ``quantdesk.compare``); returns the index payload.
    The file sizes in bytes are returned as ``payload["_sizes"]`` (not written to the files)."""
    index, sheets = build_all(snap_dir, log_path, benchmarks)
    out = Path(out_dir)
    (out / "lab").mkdir(parents=True, exist_ok=True)
    sizes = {"lab.json": _dump(out / "lab.json", index)}
    folders = {sid: runs[-1]["folder"] for sid, runs in scan_runs(snap_dir).items()}
    sizes["compare.json"] = _dump(
        out / "compare.json",
        tearsheet.json_safe(compare.build(index["strategies"], folders, benchmarks)),
    )
    if private_overlay.is_private():
        log.info("private build: %d full trade logs", _write_full(out, sheets, folders))
    for sid, ts in sheets.items():
        path = out / "lab" / f"{sid}.json"
        sizes[f"lab/{sid}.json"] = _dump(path, ts)
        if sizes[f"lab/{sid}.json"] > full_data.LIMIT and "cost_paths" in ts:
            ts["curves"] = tearsheet.weekly_curves(ts["curves"])
            sizes[f"lab/{sid}.json"] = _dump(path, ts)
            log.info("%s: weekly points, the daily ones exceed the file limit", sid)
    for old in (out / "lab").glob("*.json"):  # tearsheets of strategies that no longer exist
        if old.stem not in sheets:
            old.unlink()
    log.info("lab files: %s", ", ".join(f"{k} {v / 1024:.0f} KB" for k, v in sizes.items()))
    return {**index, "_sizes": sizes}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "command",
        choices=["record", "build"],
        help="record: append changes to the log; build: write lab.json",
    )
    ap.add_argument("--snapshots", default=str(SNAP_DIR))
    ap.add_argument("--log", default=str(LOG_PATH))
    ap.add_argument("--out", default="site/data")
    a = ap.parse_args(argv)
    if a.command == "record":
        rows = record(a.snapshots, a.log)
        print(
            f"{len(rows)} new row(s) in {a.log}"
            + "".join(f"\n  {r['date']} {r['id']} {r['verdict']} {r['point']}" for r in rows)
        )
    else:
        p = write_lab_json(a.out, a.snapshots, a.log)
        print(
            f"{len(p['strategies'])} strategies -> {a.out}/lab.json (no benchmarks: run the "
            "pipeline for the relative statistics)"
        )
        for k, v in p["_sizes"].items():
            print(f"  {k}: {v / 1024:.0f} KB")


if __name__ == "__main__":
    main()
