"""The one read of the locked period of short_term_mix (2019-01-02 to 2026-12-11). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_short_term_mix/run_locked.py --reader "<name>" \\
        --hash <frozen sha256 of prereg/short_term_mix.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result, the
data check and probe on the development window, a full run on made-up data in which every registry
row passes the engine's check for a locked panel). Without it the locked period is read ONCE: the
guard logs the read before the data is loaded.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_short_term_mix import data, report, rule  # noqa: E402


def judge(out: dict) -> dict:
    """The two falsifiers (both on the locked period) and the pass condition."""
    rank = out["rank_correlations"]["with_next_return"]["composite"]
    gap = out["monthly"]["differences"]["book_minus_all_10bp"]
    result = {"falsifier_1_rank_correlation_not_positive": bool(not rank["mean"] > 0),
              "falsifier_2_book_10bp_not_above_equal_weight": bool(not gap["mean"] > 0),
              "rank_t_at_least_2": bool(rank["t"] >= 2),
              "bar": out.get("tier_check", {})}
    result["a_falsifier_is_met"] = bool(result["falsifier_1_rank_correlation_not_positive"]
                                        or result["falsifier_2_book_10bp_not_above_equal_weight"])
    bar_ok = not out.get("tier_check", {}).get("failed", [None])
    result["outcome"] = ("falsified" if result["a_falsifier_is_met"] else
                         "pass" if result["rank_t_at_least_2"] and bar_ok else "unproven")
    return result


def smoke_test(pre) -> None:
    """The whole path on made-up data, every registry row checked as a locked row."""
    panel = report.made_up_panel()
    probe = report.probe_all(panel, bench="SYN_SPY", cuts=2, books=("book",))
    if not all(p["ok"] for p in probe):
        raise SystemExit(f"the probe fails on made-up data: {probe}; nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        out, _, _ = report.run_period(
            panel, pre, team="smoke", purpose="locked", other_purpose="locked", bench="SYN_SPY",
            on_result=lambda n, got: report.save_paths(Path(tmp), "smoke", n, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        judge(out)
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read: nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    m = rule.market_of(panel)
    found = data.problems(data.check(panel, m, rule.cross_sections(m)))
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    probe = report.probe_all(panel, cuts=2, books=("book", "c"))
    if not all(p["ok"] for p in probe):
        raise SystemExit("the probe fails on the development window: nothing read")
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
    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    print(f"locked: {panel.prices.shape}, {panel.eval_start.date()} to {panel.eval_end.date()}")
    out, m, crosses = report.run_period(
        panel, pre, team=args.reader, purpose="locked", other_purpose="locked",
        on_result=lambda n, got: report.save_paths(private, "locked", n, got))
    report.attempt(out, "data_check", lambda: data.check(panel, m, crosses))
    report.attempt(out, "verdict", lambda: judge(out))
    out = {"id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
           "prereg_sha256": pre.sha256, "code": state, **out}
    report.write_json(folder / "locked.json", out)
    print(report.summary("locked", out))
    print("verdict:", out["verdict"])
    return out


if __name__ == "__main__":
    main()
