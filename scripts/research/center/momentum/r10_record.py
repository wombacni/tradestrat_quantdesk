# ruff: noqa: E501
"""momentum-r10: the two saved paths of the account as one file for scripts/research_record.py, and result.json (statistics only).

2017 to 2021 is computed again as the rehearsal did (official auctions, mended); 2022 to 2026 is copied from the files of the one read. Nothing is tested again."""

import json

import numpy as np
import pandas as pd
import r10_build as B
import r10_read as R

RESULT = B.ROOT / "docs/research/next-level/results/mo_results_auction_short_later/result.json"


def main():
    z, x, m = R.earlier()
    days = pd.DatetimeIndex(np.sort(z.date.unique()))
    d, used = R.daily(x, days)
    rf, _ = R.market(days)
    first = pd.DataFrame({"net": d, "net_2x": R.daily(x, days, 2.)[0], "rf": rf, "exposure": used})
    later = pd.read_parquet(B.OUT / "later_daily.parquet")[["net", "net_2x", "rf", "exposure"]]
    pd.concat([first, later]).rename_axis("date").to_parquet(B.OUT / "record.parquet")
    r = json.loads((B.OUT / "later_result.json").read_text())
    r2 = R.two(x.net, x.date)
    out = {"id": "mo_results_auction_short_later", "result": r["word"], "freeze_and_release_commit": r["commit"], "read": "2026-12-31, once",
           "development_2017_2021": {"note": "official auctions, mended; these years chose the rule", "lead_after_cost_bp": {k: r2[k] for k in ("cases", "days")}, "cases": r2["n"], "days": r2["nd"], "account": m},
           "read_2022_2026": {"lead_after_cost_and_deduction_bp": {k: r["lead"][k] for k in ("cases", "days")}, "cases": r["lead"]["n"], "days": r["lead"]["nd"], "account": r["money"], "account_at_twice_the_cost": r["twice"],
                              "mean_deduction_bp": r["deduction"], "price_of_the_opening": r["sources"]}, "conditions_of_A17": r["passed"], "note": "pairs are mean and error, by cases and by days"}
    RESULT.write_text(json.dumps(out, indent=1, default=lambda v: v.item()) + "\n")
    print(len(first), len(later), {k: round(m[k], 3) for k in ("year", "loss", "ratio")})


if __name__ == "__main__":
    main()
