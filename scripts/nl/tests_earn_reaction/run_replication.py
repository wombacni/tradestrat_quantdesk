"""The one read of the replication set ``osap_announcement_return`` of earn_reaction: the
published decile portfolios of the announcement return, September 1971 to December 2025. FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    <python> scripts/nl/tests_earn_reaction/run_replication.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/earn_reaction.md> --check
    ... then the same without --check

The reading (pre-registration, "Replication, exact"): decile 10 minus the mean of the ten
deciles, daily, the first three sessions of every month set to zero (lag 1), less 1.2% a year;
cells ``equal`` and ``value``, the average is the headline. Criterion 6 counts 1993 to 2025;
1971 to 1992 is the paper's sample (shown); 2011 to 2025 decides falsifier 3 (before cost).
Before any of it the weighting of the two daily tables is checked against the monthly tables on
1971 to 1992. Numbers: results/earn_reaction/replication.json.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry, series, stats  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_earn_reaction import data, report, rule  # noqa: E402

SET = "osap_announcement_return"
CFG = rule.CONFIG["osap"]
PORTS = [f"{k:02d}" for k in range(1, 11)]


def deciles(panel, cell: str, prefix: str = "") -> pd.DataFrame:
    """Daily returns of the ten deciles of one weighting, from the panel's levels."""
    cols = [prefix + data.osap_column(cell, port) for port in PORTS]
    out = panel.prices[cols].pct_change(fill_method=None).iloc[1:]
    if "known" in panel.extra:      # a hole inside a published series is no return of zero
        out = out.where(panel.extra["known"][cols].reindex(out.index) > 0)
    out.columns = PORTS
    return out


def weighting_check(panel, prefix: str = "") -> dict:
    """Which monthly table each daily table follows, on the paper's sample only: correlation of
    the monthly compounded top and bottom deciles with ``ports_decilesew`` and ``_vw``."""
    end = pd.Timestamp(CFG["paper_sample_end"])
    out = {}
    for cell in CFG["cells"]:
        daily = deciles(panel, cell, prefix).loc[:end, ["01", "10"]]
        monthly = (1.0 + daily).groupby(daily.index.to_period("M")).prod() - 1.0
        fit = {}
        for label, variant in CFG["check_against"].items():
            table = panel.extra[f"monthly_{CFG['signal']}_{variant}"].loc[:end, ["01", "10"]]
            table = table.set_axis(table.index.to_period("M"))
            both = monthly.index.intersection(table.index)[1:]     # first month may be partial
            a, b = monthly.loc[both], table.loc[both]
            fit[label] = {"months": len(both),
                          "correlation": float(np.corrcoef(a.to_numpy().ravel(),
                                                           b.to_numpy().ravel())[0, 1]),
                          "mean_abs_gap": float((a - b).abs().to_numpy().mean())}
        out[cell] = {**fit, "follows": max(fit, key=lambda k: fit[k]["correlation"])}
    out["as_registered"] = all(out[cell]["follows"] == cell for cell in CFG["cells"])
    return out


def window_stats(before: pd.Series, cost: pd.Series, ppy: int) -> dict:
    """Mean a year before and after the stated cost, Sharpe and Newey-West t (after cost)."""
    net = before - cost
    fit = stats.mean_t(net, ppy=ppy)
    return {"first": before.index[0], "last": before.index[-1], "n": len(before),
            "mean_before_cost_a_year": float(before.mean() * ppy),
            "mean_after_cost_a_year": float(net.mean() * ppy),
            "sharpe_after_cost": stats.sharpe(net, ppy)["sharpe"], "t_after_cost": fit["t"],
            "t_before_cost": stats.mean_t(before, ppy=ppy)["t"],
            "positive_before_cost": bool(before.mean() > 0)}


def windows(index: pd.DatetimeIndex, eval_start) -> dict:
    paper, late = pd.Timestamp(CFG["paper_sample_end"]), pd.Timestamp(CFG["survival_from"])
    return {"paper_sample_shown": (index[0], paper),
            "criterion_6_window": (pd.Timestamp(eval_start), index[-1]),
            "after_sample_to_2010": (pd.Timestamp(eval_start), late - pd.Timedelta(days=1)),
            "survival_from_2011": (late, index[-1])}


