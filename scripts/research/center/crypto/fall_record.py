# ruff: noqa: E501
"""The saved path of `cr_fall_goes_on`, step 1, in the form scripts/research_record.py reads: date, net, net_2x, rf, exposure. The same run as `report.py step1`,
read-only; it stops if the daily net series is not the saved one. A row is dated the day after the decision, when its return is earned. Nothing after 2024."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "falls"))
import build  # noqa: E402
import report  # noqa: E402

s = build.STEPS["step1"]
P = report.Period(build.load(*s["tables"]), s["first"], s["last"], s["series"])
R = P.main
old = pd.read_parquet(build.home() / "step1_daily.parquet")["main"]
if not np.allclose(old.to_numpy(), P.x, atol=1e-12):
    raise SystemExit("not the saved series")
gross = R.money(costs=False).mean(axis=1)
held = np.zeros(len(R.days))
for k, n in zip(R.cases.k, R.cases["days held"], strict=True):                   # money short and long, by day held
    held[k - R.a : k - R.a + max(int(np.ceil(n)), 1)] += 2 * 0.10 / 18
day = R.days + pd.Timedelta(days=1)
bill = pd.read_csv(build.store() / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3 / 100
rf = bill.reindex(day.union(bill.index)).ffill().reindex(day).to_numpy() / 365
d = pd.DataFrame({"date": day, "net": P.x + rf, "net_2x": 2 * P.x - gross + rf, "rf": rf, "exposure": held})
d.to_parquet(build.home() / "record_step1.parquet", index=False)
x = d.net - d.rf
print("rows", len(d), "Sharpe above T-bills", round(x.mean() / x.std() * 365**0.5, 2), "at double costs", round((d.net_2x - d.rf).mean() / (d.net_2x - d.rf).std() * 365**0.5, 2), "money at work, mean", round(held.mean(), 3), "most", round(held.max(), 2))
