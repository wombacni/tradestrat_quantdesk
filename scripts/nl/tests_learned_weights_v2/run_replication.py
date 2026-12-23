"""The one read of each replication set of learned_weights_v2. FOR THE READER, who did not
develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights_v2/run_replication.py --set foreign \\
        --reader "<name>" --hash <frozen sha256 of prereg/learned_weights_v2.md> --check
    ... then the same without --check; then the same with --set osap

``foreign`` = ``five_foreign_indices_us_weights``: the parent's set and code (ranks inside each
country, the US weights of the latest fit dated on or before each month end, taken from
``locked.json``; nothing fitted abroad; all five countries filled on the first day after the month
ends on which every exchange is open). Added here: the readings for the whole period AND for the
months from 2019, falsifier 4 on both (the difference learned minus composite or the learned
forecast's own rank correlation not positive in either), and per metric the sign of the US weight
in force beside the sign of the metric's own rank correlation abroad. The set is a panel of
survivors and favours a learner that buys weakness: it can falsify, it cannot confirm.

``osap`` = ``osap_single_features_long_side`` (context only, reaches no criterion): per signal the
value-weighted long decile minus the mean of the ten deciles, whole series, after the paper's
sample, and for 2006 to 2018 and 2019 to 2025 (complete US history with the companies that
failed); the registered series is the mean over the four signals. Gross, lag 0.

Neither set is read if the development run stopped at the first falsifier. ``--check`` reads
nothing. Registry purpose of every row: replication.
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
from tests_learned_weights import run_replication as parent  # noqa: E402

from tests_learned_weights_v2 import data, report, rule  # noqa: E402

SETS, FILES = parent.SETS, parent.FILES
FROM = pd.Timestamp(rule.CONFIG["foreign_from"])
made_up_foreign, made_up_osap = parent.made_up_foreign, parent.made_up_osap


# -------------------------------------------------------------------------------- foreign
def weight_signs(parts: dict, table: pd.DataFrame, priors, features: pd.DataFrame) -> dict:
    """Per metric: the share of the foreign months in which the US weight in force is negative
    (each cell), beside the metric's own mean rank correlation with realised returns abroad
    (published sign; pooled over the five countries). ``agree``: the least-shrunk cell's weight
    is negative in most months exactly when the metric's own correlation abroad is negative."""
    market = next(iter(parts["markets"].values()))
    days = [market.days[c.row] for c, _ in next(iter(parts["scored"].values()))]
    rows = [rule.base.latest_weights(table, day) for day in days]
    rows = [r for r in rows if r is not None]
    out = {}
    for k, name in enumerate(rule.NAMES):
        negative = {str(m): float(np.mean([r[m].reindex(rule.NAMES).to_numpy()[k] < 0
                                           for r in rows])) for m in priors} if rows else {}
        own = float(features[name].mean()) if len(features) else float("nan")
        first = negative.get(str(priors[0]))
        out[name] = {"share_of_months_us_weight_negative": negative,
                     "own_rank_correlation_abroad": own,
                     "agree": None if first is None or not np.isfinite(own)
                     else bool((first > 0.5) == (own < 0))}
    out["agreeing_metrics"] = int(sum(bool(v["agree"]) for v in out.values()))
    return out


def window_block(tables: dict, priors, inside) -> dict:
    """Readings 2 and 4 of one window: pooled and per country."""
    pooled = inside(tables["pooled"])
    out: dict = {"errors": {}}
    report.attempt(out, "rank_correlations", lambda: report.rank_block(pooled, priors))
    report.attempt(out, "by_country", lambda: {
        code: {"learned": float(inside(t)["learned"].mean()),
               rule.COMPOSITE: float(inside(t)[rule.COMPOSITE].mean()),
               "learned_minus_composite": report.mean_block(
                   inside(t)["learned"] - inside(t)[rule.COMPOSITE])}
        for code, t in tables["by_country"].items()})
    report.attempt(out, "feature_signs", lambda: report.feature_signs(
        {**tables, "pooled_features": inside(tables["pooled_features"]),
         "features": {c: inside(t) for c, t in tables["features"].items()}}))
    return out


def falsified(block: dict) -> bool | None:
    ranks = block.get("rank_correlations", {})
    if "learned_minus_composite" not in ranks:
        return None
    return not (ranks["learned_minus_composite"]["mean"] > 0 and ranks["learned"]["mean"] > 0)


