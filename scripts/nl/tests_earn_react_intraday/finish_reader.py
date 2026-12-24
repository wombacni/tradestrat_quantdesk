"""Reader's finishing step: the tier check and the site record, from the SAVED books of the
development run and of the one locked read. No price of an event is read again. Written by the
reader after the read (24 Dec 2026); not part of the frozen code.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_earn_react_intraday/finish_reader.py --record

The record's daily figures are the parent's books with the entry price moved (pre-registered
comparison 5, shown only); the deciding reading is the difference per event, in the result files.
The data is licensed, so no daily file is published.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg, record, stats, tier  # noqa: E402
from tests_dip_overlay import data as dip  # noqa: E402
from tests_earn_reaction import data as parent  # noqa: E402

from quantdesk import report  # noqa: E402
from quantdesk import validation as qv  # noqa: E402
from tests_earn_react_intraday import data  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-24"
ID = data.ID
FOLDER = ROOT / "docs" / "research" / "next-level" / "results" / ID


def books(part: str) -> pd.DataFrame:
    b = pd.read_parquet(data.store_dir() / "nl_results" / ID / f"{part}_books.parquet")
    idx = pd.DatetimeIndex(b.index)
    spy = parent.read_store("SPY", idx[-1])["close"].pct_change().reindex(idx)
    return b.assign(rf=dip.tbill(idx[-1], idx).reindex(idx), spy=spy)


def block(x: pd.DataFrame) -> dict:
    excess = x["moved"]
    ci = qv.sharpe_ci(excess, n_boot=2000, periods_per_year=252)
    fit = stats.newey_west_alpha(excess, (x["spy"] - x["rf"]).rename("b"))
    sharpe = qv.annual_sharpe(excess, 252)
    return {"period": [str(x.index[0].date()), str(x.index[-1].date())], "point": sharpe,
            "lo": ci["lo"], "hi": ci["hi"], "double_cost": qv.annual_sharpe(x["moved_2x"], 252),
            "excess_sharpe": sharpe,
            "total_sharpe": qv.annual_sharpe(excess + x["rf"], 252),
            "alpha_ann": fit["alpha_ann"], "alpha_t": fit["t_alpha"], "beta": fit["betas"]["b"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", required=True)
    parser.parse_args()
    pre, _ = prereg.require_frozen(ID)
    dev_json = json.loads((FOLDER / "result.json").read_text())
    locked_json = json.loads((FOLDER / "result_locked.json").read_text())
    dev, late = books("dev"), books("locked").loc[locked_json["window"][0]:]
    head, held = block(dev), block(late)

    dsr = dev_json["deflated_sharpe_moved_book"]
    inputs = tier.TierInputs(
        candidate=ID, role="alpha", has_published_evidence=True, needs_factors=False, n_cells=4,
        prior_confirmed=True, lag=1, sharpe=head["point"], sharpe_lo=head["lo"],
        sharpe_hi=head["hi"], sharpe_2x=head["double_cost"], alpha_t_benchmark=head["alpha_t"],
        dsr=dsr["dsr"], n_trials=dsr["n_trials"], pbo_gate=False, locked_sharpe=held["point"],
        locked_reads=1, total_excess=float((1 + dev["moved"]).prod() - 1),
        tradable_declared=True, max_tier="B")
    check = tier.check(inputs)
    import dataclasses
    (FOLDER / "result_tier.json").write_text(json.dumps(
        {"inputs": dataclasses.asdict(inputs), "check": check,
         "note": "Sharpe criteria are applied to the parent's book with the entry moved (shown "
                 "only); the deciding paired difference per event leads to the same tier."},
        indent=1, default=float) + "\n")

    d0, d1 = dev_json["deciding"], locked_json["deciding"]
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"][ID])

    def bp(r):
        return f"{1e4 * r['mean']:+.1f} bp ({1e4 * r['lo']:+.1f} to {1e4 * r['hi']:+.1f})"

    summary = {
        "id": ID, "name": "Earnings reactions, bought during the following day",
        "verdict": "no_edge",
        "verdict_text": (
            "Buying earnings-reaction stocks during the following session instead of at its close "
            "could not be told apart from waiting for the close, after the wider intraday spread."),
        "metric": "sharpe", **{k: v for k, v in head.items() if k != "period"},
        "period": head["period"], "deflated_sharpe": dsr["dsr"], "n_trials": dsr["n_trials"],
        "source": "Licensed minute bars (internal use, not published), local daily closes, a "
                  "delisted-stock set, SEC earnings releases, T-bill rate FRED DTB3",
        "run_date": RUN_DATE,
        "universe": "US stocks with an earnings release, USD 5M to 100M traded a day",
        "benchmark": "SPY", "stage": "retired", "lag": 1,
        "caveats": [
            "The test decides on the difference per event against the parent's fill, grid average "
            f"of four entry times, against SPY: development {bp(d0)}, from 2023 {bp(d1)}. The "
            "book figures on this page are only shown.",
            "Tier C (cap B): met 1; failed 2, 3, 4, 5 and 7; 6, 8 and 9 "
            "not shown.",
            "No falsifier fired, but the interval of the deciding difference includes zero and "
            "development had the opposite sign.",
            "Spreads are assumed (15 to 30 bp a side), no quotes. Nasdaq prints only. Not blind: "
            "the parent had read these years; 2018 holds survivors only.",
        ],
        "headline_kind": "grid_average", "sharpe_basis": "excess", "in_sample": False,
        "tradable": True, "not_tradable_reason": None, "selection": "fixed_rule",
        "out_of_sample": record.RULE_NOTE,
        "execution": "Signal on data through the close of t-1, bought during day t.",
        "cash_convention": record.CASH_CONVENTION["tbill"], "daily_file": False,
        "family": "factor_themes", "parent": "earn_reaction",
        "holdout": {**held, "read_count": 1},
        "tier": check["tier"], "tier_cap": "B", "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(k): v["sentence"] for k, v in check["criteria"].items()},
        "audit": {"date": RUN_DATE, **{k: v for k, v in audit.items() if k != "date"}},
        "result_doc": f"docs/research/next-level/results/{ID}/RESULT.md",
    }
    meta = {
        "command": "python scripts/nl/tests_earn_react_intraday/finish_reader.py --record (from "
                   "the saved books of run_dev.py and run_locked.py)",
        "data_source": summary["source"], "run_date": RUN_DATE, "universe": summary["universe"],
        "candidate": ID, "lag": 1, "execution": summary["execution"],
        "cash": record.CASH_CONVENTION["tbill"],
        "returns_source": "the parent's averaged book with each taken trade's entry price moved "
                          "(1/30 a trade, average of four entry times); net excess returns plus "
                          "the T-bill return",
        "costs": {"parent_bp": 15, "entry_bp": {"09:35": 30, "10:00": 20, "12:00": 15,
                                                "15:40": 15}},
        "known_biases": [
            "Not blind: the parent had read these years; only the path inside day 1 is new.",
            "Spreads are assumed, not measured; Nasdaq prints only.",
            "2018 holds surviving companies only; the delisted-stock set is of doubtful origin.",
        ],
        "prereg": f"docs/research/next-level/prereg/{ID}.md", "prereg_sha256": pre.sha256,
        "reader": locked_json["reader"], "result": summary["result_doc"],
    }
    daily = pd.DataFrame({
        "ret": pd.concat([dev["moved"] + dev["rf"], late["moved"] + late["rf"]]),
        "ret_2x": pd.concat([dev["moved_2x"] + dev["rf"], late["moved_2x"] + late["rf"]]),
        "rf": pd.concat([dev["rf"], late["rf"]]),
        "oos": 1,
        "holdout": pd.concat([pd.Series(0, dev.index), pd.Series(1, late.index)]),
    })
    both = pd.concat([dev, late])
    costs = [{"bps_per_side": bps, "sharpe": qv.annual_sharpe(both[col], 252),
              "cagr": float((1 + both[col] + both["rf"]).prod() ** (252 / len(both)) - 1)}
             for bps, col in ((15, "moved"), (30, "moved_2x"))]
    bench = both["spy"].dropna()
    report.write_record(ROOT / "history" / "snapshots" / RUN / ID, summary, daily, meta,
                        costs=costs, publish_daily=False, bench=bench, bench_id="SPY",
                        withheld_note="The source is licensed: statistics only.")
    print(check["tier"], check["failed"], check["missing"])
    print(json.dumps(head), json.dumps(held))


if __name__ == "__main__":
    main()
