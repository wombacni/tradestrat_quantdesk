# ruff: noqa: E501
"""events_flow-r03, fourth count: as r03_count3, but the link is measured on returns less the market's middle share, so
that days of panic, on which everything moves together, make no pairs. Also the pairs seen on two looks in a row, and the
overlap with the pins of rule A. COUNT ONLY, no return after a signal.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/events_flow/r03_count4.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r03_count3", HERE / "r03_count3.py")
c3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c3)
c1 = c3.c1


def main() -> None:
    d = c1.load()
    a = c1.signals(d, c1.BASE | {"days": 15})
    a = a[~a.again & (a.year >= 1999)]
    act = pd.read_parquet(c1.panel.store() / "clean/actions.parquet", columns=["date", "action", "ticker", "contraticker"])
    act = act[act.action.isin(["acquisitionby", "acquisitionstock", "mergerto", "acquisitionelectstock"]) & (pd.to_datetime(act.date) < "2011-01-15")]
    buyers = act.dropna().groupby("ticker").contraticker.agg(set).to_dict()
    with np.errstate(all="ignore"):
        ok = d["primary"] & ((d["mark"] & 16) == 0) & (d["price"] >= 3)
        market = np.nanmedian(np.where(ok, np.clip(d["ret"], -0.5, 0.5), np.nan), axis=1)
    net = dict(d, ret=(d["ret"] - market[:, None]).astype(np.float32))
    x = c3.candidates(net, 0.10)
    calm = x.rest <= 0.25 * x.sd0
    new = (x.before <= 0.5) | x.before.isna()
    again = x.sort_values(["c", "j", "t"])
    twice = (again.c == again.c.shift()) & (again.j == again.j.shift()) & (again.b == again.b.shift()) & (again.t - again.t.shift() == c3.STEP) & (again["corr"].shift() >= 0.80)
    twice = twice.reindex(x.index)
    for name, keep in (("net link 0.80, new, calm", (x["corr"] >= 0.80) & new & calm), ("net link 0.90, new, calm", (x["corr"] >= 0.90) & new & calm),
                       ("net link 0.95, new, calm", (x["corr"] >= 0.95) & new & calm), ("net link 0.80, new, calm, same partner a week before", (x["corr"] >= 0.80) & new & calm & twice),
                       ("net link 0.90, new, calm, same partner a week before", (x["corr"] >= 0.90) & new & calm & twice)):
        c3.show(name, x[keep], d, buyers)
        z = c3.first_only(x[keep])
        pins = set(zip(a.c, a.j, strict=True))
        print("   also a pin of rule A:", sum((c, j) in pins for c, j in zip(z.c, z.j, strict=True)), "of", len(z))


if __name__ == "__main__":
    main()
