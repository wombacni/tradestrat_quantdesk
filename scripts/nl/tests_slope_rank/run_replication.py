"""The one read of each replication set of slope_rank. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_slope_rank/run_replication.py --set <name> --reader "<name>" \\
        --hash <frozen sha256 of prereg/slope_rank.md> --check
    ... then the same without --check; once per set

Sets: ``five_foreign_indices`` (see foreign.py) and ``french_49_industries_1927_1999`` (high =
low = close, so that ATR20 is the mean absolute daily change; the index filter and rows 1, 2 on
the French market; row 2 at the set's own average exposure; no ndx_leaders board).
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

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import guard, prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_slope_rank import data, foreign, report, rule  # noqa: E402

INTL, INDUSTRIES = "five_foreign_indices", "french_49_industries_1927_1999"
SETS = (INTL, INDUSTRIES)
_ONE = rule.CONFIG["sets"][INDUSTRIES]
INDUSTRY_SPEC = report.Spec(INDUSTRIES, _ONE["market"], _ONE["first_fill"])


def run_industries(panel, pre, spec, *, team: str, save=None) -> dict:
    books = report.run_books(panel, spec, pre_costs=pre.costs, cash=pre.cash, team=team,
                             purpose="replication", other_purpose="replication", on_result=save)
    return report.statistics(books, spec, ppy=panel.ppy)


def made_up_industries(seed: int = 0):
    """``(panel, spec)``: the industry panel's shape on made-up returns."""
    days = pd.bdate_range("1926-07-01", "1931-12-31", name="date")
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0004, 0.01, len(days))
    returns = pd.DataFrame(market[:, None] + rng.normal(0, 0.006, (len(days), 20))
                           + rng.normal(0.0003, 0.001, 20), index=days,
                           columns=[f"SYN{k:02d}" for k in range(20)])
    returns.iloc[:400, 3] = np.nan                        # an industry that starts late
    got = data.industry_panel(returns, pd.DataFrame({"mkt_rf": market, "rf": 0.00005},
                                                    index=days))
    prices = got["prices"].rename(columns={_ONE["market"]: "SYN_MKT"})
    panel = synthetic_panel(prices, got["rf"], extra=got["extra"], eval_start="1927-07-01")
    return panel, report.Spec("made_up", "SYN_MKT", "1927-07-01")


def smoke(name: str, pre) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        if name == INTL:
            got = foreign.run(foreign.made_up(), team="smoke")
            out = foreign.statistics(got)
        else:
            panel, spec = made_up_industries()
            out = run_industries(panel, pre, spec, team="smoke",
                                 save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(pre, one, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit(f"{one.name} was already read (locked_reads.csv): nothing read")
    if (folder / f"replication_{one.name}.json").exists():
        raise SystemExit(f"replication_{one.name}.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_sp500)    # the same rule code, on
    if not all(p["ok"] for p in report.probe_all(panel, report.US, cuts=3,      # development
                                                 books=("rule", "equal", "plain"))):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    smoke(one.name, pre)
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
    fetch = data.fetch_intl if args.name == INTL else data.fetch_industries
    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, fetch, args.reader)
    label = f"replication_{args.name}"
    if args.name == INTL:
        got = foreign.run(panel, team=args.reader)
        pd.concat(got["pooled"], axis=1).to_parquet(private / f"{label}_pooled_daily.parquet")
        for code, paths in got["countries"].items():
            pd.concat(paths, axis=1).to_parquet(private / f"{label}_{code}_daily.parquet")
        out = foreign.statistics(got)
    else:
        out = run_industries(panel, pre, INDUSTRY_SPEC, team=args.reader,
                             save=lambda n, g: report.save_paths(private, label, n, g))
        print(report.summary_lines(args.name, out))
    report.write_json(folder / f"{label}.json", {
        "id": report.CANDIDATE, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(f"failed blocks: {out['errors']}; numbers: {folder}")
    return out


if __name__ == "__main__":
    main()
