# ruff: noqa: E501
"""Skeptic, second reading of coin_america_forward: does the pinned function run on a fresh folder, is seven months of warm-up enough, does it look
ahead, how many coin-days have candles. Days to 31 December 2024 only. Also the arithmetic of the status box of cr_delisting_short."""
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import nct
from scipy.stats import t as student

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import forward_ic as F  # noqa: E402

END = pd.Timestamp("2024-12-31")
P = F.load(F.reg.STORE / "nl_results/coin_neutral/panel/h00", END)
assert P["close"].index.max() <= END
full, ok = F.rank_correlations(P, "daily")
print("full panel by year", full.loc["2021-04-01":].groupby(lambda d: d.year).mean().round(4).to_dict("index"))
# 1. warm-up as in the plan: panel from 1 June, first score day 1 January
for y in (2022, 2023):
    C = {k: v.loc[f"{y}-06-01":] for k, v in P.items()}
    cut, okc = F.rank_correlations(C, "daily")
    s = slice(f"{y + 1}-01-01", f"{y + 1}-12-26")
    print("warm-up from June", y, "largest difference", (cut.loc[s] - full.loc[s]).abs().max().round(6).to_dict(), "universe differs on coin-days", int((okc.loc[s].fillna(False) != ok.loc[s]).to_numpy().sum()))
# 2. look-ahead: spoil everything after a day; score days whose five later days end before it must not move
d = pd.Timestamp("2024-06-30")
S = {k: v.copy() for k, v in P.items()}
for v in S.values():
    v.loc[v.index > d] *= 1.7
sp, _ = F.rank_correlations(S, "daily")
print("spoiled after", d.date(), "| largest change to", (d - pd.Timedelta(days=5)).date(), (sp.loc[:d - pd.Timedelta(days=5)] - full.loc[:d - pd.Timedelta(days=5)]).abs().max().to_dict())
# 3. a fresh candle folder without its Upbit twin, as a look will have it: Coinbase from the old folder, Upbit not there
import regions_screen as reg  # noqa: E402

real = reg.region
reg.region = lambda where, P, folder="daily": real(where, P, "daily" if where == "coinbase" else "no_such_folder")
try:
    x, _ = F.rank_correlations(P, "fresh")
    print("without an Upbit folder: runs, same figures", bool(np.allclose(x.fillna(9), full.fillna(9))))
except Exception:
    print("without an Upbit folder: STOPS\n", traceback.format_exc()[-700:])
reg.region = real
# 4. candles
gap, _ = reg.region("coinbase", P, "daily")
raw = {}
for n in ok.columns:
    f = F.reg.STORE / "ext/coinbase_daily" / f"{F.reg.re.sub(r'^(1M|10+)(?=[A-Z])', '', F.reg.re.sub(r'USDT.*$', '', n))}.parquet"
    raw[n] = pd.read_parquet(f).loc[:END].close.reindex(ok.index).notna() if f.exists() else pd.Series(False, ok.index)
raw = pd.DataFrame(raw)
file = raw.any()
g = ok.loc["2021-04-01":]
yr = g.index.year
tot = g.sum(axis=1).groupby(yr).sum()
print("share of coin-days: coin has a file", ((g & file).sum(axis=1).groupby(yr).sum() / tot).round(3).to_dict(), "| candle on that day", ((g & raw.loc[g.index]).sum(axis=1).groupby(yr).sum() / tot).round(3).to_dict())
Z = {k: v.where(ok) for k, v in reg.scores(P, "daily").items() if k.startswith("us")}
n = Z["us_premium"].loc["2021-04-01":].notna().sum(axis=1)
print("coins with a gap score, fewest and tenth percentile by year", n.groupby(yr).min().to_dict(), n.groupby(yr).quantile(.1).to_dict())
# 5. the status box of plan 1
e = pd.read_csv(HERE.parent / "delisting_events.csv")
e = e[e["in"] & (e.notice >= "2025-01-01")]
k, held = e.groupby("batch").size().to_numpy(), e.groupby("batch").days.first().to_numpy()
sd = np.interp(held, [2, 4, 6], [.21, .24, .27])
var = sd**2 * (.2 + .8 / k)
for y in (0.015, 0.019):
    se = (var.sum() / 18**2 + y**2) ** .5
    c = student.ppf(.95, 17)
    print("yardstick error", y, "error", round(se, 4), "seen", round(next(m for m in np.arange(.01, .5, .001) if 1 - nct.cdf(c, 17, m / se) >= .8), 3), {m: round(1 - nct.cdf(c, 17, m / se), 2) for m in (.10, .05, .02)},
          "| years of new notices to see 5% at nine a year:", "never" if .05 / 2.49 <= y else round(var.mean() / ((.05 / 2.49) ** 2 - y**2) / 9, 1), "with an exact yardstick", round(var.mean() / (.05 / 2.49) ** 2 / 9, 1))
