# ruff: noqa: E501
"""Job 1, the figures: every series of records.yaml over its own development period, with its market exposure."""

import lib
import pandas as pd

rows = []
for i in lib.records():
    if i.startswith("_"):
        continue
    s = lib.load(i)
    rf, spy = lib.tbill(s.index), lib.fund("SPY").reindex(s.index)
    k = spy.notna()
    a = lib.stats.newey_west_alpha((s - rf)[k], (spy - rf)[k].rename("spy"))
    rows.append({"id": i, "from": s.index[0].date(), "to": s.index[-1].date(),
                 **lib.summary(s, rf), "spy_sharpe": lib.sharpe(spy[k], rf[k]),
                 "beta": a["betas"]["spy"], "alpha": a["alpha_ann"] * 100, "t": a["t_alpha"]})
d = pd.DataFrame(rows)
d.to_csv(lib.HERE / "inventory_dev.csv", index=False, float_format="%.4f")
print(d.round(2).to_string(index=False))