def by_window(before: pd.Series, cost: pd.Series, eval_start, ppy: int) -> dict:
    out = {}
    for name, (first, last) in windows(before.index, eval_start).items():
        part = before.loc[first:last]
        if len(part) > 2:
            out[name] = window_stats(part, cost.loc[first:last], ppy)
    return out


def monthly_row(table: pd.DataFrame, eval_start) -> dict:
    """A monthly table shown beside the headline: top portfolio minus the mean of all, lag 0."""
    ports = sorted(c for c in table.columns if c.isdigit())
    spread = (table[ports[-1]] - table[ports].mean(axis=1)).dropna()
    cost = pd.Series(CFG["cost_a_year"] / 12.0, index=spread.index)
    return {"portfolios": len(ports), "lag": 0, **by_window(spread, cost, eval_start, 12)}


def reading(panel, *, team: str, prefix: str = "") -> dict:
    """Everything the one read gives. Registry rows: the two cells (through the bench), and one
    row for every reading shown beside them."""
    ppy, real = panel.ppy, panel.kind != "synthetic"
    out: dict = {"window": [panel.eval_start, panel.eval_end], "errors": []}
    report.attempt(out, "weighting_check", lambda: weighting_check(panel, prefix))
    paths = {cell: rule.published_series(deciles(panel, cell, prefix)) for cell in CFG["cells"]}
    days = panel.prices.index[panel.prices.index >= panel.eval_start]
    keys = {cell: engine.combo_key({"weights": cell}) for cell in paths}
    info = engine.RunInfo(team=team, candidate=report.CANDIDATE, hypothesis_id="H1_replication",
                          purpose="replication", params={"set": SET})
    grid = series.run_series_grid(
        panel, pd.DataFrame({keys[c]: p.loc[days, "before_cost"] for c, p in paths.items()}),
        cost=pd.DataFrame({keys[c]: p.loc[days, "cost"] for c, p in paths.items()}),
        info=info, lag=1, cash="zero", basis="excess",
        note="published top decile minus the mean of the ten deciles, first three sessions of "
             "each month set to zero, less 1.2% a year")
    average = grid.average.daily
    boot = stats.bootstrap_sharpe(average["excess"], n_boot=report.N_BOOT, seed=report.SEED,
                                  ppy=ppy)
    out["criterion_6"] = {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"],
        "t": stats.mean_t(average["excess"], ppy=ppy)["t"],
        "mean_after_cost_a_year": float(average["excess"].mean() * ppy),
        "first": average.index[0], "last": average.index[-1], "n": len(average)}
    before = pd.DataFrame({c: p["before_cost"] for c, p in paths.items()})
    cost = pd.DataFrame({c: p["cost"] for c, p in paths.items()})
    out["headline_average"] = by_window(before.mean(axis=1), cost.mean(axis=1),
                                        panel.eval_start, ppy)
    out["cells"] = {c: by_window(before[c], cost[c], panel.eval_start, ppy) for c in paths}
    survival = out["headline_average"].get("survival_from_2011", {})
    out["falsifier_3_not_positive_from_2011_before_cost"] = \
        not survival.get("positive_before_cost", False)
    out["sessions_set_to_zero"] = int((~paths["equal"]["evaluated"]).sum())

    def register(hyp: str, params: dict, x: pd.Series, per_year: int, note: str) -> None:
        if real:
            registry.record_run(
                engine.RunInfo(team=team, candidate=report.CANDIDATE, hypothesis_id=hyp,
                               purpose="replication", params={"set": SET, **params}, note=note),
                panel.dataset, (x.index[0], x.index[-1]), engine.excess_sharpe(x, per_year))

    register("R_paper_sample", {"window": "paper_sample_shown"},
             (before.mean(axis=1) - cost.mean(axis=1)).loc[:CFG["paper_sample_end"]], ppy,
             "the paper's sample, shown only")
    beside = panel.extra.get("beside_daily")
    if beside is not None:
        def other():
            rows = {}
            for cell in CFG["cells"]:
                table = beside[[prefix + data.osap_column(cell, p) for p in PORTS]]
                path = rule.published_series(table.set_axis(PORTS, axis=1))
                rows[cell] = by_window(path["before_cost"], path["cost"], panel.eval_start, ppy)
                register("R_beside_daily", {"signal": CFG["beside"], "weights": cell},
                         (path["before_cost"] - path["cost"]).loc[panel.eval_start:], ppy,
                         "shown beside the headline")
            return rows
        report.attempt(out, f"beside_{CFG['beside']}", other)
    for key, table in panel.extra.items():
        if key.startswith("monthly_") and any(key.endswith(v) for v in CFG["monthly_rows"]):
            report.attempt(out, key, lambda t=table: monthly_row(t, panel.eval_start))
            if "error" not in out[key]:
                ports = sorted(c for c in table.columns if c.isdigit())
                spread = (table[ports[-1]] - table[ports].mean(axis=1)).dropna()
                register("R_monthly_lag0", {"table": key},
                         spread.loc[panel.eval_start:] - CFG["cost_a_year"] / 12.0, 12,
                         "monthly table, lag 0, shown beside the headline")
    out["grid"] = grid
    return out


