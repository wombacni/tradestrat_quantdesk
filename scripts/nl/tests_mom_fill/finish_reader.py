"""Reader's finishing step for mom_fill: the site record, from the SAVED daily paths of the one
whole-span read (form a, the parent's research headline with a one-day signal lag). Nothing is
read or computed again from prices. Written by the reader after the read (23 Dec 2026); not part of
the frozen code.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_mom_fill/finish_reader.py --record
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg, record, registry, stats  # noqa: E402

from quantdesk import report  # noqa: E402
from quantdesk import validation as qv  # noqa: E402
from tests_mom_fill import data  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CUT = pd.Timestamp("2023-01-01")
CANDIDATE = data.ID


def block(x: pd.DataFrame) -> dict:
    """Excess Sharpe with the tearsheet's interval, double cost, total Sharpe and alpha."""
    excess, double = x["ret"] - x["rf"], x["ret_2x"] - x["rf"]
    ci = qv.sharpe_ci(excess, n_boot=2000, periods_per_year=252)
    fit = stats.newey_west_alpha(excess, (x["qqq"] - x["rf"]).rename("b"))
    sharpe = qv.annual_sharpe(excess, 252)
    return {"period": [str(x.index[0].date()), str(x.index[-1].date())], "point": sharpe,
            "lo": ci["lo"], "hi": ci["hi"], "double_cost": qv.annual_sharpe(double, 252),
            "excess_sharpe": sharpe, "total_sharpe": qv.annual_sharpe(x["ret"], 252),
            "alpha_ann": fit["alpha_ann"], "alpha_t": fit["t_alpha"], "beta": fit["betas"]["b"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", required=True)
    parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    folder = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
    result = json.loads((folder / "result_locked.json").read_text())
    saved = pd.read_parquet(data.store_dir() / "nl_results" / CANDIDATE / "daily_locked.parquet")
    rf = data.RM.MR.tbill_daily(data.store.read_rates(), saved.index)
    late = (saved.index >= CUT).astype(int)
    # form a holds five names at 20% from the close of the first rebalance day on
    exposure = pd.Series(1.0, saved.index)
    exposure.iloc[0] = 0.0
    daily = pd.DataFrame({"ret": saved["a_5bp"], "oos": 1, "holdout": late,
                          "exposure": exposure, "ret_2x": saved["a_10bp"],
                          "n_pos": exposure * 5, "rf": rf})
    both = daily.assign(qqq=saved["QQQ"])
    head, held = block(both[both.index < CUT]), block(both[both.index >= CUT])
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"][CANDIDATE])
    verdict = "inconclusive" if head["lo"] > 0 and head["alpha_ann"] > 0 else \
        ("lags_benchmark" if head["alpha_ann"] <= 0 else "no_edge")
    base = result["cost_5bp"]
    summary = {
        "id": CANDIDATE, "name": "Nasdaq-100 momentum book: when it is filled (measurement)",
        "verdict": verdict,
        "verdict_text": (
            "A measurement, not a new rule. Filling the five-name momentum book on the decision "
            "day, a day later or at the next open could not be told apart: the differences in "
            "return are within chance."),
        "metric": "sharpe", **{k: v for k, v in head.items() if k != "period"},
        "period": head["period"], "deflated_sharpe": None,
        "n_trials": registry.own_trials(CANDIDATE),
        "source": "Local research store: daily adjusted closes of member stocks and QQQ, T-bill "
                  "rate FRED DTB3; fill prices checked against licensed auction and minute data "
                  "(internal use, not published)",
        "run_date": RUN_DATE,
        "universe": "Nasdaq-100 members as of each decision day, five names at 20%",
        "benchmark": "QQQ", "stage": "research", "lag": 1,
        "caveats": [
            "Measurement of fill timing for mom_rot_ndx100, no claim of an edge. Shown here: form "
            "a, the ranking of the day before, filled at the closing auction.",
            "The other fills, difference a year against form a: same-day ranking "
            f"{base['b_minus_a']['diff'] * 100:+.1f} points, next open "
            f"{base['c_minus_a']['diff'] * 100:+.1f} points; both intervals include zero.",
            "Not blind (the history was read before); cap B, no tier above C can be shown. Almost "
            "no delisted stocks in the store: the levels are too good.",
        ],
        "headline_kind": "single", "sharpe_basis": "excess", "in_sample": False,
        "tradable": True, "not_tradable_reason": None, "selection": "fixed_rule",
        "out_of_sample": record.RULE_NOTE,
        "execution": "Signal on data through the close of t-1, filled at the close of t.",
        "cash_convention": record.CASH_CONVENTION["tbill"], "daily_file": True,
        "family": "stock_momentum", "parent": "mom_rot_ndx100",
        "holdout": {**held, "read_count": 1},
        "audit": {"date": RUN_DATE, **audit},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    meta = {
        "command": "python scripts/nl/tests_mom_fill/finish_reader.py --record (from the saved "
                   "daily paths of run.py --read)",
        "data_source": summary["source"], "run_date": RUN_DATE, "universe": summary["universe"],
        "candidate": CANDIDATE, "lag": 1, "execution": summary["execution"],
        "cash": record.CASH_CONVENTION["tbill"],
        "returns_source": "ret = net total return at 5 bp a side, ret_2x the same at 10 bp",
        "costs": {"bps": 5},
        "known_biases": [
            "Not blind: the desk had read momentum on these members to 2026.",
            "Almost no delisted stocks in the daily store: levels too good, differences much "
            "less so.",
            "The daily store ends 11 Dec 2026, not 22 Dec as registered.",
        ],
        "prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
        "prereg_sha256": pre.sha256, "reader": "reader mom_fill, Sonnet",
        "result": summary["result_doc"],
    }
    out = ROOT / "history" / "snapshots" / RUN / CANDIDATE
    costs = [{"bps_per_side": bps, "sharpe": qv.annual_sharpe(saved[f"a_{bps}bp"] - rf, 252),
              "cagr": float((1 + saved[f"a_{bps}bp"]).prod() ** (252 / len(saved)) - 1)}
             for bps in (5, 10)]
    report.write_record(out, summary, daily, meta, costs=costs)
    print(f"record: {out}; verdict {verdict}; {json.dumps(head)}; holdout {json.dumps(held)}")


if __name__ == "__main__":
    main()
