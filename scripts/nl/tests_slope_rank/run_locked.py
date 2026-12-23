"""The one read of the locked period of slope_rank (2019-01-02 to 2026-12-11). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_slope_rank/run_locked.py --reader "<name>" --hash <sha256> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result with
its frozen exposure, the data check and the probe on the development window, a full run on made-up
data). Without it the locked period is read ONCE; the guard logs the read before the data loads.
The books start on 2 January 2002 as in development; results count from 2 January 2019. Row 2 at
the exposure frozen in development decides; at the locked period's own exposure it is shown.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_slope_rank import data, report  # noqa: E402

SPEC = report.US


def run_period(panel, pre, spec, *, team: str, exposure: float, save=None) -> dict:
    books = report.run_books(panel, spec, pre_costs=pre.costs, cash=pre.cash, team=team,
                             purpose="locked", other_purpose="locked", exposure=exposure,
                             on_result=save)
    return report.statistics(books, spec, ppy=panel.ppy, factors=panel.extra.get("factors"))


def smoke_test(pre) -> None:
    panel, spec = report.made_up_us()
    with tempfile.TemporaryDirectory() as tmp:
        out = run_period(panel, pre, spec, team="smoke", exposure=0.8,
                         save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json",
                          {**out, "falsifiers": report.falsifiers(out)})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> tuple[dict, dict]:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: the frozen exposure is missing")
    dev = json.loads((folder / "result.json").read_text())
    exposure = dev.get("frozen_exposure_for_the_locked_period")
    if not isinstance(exposure, float) or not 0.05 < exposure <= 1.0:
        raise SystemExit(f"the development result holds no usable exposure ({exposure!r})")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_sp500)
    found = data.problems(data.check(panel, SPEC.first_fill))
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    if not all(p["ok"] for p in report.probe_all(panel, SPEC, cuts=3)):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    smoke_test(pre)
    return state, dev


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state, dev = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    exposure = dev["frozen_exposure_for_the_locked_period"]
    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_sp500, args.reader)
    out = run_period(panel, pre, SPEC, team=args.reader, exposure=exposure,
                     save=lambda n, g: report.save_paths(private, "locked", n, g))
    try:    # the read is spent: nothing below may lose the numbers
        out["data_check"] = data.check(panel, SPEC.first_fill)
    except Exception as exc:
        out["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        out["falsifiers"] = report.falsifiers(out)
    except Exception as exc:
        out["falsifiers"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {
        "id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, "frozen_exposure": exposure, **out})
    print(report.summary_lines("locked", out))
    return out


if __name__ == "__main__":
    main()
