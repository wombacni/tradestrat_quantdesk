"""Development run of night_day, 2018-06-01 to 2022-12-30.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_night_day/run_dev.py [--check-only]

Order: data check (stop if it fails), look-ahead probes (stop if one fails), the pick
(PICK.json, written once), then every registered row.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_night_day import data, report  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check-only", action="store_true",
                        help="data check and probes, then stop: no performance, no registry row")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(data.ID)
    folder = report.results_dir()
    if (folder / "result.json").exists() or report.pick_file().exists():
        raise SystemExit("result.json or PICK.json exists: development runs once, nothing run")
    state = report.code_state()
    if state["uncommitted"] and not args.check_only:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")

    panel = guard.dev_panel(data.ID, data.fetch_main)
    checked = data.check(panel)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    print("data check:", checked)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    probes = report.run_probes(panel)
    report.write_json(folder / "probes.json", probes, overwrite=True)
    print("probes:", probes)
    if not all(p["ok"] for p in probes.values()):
        raise SystemExit("look-ahead probe failed: no performance is computed")
    if args.check_only:
        return

    grid, rate = report.frozen_terms()
    books = report.Books(panel, grid)
    pick = report.choose(books, rate)
    report.write_json(report.pick_file(), {
        "id": data.ID, "part": pick["part"],
        "mean_daily_net_excess_bp": {k: v * 1e4 for k, v in
                                     pick["mean_daily_net_excess"].items()},
        "cost_bps_per_side": rate * 1e4, "window": [str(books.index[0].date()),
                                                    str(books.index[-1].date())],
        "prereg_sha256": pre.sha256, "code_commit": state["commit"]})
    out, daily = report.evaluate(panel, "dev", pick["part"], books=books)
    report.save("dev", daily)
    report.write_json(folder / "result.json", {
        "id": data.ID, "stage": "development", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": state, "probes_ok": True, **out})
    print(report.summary("development", out))
    print("diagnostics:", out["diagnostics"])
    print("series end at 0%:", out["series_end_at_zero_percent"])
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
