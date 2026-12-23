"""Reader's finishing step for dip_overlay: the period table, the tier check, the small result
files and the site record, all from the SAVED paths of run_dev.py, run_locked.py and
run_replication.py.

No strategy is run and bench.guard is not called: nothing is read a second time and no registry
row is written.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_dip_overlay/finish_reader.py            # result files
    <python> scripts/nl/tests_dip_overlay/finish_reader.py --record   # and the record

Written by the reader after the reads (23 Dec 2026); not part of the code frozen for them.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import confirm, engine, prereg, record, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_dip_overlay import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = data.ID
READER = "reader-dip-overlay"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
FUNDS, INDICES = data.SET_FUNDS, data.SET_INDICES


def store(name: str) -> pd.DataFrame:
    return pd.read_parquet(data.store_dir() / "nl_results" / CANDIDATE / f"{name}.parquet")


def grid_of(label: str, source: dict, dataset: str) -> engine.GridResult:
    """The saved cells of one stage; the average's Sharpe must equal the saved one."""
    daily = lib.split_keys(store(f"{label}_cells_daily"))
    held = lib.split_keys(store(f"{label}_cells_held"))
    cells = [{"overlay": 0.25}, {"overlay": 0.5}]
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1_1540",
                          purpose=label, params={}, note="rebuilt from saved paths")
    grid = lib.rebuild_grid(daily, held, cells, source["settings"], dataset=dataset, info=info,
                            ppy=252)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-6)
    return grid


def twin(label: str, name: str) -> pd.DataFrame:
    """Mean of the constant-leverage books of the cells."""
    books = lib.split_keys(store(f"{label}_{name}_daily"))
    out = sum(books.values()) / len(books)
    return out


def paths(label: str, frozen: str, own: str) -> dict[str, pd.DataFrame]:
    return {"overlay": store(f"{label}_cells_daily")["average"],
            "core": store(f"{label}_core_daily")["core"],
            "constant_frozen": twin(label, frozen), "constant_own": twin(label, own),
            "next_day": store(f"{label}_other_daily")["average"],
            "next_day_constant": twin(label, "other_constant")}


def period(books: dict) -> dict:
    """The period table of one window: figures per book and the differences."""
    d = {"first": books["overlay"].index[0], "last": books["overlay"].index[-1],
         "n": len(books["overlay"])}
    for name, p in books.items():
        d[name] = {"cagr": report.cagr(p["net"], 252),
                   "sharpe": stats.sharpe(p["excess"], 252)["sharpe"],
                   "largest_loss": stats.drawdown(p["net"])["depth"],
                   "worst_day": float(p["net"].min()),
                   "mean_exposure": float(p["exposure"][p["exposure"] > 0].mean())}
    keep = ("mean_a_year", "t", "ci95", "mean_a_year_double_cost")
    for key, y, x in (("overlay_minus_constant_frozen", "overlay", "constant_frozen"),
                      ("overlay_minus_constant_own", "overlay", "constant_own"),
                      ("next_day_minus_its_constant", "next_day", "next_day_constant")):
        got = report.difference_block(books[y], books[x], 252)
        d[key] = {k: got[k] for k in keep}
    out_of = ~books["overlay"].index.year.isin([2020, 2022])
    got = report.difference_block(books["overlay"][out_of], books["constant_frozen"][out_of], 252)
    d["outside_2020_2022"] = {**{k: got[k] for k in keep}, "n": int(out_of.sum())}
    return d


def pooled_overlay_days(parts: list[dict]) -> dict:
    """Mean fund return on overlay days and other days over several windows (weighted by days)."""
    out = {}
    for fund in ("SPY", "QQQ"):
        on = off = n_on = n_off = 0.0
        for block, n in parts:
            f = block["funds"][fund]
            days = f["days"]
            on += f["mean_return_on_overlay_days_bp"] * days
            off += f["mean_return_on_other_days_bp"] * (n - days)
            n_on, n_off = n_on + days, n_off + n - days
        out[fund] = {"days": int(n_on), "mean_return_on_overlay_days_bp": on / n_on,
                     "mean_return_on_other_days_bp": off / n_off}
    out["share_of_days_any"] = (sum(b["share_of_days_any"] * n for b, n in parts)
                                / sum(n for _, n in parts))
    return out


