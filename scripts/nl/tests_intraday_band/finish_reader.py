"""Reader's finishing step for intraday_band: result_tier.json and the site record, from the SAVED
paths and decisions of run_dev.py, run_locked.py and run_replication.py and their JSON files. No
market data is read and nothing is run a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_intraday_band/finish_reader.py [--record]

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
from tests_intraday_band import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = data.ID
READER = "reader-sonnet-intraday_band"
NUMBERS = report.results_dir()
SET_REP = data.SET_DAX
EXECUTION = ("Decided every 30 minutes on minute bars complete at that time, filled at the next "
             "minute's open; flat by the close.")


def saved(name: str, kind: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}_{kind}.parquet")


def activity(label: str) -> pd.DataFrame:
    """Exposure and number of funds traded a day of the headline book, from its decisions."""
    frame = saved(label, "decisions")
    per = {}
    for name in data.US:
        rows = {}
        for day, d in frame.xs(f"headline|{name}", level="book").groupby("date"):
            close = int(d["check"].max()) + 30
            position, since, held, traded = 0, 0.0, 0.0, 0
            for row in d.itertuples():
                if pd.isna(row.fill_time):
                    continue
                if position:
                    held += row.fill_time - since
                position, since = row.position, row.fill_time
                traded |= int(position != 0)
            if position:
                held += close - since
            rows[day] = (d["size"].iloc[0] * held / (close - 570), traded)
        per[name] = pd.DataFrame.from_dict(rows, orient="index", columns=["exposure", "n_pos"])
    out = (per[data.US[0]] + per[data.US[1]])
    out["exposure"] /= 2
    return out


def path_of(label: str, kind: str, pre) -> validate.Headline:
    daily, rf = saved(label, "daily"), saved(label, "daily")["rf"]
    act = activity(label).reindex(daily.index)
    if act.isna().any().any():
        raise ValueError("decisions do not cover every day of the path")
    frame = pd.DataFrame({
        "net": rf + daily["headline"], "net_2x": rf + daily["headline__2x"],
        "gross": rf + daily["gross"], "excess": daily["headline"],
        "excess_2x": daily["headline__2x"], "rf": rf, "exposure": act["exposure"],
        "n_pos": act["n_pos"], "turnover": (daily["gross"] - daily["headline"]) / 1e-4,
        "cost": daily["gross"] - daily["headline"], "pre": rf + daily["gross"],
    })[list(validate.DAILY_COLUMNS)]
    settings = {"lag": 1, "cash": pre.cash, "ppy": 252, "bps": pre.costs["bps"],
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": kind,
                "execution": None, "eval_start": str(daily.index[0].date()),
                "eval_end": str(daily.index[-1].date())}
    return validate.Headline("grid_average", frame, None, settings, pre.dataset, 252, 1,
                             CANDIDATE)


def spy_total(label: str) -> pd.Series:
    daily = saved(label, "daily")
    return (daily["buy_and_hold_SPY"] + daily["rf"]).rename("SPY")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    dev_json = json.loads((NUMBERS / "result.json").read_text())
    lk = json.loads((NUMBERS / "result_locked.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{SET_REP}.json").read_text())
    head, locked = path_of("dev", "dev", pre), path_of("locked", "locked", pre)
    for h, j in ((head, dev_json), (locked, lk)):
        want = j["diagnostics"]["trades"]
        mean = float(np.mean([want[n]["mean_exposure"] for n in data.US]))
        assert abs(h.daily["exposure"].mean() - mean) < 2e-6, "rebuilt exposure differs"

    x = head.daily["excess"]
    interval = stats.bootstrap_sharpe(x, seed=0)
    n_own = registry.own_trials(CANDIDATE)
    cells = saved("dev", "daily")[[f"cell_{n}" for n in data.US]]
    by_cell = [float(cells[c].mean() / cells[c].std() * 252 ** 0.5) for c in cells]
    rep_sharpe = rep["rows"]["headline"]["base"]["sharpe"]
    rep_x = saved(SET_REP, "daily")["headline"]
    bench = spy_total("dev")
    inputs = tier.TierInputs(
        candidate=CANDIDATE, role=pre.role, has_published_evidence=True, needs_factors=False,
        n_cells=2, prior_confirmed=True, tradable_declared=True, lag=1,
        sharpe=interval["sharpe"], sharpe_lo=interval["lo"], sharpe_hi=interval["hi"],
        sharpe_2x=float(head.daily["excess_2x"].mean() / head.daily["excess_2x"].std()
                        * 252 ** 0.5),
        alpha_t_benchmark=stats.newey_west_alpha(x, bench - head.daily["rf"])["t_alpha"],
        dsr=stats.dsr(x, trial_sharpes=registry.own_trial_sharpes(CANDIDATE), n_trials=n_own,
                      ppy=252)["dsr"], n_trials=n_own, pbo_gate=False,
        locked_sharpe=lk["rows"]["headline"]["base"]["sharpe"], locked_reads=1,
        replications=(tier.Replicated(SET_REP, rep_sharpe, stats.mean_t(rep_x, ppy=252)["t"],
                                      True),),
        plateau_share=validate.plateau_share(by_cell),
        total_excess=float(np.prod(1 + x.to_numpy()) - 1),
        year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, tier.BEST_DAYS)["total_without"],
        max_tier=pre.max_tier)
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench)
    fired = lk["falsifiers"]
    report.write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declaration by the reader; no whole-share run.",
                  "Criterion 9 not claimed: the reader's own simulator matched every decision "
                  "and fill, but was written after reading the code."]}), overwrite=True)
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
    side = lk["after_the_paper"]["headline"]
    rep_head = rep["rows"]["headline"]
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Noise-band intraday trend on SPY and QQQ", verdict="inconclusive",
        verdict_text=(
            "Following a move that leaves its usual range during the day beat holding the funds "
            "for the same time from 2022, but not beyond chance, not from May 2024, not in "
            "2016 to 2021 and not on the German index."),
        universe="SPY and QQQ, half each", benchmark="SPY",
        data_source="Local research store: 1-minute trade bars of SPY and QQQ, daily total-return "
                    "prices, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_intraday_band/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: these minute bars were read to 2026 by other rules and the paper's "
            "sample runs to April 2024.",
            "Fills are a minute's first trade without quotes; the closing auction is not "
            "modelled.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True, locked=locked,
        benchmark_returns=bench, statistics_only=True,
        caveats=[
            f"Tier {check['tier']} (cap B). Sharpe {inputs.sharpe:.2f} in 2016 to 2021 and "
            f"{inputs.locked_sharpe:.2f} from 2022, after 1 bp a side.",
            f"From May 2024 the Sharpe was {side['sharpe']:.2f}.",
            f"German index CFD 2013 to 2026: Sharpe {rep_head['base']['sharpe']:.2f}, and "
            f"{rep_head['double_cost']['sharpe']:.2f} at double cost.",
            "Cost decides: the result depends on trading at about 1 bp a side or better.",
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
