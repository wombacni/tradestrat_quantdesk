"""The one read of each replication set of trend_factor. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_trend_factor/run_replication.py --set foreign \\
        --reader "<name>" --hash <frozen sha256 of prereg/trend_factor.md> --check
    ... then the same without --check; then the same with --set osap

``foreign`` = ``five_foreign_indices_us_weights`` (after run_locked.py: the monthly US
coefficients come from ``locked.json``; nothing is fitted abroad). Falsifier 4: the mean rank
correlation of the pooled forecast (mean of the two cells) with the pooled fill-to-fill returns,
local currency, is not positive. Per country and the mean over countries are reported beside it.
``osap`` = ``osap_trend_factor``. Falsifier 5: the value-weighted best decile does not beat the
mean of the ten over 2015 to 2025. Beside it quintile 5 minus the mean of five of the portfolios
screened at NYSE size 20%. Gross, lag 0.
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
from bench import engine, guard, prereg, series, stats  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_learned_weights import run_replication as parent_run  # noqa: E402

from tests_trend_factor import data, report, rule  # noqa: E402

SETS = {"foreign": "five_foreign_indices_us_weights", "osap": "osap_trend_factor"}
FILES = {"foreign": "replication_foreign.json", "osap": "replication_osap.json"}
made_up_foreign = parent_run.made_up_foreign


def table_from_json(by_day: dict) -> pd.DataFrame:
    rows = {pd.Timestamp(day): {(cell, int(lag)): float(v) for cell, row in cells.items()
                                for lag, v in row.items()} for day, cells in by_day.items()}
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["cell", "lag"])
    return out


# -------------------------------------------------------------------------------- foreign
def foreign_tables(panel, model: dict) -> tuple[pd.DataFrame, dict]:
    """The pooled monthly table and one per country, dated by the day the return ends."""
    ends = panel.prices.index[[fill for _, fill in model["months"]]]
    pooled, by_country = {}, {}
    for k, got in enumerate(model["realised"]):
        month, day = model["scored"][k], ends[k + 1]
        pooled[day] = report.one_month(month["score"], got)
        for code in np.unique(month["country"]):
            at = month["country"] == code
            by_country.setdefault(str(code), {})[day] = report.one_month(
                {n: s[at] for n, s in month["score"].items()}, got[at])
    frame = lambda rows: pd.DataFrame.from_dict(rows, orient="index")       # noqa: E731
    inside = lambda t: t[(t.index >= panel.eval_start) & (t.index <= panel.eval_end)]  # noqa: E731
    return inside(frame(pooled)), {c: inside(frame(r)) for c, r in by_country.items()}


def run_foreign(panel, pre, coefs: pd.DataFrame, *, team: str, save=None) -> dict:
    model = rule.foreign_model(panel, coefs)
    pooled, by_country = foreign_tables(panel, model)
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
                 "months": len(model["months"]), "errors": {},
                 "label": "a panel of survivors: it can falsify, it cannot confirm",
                 "eligible_median": float(np.median([len(m["cols"]) for m in model["scored"]]))}
    report.attempt(out, "rank_correlations", lambda: report.rank_block(pooled))
    report.attempt(out, "by_country", lambda: {
        c: {n: report.mean_block(t[n]) for n in ("forecast", *rule.CELLS, rule.MOM)}
        for c, t in by_country.items()})
    report.attempt(out, "mean_of_the_countries", lambda: report.mean_block(
        sum(t["forecast"] for t in by_country.values()) / len(by_country)))
    books = rule.foreign_books(panel, model)
    costs = engine.Costs(bps=float(rule.CONFIG["foreign_cost_bps"]))
    ran = report.run_books(panel, books, pre, team=team, purpose="replication",
                           other_purpose="replication", costs=costs,
                           index_bps=None, delisting=report.foreign_delisting(panel), save=save,
                           note="US coefficients, nothing fitted abroad; T-bill = mean call money")
    out["books"] = report.book_block(ran, panel.ppy)
    head = ran["grid"].average.daily
    report.attempt(out, "criterion_6", lambda: {
        "t_mean_excess": stats.mean_t(head["excess"], ppy=panel.ppy)["t"],
        "t_mean_net_minus_equal_weight": stats.mean_t(
            head["net"] - ran[rule.EQUAL].daily["net"], ppy=panel.ppy)["t"]})
    ranks = out.get("rank_correlations")
    out["verdict"] = {"falsifier_4": None if ranks is None else
                      not ranks["forecast"]["mean"] > 0,
                      "forecast_mean": None if ranks is None else ranks["forecast"]["mean"]}
    return out


# ----------------------------------------------------------------------------------- OSAP
def run_osap(panel, *, team: str, prefix: str = "") -> dict:
    returns = panel.prices.pct_change(fill_method=None).iloc[1:]
    returns = returns[(returns.index >= panel.eval_start) & (returns.index <= panel.eval_end)]
    out: dict = {"period": [report.day_text(returns.index[0]), report.day_text(returns.index[-1])],
                 "months": len(returns), "readings": {}}
    note = "OSAP TrendFactor, best portfolio minus the mean of all, gross, lag 0"
    pairs = {"value_weighted_decile_10": ("top", "mean10"),
             "screened_quintile_5": ("q5", "mean5")}
    first, last = (int(v) for v in rule.CONFIG["osap"]["falsifier_window"])
    for name, (long, mean) in pairs.items():
        gap = (returns[prefix + long] - returns[prefix + mean]).rename(name)
        info = engine.RunInfo(team=team, candidate=report.CANDIDATE,
                              hypothesis_id="R2_osap_trend_factor", purpose="replication",
                              params={"portfolio": name}, note=note)
        got = series.run_series(panel, gap, info=info, lag=0, cash="zero", basis="excess",
                                note=note, register=panel.kind != "synthetic")
        out["readings"][name] = {
            "whole": report.mean_block(gap),
            f"{first}_to_{last}": report.mean_block(gap[(gap.index.year >= first)
                                                        & (gap.index.year <= last)]),
            "sharpe": stats.sharpe(got.daily["excess"], panel.ppy)["sharpe"]}
    main_gap = out["readings"]["value_weighted_decile_10"][f"{first}_to_{last}"]["mean"]
    out["verdict"] = {"falsifier_5": None if main_gap is None else not main_gap > 0}
    return out


def made_up_osap(months: int = 144, seed: int = 0):
    rng = np.random.default_rng(seed)
    index = pd.date_range("2014-01-31", periods=months, freq="ME")
    table = lambda n: pd.DataFrame(rng.normal(0.008, 0.04, (months, n)), index=index,  # noqa: E731
                                   columns=[f"{i:02d}" for i in range(1, n + 1)])
    levels = data.parent.osap_levels(data.osap_returns(table(10), table(5))).add_prefix("SYN")
    return synthetic_panel(levels, pd.Series(0.0, index=levels.index),
                                       eval_start=levels.index[1], ppy=12)


# ------------------------------------------------------------------------------ the runner
def smoke_test(pre, which: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        if which == "foreign":
            us = report.made_up_trend(last="2012-12-31")
            _, model = rule.us_books(us, report.MADE_UP_BENCH)
            out = run_foreign(made_up_foreign(end="2012-12-31"), pre,
                              report.coefficient_table(model), team="smoke",
                              save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
            bad = {**out["errors"], **out["books"]["errors"]}
        else:
            out = run_osap(made_up_osap(), team="smoke", prefix="SYN")
            bad = {}
        if bad:
            raise SystemExit(f"statistics fail on made-up data: {bad}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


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
    if which == "foreign" and not (folder / "locked.json").exists():
        raise SystemExit("no locked.json: the foreign set needs the US coefficients to 2026, so "
                         "the locked period is read first; nothing read")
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
    state = preflight(pre, args.which, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    name = SETS[args.which]
    fetch = data.fetch_intl if args.which == "foreign" else data.fetch_osap
    coefs = None
    if args.which == "foreign":
        locked = json.loads((folder / "locked.json").read_text())
        coefs = table_from_json(locked["coefficients_by_decision_day"])
    panel = guard.replication_panel(report.CANDIDATE, args.hash, name, fetch, args.reader)
    print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    if args.which == "foreign":
        out = run_foreign(panel, pre, coefs, team=args.reader,
                          save=lambda n, g: report.save_paths(private, "foreign", n, g))
    else:
        out = run_osap(panel, team=args.reader)
    report.write_json(folder / FILES[args.which], {
        "id": report.CANDIDATE, "stage": f"replication {name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(json.dumps(report.rounded(out["verdict"], 4), indent=1, default=str))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
