"""Print the saved statistics of one period: ``show.py dev|locked``. Reads stats.json only."""

import json
import os
import sys
from pathlib import Path

folder = Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / "multi_premium" / sys.argv[1]
s = json.loads((folder / "stats.json").read_text())
for run, cells in s["paths"].items():
    for cell, p in cells.items():
        h = p.get("sharpe") or {}
        d = p.get("sharpe_2x") or {}
        turn = p["turnover"] or {}
        print(f"{run:26s} {cell[-48:]:48s} S {h.get('sharpe') or 0:5.2f} [{h.get('lo') or 0:5.2f},"
              f"{h.get('hi') or 0:5.2f}] 2x {d.get('sharpe') or 0:5.2f} ret {p['cagr']:6.2%} vol "
              f"{p['volatility']:6.2%} dd {p['drawdown']['depth']:6.1%} to "
              f"{turn.get('turnover_year') or 0:5.1f} exp {p['exposure_mean'] or 0:4.2f}/"
              f"{p['exposure_max'] or 0:4.2f} debit {p['debit_days']}")
for name, a in s["against"].items():
    print(name, {k: {x: round(v, 3) for x, v in a[k].items() if x in (
        "diff", "lo", "hi", "alpha_ann", "t_alpha")} for k in ("difference", "alpha", "mix_gain")
        if k in a}, "corr", round(a["correlation"], 2), a.get("mix_from"))
print({k: v["dsr"] for k, v in s["deflated_sharpe"].items() if v})
corr = s["sleeves"]["correlations"]
print(corr["first"], corr["days"], "bets", round(corr["effective_number_of_bets"], 2))
for a, line in corr["matrix"].items():
    print(f"{a:18s}", *[f"{v:5.2f}" for v in line.values()])
print({k: (round(v["average_share"] or 0, 3), round(v["risk_contribution"], 3))
       for k, v in s["sleeves"]["shares"].items()})
head = s["paths"]["grid"]["average"]
print("cap", s["cap"], "orders a month", s["orders_per_month"])
print("years", {y: tuple(round(x, 3) if isinstance(x, float) else x for x in v.values())
                for y, v in head["year_table"].items()})
print("drawdown", head["drawdown"], "\nmin detectable", head["min_detectable"])
