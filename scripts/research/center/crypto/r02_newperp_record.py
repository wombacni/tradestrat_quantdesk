# ruff: noqa: E501
"""The saved daily series of `cr_new_perp_short`, both steps in a row, for scripts/research_record.py: date, net, net_2x, gross, rf, exposure.

Reads step1_daily.csv and step2_daily.csv of the store only; nothing is run again. A value is the day's gain of the account over its first 25,000 dollars (stakes never change,
gains are not staked again). Costs twice = net less costs once more, so gross = 2 x net - net at double cost. net, net_2x and gross carry the T-bill, as the desk's records do;
the rule itself lets idle money lie. 25 to 31 December 2024 belong to neither step: no case, zero.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
H = S / "nl_results/center/crypto/newperp"
d = pd.concat([pd.read_csv(H / f"{s}_daily.csv", parse_dates=["date"]).assign(step=s) for s in ("step1", "step2")]).sort_values("date")
if d.date.duplicated().any():
    raise SystemExit("a day stands in both steps")
for s, g in d.groupby("step"):
    a = json.loads((H / f"{s}.json").read_text())["figures"]["account"]["as planned"]
    year, ratio = g.gain.mean() * 365, g.gain.mean() / g.gain.std() * 365**0.5
    if not np.isclose(year, a["a year"], atol=1e-6) or not np.isclose(ratio, a["sharpe"], atol=1e-6):
        raise SystemExit(f"{s}: not the published figures")
x = d.set_index("date")[["gain", "gain_2x", "exposure"]].asfreq("D", fill_value=0.0)
bill = pd.read_csv(S / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3 / 100
rf = bill.reindex(x.index.union(bill.index)).ffill().reindex(x.index) / 365
out = pd.DataFrame({"date": x.index, "net": x.gain + rf, "net_2x": x.gain_2x + rf, "gross": 2 * x.gain - x.gain_2x + rf, "rf": rf, "exposure": x.exposure}).reset_index(drop=True)
out.to_parquet(H / "record.parquet", index=False)
for nm, m in (("both steps", slice(None)), ("development", out.date < "2025"), ("read", out.date >= "2025")):
    z = out.loc[m]
    r = {k: (z[k] - z.rf) for k in ("gross", "net", "net_2x")}
    print(f"{nm}: days {len(z)}, {z.date.min():%Y-%m-%d} to {z.date.max():%Y-%m-%d}; a year " + ", ".join(f"{k} {v.mean() * 365:+.1%}" for k, v in r.items()) + f"; ratio {r['net'].mean() / r['net'].std() * 365**.5:+.2f}; exposure {z.exposure.mean():.2f}; missing {int(z.isna().sum().sum())}")
