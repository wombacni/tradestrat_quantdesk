"""The one read of the locked period of pre_announce (2019-01-02 to 2026-10-30). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_pre_announce/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/pre_announce.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader of the read and
the data check on the development window, the probe on the reduced development panel, a full run
on made-up data) and reads nothing. Without it the locked period is read ONCE: the guard logs the
read before the data is loaded, so a failure counts too. Numbers:
results/pre_announce/locked.json; daily paths and lists: data/store/nl_results/pre_announce/.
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

from tests_pre_announce import data, report, rule  # noqa: E402


def run_period(panel, pre, *, team: str, purpose: str, band: str = "mid", costs=None,
               save=None, extras: bool = True) -> tuple[dict, dict]:
    """Every book and reading of one period, and their statistics."""
    costs = costs or pre.costs
    books = report.run_books(panel, pre, rule.schedule(panel, band), costs, team=team,
                             purpose=purpose, other_purpose=purpose, on_result=save,
                             extras=extras)
    return books, report.statistics(books, panel, pre, float(costs["bps"]["*"]))


def judge(dev: dict, locked: dict) -> dict:
    """Falsifiers 1 to 3 and criterion 5 (falsifier 4: run_replication.py)."""
    sharpe_dev = dev["headline_grid_average"]["sharpe"]
    sharpe = locked["headline_grid_average"]["sharpe"]
    return {
        **locked["falsifiers"],
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe > 0 and abs(sharpe) >= 0.5 * abs(sharpe_dev)),
        "sharpe": {"development": sharpe_dev, "locked": sharpe},
        "note": "development prices hold survivors only: its Sharpe is flattered, which makes "
                "criterion 5 stricter; falsifier 4 is decided by run_replication.py",
    }


def smoke_test(pre, band: str = "mid", costs=None) -> dict:
    """The whole path on made-up data: probe, books, statistics, saving."""
    panel = report.made_up_panel(premium=0.001, scale=40.0 if band == "large" else 1.0)
    if not report.probe(panel, cuts=3, band=band)["ok"]:
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        books, out = run_period(panel, pre, team="smoke", purpose="locked", band=band,
                                costs=costs, save=save)
        report.save_lists(Path(tmp), "smoke", books)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", out)
    return out


def preflight(pre, folder: Path, private: Path, check_only: bool, *, kind: str, target: str,
              band: str = "mid", costs=None) -> dict:
    """Everything that can fail without a read. Raises before the read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == kind for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit(f"the {kind} data was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / target).exists():
        raise SystemExit(f"{target} exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)     # the loader of the read, on
    found = data.problems(data.check(panel, rule.schedule(panel, band)))   # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    del panel
    probed = report.probe(guard.dev_panel(report.CANDIDATE, data.fetch_probe), cuts=4,
                          band=band)
    if not probed["ok"]:
        raise SystemExit(f"the look-ahead probe fails ({probed['message']}): nothing read")
    end = pre.locked_end
    if not len(data.tbill_rates(end).loc[str(pre.locked_start):]):
        raise SystemExit("the T-bill rates do not reach the period: nothing read")
    smoke_test(pre, band, costs)
    return state


def arguments(argv, doc: str):
    parser = argparse.ArgumentParser(description=doc.splitlines()[0])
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
    return args, pre


def finish(panel, books: dict, out: dict, private: Path, label: str) -> None:
    """After the read: lists and data check, never a stop (the read is spent)."""
    try:
        report.save_lists(private, label, books)
    except Exception as exc:
        out["save_lists"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        checked = data.check(panel, books["schedule"])
        report.write_json(private / f"{label}_data_check.json", checked, overwrite=True)
        out["data_check"] = {**checked, "problems": data.problems(checked)}
    except Exception as exc:
        out["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}


def main(argv: list[str] | None = None) -> dict:
    args, pre = arguments(argv, __doc__)
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(pre, folder, private, args.check, kind="locked", target="locked.json")
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state}
    dev = json.loads((folder / "result.json").read_text())
    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    books, out = run_period(
        panel, pre, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    finish(panel, books, out, private, "locked")
    try:
        out["verdict"] = judge(dev, out)
    except Exception as exc:
        out["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **out})
    print(report.summary_lines("locked", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
