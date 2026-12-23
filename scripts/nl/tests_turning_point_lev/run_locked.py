"""The one read of the locked period of turning_point_lev (2019-01-02 to 2026-12-18). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turning_point_lev/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/turning_point_lev.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader, the data check
and the probe on the development window, a full run on made-up data) and reads nothing. Without
it the locked period is read ONCE: the guard logs the read before the data is loaded, so a failure
counts too. The constants k and b of every cell come from the development ``result.json`` and are
not measured again. A fund date without a price in the locked years does not end the run: it is
not a session of that fund, and it is counted in the output under ``data_check``.
Numbers: results/turning_point_lev/locked.json; daily paths:
data/store/nl_results/turning_point_lev/ (never committed).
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

from tests_turning_point_lev import data, report, rule, run_dev  # noqa: E402


def run_period(panel, pre, symbols, constants: dict, *, team: str, save=None) -> dict:
    """Every row of the locked period with the frozen constants: ``{symbol: statistics}``; a
    fund that fails is recorded with its error."""
    out = run_dev.run_funds(panel, pre, symbols, team=team, headline_purpose="locked",
                            other_purpose="locked", constants=constants, own_calendar=True,
                            keep_going=True, save=save)
    for stat in out.values():
        cells = stat.get("cells")
        for cell in cells if isinstance(cells, list) else []:
            cell["exposure_minus_frozen_k"] = cell["average_exposure"] - cell["k_used"]
    return out


def judge(dev: dict, locked: dict, headline: str) -> dict:
    """Criterion 5 on the headline, and the registered readings of the locked period beside
    those of development (a check, not evidence: the period is not blind)."""
    d, lk = dev["instruments"][headline], locked[headline]
    sharpe_dev, sharpe_locked = d["headline_average"]["sharpe"], lk["headline_average"]["sharpe"]
    out = {"sharpe": {"development": sharpe_dev, "locked": sharpe_locked},
           "criterion_5_same_sign_and_half": bool(
               sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev))}
    for name, stat in locked.items():
        if stat["errors"]:
            out[name] = {"error": f"failed blocks: {stat['errors']}"}
            continue
        out[name] = {
            "loss_readings_hold": report.loss_reading_holds(stat),
            "growth_interval_below_zero": report.growth_below_zero(stat),
            "growth_difference": stat["against_constant_k"]["growth"]["growth_difference"],
            "episodes_won": [sum(e["rule_wins"] for e in stat["episodes"]),
                             len(stat["episodes"])]}
    return out


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, development constants, locked run, verdict."""
    panel, names = report.made_up_funds()
    probe = report.probe_all(panel, names, pre.grid, rule.FUND_EXCHANGE, cuts=3)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the probe fails on made-up data: nothing read")
    dev = run_dev.run_funds(panel, pre, names, team="smoke", headline_purpose="dev",
                            other_purpose="robustness")
    later, _ = report.made_up_funds(eval_start="2003-01-02")
    with tempfile.TemporaryDirectory() as tmp:
        locked = run_period(later, pre, names, run_dev.frozen_constants(dev), team="smoke",
                            save=lambda books: report.save_paths(Path(tmp), "smoke", books))
        failed = {n: s["errors"] for n, s in {**dev, **locked}.items() if s["errors"]}
        if failed:
            raise SystemExit(f"statistics fail on made-up data: {failed}")
        verdict = judge({"instruments": dev}, locked, names[0])
        report.write_json(Path(tmp) / "smoke.json", {"locked": locked, "verdict": verdict})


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
        raise SystemExit("no development result.json: the constants k and b are missing")
    constants = json.loads((folder / "result.json").read_text())["frozen_constants"]
    cells = {report.key_of(c) for c in report.validate.grid_cells(pre.grid)}
    if set(constants) != set(data.FUNDS) or any(set(v) != cells for v in constants.values()):
        raise SystemExit("result.json does not hold k and b for every fund and cell")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_funds_check)   # the loader of the read,
    found = data.fund_problems(data.check_funds(panel))                 # on development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    probe = report.probe_all(panel, data.FUNDS, pre.grid, rule.FUND_EXCHANGE, cuts=4)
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
    meta = {"id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
            "prereg_sha256": pre.sha256, "code": state}
    dev = json.loads((folder / "result.json").read_text())

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_funds_check, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    out = dict(meta)
    try:   # the read is spent: whatever can be computed is written
        locked = run_period(panel, pre, data.FUNDS, dev["frozen_constants"], team=args.reader,
                            save=lambda books: report.save_paths(private, "locked", books))
        out["instruments"] = locked
        out["frozen_constants"] = dev["frozen_constants"]
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
        report.write_json(folder / "locked.json", out)
        raise
    try:   # the data check of the whole history, the locked years included: reported, not a stop
        checked = data.check_funds(panel)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        out["data_check"] = {"window": checked["window"], "sessions": checked["sessions"],
                             "problems": data.fund_problems(checked)}
    except Exception as exc:
        out["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        out["verdict"] = judge(dev, locked, data.FUNDS[0])
    except Exception as exc:
        out["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", out)
    for name, stat in locked.items():
        print(report.summary_lines(f"locked {name}", stat) if "window" in stat
              else f"--- locked {name}: {stat['error']}")
    print(f"verdict: {json.dumps(report.rounded(report.json_safe(out['verdict']), 4))}")
    print(f"numbers: {folder / 'locked.json'}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