def made_up_panel(seed: int = 0, premium: float = 0.0002):
    """Levels in the shape of :func:`data.fetch_osap`, with names that start with SYN."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("1988-01-04", "1999-12-31")
    cols = {}
    for cell in CFG["cells"]:
        market = rng.normal(0.0004, 0.01, len(index))
        for k, port in enumerate(PORTS):
            cols["SYN" + data.osap_column(cell, port)] = \
                market + rng.normal(premium * (k - 4.5) / 4.5, 0.004, len(index))
    returns = pd.DataFrame(cols, index=index)
    monthly = (1.0 + returns).groupby(index.to_period("M")).prod() - 1.0
    monthly.index = monthly.index.to_timestamp(how="end").normalize()
    extra = {"beside_daily": returns.iloc[::-1].set_axis(index)}
    for cell, variant in CFG["check_against"].items():
        table = monthly[["SYN" + data.osap_column(cell, p) for p in PORTS]].set_axis(PORTS, axis=1)
        extra[f"monthly_{CFG['signal']}_{variant}"] = table
    extra[f"monthly_{CFG['signal']}_{CFG['monthly_rows'][0]}"] = \
        extra[f"monthly_{CFG['signal']}_{CFG['check_against']['equal']}"][PORTS[:5]]
    prices = series.levels(returns.reindex(index.insert(0, index[0] - pd.offsets.BDay(1))))
    return synthetic_panel(prices, None, extra, eval_start="1993-01-04")


def smoke_test() -> None:
    out = reading(made_up_panel(), team="smoke", prefix="SYN")
    out.pop("grid")
    if out["errors"] or not out["weighting_check"]["as_registered"]:
        raise SystemExit(f"the reading fails on made-up data: {out['errors']}")
    with tempfile.TemporaryDirectory() as tmp:
        report.write_json(Path(tmp) / "smoke.json", out)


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
    folder = report.results_dir()
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not args.check:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the replication set was already read (locked_reads.csv): nothing read")
    if (folder / "replication.json").exists():
        raise SystemExit("replication.json exists already: nothing read")
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=folder):
        pass
    if not len(data.tbill_rates("1971-12-31")):
        raise SystemExit("the T-bill rates do not reach 1971: nothing read")
    smoke_test()
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, SET, data.fetch_osap,
                                    args.reader)
    out = reading(panel, team=args.reader)
    out.pop("grid")
    report.write_json(folder / "replication.json", {
        "id": report.CANDIDATE, "stage": "replication", "set": SET, "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    crit, check = out["criterion_6"], out.get("weighting_check", {})
    print(f"weighting as registered: {check.get('as_registered')}")
    print(f"criterion 6, {crit['first'].date()} to {crit['last'].date()}: Sharpe "
          f"{crit['sharpe']:.3f} ({crit['lo']:.3f} to {crit['hi']:.3f}), t {crit['t']:.2f}")
    print(f"falsifier 3 (not positive from 2011, before cost): "
          f"{out['falsifier_3_not_positive_from_2011_before_cost']}")
    print(f"numbers: {folder}")
    return out


if __name__ == "__main__":
    main()
