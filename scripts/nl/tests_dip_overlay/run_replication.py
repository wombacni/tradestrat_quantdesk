"""The one read of each replication set of dip_overlay, in the next-day form (the official daily
bar of t-1 decides, the order is filled at the close of t). FOR THE READER, who did not develop
the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_dip_overlay/run_replication.py --set funds_next_day_1999_2015 \\
        --reader "<name>" --hash <frozen sha256 of prereg/dip_overlay.md> --check
    ... then the same without --check; then the same two steps with
        --set indices_before_the_funds

``funds_next_day_1999_2015``: SPY and QQQ of ext/etf_daily from 10 March 1999 to 31 Dec 2015,
core QQQ. It decides falsifier 3; it is not unused data and does not count for criterion 6.
``indices_before_the_funds``: ^GSPC and ^NDX price indices. Two segments, each started with all
states off, in one account: to 30 Sep 1985 the core is ^GSPC with its own signal; the row decided
on 30 Sep 1985 changes the core to ^NDX with both signals. Unused; counts for criterion 6.

Rows of a set (all with the registry purpose "replication"): the two cells, the core held, and
per cell the core at a constant level equal to the cell's own mean exposure in the set (per
segment). Statistic, as pre-registered: the Newey-West t of the mean daily difference between the
average of the cells and the average of those constants. A missing price is carried and listed,
not an error: the read is made once. Numbers: results/dip_overlay/replication_<set>.json; daily
paths: data/store/nl_results/dip_overlay/ (never committed).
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

from bench import engine, guard, prereg, stats  # noqa: E402

from quantdesk import store  # noqa: E402
from tests_dip_overlay import data, report, rule  # noqa: E402

FETCH = {data.SET_FUNDS: data.fetch_funds, data.SET_INDICES: data.fetch_indices}
T_NEEDED = 1.5   # criterion 6


def by_segment(books: dict, panel) -> list[dict]:
    """The difference to the constants, per segment (the index set has two)."""
    gap = (books["cells"].average.daily["net"]
           - report.mean_daily(books["constant_own"])["net"])
    bounds = report.fill_bounds(panel, books["segments"], books["form"])
    edges = [None, *bounds, None]
    out = []
    for seg, a, b in zip(books["segments"], edges[:-1], edges[1:], strict=True):
        part = gap
        if a is not None:
            part = part[part.index > a]
        if b is not None:
            part = part[part.index <= b]
        mean = stats.mean_t(part, ppy=panel.ppy)
        out.append({"core": seg.core, "funds": list(seg.funds), "first": part.index[0],
                    "last": part.index[-1], "n": len(part),
                    "difference_a_year": mean["mean_ann"], "t": mean["t"]})
    return out


def run_set(panel, one, segments, *, team: str, save=None) -> dict:
    """The cells, the core and the constants of one set; then the numbers and what they decide."""
    books = report.run_books(
        panel, segments, grid=dict(one.grid), costs=engine.Costs(**one.costs), cash=one.cash,
        form="next_day", team=team, purpose="replication", other_purpose="replication",
        full=False, missing="hold", on_result=save)
    out = report.statistics(books, panel)
    gap = out["average_against_constant_frozen"]   # here the set's own exposure
    report.attempt(out, "by_segment", lambda: by_segment(books, panel))
    report.attempt(out, "data_check", lambda: {
        n: {k: (len(v) if isinstance(v, list) else v) for k, v in d.items()}
        for n, d in data.check_daily(panel, list(panel.prices.columns)).items()})
    report.attempt(out, "statistic", lambda: {
        "difference_a_year": gap["return_difference"]["mean_a_year"],
        "t": gap["return_difference"]["t"], "ci95": gap["return_difference"]["ci95"],
        "positive": gap["return_difference"]["positive"]})
    if one.name == data.SET_FUNDS:
        report.attempt(out, "falsifier_3", lambda: {
            "falsified": not out["statistic"]["positive"],
            "text": "the next-day form does not earn more than constant leverage at its own "
                    "average exposure: the idea rests on the 15:40 fill and on eleven years"})
        out["criterion_6"] = {"counts": False, "reason": "not unused data"}
    else:
        report.attempt(out, "criterion_6", lambda: {
            "counts": True, "t_needed": T_NEEDED,
            "holds": bool(out["statistic"]["positive"] and out["statistic"]["t"] >= T_NEEDED),
            "note": "price indices: not buyable, no dividends; no gain was expected before "
                    "about 1999"})
    return out


def made_up(name: str):
    """A made-up panel with the shape of the set."""
    return report.made_up_daily(second_from=400 if name == data.SET_INDICES else None)


def smoke_test(one) -> None:
    """The whole path on made-up data: probe, engine, numbers, saving."""
    panel, segments = made_up(one.name)
    if not all(p["ok"] for p in report.probe_all(panel, dict(one.grid), segments,
                                                 forms=("next_day",))):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        out = run_set(panel, one, segments, team="smoke", save=save)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(one, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read. Raises before the read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("this set was already read (locked_reads.csv): nothing read")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / f"replication_{one.name}.json").exists():
        raise SystemExit(f"replication_{one.name}.json exists already: nothing read")
    if (one.lag, one.execution, one.ppy) != (1, None, 252):
        raise SystemExit("the set is not registered in the next-day form: nothing read")
    data.preflight([one.name])
    rates = store.read_rates(data.store_dir())
    if rates.empty or rates.index[0] > rule.segments_of(one.name)[0].start:
        raise SystemExit("the T-bill rates do not reach back to the set's start: nothing read")
    smoke_test(one)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=sorted(FETCH), dest="name")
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
    one = {r.name: r for r in pre.replication}[args.name]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    segments = rule.segments_of(one.name)
    panel = guard.replication_panel(report.CANDIDATE, args.hash, one.name, FETCH[one.name],
                                    args.reader)
    print(f"{one.name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    out = run_set(panel, one, segments, team=args.reader,
                  save=lambda name, got: report.save_paths(private, one.name, name, got))
    report.write_json(folder / f"replication_{one.name}.json", {
        "id": report.CANDIDATE, "stage": f"replication {one.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, "dataset": one.dataset, **out})
    print(report.summary_lines(one.name, out))
    for key in ("statistic", "falsifier_3", "criterion_6", "by_segment"):
        if key in out:
            print(f"{key}: {report.rounded(report.json_safe(out[key]), 4)}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
