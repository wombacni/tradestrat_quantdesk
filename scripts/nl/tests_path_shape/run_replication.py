"""The one read of each replication set of path_shape. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_path_shape/run_replication.py --set foreign --reader "<name>" \\
        --hash <frozen sha256 of prereg/path_shape.md> --check
    ... then the same without --check; then the same with --set industries

``foreign`` = ``five_foreign_indices_us_weights``: the US weights of the latest fit on or before
each month end (from ``locked.json``), ranks inside each country, a tenth of the names kept in the
best three tenths; readings for the whole period and for returns ending from 2019. Falsifier 4:
the learned rank correlation not positive, or not above momentum's, in either.
``industries`` = ``french_49_industries_first_weights``: the first fit's three weight sets (from
``result.json``), rank correlation of learned and momentum only, context. ``--check`` reads
nothing. Registry purpose: replication.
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

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, registry  # noqa: E402
from tests_learned_weights import run_replication as parent  # noqa: E402

from tests_path_shape import data, report, rule  # noqa: E402

SETS = {"foreign": "five_foreign_indices_us_weights",
        "industries": "french_49_industries_first_weights"}
FILES = {"foreign": "replication_foreign.json", "industries": "replication_industries.json"}
FROM = pd.Timestamp("2019-01-02")


def weights_from_json(weights: dict, priors) -> pd.DataFrame:
    """The fitted US weights (``weights_block``) as the table the forecasts read."""
    raw = weights["variants"]["prior"]["by_prior"]
    rows: dict = {}
    for m in priors:
        for day, row in raw[str(m)]["raw_by_fit"].items():
            rows.setdefault(pd.Timestamp(day), {}).update(
                {(m, name): float(row[name]) for name in rule.FEATURES})
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["prior_months", "feature"])
    return out


def window_block(tables: dict, priors, inside) -> dict:
    pooled = report.rank_block(inside(tables["pooled"]), priors)
    return {"rank_correlations": pooled,
            "by_country": {code: {"learned": float(inside(t)["learned"].mean()),
                                  "mom": float(inside(t)["mom"].mean())}
                           for code, t in tables["by_country"].items()}}


def falsified(block: dict) -> bool | None:
    ranks = block["rank_correlations"]
    if "learned" not in ranks:
        return None
    return not (ranks["learned"]["mean"] > 0 and ranks["paired"]["learned_minus_mom"]["mean"] > 0)


def run_foreign(panel, pre, table: pd.DataFrame, *, team: str, save=None, later=FROM) -> dict:
    priors = report.priors_of(pre)
    books, parts = rule.foreign_books(panel, table, priors)
    tables = rule.foreign_tables(panel, parts, priors)
    whole = lambda t: t[(t.index >= panel.eval_start) & (t.index <= panel.eval_end)]  # noqa: E731
    late = lambda t: whole(t)[whole(t).index >= pd.Timestamp(later)]             # noqa: E731
    key = f"from_{pd.Timestamp(later).year}"
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
                 "months": len(parts["months"]),
                 "label": "a panel of survivors: it can falsify, it cannot confirm",
                 "eligible_names_median": {
                     c: float(np.median([len(x.cols) for x, _ in parts["scored"][c]]))
                     for c in parts["markets"]},
                 "whole_period": window_block(tables, priors, whole),
                 key: window_block(tables, priors, late)}
    costs = engine.Costs(bps=float(rule.FOREIGN["cost_bps"]))
    ran = report.run_books(panel, books, pre, team=team, purpose="replication",
                           other_purpose="replication", costs=costs,
                           delisting=report.foreign_delisting(panel), on_result=save,
                           note="US weights, nothing fitted abroad; T-bill = mean call money")
    out["books"] = report.block_of(ran, pre, panel.ppy)
    first, second = falsified(out["whole_period"]), falsified(out[key])
    out["verdict"] = {"falsifier_4_whole_period": first, "falsifier_4_months_from_2019": second,
                      "falsified_abroad": None if first is None or second is None
                      else bool(first or second),
                      "reading": "not falsified abroad is no confirmation (survivors only)"}
    return out


def run_industries(panel, pre, table: pd.DataFrame, *, team: str) -> dict:
    priors = report.priors_of(pre)
    ranks = rule.industry_table(panel.extra["returns"], table, priors)
    ranks = ranks[(ranks.index >= panel.eval_start) & (ranks.index <= panel.eval_end)]
    out: dict = {"period": [report.day_text(ranks.index[0]), report.day_text(ranks.index[-1])],
                 "months": len(ranks), "industries_median": float(ranks["n"].median()),
                 "weights_dated": report.day_text(table.index[0]),
                 "learned": report.mean_block(ranks["learned"]),
                 "mom": report.mean_block(ranks["mom"]),
                 "learned_minus_mom": report.mean_block(ranks["learned"] - ranks["mom"]),
                 "note": ("context only: other objects, weights from later years, lag 0; "
                          "industries continue where stocks reverse, so it cannot falsify")}
    if panel.kind != "synthetic":
        info = engine.RunInfo(team=team, candidate=report.CANDIDATE,
                              hypothesis_id="R2_industries", purpose="replication",
                              params={"grid": dict(pre.grid)},
                              note="rank correlations only, no return series")
        registry.record_many([(info, panel.dataset, (panel.eval_start, panel.eval_end), None)])
    return out


def smoke_test(pre, which: str) -> None:
    priors = report.priors_of(pre)
    us = report.made_up_us(last="2019-12-31")
    table = rule.us_books(us, priors, report.BENCH_MADE_UP)[1]["tables"]["prior"]
    with tempfile.TemporaryDirectory() as tmp:
        if which == "foreign":
            panel = parent.made_up_foreign(end="2012-12-31")
            shifted = table.set_axis(table.index - pd.DateOffset(years=5))
            out = run_foreign(panel, pre, shifted, team="smoke", later="2011-01-03",
                              save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
            bad = out["books"]["errors"]
        else:
            out, bad = run_industries(made_up_industries(), pre, table, team="smoke"), {}
        if bad:
            raise SystemExit(f"statistics fail on made-up data: {bad}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def made_up_industries(months: int = 400, seed: int = 0):
    index = pd.date_range("1927-07-31", periods=months, freq="ME")
    rng = np.random.default_rng(seed)
    returns = pd.DataFrame(rng.normal(0.01, 0.05, (months, 20)), index=index,
                           columns=[f"SYN{i}" for i in range(20)])
    returns.iloc[:60, 3] = np.nan
    raw = data.industry_frame(returns)
    return data_panel(raw, index)


def data_panel(raw: dict, index):
    from bench.panel import synthetic_panel
    return synthetic_panel(raw["prices"], raw["rf"], extra=raw["extra"], eval_start=index[12],
                           ppy=12)


def preflight(pre, which: str, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    one = {r.name: r for r in pre.replication}[SETS[which]]
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit(f"{SETS[which]} was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    dev = json.loads((folder / "result.json").read_text())
    if dev.get("stop_reading", {}).get("stop"):
        raise SystemExit("the development run stopped: the replication sets stay unread")
    if which == "foreign" and not (folder / "locked.json").exists():
        raise SystemExit("no locked.json: the foreign set needs the US fits to 2025, so the "
                         "locked period is read first; nothing read")
    if (folder / FILES[which]).exists():
        raise SystemExit(f"{FILES[which]} exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    smoke_test(pre, which)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=sorted(SETS), dest="which")
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...)")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    priors = report.priors_of(pre)
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(pre, args.which, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    name = SETS[args.which]
    source = "locked.json" if args.which == "foreign" else "result.json"
    table = weights_from_json(json.loads((folder / source).read_text())["weights"], priors)
    fetch = data.fetch_intl if args.which == "foreign" else data.fetch_industries
    panel = guard.replication_panel(report.CANDIDATE, args.hash, name, fetch, args.reader)
    if args.which == "foreign":
        out = run_foreign(panel, pre, table, team=args.reader,
                          save=lambda n, g: report.save_paths(private, "foreign", n, g))
    else:
        out = run_industries(panel, pre, table, team=args.reader)
    report.write_json(folder / FILES[args.which], {
        "id": report.CANDIDATE, "stage": f"replication {name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(json.dumps(report.rounded(out.get("verdict", {k: out[k] for k in ("learned", "mom")
                                                        if k in out}), 4), indent=1))
    print(f"numbers: {folder}")
    return out


if __name__ == "__main__":
    main()
