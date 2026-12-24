"""Fill the private overlay: the daily files of every withheld record (docs/HOSTING.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/private_overlay_build.py [--clone $QUANTDESK_STORE/private_site] [--only ID ...]
        [--corrections <folder of the corrected paths>] [--dry-run]

Runs on the laptop only. Records are found by rule: a snapshot with ``tearsheet.json`` and no
``returns.csv``. Nothing is backtested again; the daily path comes from

- the test's own finishing step (``scripts/nl/tests_<id>/finish_reader.py``), run on its saved paths
  in a throw-away clone of this repository, so no file here and no registry row changes, or
- the saved path of the correction run (``<id>.parquet``, written by ``evidence.save_path``).

Trade logs with prices and the cost columns of records with a public daily file are the work of
``scripts/private_overlay_logs.py``, which runs after this script and whose logs are kept here.
A record is written only if the statistics recomputed from the daily file equal the published ones
to the printed precision. This script neither commits nor pushes; it prints ids and counts only.
New records do not need it: set ``QUANTDESK_PRIVATE_REPO`` when they are written.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from quantdesk import evidence, private_overlay, report, tearsheet  # noqa: E402

SNAP = ROOT / "history" / "snapshots"
TOL = 5e-4  # half a unit of the last printed digit: 0.1% for returns, 0.01 would do for ratios
README = """# Private overlay of QuantDesk

Internal use only. Daily files, cost columns and priced trade logs that must not be in the public
repository, because they would give away licensed prices. The site build of `tradestrat_quantdesk`
reads them; the site is behind a login.

    records/<run>/<strategy_id>/     same names as history/snapshots/<run>/<strategy_id>/ in public
      returns.csv    daily returns in the form of docs/RESULTS.md, cost columns included
      bench.csv      daily returns of the record's own benchmark (date, ret), where it has one
      trades.csv     trade log, with entry_price, exit_price, weight (share of capital) and cost
                     (share of the money in the trade) where they are known
      meta.json      keys that replace those of the public meta.json (for example trades_scope)

How it is used, how a record gets here and the safety rules: `docs/HOSTING.md` in the public
repository, section "Private data". Never make this repository public.
"""


def withheld() -> list[Path]:
    return sorted(p.parent for p in SNAP.glob("*/*/tearsheet.json")
                  if not (p.parent / "returns.csv").exists())


def corrections_folder() -> Path | None:
    """The newest folder of corrected paths in any checkout of this repository on this machine."""
    out = subprocess.run(["git", "-C", str(ROOT), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, check=True).stdout
    trees = [Path(x.split(" ", 1)[1]) for x in out.splitlines() if x.startswith("worktree ")]
    found = [d for t in trees if (d := t / "data" / "cache" / "corrections").is_dir()]
    return max(found, key=lambda d: d.stat().st_mtime, default=None)


# ------------------------------------------------------------------------------ the two sources
def from_correction(folder: Path, cache: Path, staging: Path) -> None:
    evidence.CACHE = cache
    path, oos, holdout = evidence.load_path(folder.name)
    table = pd.DataFrame({
        "ret": path.ret(), "oos": oos, "holdout": holdout, "exposure": path.exposure,
        "ret_2x": path.ret(2.0), "ret_gross": path.ret(0.0), "n_pos": path.n_pos,
        "rf": evidence.tbill(path.index)})
    public = report.read_record(folder)
    basket = equal_weight(folder.name)
    if basket is not None:
        table["bench_ew"] = basket.reindex(path.index).fillna(0.0)
    meta = None
    if "left out" in public["meta"].get("returns_source", ""):  # evidence.Spec.hide_costs
        meta = {"returns_source": "ret = positions + interest on idle cash - trading cost; ret_2x "
                                  "and ret_gross are the same path at double and at zero cost"}
    private_overlay.save(staging, folder, table, meta=meta, bench=evidence.benchmark(
        public["summary"].get("benchmark") or "SPY"))


def equal_weight(sid: str) -> pd.Series | None:
    """The equal-weight basket the correction run stored beside the path (not in its saved file)."""
    if sid == "dual_momentum_etf":
        from scripts.corrections import rotation

        return rotation.load_data(sid, rotation.load_config()).ew
    if sid.startswith("swing_"):
        from scripts.corrections import swing

        return swing.context(sid.removeprefix("swing_"), None).ew
    return None


def replay(folder: Path, work: Path, staging: Path) -> str | None:
    """Run the test's finishing step in the clone ``work``; the reason if it failed."""
    script = Path("scripts/nl") / f"tests_{folder.name}" / "finish_reader.py"
    shutil.rmtree(work / folder.relative_to(ROOT))
    env = {**os.environ, private_overlay.WRITE_ENV: str(staging)}
    env.pop(private_overlay.READ_ENV, None)
    done = subprocess.run([sys.executable, str(work / script), "--record"], cwd=work, env=env,
                          capture_output=True, text=True)
    if done.returncode:
        return (done.stderr.strip().splitlines() or ["no message"])[-1][:200]
    return None


