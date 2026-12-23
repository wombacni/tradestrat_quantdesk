"""The one read of the locked period of earn_reaction (2019-01-02 to 2026-12-11). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_earn_reaction/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/earn_reaction.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader of the read and
the data check on the development window, the probe on the reduced development panel, a full run
on made-up data) and reads nothing. Without it the locked period is read ONCE: the guard logs the
read before the data is loaded, so a failure counts too. The panel of the read starts on
2016-06-01 (warm-up); a missing price does not end the run (``missing="hold"``).
Numbers: results/earn_reaction/locked.json; daily paths, trades and event lists:
data/store/nl_results/earn_reaction/ (never committed).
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

from tests_earn_reaction import data, report  # noqa: E402


def run_period(panel, pre, *, team: str, purpose: str, save=None, extras: bool = True
               ) -> tuple[dict, dict]:
    """Every book and reading of the locked period, and their statistics."""
    books = report.run_books(panel, pre, team=team, purpose=purpose, other_purpose=purpose,
                             on_result=save, extras=extras)
    return books, report.statistics(books, panel)


def judge(dev: dict, locked: dict) -> dict:
    """The pre-registered falsifiers that the locked period decides, and criterion 5."""
    events = locked["events"]["rule"]
    gap = locked["costs"]["30bp"]["mean_return_over_baseline_a_year"]
    sharpe_dev = dev["headline_grid_average"]["sharpe"]
    sharpe_locked = locked["headline_grid_average"]["sharpe"]
    return {
        "per_event_mean_over_universe": {
            f"sessions_{h}": events[f"sessions_{h}"]["mean_over_universe"]
            for h in report.HORIZONS},
        "horizons_with_a_positive_mean": events["horizons_with_a_positive_mean"],
        "falsified_1_fewer_than_two_horizons_positive":
            events["horizons_with_a_positive_mean"] < 2,
        "mean_return_over_baseline_at_double_cost_a_year": gap,
        "falsified_2_not_above_baseline_at_double_cost": not gap > 0,
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev)),
        "sharpe": {"development": sharpe_dev, "locked": sharpe_locked},
        "note": "development prices hold survivors only: its Sharpe is flattered, which makes "
                "criterion 5 stricter; falsifier 3 is decided by run_replication.py",
    }


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, books, statistics, verdict, saving."""
    panel = report.made_up_panel(drift=0.002)
    if not all(p["ok"] for p in report.probe_all(panel, cuts=3, which=report.PROBES[:4])):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        books, out = run_period(panel, pre, team="smoke", purpose="locked", save=save)
        report.save_lists(Path(tmp), "smoke", books)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": judge(out, out)})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read. Raises before the read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: criterion 5 cannot be judged")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_locked)   # the loader of the read, on
    found = data.problems(data.check(panel))                       # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    del panel
    probe = report.probe_all(guard.dev_panel(report.CANDIDATE, data.fetch_probe), cuts=4)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    if not len(data.tbill_rates(pre.locked_end).loc[str(pre.locked_start):]):
        raise SystemExit("the T-bill rates do not reach the locked period: nothing read")
    smoke_test(pre)
    return state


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
    state = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state}
    dev = json.loads((folder / "result.json").read_text())

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_locked, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    books, locked = run_period(
        panel, pre, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:   # the read is spent: nothing after it may lose the statistics
        report.save_lists(private, "locked", books)
    except Exception as exc:
        locked["save_lists"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:   # the data check of the panel, the locked years included: reported, not a stop
        checked = data.check(panel)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check"] = {**checked, "problems": data.problems(checked)}
    except Exception as exc:
        locked["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        locked["verdict"] = judge(dev, locked)
    except Exception as exc:
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **locked})
    print(report.summary_lines("locked", locked))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
