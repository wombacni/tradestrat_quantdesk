"""The long-history reads of same_month_stocks, one read each. FOR THE READER, who did not
develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_same_month_stocks/run_replication.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/same_month_stocks.md> --check
    ... then the same without --check

Replication sets (the months before 1963, criterion 6):
    osap_before_1963         OSAP value-weighted deciles of MomSeasonShort, MomSeason and
                             MomSeason06YrPlus: mean over the three of (decile 10 minus the mean
                             of the ten deciles), less 0.10% a month; January 1932 to December 1962
    industries_before_1963   rule A as frozen (years 5 and 10) on the French 49 industries: the
                             six highest same-month signals minus the equal weight of the
                             eligible industries, less 0.10% a month; July 1931 to December 1962
Side reads (shown, no evidence): osap_1963_2025 and industries_1963_2026, with the papers'
sample (1963 to 2011) and the months from 2012 apart; on the industry side read also the paper's
own sort on 17 industries as the check of a published number.

Timing as pre-registered: lag 0 (amendment A5: the newest return in the sort ended eleven months
before the entry). Rows of the replication panels carry the registry purpose "replication",
those of the side panels "robustness"; the note says which rows the pre-registration calls
robustness rows. The series are OSAP and French data: monthly paths go to
data/store/nl_results/same_month_stocks/, only numbers into the repository.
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

import loaders_factors  # noqa: E402
import pandas as pd  # noqa: E402
from bench import guard, prereg  # noqa: E402

from tests_same_month_stocks import data, report, rule  # noqa: E402

LONG = rule.CONFIG["long_history"]
SETS = {   # replication set: (kind, fetch, its side read)
    "osap_before_1963": ("osap", data.fetch_osap, "osap_1963_2025"),
    "industries_before_1963": ("industries", data.fetch_industries, "industries_1963_2026"),
}
MAIN = {"osap": "main", "industries": "same average"}   # the row that is judged
WINDOWS = {"papers_sample_1963_2011": tuple(LONG["papers_sample"]),
           "from_2012": (LONG["after_papers"], None)}
CONDITION = "long_side_positive_from_2012"
T_NEEDED = 1.5


def run_set(panel, kind: str, grid: dict, *, team: str, purpose: str, side: bool = False,
            save=None) -> dict:
    """Every row of one long-history panel and its numbers."""
    rows = report.run_long(panel, kind, grid=grid, team=team, purpose=purpose,
                           paper=side and kind == "industries", on_result=save)
    out = report.long_statistics(rows, WINDOWS if side else None)
    report.attempt(out, "data_check", lambda: data.check_monthly(panel))
    if side and kind == "industries" and "paper sort" in out and "error" not in out["paper sort"]:
        p = LONG["paper_sort"]
        got = out["paper sort"].get("papers_sample_1963_2011", {})
        out["published_number"] = {
            "what": "Keloharju et al., Table 1: 17 industries, top two minus bottom two, "
                    "1963 to 2011, before costs",
            "published_mean_a_month": p["published_mean_a_month"], "published_t": 3.79,
            "here_mean_a_month": got.get("mean_a_month_before_cost"),
            "here_t": got.get("t_newey_west")}
    return out


def judge(sets: dict, sides: dict) -> dict:
    """Criterion 6 on the months before 1963 (t of at least 1.5 in one set and a positive mean
    in the other) and the condition on the OSAP series from 2012."""
    read = {name: sets[name][MAIN[SETS[name][0]]] for name in SETS}
    means = {name: r["mean_a_month"] for name, r in read.items()}
    ts = {name: r["t_newey_west"] for name, r in read.items()}
    passes = any(ts[a] >= T_NEEDED and means[a] > 0 and means[b] > 0
                 for a, b in (list(SETS), list(SETS)[::-1]))
    later = sides["osap_1963_2025"]["main"]["from_2012"]
    industries_later = sides["industries_1963_2026"]["same average"]["from_2012"]
    return {
        "before_1963": {name: {"mean_a_month": means[name], "t_newey_west": ts[name]}
                        for name in SETS},
        "criterion_6": bool(passes),
        CONDITION: bool(later["mean_a_month"] > 0),
        "osap_from_2012": {"mean_a_month": later["mean_a_month"],
                           "t_newey_west": later["t_newey_west"], "months": later["months"]},
        "industries_from_2012": {"mean_a_month": industries_later["mean_a_month"],
                                 "t_newey_west": industries_later["t_newey_west"],
                                 "months": industries_later["months"]},
    }


def smoke_test(pre) -> dict:
    """The whole path on made-up monthly data: the four panels, the numbers, the verdict."""
    grids = {r.name: dict(r.grid or {}) for r in pre.replication}
    sets, sides = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        for name, (kind, _, side) in SETS.items():
            early = report.made_up_monthly(kind, months=438, eval_start="1932-01-31")
            late = report.made_up_monthly(kind, months=1200, eval_start="1963-01-31")
            sets[name] = run_set(early, kind, grids[name], team="smoke", purpose="replication",
                                 save=save)
            sides[side] = run_set(late, kind, grids[name], team="smoke", purpose="robustness",
                                  side=True, save=save)
        failed = {k: v["errors"] for k, v in {**sets, **sides}.items() if v["errors"]}
        if failed:
            raise SystemExit(f"statistics fail on made-up data: {failed}; nothing read")
        out = {"sets": sets, "side_reads": sides, "verdict": judge(sets, sides)}
        report.write_json(Path(tmp) / "smoke.json", out)
    return out


def tables_present(pre) -> None:
    """The source tables exist and start early enough (their lists only: no return is read)."""
    french = loaders_factors.french_tables().set_index("table")
    for part in ("industries", "paper_sort"):
        name = f"{LONG[part]['file']}__{LONG[part]['table']}"
        if name not in french.index:
            raise SystemExit(f"French table {name} is not in the store: nothing read")
    start = {r.name: r.start for r in pre.replication}["industries_before_1963"]
    first = str(french.loc[f"{LONG['industries']['file']}__{LONG['industries']['table']}",
                           "first"])[:10]
    if pd.Timestamp(first) + pd.DateOffset(years=5) > pd.Timestamp(start) + pd.Timedelta(days=31):
        raise SystemExit(f"the industry file starts {first}: five years are missing before "
                         f"{start}; nothing read")
    doc = loaders_factors.osap_signaldoc()
    missing = set(LONG["osap"]["signals"]) - set(doc["Acronym"])
    if missing:
        raise SystemExit(f"OSAP signals {sorted(missing)} are not documented: nothing read")


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read; no return of the sets is loaded."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("a replication set was already read (locked_reads.csv): nothing read")
    if (folder / "replication.json").exists():
        raise SystemExit("replication.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if set(SETS) != {r.name for r in pre.replication} \
            or {s for _, _, s in SETS.values()} != {s.name for s in pre.side_reads}:
        raise SystemExit("the sets here are not those of the pre-registration: nothing read")
    tables_present(pre)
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

    grids = {r.name: dict(r.grid or {}) for r in pre.replication}
    sets, sides = {}, {}
    for name, (kind, fetch, side) in SETS.items():
        panel = guard.replication_panel(report.CANDIDATE, args.hash, name, fetch, args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}", flush=True)
        sets[name] = run_set(
            panel, kind, grids[name], team=args.reader, purpose="replication",
            save=lambda n, got, s=name: report.save_paths(private, f"replication_{s}", n, got))
        side_panel = guard.side_panel(report.CANDIDATE, side, fetch)
        sides[side] = run_set(
            side_panel, kind, grids[name], team=args.reader, purpose="robustness", side=True,
            save=lambda n, got, s=side: report.save_paths(private, f"side_{s}", n, got))
    out = {"id": report.CANDIDATE, "stage": "long history", "reader": args.reader,
           "prereg_sha256": pre.sha256, "code": state, "replication": sets, "side_reads": sides}
    try:
        out["verdict"] = judge(sets, sides)
    except Exception as exc:   # the reads are spent: the statistics must not be lost
        out["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "replication.json", out)
    for name in SETS:
        row = sets[name].get(MAIN[SETS[name][0]], {})
        if "error" not in row:
            print(f"{name}: mean {row['mean_a_month']:.4%} a month after cost, t "
                  f"{row['t_newey_west']:.2f}, {row['months']} months")
    print(f"verdict: {out['verdict']}")
    print(f"numbers: {folder}\nmonthly paths: {private}")
    return out


if __name__ == "__main__":
    main()
