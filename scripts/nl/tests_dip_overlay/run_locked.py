"""The one read of the locked period of dip_overlay (2022-01-03 to 2026-12-11). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_dip_overlay/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/dip_overlay.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader, the data check
and the probes on the development window, a full run on made-up data) and reads nothing. Without
it the locked period is read ONCE: the guard logs the read before the data is loaded, so a failure
counts too.

What runs: the two cells in the 15:40 form; QQQ; QQQ at the exposure and at the beta FROZEN in
development (results/dip_overlay/result.json, ``frozen``), at the locked period's own mean
exposure and at 1.5; the parent at 25% and 50%; the next-day form with its own constant; 1,000
random placements. Then the verdict on what this period decides: falsifier 1 (both periods,
frozen and own exposure), falsifier 2 (all days of both periods outside 2020 and 2022), criterion
5 and the registered condition (criteria 2, 5 and 7 on the difference to constant leverage).
Falsifier 3 belongs to run_replication.py. Numbers: results/dip_overlay/locked.json; daily paths:
data/store/nl_results/dip_overlay/ (never committed).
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

import pandas as pd  # noqa: E402
from bench import engine, guard, prereg  # noqa: E402

from quantdesk import store  # noqa: E402
from tests_dip_overlay import data, report, rule  # noqa: E402


def run_period(panel, pre, segments, frozen: dict, *, team: str, purpose: str, save=None
               ) -> tuple[dict, dict]:
    """(books, numbers) of the locked period: every row of the pre-registration."""
    books = report.run_books(
        panel, segments, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash,
        form="1540", team=team, purpose=purpose, other_purpose=purpose, frozen=frozen,
        other_form="next_day", missing="hold", on_result=save)
    return books, report.statistics(books, panel)


def half_and_same_sign(dev: float, locked: float) -> bool:
    """Criterion 5: positive in both periods and the locked figure at least half."""
    return bool(dev > 0 and locked > 0 and locked >= 0.5 * dev)


def judge(dev: dict, locked: dict, both: dict[str, pd.DataFrame], ppy: int = 252) -> dict:
    """What the locked period decides. ``both``: the headline frames of development and of the
    locked period joined (average, twin at the frozen exposure, core)."""
    first = dev["average_against_constant_frozen"]["return_difference"]
    frozen = locked["average_against_constant_frozen"]["return_difference"]
    own = locked["average_against_constant_own"]["return_difference"]
    pooled = report.without_years(both, ppy=ppy)
    pooled_gap = pooled["difference_to_constant_frozen"]
    five = half_and_same_sign(first["sharpe"], frozen["sharpe"])
    parts = dev["condition"]
    return {
        "falsifier_1": {
            "development_frozen": first["mean_a_year"], "locked_frozen": frozen["mean_a_year"],
            "locked_own": own["mean_a_year"],
            "falsified": not (first["positive"] and frozen["positive"] and own["positive"])},
        "falsifier_2": {
            "years_left_out": pooled["years_left_out"], "days": pooled["n"],
            "difference_a_year": pooled_gap["mean_a_year"], "t": pooled_gap["t"],
            "ci95": pooled_gap["ci95"], "falsified": not pooled_gap["positive"],
            "alpha_against_core_a_year": pooled["alpha_against_core_a_year"],
            "t_alpha": pooled["t_alpha"]},
        "falsifier_3": "decided by the fund set of 1999 to 2015 (run_replication.py)",
        "criterion_5_of_the_book": {
            "development": dev["headline_grid_average"]["sharpe"],
            "locked": locked["headline_grid_average"]["sharpe"],
            "holds": half_and_same_sign(dev["headline_grid_average"]["sharpe"],
                                        locked["headline_grid_average"]["sharpe"])},
        "condition": {
            "name": report.CONDITION,
            "criterion_2_development": parts["criterion_2"],
            "criterion_7_development": parts["criterion_7"],
            "criterion_5": five, "difference_sharpe": {"development": first["sharpe"],
                                                       "locked": frozen["sharpe"]},
            "held": bool(parts["criterion_2"] and parts["criterion_7"] and five)},
    }


def joined(dev_frames: pd.DataFrame, books: dict) -> dict[str, pd.DataFrame]:
    """Development (as saved by run_dev.py) and locked headline frames, one after the other."""
    now = report.headline_frames(books)
    out = {}
    for name, frame in now.items():
        before = dev_frames[name]
        if before.index[-1] >= frame.index[0]:
            raise ValueError("the development frames overlap the locked period")
        out[name] = pd.concat([before[frame.columns], frame])
    return out


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, both windows, numbers, verdict, saving."""
    panel, segments = report.made_up_main(sessions=280)
    if not all(p["ok"] for p in report.probe_all(panel, pre.grid, segments, cuts=3)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    costs = engine.Costs(**pre.costs)
    first = report.run_books(panel, segments, grid=pre.grid, costs=costs, cash=pre.cash,
                             form="1540", team="smoke", purpose="dev", other_purpose="robustness",
                             other_form="next_day")
    dev = report.statistics(first, panel)
    frozen = {"exposure": {k: v[0] for k, v in first["frozen_exposure"].items()},
              "beta": {k: v[0] for k, v in first["beta_level"].items()}}
    later, _ = report.made_up_main(sessions=280, eval_start=panel.prices.index[150])
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        books, out = run_period(later, pre, segments, frozen, team="smoke", purpose="locked",
                                save=save)
        cut = later.eval_start
        early = pd.concat(report.headline_frames(first), axis=1)
        early = early[early.index < cut]
        early.to_parquet(Path(tmp) / "dev_headline.parquet")
        verdict = judge(dev, out, joined(pd.read_parquet(Path(tmp) / "dev_headline.parquet"),
                                         books))
        if dev["errors"] or out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {dev['errors']} {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": verdict})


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
        raise SystemExit("no development result.json: the frozen exposures are missing")
    dev = json.loads((folder / "result.json").read_text())
    cells = {report.key_of(c) for c in report.validate.grid_cells(pre.grid)}
    for kind in ("exposure", "beta"):
        if set(dev.get("frozen", {}).get(kind, {})) != cells:
            raise SystemExit(f"result.json has no frozen {kind} for every cell: nothing read")
    if not (private / "dev_headline.parquet").exists():
        raise SystemExit(f"{private / 'dev_headline.parquet'} is missing (run_dev.py writes it): "
                         "falsifier 2 could not be computed, nothing read")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    data.preflight(["locked"])
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_main)   # the loader, on development data
    if data.problems(data.check(panel)):
        raise SystemExit("the data check fails on the development window: nothing read")
    if not all(p["ok"] for p in report.probe_all(panel, pre.grid, rule.MAIN)):
        raise SystemExit("a look-ahead probe fails on the development window: nothing read")
    rates = store.read_rates(data.store_dir())
    if not len(rates.loc[str(pre.locked_start):]):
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
    dev = json.loads((folder / "result.json").read_text())
    dev_frames = pd.read_parquet(private / "dev_headline.parquet")
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state, "frozen": dev["frozen"]}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_main, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    try:
        checked = data.check(panel)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        meta["data_check_problems"] = data.problems(checked)
    except Exception as exc:   # the read is spent: go on, and say so
        meta["data_check_problems"] = [f"the check itself failed: {type(exc).__name__}: {exc}"]
    books, locked = run_period(
        panel, pre, rule.MAIN, dev["frozen"], team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:
        locked["verdict"] = judge(dev, locked, joined(dev_frames, books), panel.ppy)
    except Exception as exc:   # the read is spent: the statistics must not be lost
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **locked})
    print(report.summary_lines("locked", locked))
    print("verdict:", json.dumps(report.rounded(report.json_safe(locked["verdict"]), 4)))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