def run_foreign(panel, pre, table: pd.DataFrame, *, team: str, save=None,
                later=FROM) -> dict:
    """The readings of the foreign set in the registered order, then the books."""
    priors = report.priors_of(pre)
    books, parts = rule.base.foreign_books(panel, table, priors)
    tables = rule.base.foreign_tables(panel, parts, priors)
    whole = lambda t: t[(t.index >= panel.eval_start) & (t.index <= panel.eval_end)]  # noqa: E731
    late = lambda t: whole(t)[whole(t).index >= pd.Timestamp(later)]                 # noqa: E731
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
                 "months": len(parts["months"]), "errors": {},
                 "label": "a panel of survivors: it can falsify, it cannot confirm"}
    report.attempt(out, "forecast_correlation_with_composite", lambda: {
        code: {k: float(v) for k, v in rule.base.forecast_correlations(
            market, parts["scored"][code], priors).mean().items()}
        for code, market in parts["markets"].items()})
    report.attempt(out, "eligible_names_median", lambda: {
        code: float(np.median([len(c.cols) for c, _ in parts["scored"][code]]))
        for code in parts["markets"]})
    out["whole_period"] = window_block(tables, priors, whole)
    key = f"from_{pd.Timestamp(later).year}"
    out[key] = window_block(tables, priors, late)
    report.attempt(out, "weight_signs", lambda: weight_signs(
        parts, table, priors, whole(tables["pooled_features"])))
    costs = engine.Costs(bps=float(rule.base.FOREIGN["cost_bps"]))
    ran = report.run_books(panel, books, pre, team=team, purpose="replication",
                           other_purpose="replication", costs=costs,
                           delisting=report.foreign_delisting(panel), on_result=save,
                           note="US weights, nothing fitted abroad; T-bill = mean call money")
    out["books"] = report.book_block(ran, panel.ppy)
    out["books"]["series_that_ended_while_held"] = sum(
        len(report.delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    head = ran["grid"].average.daily
    report.attempt(out, "criterion_6", lambda: {
        "t_mean_excess": stats.mean_t(head["excess"], ppy=panel.ppy)["t"],
        "t_mean_net_minus_equal_weight": stats.mean_t(
            head["net"] - ran[rule.EQUAL].daily["net"], ppy=panel.ppy)["t"]})
    first, second = falsified(out["whole_period"]), falsified(out[key])
    brief = lambda b: {k: b.get("rank_correlations", {}).get(k, {}).get("mean")       # noqa: E731
                       for k in ("learned", rule.COMPOSITE, "learned_minus_composite")}
    out["verdict"] = {
        "falsifier_4_whole_period": first, "falsifier_4_months_from_2019": second,
        "falsified_abroad": None if first is None or second is None else bool(first or second),
        "whole_period": brief(out["whole_period"]),
        key: brief(out[key]),
        "reading": "not falsified abroad is no confirmation: the panel lacks delisted companies"}
    return out


# ----------------------------------------------------------------------------------- OSAP
def run_osap(panel, *, team: str, prefix: str = "") -> dict:
    """Per signal the long decile minus the mean of the ten, and their mean (the registered
    series); one registry row each."""
    returns = panel.prices.pct_change(fill_method=None).iloc[1:]
    returns = returns[(returns.index >= panel.eval_start) & (returns.index <= panel.eval_end)]
    out: dict = {"period": [report.day_text(returns.index[0]), report.day_text(returns.index[-1])],
                 "months": len(returns), "signals": {}, "errors": {}}
    note = ("OSAP value-weighted deciles: long decile minus the mean of the ten, gross, formed at "
            "the close they are bought at (lag 0); context only")
    pairs = {s: (f"{prefix}{s}", f"{prefix}{s}_mean", int(spec[1]))
             for s, spec in data.OSAP["signals"].items()}
    pairs["mean_of_the_four"] = (f"{prefix}long", f"{prefix}mean", None)
    for name, (long, mean, last_year) in pairs.items():
        gap = (returns[long] - returns[mean]).rename(name)
        info = engine.RunInfo(team=team, candidate=report.CANDIDATE,
                              hypothesis_id="R2_osap_long_side", purpose="replication",
                              params={"signal": name}, note="context only")
        got = series.run_series(panel, gap, info=info, lag=0, cash="zero", basis="excess",
                                note=note, register=panel.kind != "synthetic")
        block = {"whole": report.mean_block(gap),
                 "sharpe": stats.sharpe(got.daily["excess"], panel.ppy)["sharpe"]}
        if last_year is not None:
            block["paper_sample_ends"] = last_year
            block["after_the_sample"] = report.mean_block(gap[gap.index.year > last_year])
        for first, last in rule.CONFIG["osap_windows"]:
            years = (gap.index.year >= int(first)) & (gap.index.year <= int(last))
            block[f"{first}_to_{last}"] = report.mean_block(gap[years])
        out["signals"][name] = block
    out["note"] = ("positive = the published sign holds on the long side. A sign that holds here "
                   "in 2006 to 2018 while the member panel reverses it points to the missing "
                   "companies or to large stocks; this set cannot tell these apart. No portfolio "
                   "exists for MA200; OSAP's volatility uses one month of daily data; the set "
                   "reaches no criterion")
    return out


# ------------------------------------------------------------------------------ the runner
def smoke_test(pre, which: str) -> None:
    """The whole path of one set on made-up data."""
    with tempfile.TemporaryDirectory() as tmp:
        if which == "foreign":
            us = report.made_up_us(reversed_premium=0.001, last="2012-12-31")
            table = rule.us_books(us, report.priors_of(pre), report.MADE_UP_BENCH)[1]["table"]
            out = run_foreign(made_up_foreign(), pre, table, team="smoke", later="2011-01-03",
                              save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
            bad = {**out["errors"], **out["books"]["errors"], **out["whole_period"]["errors"]}
        else:
            out = run_osap(made_up_osap(), team="smoke", prefix="SYN")
            bad = out["errors"]
        if bad:
            raise SystemExit(f"statistics fail on made-up data: {bad}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(pre, which: str, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read."""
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
        raise SystemExit("the development run stopped at the first falsifier: the replication "
                         "sets stay unread")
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
    if args.which == "foreign":
        locked = json.loads((folder / "locked.json").read_text())
        table = report.table_from_json(locked["weights"], report.priors_of(pre))
        panel = guard.replication_panel(report.CANDIDATE, args.hash, name, data.fetch_intl,
                                        args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}")
        out = run_foreign(panel, pre, table, team=args.reader,
                          save=lambda n, g: report.save_paths(private, "foreign", n, g))
    else:
        panel = guard.replication_panel(report.CANDIDATE, args.hash, name, data.fetch_osap,
                                        args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}")
        out = run_osap(panel, team=args.reader)
    report.write_json(folder / FILES[args.which], {
        "id": report.CANDIDATE, "parent": report.PARENT, "stage": f"replication {name}",
        "reader": args.reader, "prereg_sha256": pre.sha256, "code": state, **out})
    print(json.dumps(report.rounded(out.get("verdict", out.get("signals", {})), 4), indent=1,
                     default=str)[:3000])
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
