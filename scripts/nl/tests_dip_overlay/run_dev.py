"""Development run of dip_overlay, 2016-01-04 to 2021-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_dip_overlay/run_dev.py

Order: the data check (stop if it fails), the look-ahead probes of the 15:40 form and of the
next-day form (stop if one fails), then the two cells (registry purpose dev) and the comparison
rows (purpose robustness), each with its registry row. Numbers go to
docs/research/next-level/results/dip_overlay/, daily paths and the full data check to
data/store/nl_results/dip_overlay/ of the main checkout (never committed).

The exposures and betas measured here are frozen in result.json (``frozen``): run_locked.py
holds QQQ at exactly these levels.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, registry  # noqa: E402

from tests_dip_overlay import data, report, rule  # noqa: E402


def check_summary(checked: dict) -> dict:
    """The data check without the lists (the full table stays outside git)."""
    return {"window": checked["window"], "duplicate_dates": checked["duplicate_dates"],
            "daily": {n: {k: (len(v) if isinstance(v, list) else v) for k, v in d.items()}
                      for n, d in checked["daily"].items()},
            "minute": checked["minute"], "tbill": checked["tbill"],
            "problems": data.problems(checked)}


def registry_rows() -> dict:
    """How many rows of this candidate the register holds, by purpose."""
    frame = registry.read()
    own = frame[frame["candidate"] == report.CANDIDATE]
    return {"total": int(len(own)), **{str(k): int(v) for k, v in
                                       own.groupby("purpose").size().items()}}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="dip_overlay developer")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    parser.add_argument("--probe-only", action="store_true",
                        help="data check and probes, then stop: no performance, no registry row")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    if (pre.lag, pre.execution) != (0, "intraday_1540"):
        raise SystemExit("the pre-registration does not name the 15:40 form as the headline")
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_main)
    checked = data.check(panel)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    summary = check_summary(checked)
    if summary["problems"]:
        raise SystemExit(f"data check failed, nothing run: {summary['problems']}")
    print(f"data check ok: {panel.eval_start.date()} to {panel.eval_end.date()}", flush=True)

    probe = report.probe_all(panel, pre.grid, rule.MAIN)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['book']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probes ok for {len(probe)} books", flush=True)
    if args.probe_only:
        return {"data_check": summary, "probe": report.probe_summary(probe)}

    books = report.run_books(
        panel, rule.MAIN, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash,
        form="1540", team=args.team, purpose="dev", other_purpose="robustness",
        other_form="next_day",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    pd.concat(report.headline_frames(books), axis=1).to_parquet(private / "dev_headline.parquet")

    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": summary, "probe": report.probe_summary(probe)}
    out |= report.statistics(books, panel, pre=pre, probe_ok=report.intraday_ok(probe))
    out["frozen"] = {"exposure": {k: v[0] for k, v in books["frozen_exposure"].items()},
                     "beta": {k: v[0] for k, v in books["beta_level"].items()},
                     "note": "QQQ is held at these levels by run_locked.py; six decimals"}
    out["registry_rows"] = registry_rows()
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
