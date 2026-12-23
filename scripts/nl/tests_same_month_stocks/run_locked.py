"""The one read of the locked period of same_month_stocks (2019-01-02 to 2026-12-11). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_same_month_stocks/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/same_month_stocks.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader, the data check
and the probes on the development window, a full run on made-up data) and reads nothing. Without
it the locked period is read ONCE: the guard logs the read before the data is loaded, so a failure
counts too. The run is the development run continued (fills from 2005, the years before 2019 are
warm-up): rule A's two cells, rule B, every comparison book, the lag-0 run, whole shares and the
run with the delisted set. All rows carry the registry purpose "locked", because the bench takes
no other on a locked panel; the note of a robustness row says what it is.
Numbers: results/same_month_stocks/locked.json; daily paths:
data/store/nl_results/same_month_stocks/ (never committed).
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

from tests_same_month_stocks import data, report, run_dev  # noqa: E402


def judge(dev: dict, locked: dict) -> dict:
    """The pre-registered falsifiers, which need both periods, and criterion 5."""
    def both(read) -> dict:
        a, b = read(dev), read(locked)
        return {"development": a, "locked": b, "above_zero_in_both": bool(a > 0 and b > 0)}

    rank = both(lambda r: r["rank_correlation"]["same_month_average"]["mean"])
    off = both(lambda r: r["rule_a_minus_off_season_monthly"]["difference"]["mean"])
    plain = both(lambda r: r["rule_b_against_momentum_20"]["sharpe_difference"])
    sharpe_dev = dev["rule_a_grid_average"]["sharpe"]
    sharpe_locked = locked["rule_a_grid_average"]["sharpe"]
    return {
        "rank_correlation_same_month": rank,
        "rule_a_minus_off_season_mean_month": off,
        "rule_b_minus_momentum_20_sharpe": plain,
        "falsified_rank_correlation_not_above_zero": not rank["above_zero_in_both"],
        "falsified_rule_a_not_above_off_season": not off["above_zero_in_both"],
        "falsified_rule_b_not_above_plain_momentum": not plain["above_zero_in_both"],
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev)),
        "sharpe_rule_a": {"development": sharpe_dev, "locked": sharpe_locked},
    }


def run_period(panel, pre, *, team: str, purpose: str, other: str, label: str,
               private: Path) -> dict:
    """Every run of one period: the store books with their numbers, then robustness run (b)."""
    books, ranks, out = run_dev.stock_stage(panel, pre, team=team, purpose=purpose, other=other,
                                            label=label, private=private)
    report.attempt(out, "robustness_with_delisted_set", lambda: run_dev.delisted_stage(
        panel, pre, books, ranks, team=team, purpose=other, label=label, private=private))
    return out


def smoke_test(pre) -> dict:
    """The whole path on made-up data that reaches past the first fill of robustness run (b):
    probes, engine, statistics, verdict, saving."""
    panel, _ = report.made_up_stocks(first="2010-06-01", last="2019-12-31",
                                     eval_start="2016-02-01", delisted=3)
    if not all(p["ok"] for p in run_dev.probe_everything(panel, pre, cuts=3)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        out = run_period(panel, pre, team="smoke", purpose="locked", other="locked",
                         label="smoke", private=Path(tmp))
        out["verdict"] = judge(out, out)
        if out["errors"] or out["robustness_with_delisted_set"].get("errors"):
            raise SystemExit(f"statistics fail on made-up data: {out['errors']} "
                             f"{out['robustness_with_delisted_set'].get('errors')}")
        report.write_json(Path(tmp) / "smoke.json", out)
    return out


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
        raise SystemExit("no development result.json: the falsifiers need both periods")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)   # the loader of the read, on
    checked = run_dev.data_checks(panel, private, "preflight")   # development data
    if checked["problems"]:
        raise SystemExit(f"the data check fails on the development window: "
                         f"{checked['problems']}; nothing read")
    probe = run_dev.probe_everything(panel, pre, cuts=3)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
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

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}", flush=True)
    locked: dict = {}
    try:   # the data check of the whole history, the locked years included: reported, not a stop
        locked["data_check"] = run_dev.data_checks(panel, private, "locked")
    except Exception as exc:
        locked["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    locked |= run_period(panel, pre, team=args.reader, purpose="locked", other="locked",
                         label="locked", private=private)
    try:
        locked["verdict"] = judge(dev, locked)
    except Exception as exc:   # the read is spent: the statistics must not be lost
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {
        "id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **locked})
    print(report.summary_lines("locked", locked))
    print(json.dumps(report.rounded(locked["verdict"], 4), indent=1, default=str))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
