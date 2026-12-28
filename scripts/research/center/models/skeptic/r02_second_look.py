# ruff: noqa: E501
"""Skeptic of models-r02, second look at ml_coin_week_rank. No return, no later price.

1  the stored fits that the leak test looked at against the file of forecasts that the book reads (2022 to 2024)
2  sizes in the safe form when every price stands still: how far above the cap a net short gets when long parts leave
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts/research/center/models/week_rank"))
import wr_engine as we  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_run as wr  # noqa: E402
import wr_settings as st  # noqa: E402

st.quiet()
cfg = st.config()
f = np.load(st.store() / cfg["forecasts"])
times, m = pd.DatetimeIndex(f["times"]), f["m"]
shelf = st.store() / "nl_results/crypto_models/run/fits/a6a8ae4c58_4284c263"
for model in cfg["models"]:
    z = f[f"yearly {model}"][:, 2]
    for year in (2022, 2023, 2024):
        rows = np.flatnonzero(np.asarray(times.year)[m] == year)
        if model == "M2":
            # name: fit_M2_s<seed>_<first row>_<last row>_j ; the January fits are those with one row range a year
            names = sorted(shelf.glob("fit_M2_s*_j.pt")) + sorted(p for p in shelf.glob("fit_M2_s[2-5]_*.pt") if not p.stem.endswith("_j"))
        else:
            names = sorted(shelf.glob(f"fit_{model}_168_*_j.pt"))
        got = [(p, x) for p in names if len(x := torch.load(p, weights_only=True)["z"].numpy()) == len(rows)]
        own = [x[:, 2] if x.ndim == 2 else x for _, x in got]
        if model == "M2":
            own = [np.mean(own, axis=0)] if len(own) == 5 else []
        print(model, year, "rows", len(rows), "stored fits", len(got), "largest difference", [float(np.abs(x - z[rows]).max()) for x in own])

um = wi.filled(cfg)
s = wi.steps(cfg, um)
top, low = wi.fifths(s.score(s.mix("yearly")), s.step4, cfg)
mk = wi.market(um, "2021-12-31 01:00")
o = wi.orders(s, top, low, mk, cfg["hours"])
one = np.ones(mk.open.shape, np.float32)
flat = we.Market(mk.times, mk.names, one, one, one, one, mk.traded, np.zeros_like(one), np.zeros_like(one))
for name, r in (("main", wr.rules(cfg, fee=0.0, no_spread=0.0)), ("cap alone", wr.rules(cfg, fee=0.0, no_spread=0.0, cap=0.04))):
    b = we.run(flat, o, r)
    on = b.days >= "2022-01-08"
    x = pd.Series(b.short[on], b.days[on])
    print(name, "| equity at the end", b.equity[-1], "| largest net short of the day, by year: mean, largest; share of days above 4.4%")
    print(pd.DataFrame({"mean": x.groupby(x.index.year).mean(), "largest": x.groupby(x.index.year).max(), "days above 4.4%": (x > .044).groupby(x.index.year).mean()}).round(3).to_string())