def clone_of_this(work: Path, store: str) -> None:
    """HEAD plus the working copy of the code that writes records; the store is linked in."""
    subprocess.run(["git", "clone", "--quiet", "--shared", str(ROOT), str(work)], check=True)
    for part in ("quantdesk", "scripts/nl/bench"):
        shutil.copytree(ROOT / part, work / part, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    (work / "data").mkdir(exist_ok=True)
    (work / "data" / "store").symlink_to(Path(store).resolve())


# ------------------------------------------------------------------ trade logs of finished tests
def _side(s: pd.Series) -> pd.Series:
    return s.map({1: "long", -1: "short"})


def _band_stocks(t: pd.DataFrame, bps: float) -> pd.DataFrame:
    ratio = t["exit"] / t["entry"]
    return pd.DataFrame({
        "symbol": t["ticker"], "side": _side(t["side"]), "entry_date": t["date"],
        "exit_date": t["date"], "days": 0, "entry_price": t["entry"], "exit_price": t["exit"],
        "weight": t["traded"] / (1 + ratio), "cost": bps / 1e4 * (1 + ratio),
        "ret": t["side"] * (ratio - 1) - bps / 1e4 * (1 + ratio),
        "setup": t["slots"].astype(str) + " slots"})


def _orb_in_play(t: pd.DataFrame, bps: float) -> pd.DataFrame:
    t = t.reset_index()
    return pd.DataFrame({
        "symbol": t["ticker"], "side": _side(t["side"]), "entry_date": t["date"],
        "exit_date": t["date"], "days": 0, "entry_price": t["entry_raw"],
        "exit_price": t["exit_raw"], "cost": bps / 1e4 * t["traded"],
        "ret": t["gross"] - bps / 1e4 * t["traded"],
        "r_multiple": t["risks"], "exit_reason": t["stopped"].map({True: "stop", False: "close"}),
        "setup": t["cell"]})


# id: (saved log, converter); logs that must be priced or rebuilt: scripts/private_overlay_logs.py
TRADES = {"band_stocks": ("trades", _band_stocks), "orb_in_play": ("trades", _orb_in_play)}
SCOPE = ("Trades of every setting in the grid (column setup), so a trade can appear once per "
         "setting; the headline is the average of the settings. Result after the base cost, on "
         "the money in the trade.")


def add_trades(folder: Path, staged: Path, results: Path) -> int:
    if folder.name not in TRADES:
        return 0
    name, convert = TRADES[folder.name]
    bps = json.loads((folder / "meta.json").read_text())["costs"]["bps"]
    log = pd.concat([convert(pd.read_parquet(results / folder.name / f"{part}_{name}.parquet"), bps)
                     for part in ("dev", "locked")], ignore_index=True)
    for c in ("entry_date", "exit_date"):
        log[c] = pd.to_datetime(log[c]).dt.strftime("%Y-%m-%d")
    log["id"] = range(1, len(log) + 1)
    first = [c for c in ("id", "symbol", "side", "entry_date", "exit_date", "days", "entry_price",
                         "exit_price", "weight", "cost", "ret", "r_multiple",
                         "exit_reason", "setup") if c in log]
    log[first].to_csv(staged / "trades.csv", index=False, float_format="%.6g")
    (staged / "meta.json").write_text(json.dumps({"trades_scope": SCOPE}, indent=1) + "\n")
    return len(log)


# id: saved book that the test used as its benchmark, where the finishing step passed no series to
# the record (its public tearsheet has no relative figures; the private page then has them)
BENCH = {"reversal_lowturn": "low", "short_term_mix": "all", "turnover_continuation": "base"}


def add_bench(folder: Path, staged: Path, results: Path) -> None:
    if folder.name not in BENCH or (staged / "bench.csv").exists():
        return
    parts = [pd.read_parquet(results / folder.name / f"{part}_{BENCH[folder.name]}_daily.parquet")
             for part in ("dev", "locked")]
    net = [p["average"]["net"] if p.columns.nlevels > 1 else p["net"] for p in parts]
    private_overlay._to_csv(pd.concat(net).rename("ret").to_frame(), staged / "bench.csv")


# ------------------------------------------------------------------------------------ the check
def _numbers(x, where: str = "") -> dict[str, float]:
    if isinstance(x, dict):
        return {k: v for key, val in x.items() for k, v in _numbers(val, f"{where}/{key}").items()}
    if isinstance(x, list):
        return {k: v for i, val in enumerate(x) for k, v in _numbers(val, f"{where}/{i}").items()}
    number = isinstance(x, int | float) and not isinstance(x, bool)
    return {where: float(x)} if number else {}


def mismatch(folder: Path, staged: Path) -> str | None:
    """Every published figure per period, calendar year and drawdown episode, recomputed from the
    staged daily file; the worst difference if one is beyond the printed precision."""
    public, staged_record = report.read_record(folder), report.read_record(staged)
    bench = private_overlay._read_series(staged / "bench.csv")
    record = {**public, "returns": staged_record["returns"]}
    ours = tearsheet.build_tearsheet(record, bench, public["tearsheet"]["benchmark"])
    part = {k: ({"periods": s["periods"], "years": s["tables"]["calendar_years"],
                 "drawdowns": s["tables"]["drawdowns"]})
            for k, s in (("public", public["tearsheet"]), ("ours", ours))}
    want, got = _numbers(part["public"]), _numbers(part["ours"])
    if set(want) != set(got):
        return f"{len(set(want) ^ set(got))} figures exist on one side only"
    s = public["summary"]
    head = ours["periods"][ours["headline_block"]]["strategy"]
    if s["metric"] == "sharpe":
        want["/summary/point"], got["/summary/point"] = s["point"], head["sharpe_excess"]
    want["/summary/total_sharpe"], got["/summary/total_sharpe"] = s["total_sharpe"], head["sharpe"]
    off = {k: abs(want[k] - got[k]) for k in want if not math.isclose(
        want[k], got[k], abs_tol=TOL, rel_tol=TOL)}
    if off:
        worst = max(off, key=off.get)
        return f"{len(off)} of {len(want)} figures differ, most {worst} by {off[worst]:.2g}"
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    store = os.environ.get("QUANTDESK_STORE", str(ROOT / "data" / "store"))
    ap.add_argument("--clone", default=os.environ.get(private_overlay.WRITE_ENV)
                    or str(Path(store) / "private_site"))
    ap.add_argument("--corrections", type=Path, default=corrections_folder())
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--dry-run", action="store_true", help="check, write nothing")
    a = ap.parse_args()
    os.environ[private_overlay.WRITE_ENV] = a.clone
    target = private_overlay.write_root()
    todo = [f for f in withheld() if a.only is None or f.name in a.only]
    counts: dict[str, int] = {}
    with tempfile.TemporaryDirectory() as tmp:
        work, staging = Path(tmp) / "work", Path(tmp) / "staging"
        subprocess.run(["git", "init", "--quiet", str(staging)], check=True)
        clone_of_this(work, store)
        for folder in todo:
            sid, staged = folder.name, private_overlay.folder_of(staging, folder)
            script = ROOT / "scripts" / "nl" / f"tests_{sid}" / "finish_reader.py"
            saved = a.corrections and (a.corrections / f"{sid}.parquet").exists()
            reason, note = None, ""
            if script.exists():
                reason = replay(folder, work, staging)
            elif saved:
                from_correction(folder, a.corrections, staging)
            else:
                reason = "no saved daily path on this machine"
            state = "not found"
            if reason is None and not (staged / "returns.csv").exists():
                reason = "the finishing step wrote no daily file"
            if reason is None:
                reason = mismatch(folder, staged)
                state = "mismatch" if reason else "written"
            if state == "written":
                add_bench(folder, staged, Path(store) / "nl_results")
                n = add_trades(folder, staged, Path(store) / "nl_results")
                note = f"{len(pd.read_csv(staged / 'returns.csv'))} days" + (
                    f", {n} trades" if n else "")
                if not a.dry_run:
                    out = private_overlay.folder_of(target, folder)
                    if (out / "trades.csv").exists() and not (staged / "trades.csv").exists():
                        for name in ("trades.csv", "meta.json"):    # private_overlay_logs.py
                            shutil.copy2(out / name, staged / name)
                    shutil.rmtree(out, ignore_errors=True)
                    shutil.copytree(staged, out)
            counts[state] = counts.get(state, 0) + 1
            print(f"{state:10} {folder.parent.name}/{sid}: {reason or note}", flush=True)
    if not a.dry_run and counts.get("written"):
        (target / "README.md").write_text(README)
    print(", ".join(f"{k} {v}" for k, v in counts.items()), "(dry run)" if a.dry_run else "")


if __name__ == "__main__":
    main()
