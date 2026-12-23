"""The one read of the locked period of intraday_band, 2022-01-03 to 2026-12-11. Run by someone
who did not develop the test; ``--check`` reads nothing.

    <python> scripts/nl/tests_intraday_band/run_locked.py --reader NAME --hash SHA [--check]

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

from tests_intraday_band import data, preflight, report  # noqa: E402

SIDE = "after_the_paper"
SIDE_ROWS = ("headline", "buy_and_hold")


def side_read(panel, saved: dict, start, team: str, register: bool) -> dict:
    daily = saved["daily"].loc[pd.Timestamp(start):]
    out = {}
    for label in SIDE_ROWS:
        out[label] = report.period_stats(daily[label], daily["rf"])
        if register:
            x = daily[label]
            info = engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=f"S1_{label}",
                                  purpose="locked", params={"side_read": SIDE})
            registry.record_run(info, panel.dataset, (x.index[0], x.index[-1]),
                                float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else None)
    return out


def files() -> list:
    return [data.store_dir() / "intraday" / s / f"{y}.parquet"
            for s in data.US for y in range(2016, 2027)]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    state = preflight.preflight(args, "locked", "result_locked.json", files(), args.check)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    pre, _ = prereg.require_frozen(data.ID)
    panel = guard.locked_panel(data.ID, args.hash, data.fetch_main, args.reader)
    folder, private = report.results_dir(), report.private_dir()
    checked = data.check(panel, data.US, report.rule.CONFIG["us"]["open"])
    checked["problems"] = data.problems(checked, data.US)
    probes = report.run_probes(panel, "us")
    report.write_json(folder / "locked_checks.json", {"data": checked, "probes": probes})
    if checked["problems"] or not all(v["ok"] for v in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed (locked_checks.json)")
    out, saved = report.evaluate(panel, "us", "locked", team=args.reader)
    report.save(private, "locked", saved)
    start = {s.name: s for s in pre.side_reads}[SIDE].start
    out[SIDE] = side_read(panel, saved, start, args.reader, register=True)
    report.write_json(folder / "result_locked.json", {
        "id": data.ID, "stage": "locked", "reader": args.reader, "prereg_sha256": pre.sha256,
        "code": state, **out})
    print(report.summary("locked", out))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
