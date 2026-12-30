# ruff: noqa: E501
"""cross_asset-r05: how much the three coin books hold (gross, per unit of stake) and how far trend and America hold the same coins. No return."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
R = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
sys.path[:0] = [str(ROOT / "scripts/research/neutral"), str(ROOT / "scripts/research/coin_premia")]
import crypto_books as c  # noqa: E402
import read as cp  # noqa: E402

W = {}
parts = []
for h in c.FI["hours"]:
    P = c.load(R / f"coin_neutral/panel/h{h:02d}", "2026-12-24")
    r = c.returns(P)
    w = c.scaled(c.raw_weights(P)[0]["trend"], P, r)
    w.index = w.index.normalize()
    parts.append(w)
cols = sorted(set().union(*[p.columns for p in parts]))
W["trend"] = sum(p.reindex(index=parts[0].index, columns=cols).fillna(0) for p in parts) / 4
am = []
for end, folder, a, b in (("2024-12-31", "daily", "2021-04-01", "2024-12-29"), ("2026-12-24", "daily_full", "2025-01-01", "2026-12-21")):
    P = cp.load(cp.PANEL, end)
    _, ok, vol, beta, _ = cp.signals(P)
    rr = cp.returns(P)
    _, Z = cp.reg.four(P, ok, folder)
    s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
    F = cp.CFG["final"]["regions"]
    am.append(cp.banded(cp.scaled(cp.weights(s, vol, beta, ok & s.notna()), P, rr), ok, F["rate"], F["band"]).loc[a:b])
W["america"] = pd.concat(am).fillna(0)
W["america"].index = W["america"].index.normalize()
d = pd.read_parquet(R / "center/ml_coin_week_rank_v2/daily_check_and_read.parquet")
rank = d[d.form == "stakes"].set_index("date").exposure
G = pd.DataFrame({"rank": rank, "trend": W["trend"].abs().sum(axis=1), "america": W["america"].abs().sum(axis=1)}).dropna()
G["all three"] = G.sum(axis=1)
print("gross per unit of stake, calendar days", G.index[0].date(), G.index[-1].date())
print(G.describe(percentiles=[.05, .5, .95, .99]).round(2).to_string())
print("by year\n", G.groupby(G.index.year).mean().round(2).to_string())
print("largest single coin, share of the stake: trend", round(float(W["trend"].abs().max(axis=1).loc["2022":].mean()), 3), "most", round(float(W["trend"].abs().max(axis=1).loc["2022":].max()), 3),
      "| america", round(float(W["america"].abs().max(axis=1).loc["2022":].mean()), 3), "most", round(float(W["america"].abs().max(axis=1).loc["2022":].max()), 3))
print("net money, share of the stake: trend mean", round(float(W["trend"].sum(axis=1).loc["2022":].mean()), 2), "from", round(float(W["trend"].sum(axis=1).loc["2022":].min()), 2), "to", round(float(W["trend"].sum(axis=1).loc["2022":].max()), 2))
a, b = W["trend"].loc["2022":].align(W["america"].loc["2022":], join="inner")
a, b = a.fillna(0), b.fillna(0)
same = np.minimum(a.abs(), b.abs()).where(np.sign(a) == np.sign(b), 0).sum(axis=1)
opp = np.minimum(a.abs(), b.abs()).where(np.sign(a) == -np.sign(b), 0).sum(axis=1)
least = np.minimum(a.abs().sum(axis=1), b.abs().sum(axis=1))
print("trend and america, of the smaller book's money: in the same coin and on the same side", round(float((same / least).mean()), 2), "opposite side", round(float((opp / least).mean()), 2), "| after netting gross falls by", round(float(1 - ((a + b).abs().sum(axis=1) / (a.abs().sum(axis=1) + b.abs().sum(axis=1))).mean()), 2))
G.to_parquet(Path(sys.argv[1]) / "gross.parquet")
