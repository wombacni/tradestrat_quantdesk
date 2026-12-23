"""Reader's finishing step for orb_in_play: result_tier.json and the site record, from the SAVED
daily paths and trades of the three runs and their JSON files. No market data is read and nothing
is run a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_orb_in_play/finish_reader.py [--record]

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
from tests_orb_in_play import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = data.ID
NAME = "Opening-range breakout on busy Nasdaq-100 members"
READER = "reader orb_in_play, Sonnet"
NUMBERS = report.results_dir()
EXECUTION = ("Stocks chosen at 9:35 by opening volume; bought at the close of the minute after "
             "the first break of the opening range, stopped at 0.10 ATR, sold at the closing "
             "cross at the latest.")
UNIVERSE = "Nasdaq-100 members on the day, delisted ones included"


def saved(stage: str, kind: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{stage}_{kind}.parquet")


def path_of(kind: str, pre) -> validate.Headline:
    daily = saved(kind, "daily")
    trades = saved(kind, "trades").reset_index()
    cells = len(pre.grid["max_names"]) * len(pre.grid["min_rel_volume"])
    n_pos = trades.groupby("date").size().reindex(daily.index).fillna(0) / cells
    rf, x, gross = daily["rf"], daily["headline"], daily["gross"]
    rate = pre.costs["bps"] / 1e4
    frame = pd.DataFrame({
        "net": rf + x, "net_2x": rf + daily["headline__2x"], "gross": rf + gross, "excess": x,
        "excess_2x": daily["headline__2x"], "rf": rf, "exposure": daily["exposure"],
        "n_pos": n_pos, "turnover": (gross - x) / rate, "cost": gross - x, "pre": rf + gross,
    })[list(validate.DAILY_COLUMNS)]
    settings = {"lag": 1, "cash": pre.cash, "ppy": 252, "bps": pre.costs["bps"],
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": kind,
                "execution": None, "eval_start": str(daily.index[0].date()),
                "eval_end": str(daily.index[-1].date())}
    return validate.Headline("grid_average", frame, None, settings, pre.dataset, 252, 1,
                             CANDIDATE)


def spy_total(stage: str) -> pd.Series:
    daily = saved(stage, "daily")
    return (daily["spy"] + daily["rf"]).rename("SPY")


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std() * 252 ** 0.5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, _ = prereg.require_frozen(CANDIDATE)
    lk = json.loads((NUMBERS / "result_locked.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{data.SET_FUNDS}.json").read_text())
    head, locked = path_of("dev", pre), path_of("locked", pre)

    dev = saved("dev", "daily")
    x = dev["headline"]
    interval = stats.bootstrap_sharpe(x, seed=0)
    n_own = registry.own_trials(CANDIDATE)
    cells = [c for c in dev.columns if c.startswith("cell_") and not c.endswith("__2x")]
    rep_x = saved("replication", "daily")["headline"]
    bench = spy_total("dev")
    inputs = tier.TierInputs(
        candidate=CANDIDATE, role=pre.role, has_published_evidence=True, needs_factors=False,
        n_cells=len(cells), prior_confirmed=True, tradable_declared=True, lag=1,
        sharpe=interval["sharpe"], sharpe_lo=interval["lo"], sharpe_hi=interval["hi"],
        sharpe_2x=sharpe(dev["headline__2x"]),
        alpha_t_benchmark=stats.newey_west_alpha(x, bench - dev["rf"])["t_alpha"],
        dsr=stats.dsr(x, trial_sharpes=registry.own_trial_sharpes(CANDIDATE), n_trials=n_own,
                      ppy=252)["dsr"], n_trials=n_own, pbo_gate=False,
        locked_sharpe=lk["rows"]["headline"]["base"]["sharpe"], locked_reads=1,
        replications=(tier.Replicated(data.SET_FUNDS, rep["rows"]["headline"]["base"]["sharpe"],
                                      stats.mean_t(rep_x, ppy=252)["t"], True),),
        plateau_share=validate.plateau_share([sharpe(dev[c]) for c in cells]),
        total_excess=float(np.prod(1 + x.to_numpy()) - 1),
        year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, tier.BEST_DAYS)["total_without"],
        whole_share_sharpe=sharpe(dev["whole_shares"]), max_tier=pre.max_tier)
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench)
    fired = lk["falsifiers"]
    report.write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declaration by the reader.",
                  "Criterion 9 not claimed: the reader recomputed the development rows with its "
                  "own fill loop, after reading the code."]}), overwrite=True)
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
    bench = pd.concat([spy_total("dev"), spy_total("locked")])
    base, double = (lk["rows"]["headline"][k] for k in ("base", "double_cost"))
    funds = rep["rows"]["headline"]["base"]
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN, name=NAME,
        verdict="inconclusive",
        verdict_text=(
            "Buying the first break of the busiest openings lost money from 2018 to 2022 and "
            "earned a little over T-bills from 2023, far less than the market, and nothing at "
            "double cost."),
        universe=UNIVERSE, benchmark="SPY",
        data_source="Local research store: 1-minute bars with volume and cross prices of "
                    "Nasdaq-100 members (Databento, Nasdaq prints), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_orb_in_play/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the daily returns of these stocks were read to 2026.",
            "No quotes: the spread after the open may be above the 2 bp a side charged.",
            "Volume is that of one exchange, not the whole tape.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True, locked=locked,
        benchmark_returns=bench, statistics_only=True,
        caveats=[
            f"Tier {check['tier']} (cap B). Sharpe {inputs.sharpe:.2f} in 2018 to 2022 and "
            f"{inputs.locked_sharpe:.2f} from 2023, after 2 bp a side.",
            f"From 2023 the excess return was {base['mean_excess_ann']:+.1%} a year, "
            f"{double['mean_excess_ann']:+.1%} at double cost.",
            f"IWM and DIA 2018 to 2026: Sharpe {funds['sharpe']:.2f}.",
            "The fill decides: resting stop orders look much better, but that figure charges no "
            "slippage and is an upper bound.",
        ],
        stage="research", family="sessions", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    for name in ("summary.json", "meta.json"):  # the record's lag text means daily closes
        path = folder / name
        obj = json.loads(path.read_text())
        obj["execution"] = EXECUTION
        path.write_text(json.dumps(obj, indent=1) + "\n")
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