def rounded(obj):
    return report.rounded(json_safe(obj))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    saved = {n: json.loads((NUMBERS / f"{n}.json").read_text())
             for n in ("result", "locked", f"replication_{FUNDS}", f"replication_{INDICES}")}
    d, lk = saved["result"], saved["locked"]
    fu, ix = saved[f"replication_{FUNDS}"], saved[f"replication_{INDICES}"]

    dev, locked = grid_of("dev", d, pre.dataset), grid_of("locked", lk, pre.dataset)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    books = {"development": paths("dev", "constant_own", "constant_own"),
             "locked": paths("locked", "constant_frozen", "constant_own")}
    books["both"] = {k: pd.concat([books["development"][k], books["locked"][k]])
                     for k in books["development"]}
    periods = {k: period(v) for k, v in books.items()}
    for short, got in (("development", d), ("locked", lk)):
        lib.assert_same(got["average_against_constant_frozen"]["return_difference"]["mean_a_year"],
                        periods[short]["overlay_minus_constant_frozen"]["mean_a_year"],
                        f"{short} difference", 1e-6)
    lib.assert_same(lk["verdict"]["falsifier_2"]["difference_a_year"],
                    periods["both"]["outside_2020_2022"]["mean_a_year"], "falsifier 2", 1e-4)
    days = pooled_overlay_days([(d["overlay_days"]["0.25"], d["n"]),
                                (lk["overlay_days"]["0.25"], lk["n"])])

    # the tier: first as the bench reads the book itself, then as pre-registered (criteria 2, 5 and
    # 7 on the difference to constant leverage at the frozen exposure; criterion 6 on the
    # difference in the index set alone)
    core = {k: books[k]["core"] for k in books}
    inputs = tier.from_results(
        pre, head, dev, benchmark=core["development"]["net"], prior_confirmed=True,
        tradable_declared=None, locked=locked_head, intraday_probe=True,
        conditions={report.CONDITION: bool(lk["verdict"]["condition"]["held"])})
    inputs = replace(inputs, alpha_t_factors=d["tier_inputs"]["alpha_t_factors"])
    book_check = tier.check(inputs)

    gap = {k: (books[k]["overlay"]["net"] - books[k]["constant_frozen"]["net"])
           for k in ("development", "locked")}
    diff = d["average_against_constant_frozen"]["return_difference"]
    reps = (
        tier.Replicated(FUNDS, fu["average_against_constant_frozen"]["return_difference"]["sharpe"],
                        fu["statistic"]["t"], counts=False),
        tier.Replicated(INDICES,
                        ix["average_against_constant_frozen"]["return_difference"]["sharpe"],
                        ix["statistic"]["t"]),
    )
    registered = replace(
        inputs, sharpe=diff["sharpe"], sharpe_lo=diff["sharpe_lo"], sharpe_hi=diff["sharpe_hi"],
        sharpe_2x=diff["sharpe_double_cost"],
        locked_sharpe=stats.sharpe(gap["locked"], 252)["sharpe"], replications=reps,
        plateau_share=d["condition"]["plateau_share"], total_excess=diff["total"],
        year_share=diff["year_share"], total_without_best=diff["total_without_best_10_days"])
    check = tier.check(registered)
    # the bench words every set that does not count as "lag 0"; this one is lag 1 but not unused
    six = check["criteria"][6]
    six["sentence"] = six["sentence"].replace("lag 0: an upper bound, not counted",
                                              "lag 1, not unused data, not counted")
    lib.assert_same(diff["sharpe"], stats.sharpe(gap["development"], 252)["sharpe"], "gap", 1e-6)
    p_value = confirm.confirmatory_p(pre, head, benchmark=core["development"]["net"])
    lib.assert_same(d["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-6)

    f1, f2 = lk["verdict"]["falsifier_1"], lk["verdict"]["falsifier_2"]
    falsifiers = {
        "1_not_above_constant_leverage_in_development_or_locked": {
            "met": bool(f1["falsified"]), "difference_a_year": {
                k: f1[k] for k in ("development_frozen", "locked_frozen", "locked_own")}},
        "2_not_positive_outside_2020_and_2022": {
            "met": bool(f2["falsified"]),
            **{k: f2[k] for k in ("difference_a_year", "t", "ci95", "days",
                                  "alpha_against_core_a_year")}},
        "3_next_day_form_1999_2015_not_above_constant_leverage": {
            "met": bool(fu["falsifier_3"]["falsified"]),
            **{k: fu["statistic"][k] for k in ("difference_a_year", "t", "ci95")}},
    }
    met = [n for n, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": "saved paths in data/store/nl_results/dip_overlay (not in git)"}
    files = {
        "result_locked": {**meta, "stage": "locked, with the reader's verdict",
                          "full_numbers": "locked.json", "periods": periods,
                          "overlay_days_both_periods": days, "verdict": lk["verdict"],
                          "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {
            **meta, "stage": "the two replication sets, next-day form",
            "full_numbers": "replication_<set>.json",
            **{n: {"statistic": s["statistic"], "by_segment": s["by_segment"],
                   "overlay": s["headline_grid_average"], "core": s["core"],
                   "constant": s["constant_frozen"], "overlay_days": s["overlay_days"]["0.25"]}
               for n, s in ((FUNDS, fu), (INDICES, ix))}},
        "result_tier": {
            "reading": "criteria 2, 5 and 7 on the daily difference to constant leverage at the "
                       "frozen exposure (pre-registered); criterion 6 on that difference in the "
                       "index set alone",
            "inputs": asdict(registered), "check": check,
            "check_on_the_book_itself": book_check, "confirmatory_p": p_value,
            "falsifiers_met": met, "own_trials": registry.own_trials(CANDIDATE),
            "deflated_sharpe_on_the_line": d["deflated_sharpe_on_the_line"],
            "notes": [
                "Criterion 1 is the reader's judgement (published evidence older than the test).",
                "Criteria 8 and 9 were not run: no whole-share run, no blind re-implementation.",
                "Criteria 3 and 4 are read on the book's own return (the pre-registration moves "
                "only 2, 5 and 7): the deflated Sharpe passes on QQQ's premium.",
                "The tier is capped at B by the pre-registration (not blind)."]},
    }
    for name, obj in files.items():
        path = NUMBERS / f"{name}.json"
        path.write_text(json.dumps(rounded(obj), indent=1) + "\n")
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); on the "
          f"book itself {book_check['tier']} (failed {book_check['failed']}); falsifiers met: "
          f"{met}; confirmatory p {p_value['p']:.3f}")
    for n, crit in check["criteria"].items():
        print(n, crit["sentence"])
    for name, p in periods.items():
        print(name, json.dumps(report.rounded(json_safe(p), 4), default=str))
    print(json.dumps(report.rounded(json_safe(days), 3)))
    if args.record:
        folder = write_record(pre, head, locked_head, dev, core, registered, check, p_value,
                              falsifiers, periods, saved)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


def write_record(pre, head, locked_head, grid, core, inputs, check, p_value, falsifiers, periods,
                 saved) -> Path:
    c, met = check["criteria"], [n for n, f in falsifiers.items() if f["met"]]
    failed = ", ".join(f"{n} ({c[n]['name']})" for n in check["failed"])
    fu, ix = saved[f"replication_{FUNDS}"], saved[f"replication_{INDICES}"]
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"], "conditions": check["conditions"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_constant_leverage": {
            k: {key: periods[k][key] for key in
                ("overlay_minus_constant_frozen", "outside_2020_2022",
                 "next_day_minus_its_constant")} for k in periods},
        "replication": {n: {"statistics_only": True, **s["statistic"]}
                        for n, s in ((FUNDS, fu), (INDICES, ix))},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    return record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Nasdaq-100 held always, more on reversal days",
        verdict="no_edge",
        verdict_text=(
            "Adding SPY and QQQ exposure after a weak afternoon earned more than constant "
            "leverage of the same average size in every period tested, but by too little to "
            "separate from chance, and much less outside 2020 and 2022."),
        universe="QQQ at 100%, plus 25% or 50% extra in SPY and QQQ while the reversal signal "
                 "is on",
        benchmark="QQQ",
        data_source="Local research store: 1-minute bars of SPY and QQQ (signal), Yahoo daily "
                    "adjusted closes (returns), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_dip_overlay/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the parent rule's locked years had been read before, and its settings "
            "were chosen with data to 2021.",
            "The 15:40 form needs 1-minute bars, which exist from 2016: eleven years.",
            "Ten days supply more than the whole difference to constant leverage in both "
            "periods.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True, locked=locked_head,
        grid_result=grid, grid=dict(pre.grid),
        benchmark_returns=pd.concat([core["development"]["net"], core["locked"]["net"]]),
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (capped at B: not blind). "
            f"Criteria failed: {failed}.",
            "The Sharpe ratio shown is the whole book's and is mostly the Nasdaq-100's own "
            "return; the test is the difference to constant leverage.",
            "Orders for the close must be in by 15:50 New York time; exposure can drift just "
            "above 1.5 times. US-listed funds cannot be bought by EU retail clients. No tax.",
        ],
        stage=stage, family="index_reversal", parent="meanrev_etf_opt_1540", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})


if __name__ == "__main__":
    main()
