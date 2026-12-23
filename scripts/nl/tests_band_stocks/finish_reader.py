"""Reader's finishing step for band_stocks: result_tier.json and the site record, from the SAVED
daily paths and trade logs of the development run, the locked read and the replication. No price
is read and nothing is run a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_band_stocks/finish_reader.py [--record]

Written by the reader after the reads (23 Dec 2026); not part of the frozen code.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, prereg, record, registry, stats, tier, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_band_stocks import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = data.ID
NUMBERS = report.results_dir()
SLOTS = report.GRID["slots"]
NAME = "Noise-band intraday trend on Nasdaq-100 stocks"
UNIVERSE = "Nasdaq-100 members of the day, at most 5 to 40 held at once"
EXECUTION = ("Decided every 30 minutes on minute bars complete at that time, filled at the next "
             "minute's close; sold in the closing auction.")


def saved(name: str, kind: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}_{kind}.parquet")


def path_of(name: str, kind: str, pre) -> validate.Headline:
    daily = saved(name, "daily")
    trades = saved(name, "trades")
    cells = trades["slots"].nunique()
    per = trades.groupby("date")
    exposure = per["exposure"].sum().reindex(daily.index, fill_value=0.0) / cells
    held = per["minutes_share"].sum().reindex(daily.index, fill_value=0.0) / cells
    traded = per["traded"].sum().reindex(daily.index, fill_value=0.0) / cells
    rf, x, gross = daily["rf"], daily["headline"], daily["gross"]
    cost = gross - x
    if not np.allclose(cost, traded * report.BASE, atol=1e-12):
        raise ValueError("cost of the saved path is not the traded value times the base rate")
    frame = pd.DataFrame({
        "net": rf + x, "net_2x": rf + daily["headline__2x"], "gross": rf + gross, "excess": x,
        "excess_2x": daily["headline__2x"], "rf": rf, "exposure": exposure, "n_pos": held,
        "turnover": traded, "cost": cost, "pre": rf + gross,
    })[list(validate.DAILY_COLUMNS)]
    settings = {"lag": 1, "cash": pre.cash, "ppy": 252, "bps": pre.costs["bps"],
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": kind,
                "execution": None, "eval_start": str(daily.index[0].date()),
                "eval_end": str(daily.index[-1].date())}
    return validate.Headline("grid_average", frame, None, settings, pre.dataset, 252, 1,
                             CANDIDATE)


def qqq_total(name: str) -> pd.Series:
    daily = saved(name, "daily")
    return (daily["qqq_buy_and_hold"] + daily["rf"]).rename("QQQ")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, _ = prereg.require_frozen(CANDIDATE)
    lk = json.loads((NUMBERS / "result_locked.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{data.SET_REP}.json").read_text())
    head, locked = path_of("dev", "dev", pre), path_of("locked", "locked", pre)

    x = head.daily["excess"]
    interval = stats.bootstrap_sharpe(x, seed=0)
    trials = (registry.own_trial_sharpes("intraday_band")
              + registry.own_trial_sharpes(CANDIDATE))
    n_own = registry.own_trials("intraday_band") + registry.own_trials(CANDIDATE)
    cells = saved("dev", "daily")[[f"cell_{s}" for s in SLOTS]]
    by_cell = [float(cells[c].mean() / cells[c].std() * 252 ** 0.5) for c in cells]
    whole = saved("dev", "daily")["whole_shares"]
    rep_x = saved(data.SET_REP, "daily")["headline"]
    bench = qqq_total("dev")
    inputs = tier.TierInputs(
        candidate=CANDIDATE, role=pre.role, has_published_evidence=True, needs_factors=False,
        n_cells=len(SLOTS), prior_confirmed=True, tradable_declared=True, lag=1,
        sharpe=interval["sharpe"], sharpe_lo=interval["lo"], sharpe_hi=interval["hi"],
        sharpe_2x=float(head.daily["excess_2x"].mean() / head.daily["excess_2x"].std()
                        * 252 ** 0.5),
        alpha_t_benchmark=stats.newey_west_alpha(x, bench - head.daily["rf"])["t_alpha"],
        alpha_t_needed=pre.alpha_t,
        dsr=stats.dsr(x, trial_sharpes=trials, n_trials=n_own, ppy=252)["dsr"], n_trials=n_own,
        pbo_gate=False, locked_sharpe=lk["rows"]["headline"]["base"]["sharpe"], locked_reads=1,
        replications=(tier.Replicated(data.SET_REP, rep["rows"]["headline"]["base"]["sharpe"],
                                      stats.mean_t(rep_x, ppy=252)["t"], True),),
        plateau_share=validate.plateau_share(by_cell),
        total_excess=float(np.prod(1 + x.to_numpy()) - 1),
        year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, tier.BEST_DAYS)["total_without"],
        whole_share_sharpe=float(whole.mean() / whole.std() * 252 ** 0.5),
        max_tier=pre.max_tier)
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench)
    fired = lk["falsifiers"]
    report.write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declaration by the reader; the published source tested the "
                  "S&P 500 fund, not single stocks.",
                  "Criterion 9 not claimed: the reader's own loop reproduced the development "
                  "paths, but was written after reading the code."]}), overwrite=True)
    print(check["tier"], check["failed"], check["missing"], fired, p_value["p"])
    for c in check["criteria"].values():
        print(c["sentence"])
    if args.record:
        write_record(pre, head, locked, inputs, check, p_value, lk, rep, fired)


def write_record(pre, head, locked, inputs, check, p_value, lk, rep, fired) -> None:
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": [k for k, v in fired.items() if v],
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    bench = pd.concat([qqq_total("dev"), qqq_total("locked")])
    rows = lk["rows"]
    zero = lk["diagnostics"]["break_even"]["zero"]["bp_per_side"]
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN, name=NAME,
        verdict="lags_benchmark",
        verdict_text=(
            "Buying Nasdaq-100 stocks that leave their usual range during the day and selling at "
            "the close lost money after costs: it trades so much that the small move it captures "
            "pays only a fraction of the assumed cost."),
        universe=UNIVERSE, benchmark="QQQ",
        data_source="Licensed 1-minute trade bars and auction prices (Databento), Nasdaq-100 "
                    "membership, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_band_stocks/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the parent rule read these years on SPY and QQQ and the paper's sample "
            "runs to April 2024.",
            "Fills are a minute's last trade without quotes; delayed fills let gross exposure "
            "pass the stated 1.5 for short moments.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True, locked=locked,
        benchmark_returns=bench, statistics_only=True,
        caveats=[
            f"Tier {check['tier']} (cap B). Excess Sharpe {inputs.sharpe:.2f} in May 2018 to "
            f"2022 and {inputs.locked_sharpe:.2f} from 2023, after 2 bp a side.",
            f"Before costs {rows['gross']['base']['mean_excess_ann']:.1%} a year from 2023; the "
            f"break-even cost is {zero:.2f} bp a side.",
            f"IWM and DIA 2018 to 2026: Sharpe {rep['rows']['headline']['base']['sharpe']:.2f} "
            "after 1 bp a side.",
        ],
        stage="retired", family="sessions", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": lk["reader"],
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    for name in ("summary.json", "meta.json"):  # the record's lag text means daily closes
        path = folder / name
        obj = json.loads(path.read_text())
        obj["execution"] = EXECUTION
        path.write_text(json.dumps(obj, indent=1) + "\n")
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
