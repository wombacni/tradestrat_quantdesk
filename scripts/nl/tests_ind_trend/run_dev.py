"""Development run of ind_trend, 2000-01-03 to 2018-12-31. Run only after the lead's go.

One run: guard.dev_panel, the look-ahead probe (stop if it fails), the 10 cells, B1 and B2 (each
saved at once, each cell one registry row), then the statistics of protocol section 4.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_ind_trend/run_dev.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_ind_trend import data, report  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="T4")
    parser.add_argument("--bulky-dir", type=Path, help="daily paths, outside git")
    parser.add_argument("--numbers-dir", type=Path, help="result numbers (no series)")
    parser.add_argument("--probe-cuts", type=int, default=12)
    args = parser.parse_args(argv)

    pre = prereg.load(report.CANDIDATE)
    default_bulky, default_numbers = report.default_dirs()
    tag = f"dev_{report.stamp()}"
    bulky = (args.bulky_dir or default_bulky) / tag
    numbers = (args.numbers_dir or default_numbers) / tag
    b1_grid = report.b1_grid_dev(pre)

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_us)
    print(f"dev panel {panel.prices.shape}, {panel.prices.index[0].date()} to "
          f"{panel.prices.index[-1].date()}, results from {panel.eval_start.date()}")

    probe = report.probe_all(panel, pre, b1_grid, cuts=args.probe_cuts)
    report.write_json(numbers / "probe.json", probe)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['run']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    for note in sorted({w for p in probe for w in p["warnings"]}):
        print("probe warning:", note)
    print(f"probe ok for {len(probe)} cells")

    results = report.run_all(
        panel, pre, team=args.team, purpose="dev", b1_grid=b1_grid,
        on_result=lambda name, got: report.save_paths(bulky, f"dev_{name}", got))

    out = report.statistics(pre, results, spy_total=data.spy_total(pre.dev_end),
                            mkt_rf=data.us_mkt_rf(pre.dev_end))
    out["code"] = report.code_state()
    out["prereg_sha256"] = pre.sha256
    report.write_json(numbers / "dev.json", out)
    report.write_json(bulky / "dev.json", out)
    print(report.summary_lines("development", out))
    print(f"numbers: {numbers}\ndaily paths and held weights: {bulky}")
    return out


if __name__ == "__main__":
    main()
