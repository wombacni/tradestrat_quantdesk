"""The one read of the replication set large_band_2019_2026 (members with a median dollar volume
of USD 100M and more, own fifths, 5 bp a side with 10 beside). FOR THE READER.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_pre_announce/run_replication.py \\
        --reader "<name>" --hash <frozen sha256> --check
    ... then the same without --check

``--check`` as in run_locked.py (on development data and made-up data; reads nothing). Numbers:
results/pre_announce/replication.json.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard  # noqa: E402

from tests_pre_announce import data, report  # noqa: E402
from tests_pre_announce import run_locked as locked_run  # noqa: E402

SET = "large_band_2019_2026"
BAND = "large"


def judge(out: dict) -> dict:
    """Falsifier 4 and criterion 6 (reading (a): same sign, clustered t of at least 1.5)."""
    got = out["readings"]["all_regular"]
    return {"4_pooled_difference_all_regular": got["pooled_mean"],
            "4_falsified": not got["pooled_mean"] > 0,
            "criterion_6": bool(got["pooled_mean"] > 0 and got["pooled_t"] >= 1.5),
            "t": got["pooled_t"]}


def main(argv: list[str] | None = None) -> dict:
    args, pre = locked_run.arguments(argv, __doc__)
    costs = next(r for r in pre.replication if r.name == SET).costs
    folder, private = report.results_dir(), report.private_dir()
    state = locked_run.preflight(pre, folder, private, args.check, kind="replication",
                                 target="replication.json", band=BAND, costs=costs)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"id": report.CANDIDATE, "set": SET, "reader": args.reader,
            "prereg_sha256": pre.sha256, "code": state}
    panel = guard.replication_panel(report.CANDIDATE, args.hash, SET, data.fetch, args.reader)
    books, out = locked_run.run_period(
        panel, pre, team=args.reader, purpose="replication", band=BAND, costs=costs,
        save=lambda name, got: report.save_paths(private, "replication", name, got))
    locked_run.finish(panel, books, out, private, "replication")
    try:
        out["verdict"] = judge(out)
    except Exception as exc:
        out["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "replication.json", {**meta, "stage": "replication", **out})
    print(report.summary_lines("replication", out))
    return out


if __name__ == "__main__":
    main()
