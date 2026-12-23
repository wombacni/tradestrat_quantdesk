"""Development run of path_shape: decisions from 31 Dec 2014, returns 2015-01-02 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_path_shape/run_dev.py --check   (data check and probe only)
    <python> scripts/nl/tests_path_shape/run_dev.py

Order (fixed): 0. data check and look-ahead probe; 1. correlation of the forecast with 12-1
momentum (above +0.9 in the 60-month cell: stop, no return is computed); 2. and 3. rank
correlations with realised returns, paired differences, the same after momentum; 4. weights, sign
changes and what the books hold; 5. turnover; 6. last, the books. The development period counts
neither for nor against (survivors' panel before 2018). Numbers in
docs/research/next-level/results/path_shape/, daily paths in data/store/nl_results/path_shape/.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry  # noqa: E402

from tests_path_shape import data, report, rule  # noqa: E402

LABEL = ("development period: the delisted set holds only survivors before 2018, so training "
         "months miss the firms that failed; counts neither for nor against")


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="path_shape developer")
    parser.add_argument("--cuts", type=int, default=8)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--check", action="store_true",
                        help="data check and probe only: no reading, no registry row")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    priors = report.priors_of(pre)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite and not args.check:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    clock = time.time()
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    print(f"panel: {panel.prices.shape}, {time.time() - clock:.0f} s")
    checked = data.check(panel, data.LAST_JOIN())
    checked["problems"] = data.problems(checked)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    print(f"data check: eligible {checked['eligible_min']} to {checked['eligible_max']}, "
          f"{checked['decision_months_from_first_training']} month ends from 2012, "
          f"problems {checked['problems']}")
    if checked["problems"]:
        raise SystemExit("data check failed, nothing run")

    clock = time.time()
    probe = report.probe(panel, priors, cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    print(f"probe: ok={probe['ok']} ({probe['message']}), {time.time() - clock:.0f} s")
    if not probe["ok"]:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    if args.check:
        print("--check: no reading was made")
        return {"data_check": checked, "probe": probe}

    books, model = rule.us_books(panel, priors)
    months = report.months_of(panel, model["market"], model["scored"])
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
           "label": LABEL, "probe": {k: probe[k] for k in ("ok", "message", "cuts", "warnings")}}
    keys = ("id", "stage", "prereg_sha256", "period", "label")
    part = lambda *k: {n: out[n] for n in (*keys, *k)}                           # noqa: E731
    out["stop_reading"] = report.stop_reading(panel, model, priors)
    report.write_json(folder / "stop_reading.json", part("stop_reading"), overwrite=True)
    print(report.summary_lines("development", out))
    if out["stop_reading"]["stop"]:
        out["outcome"] = "stopped: momentum again"
        rows = [(engine.RunInfo(team=args.team, candidate=report.CANDIDATE, hypothesis_id="H1",
                                purpose="dev", params={"prior_months": m},
                                note="stopped by the first falsifier: no return computed"),
                 panel.dataset, (panel.eval_start, panel.eval_end), None) for m in priors]
        out["registry_rows"] = len(registry.record_many(rows))
        report.write_json(folder / "result.json", out, overwrite=args.overwrite)
        return out

    table = report.rank_table(panel, model, priors)
    private.mkdir(parents=True, exist_ok=True)
    table.to_parquet(private / "dev_rank_correlations.parquet")
    out["rank_correlations"] = report.rank_block(table, priors)
    out["rank_correlations_by_year"] = {
        str(y): {n: float(g[n].mean()) for n in ("learned", "mom", "linear", "store")}
        for y, g in table.groupby(table.index.year)}
    out["weights"] = report.weights_block(model, priors, months)
    out["turnover"] = report.turnover_block(model, priors, months)
    report.write_json(folder / "readings_2_to_5.json",
                      part("stop_reading", "rank_correlations", "rank_correlations_by_year",
                           "weights", "turnover"), overwrite=True)
    print(report.summary_lines("development", {k: out[k] for k in
                                               ("rank_correlations", "turnover")}))

    save = lambda name, got: report.save_paths(private, "dev", name, got)        # noqa: E731
    out["books"], out["registry_rows"] = report.books_reading(
        panel, books, pre, team=args.team, purpose="dev", other_purpose="robustness", save=save,
        factors=panel.extra.get("factors"))
    out["outcome"] = "development read; the locked period from 2019 and the foreign set decide"
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", {"books": out["books"]}))
    print(f"registry rows: {out['registry_rows']}\nnumbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
