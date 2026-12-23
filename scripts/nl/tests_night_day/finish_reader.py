"""Reader's finishing step for night_day: result_tier.json and the site record, from the SAVED
daily paths of the three runs and their JSON files. No market data is read and nothing
is run a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_night_day/finish_reader.py [--record]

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
from tests_night_day import data, report  # noqa: E402
from tests_night_day.report import write_json  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = data.ID
NAME = "Nasdaq-100 momentum winners held only overnight"
READER = "reader night_day, Sonnet"
NUMBERS = report.results_dir()
EXECUTION = ("Ranked on closes through the day before the month end; bought each day at "
             "the closing auction (order sized on the 15:48 price), sold at the next "
             "opening auction.")
UNIVERSE = "Nasdaq-100 members as of each monthly decision, best 5, 10 and 20 by 12-1 momentum"
STOCKS = (5 + 10 + 20) / 3


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(data.private_dir() / f"{name}_daily.parquet")


def path_of(kind: str, pre) -> validate.Headline:
    """The night headline as the bench's path. The night form earns no interest, so
    cost = excess - excess at double cost and gross = excess + cost + T-bill."""
    daily = saved(kind)
    rf, x, double = daily["rf"], daily["night"], daily["night__2x"]
    cost = x - double
    rate = pre.costs["bps"] / 1e4
    frame = pd.DataFrame({
        "net": rf + x, "net_2x": rf + double, "gross": rf + x + cost, "excess": x,
        "excess_2x": double, "rf": rf, "exposure": 1.0, "n_pos": STOCKS,
        "turnover": cost / rate, "cost": cost, "pre": rf + x + cost,
    })[list(validate.DAILY_COLUMNS)]
    settings = {"lag": 1, "cash": pre.cash, "ppy": 252, "bps": pre.costs["bps"],
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": kind,
                "execution": None, "eval_start": str(daily.index[0].date()),
                "eval_end": str(daily.index[-1].date())}
    return validate.Headline("grid_average", frame, None, settings, pre.dataset, 252, 1,
                             CANDIDATE)


def qqq_total(stage: str) -> pd.Series:
    daily = saved(stage)
    return (daily["qqq"] + daily["rf"]).rename("QQQ")


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std() * 252 ** 0.5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, _ = prereg.require_frozen(CANDIDATE)
    lk = json.loads((NUMBERS / "result_locked.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{data.SET_OPENS}.json").read_text())
    head, locked = path_of("dev", pre), path_of("locked", pre)

    dev = saved("dev")
    x = dev["night"]
    interval = stats.bootstrap_sharpe(x, seed=0)
    n_own = registry.own_trials(CANDIDATE)
    cells = [f"night_{n}" for n in pre.grid["names"]]
    rep_x = saved(data.SET_OPENS)["night"]
    bench = qqq_total("dev")
    inputs = tier.TierInputs(
        candidate=CANDIDATE, role=pre.role, has_published_evidence=True, needs_factors=False,
        n_cells=len(cells), prior_confirmed=True, tradable_declared=True, lag=1,
        sharpe=interval["sharpe"], sharpe_lo=interval["lo"], sharpe_hi=interval["hi"],
        sharpe_2x=sharpe(dev["night__2x"]),
        alpha_t_benchmark=stats.newey_west_alpha(x, bench - dev["rf"])["t_alpha"],
        dsr=stats.dsr(x, trial_sharpes=registry.own_trial_sharpes(CANDIDATE), n_trials=n_own,
                      ppy=252)["dsr"], n_trials=n_own, pbo_gate=False,
        locked_sharpe=lk["rows"]["night"]["base"]["sharpe"], locked_reads=1,
        replications=(tier.Replicated(data.SET_OPENS, rep["rows"]["night"]["base"]["sharpe"],
                                      stats.mean_t(rep_x, ppy=252)["t"], False),),
        plateau_share=validate.plateau_share([sharpe(dev[c]) for c in cells]),
        total_excess=float(np.prod(1 + x.to_numpy()) - 1),
        year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, tier.BEST_DAYS)["total_without"],
        whole_share_sharpe=sharpe(dev["whole_shares"]), max_tier=pre.max_tier)
    check = tier.check(inputs)
    for c in check["criteria"].values():  # the general wording for counts=False does not apply
        c["sentence"] = c["sentence"].replace("lag 0: an upper bound, not counted",
                                              "survivors only: not counted")
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench)
    fired = lk["falsifiers"]
    write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declaration by the reader.",
                  "The replication set cannot count for criterion 6 (pre-registration: "
                  "survivors only).",
                  "Criterion 9 not claimed: the reader recomputed the development night, "
                  "session and all-day rows with its own loop, after reading the code."]}),
        overwrite=True)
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
    night, held = (lk["rows"][k]["base"] for k in ("night", "all_day"))
    old = rep["rows"]
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN, name=NAME,
        verdict="inconclusive",
        verdict_text=(
            "Holding the momentum winners only overnight earned less than holding the same "
            "stocks all day, although their gains did fall mostly in the night."),
        universe=UNIVERSE, benchmark="QQQ",
        data_source="Local research store: opening and closing auction prices and 1-minute "
                    "bars of Nasdaq-100 members (Databento, Nasdaq prints), daily closes, T-bill "
                    "rate FRED DTB3",
        command="python scripts/nl/tests_night_day/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the desk had read momentum on these members to 2026.",
            "No quotes: 2 bp a side is an assumption, and the night form trades twice a day.",
            "The 2008 to 2018 check uses daily opening prices and survivors only.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True, locked=locked,
        benchmark_returns=bench, statistics_only=True,
        caveats=[
            f"Tier {check['tier']} (cap B). Night only, Sharpe {inputs.sharpe:.2f} in 2018 to "
            f"2022 and {inputs.locked_sharpe:.2f} from 2023, after 2 bp a side.",
            f"From 2023: {night['mean_excess_ann']:+.1%} a year over T-bills against "
            f"{held['mean_excess_ann']:+.1%} for the same stocks held all day.",
            f"2008 to 2018: {old['night']['base']['mean_excess_ann']:+.1%} against "
            f"{old['all_day']['base']['mean_excess_ann']:+.1%} held all day.",
        ],
        stage="retired", family="sessions", extra_summary=extra,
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
