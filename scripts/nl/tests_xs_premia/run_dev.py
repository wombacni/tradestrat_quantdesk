"""Development run of xs_premia, 2009-01-02 to 2018-12-31. Run only after the lead's go.

One run: guard.dev_panel, the look-ahead probe on the 8 cells (stop if it fails), the 8 cells
(each one registry row), then the statistics of protocol section 4. Saved: the numbers (json, no
series), the daily paths and held weights, and the order rows of the average book for
run_shares.py.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_xs_premia/run_dev.py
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

from tests_xs_premia import data, report, rule  # noqa: E402

ROWS_FILE = "dev_average_rows.parquet"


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
    bulky.mkdir(parents=True, exist_ok=True)

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_etf)
    print(f"dev panel {panel.prices.shape}, {panel.prices.index[0].date()} to "
          f"{panel.prices.index[-1].date()}, results from {panel.eval_start.date()}")

    probe = report.probe_all(panel, pre, cuts=args.probe_cuts)
    report.write_json(numbers / "probe.json", probe)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    for note in sorted({w for p in probe for w in p["warnings"]}):
        print("probe warning:", note)
    print(f"probe ok for {len(probe)} cells")

    result = report.run_etf(panel, pre, team=args.team, purpose="dev")
    report.save_paths(bulky, "dev", result)
    report.average_rows(panel, pre.grid).to_parquet(bulky / ROWS_FILE)

    out = report.statistics(pre, result, kind="dev", spy=data.spy_excess(pre.dev_end),
                            factors=data.us_factors(pre.dev_end), buckets=rule.ETF_BUCKETS)
    out["books"] = report.book_facts(panel, pre.grid)
    out["code"] = report.code_state()
    out["prereg_sha256"] = pre.sha256
    report.write_json(numbers / "dev.json", out)
    report.write_json(bulky / "dev.json", out)
    print(report.summary_lines("development", out))
    print(f"numbers: {numbers}\ndaily paths, held weights and order rows: {bulky}")
    return out


if __name__ == "__main__":
    main()
