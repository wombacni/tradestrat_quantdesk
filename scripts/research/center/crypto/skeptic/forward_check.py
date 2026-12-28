# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic, plan coin_america_forward: recomputed limits, the error of the rank correlation, and how much the daily money tells about it.
Days to 31 December 2024 only (figures of 2025 and 2026 are taken from the plan's printed output, not recomputed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/research/center/crypto"), str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import regions_screen as reg  # noqa: E402
from crypto_signals import load, signals  # noqa: E402
from what_faded import ic, mean_se  # noqa: E402

rng = np.random.default_rng(5)
Z1, Z3 = rng.standard_normal((2, 2_000_000))
for err in (0.0149, 0.0180, 0.0220):
    row = {}
    for mu in (0, .005, .012, .02, .039):
        a, b = mu / err + Z1, (mu / err + Z1 + 3 * mu / err + 3 ** .5 * Z3) / 2            # t after one year, t over four years
        win1, stop = a >= 3.29, a <= 0
        row[mu] = (round(stop.mean() * 100), round((win1 | (~stop & (b >= 1.65))).mean() * 100, 1), "single test at the end", round((1 - norm.cdf(1.65 - 2 * mu / err)) * 100, 1), "first look alone", round(win1.mean() * 100, 1))
    print("error of one year", err, "| true value: closed at look 1, shown in all", row)
print("money instead of ranking, at the figures of 2025-26 in the plan's own notes: t a year", round(12.9 / 11.3, 2), "power after four years", round(1 - norm.cdf(1.645 - 2 * 12.9 / 11.3), 2),
      "| ranking 0.012 with 0.0149:", round(1 - norm.cdf(1.645 - 2 * .012 / .0149), 2))
P = load(reg.STORE / "nl_results/coin_neutral/panel/h00", "2024-12-31")
assert P["close"].index.max() <= pd.Timestamp("2024-12-31")
_, ok, vol, beta, _ = signals(P)
_, Z = reg.four(P, ok, "daily")
U = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
p0 = P["fill_last"].where(P["close"].notna())
f = (p0.shift(-5) / p0 - 1).where(ok & U.notna())
y = f.sub(beta.mul(f.mean(axis=1), axis=0)) / vol
x = ic(U, y).loc["2021-04-01":"2024-12-20"].dropna()
yrs = len(x) / 365
print("days", len(x), "mean", round(x.mean(), 4), "error over one year by lags", {k: round(mean_se(x, k)[1] * yrs ** .5, 4) for k in (5, 10, 20, 40, 60, 90)}, "| calendar years: deviation of the four yearly means", round(x.groupby(x.index.year).mean().std(), 4))
print("autocorrelation of the daily rank correlation at 5, 10, 20, 30 days", [round(x.autocorr(k), 2) for k in (5, 10, 20, 30)])
print("coins a day with both", (U.notna() & y.notna()).sum(axis=1).loc[x.index].describe()[["min", "50%", "max"]].to_dict())
b = pd.read_parquet(reg.STORE / "nl_results/coin_premia/dev/books.parquet").America.loc["2021-04-01":"2024-12-20"]
m = pd.DataFrame({"money": b, "ic": x}).dropna()
for w in ("MS", "QS", "2QS"):
    k = m.resample(w).mean()
    print("correlation of the book's money and the rank correlation, periods of", w, round(k.corr().iloc[0, 1], 2), "in", len(k))
