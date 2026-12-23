"""The one read of each replication set of ndx_leaders. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_leaders/run_replication.py --set <name> \\
        --reader "<name>" --hash <frozen sha256 of prereg/ndx_leaders.md> --check
    ... then the same without --check; once per set

Sets (docs/research/next-level/prereg/ndx_leaders.md, "Replication, exact"):

    ndx_survivors_2007_2012           the rule unchanged on the Nasdaq-100 before the delisted
                                      set can be scored; survivors only, includes 2008
    sp500_members_2002_2026           the rule unchanged on S&P 500 members, SPY for QQQ
    large_stocks_five_countries       five non-US indices, score against each index's basket
    osap_residual_momentum_1930_2025  the published cousin: OSAP top decile minus the market

``--check`` does everything that needs no read (hash, committed code, the probe on the
development window, a full run of the set's code on made-up data) and reads nothing. Without it
the set is read ONCE: the guard logs the read before the data is loaded. Every row carries the
registry purpose "replication". Numbers: results/ndx_leaders/replication_<set>.json; daily paths:
data/store/nl_results/ndx_leaders/ (never committed).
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

import pandas as pd  # noqa: E402
from bench import guard, prereg, stats  # noqa: E402

from tests_ndx_leaders import data, foreign, published, report  # noqa: E402

US_SETS = {"ndx_survivors_2007_2012": data.fetch_ndx, "sp500_members_2002_2026": data.fetch_sp500}
INTL_SET = "large_stocks_five_countries"
OSAP_SET = published.SET
SETS = (*US_SETS, INTL_SET, OSAP_SET)


# ----------------------------------------------------------------------------------- US sets
def run_us(panel, pre, spec, *, team: str, save=None) -> dict:
    """The rule unchanged on a US member panel: both forms, plain momentum, the index fund, the
    equal weight, the parent (Nasdaq-100 only), and the fund at the set's own beta (hindsight,
    shown). What the pre-registration says of these sets: they cannot count for criterion 6."""
    books = report.run_books(panel, spec, pre_costs=pre.costs, cash=pre.cash, team=team,
                             purpose="replication", other_purpose="replication", on_result=save)
    own = report.headline_beta(books, spec, panel.ppy)
    report.add_index_at_beta(books, panel, spec, "own_period", own, pre_costs=pre.costs,
                             cash=pre.cash, team=team, purpose="replication", on_result=save)
    out = report.statistics(books, spec, ppy=panel.ppy, factors=panel.extra.get("factors"))
    head = books["board"].average.daily
    report.attempt(out, "t_of_mean_excess",
                   lambda: stats.mean_t(head["excess"], ppy=panel.ppy)["t"])
    out["counts_for_criterion_6"] = False
    out["why_not"] = "not unused, and survivors only in its early years (pre-registration)"
    return out


def smoke_us(pre) -> None:
    panel, spec = report.made_up_us()
    with tempfile.TemporaryDirectory() as tmp:
        out = run_us(panel, pre, spec, team="smoke",
                     save=lambda name, got: report.save_paths(Path(tmp), "smoke", name, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


# -------------------------------------------------------------------------- the other sets
def save_intl(out: dict, folder: Path) -> None:
    """Every daily path of the foreign set (never committed)."""
    folder.mkdir(parents=True, exist_ok=True)
    pd.concat(out["pooled"], axis=1).to_parquet(folder / "replication_intl_pooled_daily.parquet")
    for code, paths in out["countries"].items():
        pd.concat(paths, axis=1).to_parquet(folder / f"replication_intl_{code}_daily.parquet")
    out["ends"].to_csv(folder / "replication_intl_series_that_end.csv", index=False)
    report.write_json(folder / "replication_intl_closed_positions.json", out["closed"],
                      overwrite=True)


def smoke_intl() -> None:
    out = foreign.run(foreign.made_up_intl(), team="smoke")
    numbers = foreign.statistics(out)
    if numbers["errors"]:
        raise SystemExit(f"statistics fail on made-up data: {numbers['errors']}; nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save_intl(out, Path(tmp))
        report.write_json(Path(tmp) / "smoke.json", numbers)


def smoke_osap(one) -> None:
    panel, names = published.made_up_osap()
    numbers = published.statistics(published.run(panel, one, team="smoke", names=names),
                                   panel.ppy)
    if numbers["errors"]:
        raise SystemExit(f"statistics fail on made-up data: {numbers['errors']}; nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        report.write_json(Path(tmp) / "smoke.json", numbers)


# ----------------------------------------------------------------------------------- the read
def preflight(pre, one, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read; no row of the set is loaded."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    done = [r for r in prereg.locked_reads(report.CANDIDATE)
            if r["kind"] == "replication" and r["dataset"] == one.dataset]
    if done:
        raise SystemExit(f"{one.name} was already read (locked_reads.csv): nothing read")
    if (folder / f"replication_{one.name}.json").exists():
        raise SystemExit(f"replication_{one.name}.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if one.name in US_SETS:
        panel = guard.dev_panel(report.CANDIDATE, data.fetch_ndx)   # the same code, on
        probe = report.probe_all(panel, report.spec_of("ndx"), cuts=3)   # development data
        if not all(p["ok"] for p in probe):
            raise SystemExit("the look-ahead probe fails on the development window: nothing read")
        smoke_us(pre)
    elif one.name == INTL_SET:
        smoke_intl()
    else:
        smoke_osap(one)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=SETS, dest="name")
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
    state = preflight(pre, one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    if args.name in US_SETS:
        panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name,
                                        US_SETS[args.name], args.reader)
        spec = report.spec_of(args.name)
        out = run_us(panel, pre, spec, team=args.reader,
                     save=lambda name, got: report.save_paths(
                         private, f"replication_{args.name}", name, got))
        try:   # the data check of the set: reported, not a stop
            checked = data.check_us(panel, spec.bench, spec.first_fill)
            out["data_check"] = {**checked, "problems": data.problems(checked)}
        except Exception as exc:
            out["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
        print(report.summary_lines(args.name, out))
    elif args.name == INTL_SET:
        panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, data.fetch_intl,
                                        args.reader)
        got = foreign.run(panel, team=args.reader)
        save_intl(got, private)
        out = foreign.statistics(got)
    else:
        panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, data.fetch_osap,
                                        args.reader)
        got = published.run(panel, one, team=args.reader)
        pd.concat({"main": got["main"].daily, "beside": got["beside"].daily}, axis=1).to_parquet(
            private / "replication_osap_monthly.parquet")
        out = published.statistics(got, panel.ppy)
    print(f"{args.name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}; failed blocks: {out['errors']}")
    report.write_json(folder / f"replication_{args.name}.json", {
        "id": report.CANDIDATE, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
