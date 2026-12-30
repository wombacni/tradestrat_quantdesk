# ruff: noqa: E501
"""models-r07, step 1: the tables that the counts need, from stored forecasts and the known week book of 2022 to 2024.

    python r07_tables.py <scratch folder>

Reads the programs of ml_coin_week_rank and _v2 by import and changes nothing there. Writes tables.npz: ranks of the week and
the day rankings among the coins that may be traded, by decision and perpetual; units the week book holds; prices of the fills.
The week book is the published one (18.37% a year, known); it is run again only to get its trades. No timed book exists here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "week_rank_v2"), str(HERE / "week_rank")]
import v2_engine as ve  # noqa: E402
import v2_run as vr  # noqa: E402
import v2_settings as v2  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402

FAST = {"trees, 24 h, yearly": (("yearly M1",), 1), "mix, 24 h, yearly": (("yearly M0", "yearly M1", "yearly M2"), 1),
        "trees, 24 h, monthly": (("monthly M1",), 1), "trees, 4 h, yearly": (("yearly M1",), 0)}


def main() -> None:
    st.give_memory_back()
    st.quiet()
    out = Path(sys.argv[1])
    cfg = v2.config()
    first = cfg["first"]
    um = wi.filled(first)
    s = wi.steps(first, um)
    week = s.score(s.mix("yearly"))
    f = np.load(st.store() / first["forecasts"])
    a = int(pd.DatetimeIndex(f["times"]).searchsorted(pd.Timestamp("2022-01-01")))
    keep = f["m"] >= a
    d, c = f["m"][keep] - a, f["i"][keep]
    scores = {"week": week}
    for name, (keys, h) in FAST.items():
        ranks = []
        for k in keys:
            z = np.full(s.use.shape, np.nan, dtype=np.float32)
            z[d, c] = f[k][keep][:, h]
            ranks.append(ft.ranks(z, s.use & np.isfinite(z)))
        scores[name] = s.score(np.mean(ranks, axis=0))
    m = wi.market(um, pd.Timestamp("2021-12-31 01:00"))
    top, low = wi.fifths(week, s.step4, first)
    o = wi.orders(s, top, low, m, first["hours"])
    b = ve.run(m, o, vr.rules(cfg, "stakes"))
    net = b.frame().loc["2022-01-08":"2024-12-31", "net"]
    print("known return a year of the week book", round(net.mean() * 365, 5), "(on record 0.18370)")
    n, bars = len(m.names), len(m.times)
    units = np.zeros((bars + 1, n))
    x = b.deals
    np.add.at(units, (x["entry"].to_numpy(int), x["coin"].to_numpy(int)), x["units"])
    np.add.at(units, (np.minimum(x["exit"].to_numpy(int), bars), x["coin"].to_numpy(int)), -x["units"])
    units = np.cumsum(units, axis=0)[:-1]                     # held in bar k, after the open of bar k
    rows = np.array([i.row for i in o])
    onto = {k: np.full((len(rows), n), np.nan, dtype=np.float32) for k in [*scores, "side"]}
    for i in range(len(rows)):
        j = np.flatnonzero(s.step4[i])
        p = s.pick[i, j]
        for k, v in scores.items():
            onto[k][i, p] = ft.ranks(v[i:i + 1, j], np.isfinite(v[i:i + 1, j]))[0]
        onto["side"][i, p] = top[i, j].astype(int) - low[i, j].astype(int)
    value = pd.Series(b.equity[:-1], b.days)
    paid = np.cumsum(np.nan_to_num(m.mark).astype(float) * m.funding, axis=0)       # money paid by one unit since the start
    fill = rows + 2
    ok = fill < bars
    np.savez(out / "tables.npz", times=s.times.to_numpy(), rows=rows, ok=ok, names=np.array(m.names),
             units=units[fill[ok]], open=np.where(m.traded[fill[ok]], m.open[fill[ok]], np.nan),
             before=m.mark[fill[ok] - 1], paid=paid[fill[ok] - 1], hs=m.hs[fill[ok] - 1],
             equity=value.reindex((m.times[fill[ok]] - pd.Timedelta(hours=1)).normalize()).to_numpy(),
             **{f"rank {k}": v for k, v in onto.items()})
    fills = fill[ok]                                          # units due to leave at each fill, known seven days before
    due = np.zeros((len(fills), n))
    at = np.searchsorted(fills, x["entry"].to_numpy(int) + 168)
    on = at < len(fills)
    np.add.at(due, (at[on], x["coin"].to_numpy(int)[on]), x["units"].to_numpy()[on])
    np.save(out / "due.npy", due)
    print("decisions", len(rows), "coins", n, "memory GB", st.memory())


if __name__ == "__main__":
    main()
