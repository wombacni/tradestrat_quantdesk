"""The one read of the locked period of ndx_leaders (2019-01-02 to 2026-12-11). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_leaders/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/ndx_leaders.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result with
its frozen beta, the data check and the probe on the development window, a full run on made-up
data) and reads nothing. Without it the locked period is read ONCE: the guard logs the read
before the data is loaded, so a failure counts too.

The locked run is the development run continued: the panel holds the whole history, every book
starts on 1 February 2013 as in development, and the results count from 2 January 2019. Rows:
the board on fill sessions 1, 6, 11, 16 and its two forms, plain momentum the same, QQQ, the
equal weight, the parent, SPMO, QQQ at the beta frozen in development (decisive) and at the
locked period's own beta (shown). Verdict: the two falsifiers and criterion 5.
Numbers: results/ndx_leaders/locked.json; daily paths: data/store/nl_results/ndx_leaders/.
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
from bench import guard, prereg  # noqa: E402

from tests_ndx_leaders import data, report  # noqa: E402

SPEC = report.spec_of("ndx")


def run_period(panel, pre, spec, *, team: str, frozen_beta: float, save=None) -> dict:
    """Every book of the locked period and its numbers."""
    books = report.run_books(panel, spec, pre_costs=pre.costs, cash=pre.cash, team=team,
                             purpose="locked", other_purpose="locked",
                             betas={"development": frozen_beta}, on_result=save)
    own = report.headline_beta(books, spec, panel.ppy)
    report.add_index_at_beta(books, panel, spec, "locked", own, pre_costs=pre.costs,
                             cash=pre.cash, team=team, purpose="locked", on_result=save)
    out = report.statistics(books, spec, ppy=panel.ppy, factors=panel.extra.get("factors"))
    out["paths"] = {"board": books["board"].average.daily, "plain": books["plain"].average.daily}
    return out


def pooled_difference(dev_board: pd.DataFrame, dev_plain: pd.DataFrame, locked: dict,
                      ppy: int) -> dict:
    """Falsifier 2: the daily return difference to plain momentum at double cost, development
    and locked period together, with its 95% interval."""
    board = pd.concat([dev_board["net_2x"], locked["board"]["net_2x"]])
    plain = pd.concat([dev_plain["net_2x"], locked["plain"]["net_2x"]])
    if not board.index.is_monotonic_increasing or board.index.has_duplicates:
        raise ValueError("the development and the locked paths overlap")
    out = report.mean_interval(board - plain, ppy)
    return {**out, "first": board.index[0], "last": board.index[-1],
            "falsified_interval_below_zero": bool(out["hi"] < 0)}


def judge(dev: dict, locked: dict, pooled: dict | None) -> dict:
    """The pre-registered falsifiers and criterion 5."""
    lower = {name: not block["turnover"]["falsifier_turnover_not_lower"]
             for name, block in (("development", dev), ("locked", locked))}
    sharpe_dev, sharpe_locked = dev["headline"]["sharpe"], locked["headline"]["sharpe"]
    out = {
        "turnover_lower_than_plain": lower,
        "falsifier_1_turnover_not_lower_in_both": not all(lower.values()),
        "falsifier_2_return_difference": pooled,
        "falsifier_2_interval_below_zero":
            None if pooled is None else pooled["falsified_interval_below_zero"],
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev)),
        "sharpe": {"development": sharpe_dev, "locked": sharpe_locked},
    }
    out["a_falsifier_is_met"] = bool(out["falsifier_1_turnover_not_lower_in_both"]
                                     or out["falsifier_2_interval_below_zero"])
    return out


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, engine, statistics, verdict, saving."""
    panel, spec = report.made_up_us()
    if not all(p["ok"] for p in report.probe_all(panel, spec, cuts=2, books=("board", "plain"))):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        out = run_period(panel, pre, spec, team="smoke", frozen_beta=1.1, save=save)
        paths = out.pop("paths")
        half = len(paths["board"]) // 2
        pooled = pooled_difference(paths["board"].iloc[:half], paths["plain"].iloc[:half],
                                   {k: v.iloc[half:] for k, v in paths.items()}, panel.ppy)
        verdict = judge(out, out, pooled)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": verdict})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> tuple[dict, dict]:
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
        raise SystemExit("no development result.json: the frozen beta is missing")
    dev = json.loads((folder / "result.json").read_text())
    beta = dev.get("frozen_beta_for_the_locked_period")
    if not isinstance(beta, float) or not 0.3 < beta < 3.0:
        raise SystemExit(f"the development result holds no usable frozen beta ({beta!r})")
    for name in ("dev_board_daily.parquet", "dev_plain_daily.parquet"):
        if not (private / name).exists():
            raise SystemExit(f"{private / name} is missing: falsifier 2 needs the development "
                             "paths (rerun run_dev.py --overwrite first)")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_ndx)     # the loader of the read, on
    found = data.problems(data.check_us(panel, SPEC.bench, SPEC.first_fill))   # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    probe = report.probe_all(panel, SPEC, cuts=4)
    if not all(p["ok"] for p in probe):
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
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state, "frozen_beta": dev["frozen_beta_for_the_locked_period"]}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_ndx, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, SPEC, team=args.reader, frozen_beta=meta["frozen_beta"],
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    paths = locked.pop("paths")
    try:   # the data check of the whole history, the locked years included: reported, not a stop
        checked = data.check_us(panel, SPEC.bench, SPEC.first_fill)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check"] = {**checked, "problems": data.problems(checked)}
    except Exception as exc:
        locked["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        board = pd.read_parquet(private / "dev_board_daily.parquet")["average"]
        plain = pd.read_parquet(private / "dev_plain_daily.parquet")["average"]
        pooled = pooled_difference(board, plain, paths, panel.ppy)
    except Exception as exc:   # the read is spent: the statistics must not be lost
        pooled = None
        locked["pooled_difference_error"] = f"{type(exc).__name__}: {exc}"
    try:
        locked["verdict"] = judge(dev, locked, pooled)
    except Exception as exc:
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **locked})
    print(report.summary_lines("locked", locked))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
