"""The one read of the locked period of band_stocks, 2023-01-03 to 2026-12-22. Run by someone who
did not develop the test; ``--check`` reads nothing.

    <python> scripts/nl/tests_band_stocks/run_locked.py --reader NAME --hash SHA [--check]

The side read ``after_the_paper`` (from 2024-05-01) is a slice of the same daily series.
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

from tests_band_stocks import checks, data, report  # noqa: E402

SIDE = "after_the_paper"
SIDE_ROWS = ("headline", "qqq_buy_and_hold")


def side_rows(saved: dict, start, team: str) -> list:
    """(label, series, RunInfo) of the side read."""
    daily = saved["daily"].loc[pd.Timestamp(start):]
    return [(label, daily[label], daily["rf"], engine.RunInfo(
        team=team, candidate=data.ID, hypothesis_id=f"S1_{label}", purpose="locked",
        params={"side_read": SIDE, "grid": report.GRID})) for label in SIDE_ROWS]


def side_read(panel, saved: dict, start, team: str) -> dict:
    out = {}
    for label, x, rf, info in side_rows(saved, start, team):
        engine.check_run(panel, info, True)
        out[label] = report.period_stats(x, rf)
        registry.record_run(info, panel.dataset, (x.index[0], x.index[-1]),
                            float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else None)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    state = checks.preflight(args, "locked", "result_locked.json", args.check)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    pre, _ = prereg.require_frozen(data.ID)
    panel = guard.locked_panel(data.ID, args.hash, data.fetch_main, args.reader)
    folder = report.results_dir()
    cube = report.cube_of(panel)
    days = report.window(panel, cube)
    checked = report.data_check(cube, days)
    probes = checks.run_probes(panel, cube, days)
    report.write_json(folder / "locked_checks.json", {"data": checked, "probes": probes})
    if checked["non_positive_prices"] or not all(v["ok"] for v in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed (locked_checks.json)")
    out, saved = report.evaluate(panel, "locked", team=args.reader, cube=cube)
    report.save(report.private_dir(), "locked", saved)
    start = {s.name: s for s in pre.side_reads}[SIDE].start
    out[SIDE] = side_read(panel, saved, start, args.reader)
    out["deflated_sharpe"] = report.deflated(saved["daily"]["headline"])
    report.write_json(folder / "result_locked.json", {
        "id": data.ID, "stage": "locked", "reader": args.reader, "prereg_sha256": pre.sha256,
        "code": state, **out})
    print(report.summary("locked", out))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
