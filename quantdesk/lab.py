"""Research results for the site: normalised summaries, an append-only log, and lab.json.

Each finished research run writes ``summary.json`` next to its other result files, in
``history/snapshots/<run>/<strategy_id>/``. ``python -m quantdesk.lab record`` appends a row to
``history/lab_log.csv`` whenever a strategy's summary is new or its numbers or verdict changed,
and the pipeline calls :func:`write_lab_json` to publish ``site/data/lab.json``. Only committed
files under ``history/`` are read, so the Pages build needs no local data store. The contract is
described in docs/DASHBOARD.md ("Research results").
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import UTC, datetime
from pathlib import Path

SNAP_DIR = Path("history/snapshots")
LOG_PATH = Path("history/lab_log.csv")
LOG_COLS = ["date", "id", "metric", "point", "lo", "hi", "double_cost", "verdict", "source", "note"]
VERDICTS = ("pass", "inconclusive", "no_edge", "lags_benchmark", "loses")  # most to least credible
METRICS = ("sharpe", "information_ratio")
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
        "caveats": [str(c) for c in raw["caveats"]] if isinstance(raw.get("caveats"), list) else [],
    }


def load_summaries(snap_dir: Path | str = SNAP_DIR) -> list[dict]:
    """Latest usable summary per strategy id. Folders without a (valid) summary.json are skipped."""
    best: dict[str, tuple[tuple[str, str], dict]] = {}
    for p in sorted(Path(snap_dir).glob("*/*/summary.json")):
        try:
            s = normalise(json.loads(p.read_text()))
        except (OSError, ValueError):
            s = None
        if s is None:
            continue
        key = (
            s["run_date"],
            p.parent.parent.name,
        )  # newest run wins, then the later snapshot folder
        if s["id"] not in best or key >= best[s["id"]][0]:
            best[s["id"]] = (key, s)
    return [v[1] for v in best.values()]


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
        row = _row(s, "first result" if s["id"] not in last else "numbers or verdict changed")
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


def build_lab(snap_dir: Path | str = SNAP_DIR, log_path: Path | str = LOG_PATH) -> dict:
    """Payload for lab.json: latest summary and log rows per strategy, most credible first."""
    log = read_log(log_path)
    items = []
    for s in load_summaries(snap_dir):
        items.append({**s, "history": _history([r for r in log if r["id"] == s["id"]])})
    items.sort(
        key=lambda s: (
            VERDICTS.index(s["verdict"]),
            -(s["lo"] if s["lo"] is not None else s["point"]),
            s["id"],
        )
    )
    return {"generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "strategies": items}


def write_lab_json(
    out_dir: Path | str, snap_dir: Path | str = SNAP_DIR, log_path: Path | str = LOG_PATH
) -> dict:
    payload = build_lab(snap_dir, log_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "lab.json").write_text(json.dumps(payload))
    return payload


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
        print(f"{len(p['strategies'])} strategies -> {a.out}/lab.json")


if __name__ == "__main__":
    main()
