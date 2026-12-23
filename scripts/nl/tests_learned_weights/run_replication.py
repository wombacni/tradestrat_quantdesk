"""The one read of each replication set of learned_weights. FOR THE READER, who did not develop
the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights/run_replication.py --set foreign \\
        --reader "<name>" --hash <frozen sha256 of prereg/learned_weights.md> --check
    ... then the same without --check; then the same with --set osap

``foreign`` = ``five_foreign_indices_us_weights`` (FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60,
from 5 Jan 2009): ranks inside each country, the US weights of the latest fit dated on or before
each month end (taken from ``locked.json``, so the locked period is read first; nothing is fitted
abroad), monthly rank correlations per country and their mean, each feature's own sign, and the
books (a tenth of the eligible names, kept inside the best three tenths, each country one fifth,
10 bp a side, local call money). All five countries are filled on the first day after the month
ends on which every exchange is open.

``osap`` = ``osap_single_features_long_side`` (context only, reaches no criterion): per signal the
value-weighted long decile minus the mean of the ten deciles, whole series and after the paper's
sample; the registered series is the mean over the four signals. Gross, lag 0.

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
from bench.panel import synthetic_panel  # noqa: E402

from tests_learned_weights import data, report, rule  # noqa: E402

SETS = {"foreign": "five_foreign_indices_us_weights", "osap": "osap_single_features_long_side"}
FILES = {"foreign": "replication_foreign.json", "osap": "replication_osap.json"}


# -------------------------------------------------------------------------------- foreign
def run_foreign(panel, pre, table: pd.DataFrame, *, team: str, save=None) -> dict:
    """The readings of the foreign set in the registered order, then the books."""
    priors = report.priors_of(pre)
    books, parts = rule.foreign_books(panel, table, priors)
    tables = rule.foreign_tables(panel, parts, priors)
    inside = lambda t: t[(t.index >= panel.eval_start) & (t.index <= panel.eval_end)]  # noqa: E731
    pooled = inside(tables["pooled"])
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
                 "months": len(parts["months"]), "errors": {}}
    report.attempt(out, "forecast_correlation_with_composite", lambda: {
        code: {k: float(v) for k, v in rule.forecast_correlations(
            market, parts["scored"][code], priors).mean().items()}
        for code, market in parts["markets"].items()})
    report.attempt(out, "eligible_names_median", lambda: {
        code: float(np.median([len(c.cols) for c, _ in parts["scored"][code]]))
        for code in parts["markets"]})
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
    costs = engine.Costs(bps=float(rule.FOREIGN["cost_bps"]))
    ran = report.run_books(panel, books, pre, team=team, purpose="replication",
                           other_purpose="replication", costs=costs,
                           delisting=report.foreign_delisting(panel), on_result=save,
                           note="US weights, nothing fitted abroad; T-bill = mean call money")
    out["books"] = report.book_block(ran, panel.ppy)
    ended = sum(len(report.delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    out["books"]["series_that_ended_while_held"] = ended
    if ended:
        beside = report.run_beside(panel, books, pre, team=team, purpose="replication",
                                   costs=costs, on_result=save)
        report.attempt(out["books"], "headline_with_delisting_at_zero",
                       lambda: report.path_block(beside.daily, panel.ppy))
    head = ran["grid"].average.daily
    report.attempt(out, "criterion_6", lambda: {
        "t_mean_excess": stats.mean_t(head["excess"], ppy=panel.ppy)["t"],
        "t_mean_net_minus_equal_weight": stats.mean_t(
            head["net"] - ran[rule.EQUAL].daily["net"], ppy=panel.ppy)["t"]})
    ranks = out.get("rank_correlations", {})
    if "learned" in ranks:
        out["verdict"] = {
            "falsified_learned_not_positive_abroad": not ranks["learned"]["mean"] > 0,
            "difference_positive_abroad": bool(ranks["learned_minus_composite"]["mean"] > 0),
            "learned": ranks["learned"]["mean"], "composite": ranks[rule.COMPOSITE]["mean"],
            "difference": ranks["learned_minus_composite"]["mean"],
            "t_difference": ranks["learned_minus_composite"]["t"]}
    return out


def made_up_foreign(seed: int = 0, end: str = "2012-12-31"):
    """A synthetic foreign panel through ``data.assemble_intl`` (instrument names with SYN)."""
    rng = np.random.default_rng(seed)
    full = pd.bdate_range("2006-01-02", "2013-06-28")
    parts = {}
    for k, code in enumerate(rule.FOREIGN["countries"]):
        closed = set(full[rng.random(len(full)) < 0.02])
        closed.add(pd.Timestamp("2009-01-02") + pd.Timedelta(days=k))
        own_full = pd.DatetimeIndex([d for d in full if d not in closed])
        own = own_full[own_full <= end]
        n = 25 + 5 * k
        names = [f"T{j:02d}.{code}" for j in range(n)]
        returns = rng.normal(0.0003, 0.015, (len(own), n))
        close = pd.DataFrame(50.0 * np.cumprod(1.0 + returns, axis=0), index=own, columns=names)
        close.iloc[700:740, 0] = np.nan                       # a hole of 40 sessions
        close.iloc[1500:, 1] = np.nan                         # a series that ends
        volume = pd.DataFrame(1e6, index=own, columns=names)
        volume.iloc[:, 2] = np.nan                            # never a volume: not eligible
        spells = pd.DataFrame({"ticker": names, "start": pd.Timestamp("2008-01-02"),
                               "end": pd.NaT})
        spells.loc[3, "end"] = pd.Timestamp("2010-06-01")
        parts[code] = {"close": close, "volume": volume, "spells": spells, "calendar": own,
                       "full_calendar": own_full, "cash": pd.Series(0.0001, index=own)}
    holes = pd.DataFrame({"ticker": ["T01.GB"], "country": ["GB"],
                          "last_bar": [parts["GB"]["close"].index[1499]],
                          "first_bar": [pd.NaT], "class": ["failure"]})
    raw = data.assemble_intl(parts, holes, end)
    rename = {c: "SYN" + c for c in raw["prices"].columns}
    extra = dict(raw["extra"])
    for key in ("volume", "member"):
        extra[key] = extra[key].rename(columns=rename)
    extra["country"] = extra["country"].rename(index=rename)
    return synthetic_panel(raw["prices"].rename(columns=rename), raw["rf"], extra=extra,
                           eval_start="2009-01-05")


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
        block["from_2006"] = report.mean_block(gap[gap.index.year >= 2006])
        out["signals"][name] = block
    out["note"] = ("no published portfolio exists for MA200 or for the learned mix; OSAP's "
                   "volatility uses one month of daily data; this set reaches no criterion")
    return out


def made_up_osap(months: int = 240, seed: int = 0):
    index = pd.date_range("1990-01-31", periods=months, freq="ME")
    ports = [f"{i:02d}" for i in range(1, 11)]
    rng = np.random.default_rng(seed)
    tables = {s: pd.DataFrame(rng.normal(0.008, 0.04, (months, 10)), index=index, columns=ports)
              for s in data.OSAP["signals"]}
    levels = data.osap_levels(data.osap_returns(tables)).add_prefix("SYN")
    return synthetic_panel(levels, pd.Series(0.0, index=levels.index),
                           eval_start=levels.index[1], ppy=12)


# ------------------------------------------------------------------------------ the runner
def smoke_test(pre, which: str) -> None:
    """The whole path of one set on made-up data."""
    with tempfile.TemporaryDirectory() as tmp:
        if which == "foreign":
            us = report.made_up_us(low_vol_premium=0.001, last="2012-12-31")
            table = rule.us_books(us, report.priors_of(pre), report.MADE_UP_BENCH)[1]["table"]
            out = run_foreign(made_up_foreign(), pre, table, team="smoke",
                              save=lambda n, g: report.save_paths(Path(tmp), "smoke", n, g))
            bad = {**out["errors"], **out["books"]["errors"]}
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
        "id": report.CANDIDATE, "stage": f"replication {name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(json.dumps(report.rounded(out.get("verdict", out.get("signals", {})), 4), indent=1,
                     default=str)[:3000])
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
