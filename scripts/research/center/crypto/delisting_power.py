# ruff: noqa: E501
"""Spread of outcomes for the plan `cr_delisting_short`, from coins WITHOUT a notice, 2022 to 2024. No mean is printed.

Pseudo-events: a coin that has just lost more than 10% against the median coin in two days. Outcome: its return over the next 2, 4, 6 days less the mean
of the five nearest coins (traded value, two-day return, volatility). Printed: deviation, correlation of coins picked on the same day, and what
the real calendar of 2025 and 2026 (18 notices, 55 coins, days held from `delisting_events.csv`) could show.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import nct
from scipy.stats import t as student

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/coin_neutral/panel/h00"
HERE = Path(__file__).resolve().parent


def main() -> None:
    c, q, f = (pd.read_parquet(S / f"{k}.parquet").loc[:"2024-12-30"] for k in ("close", "quote", "fill_last"))
    lr = np.log(c).diff()
    vol, med, two = lr.rolling(30, min_periods=25).std().shift(2), q.rolling(30, min_periods=25).median().shift(2), np.log(c / c.shift(2))
    old = c.notna().cumsum() >= 60
    out = {k: f.shift(-k) / f - 1 for k in (2, 4, 6)}
    rng, rows = np.random.default_rng(3), []
    for d in c.loc["2022-01-01":"2024-12-20"].index:
        ok = (old.loc[d] & (med.loc[d] >= 1e6) & vol.loc[d].notna() & two.loc[d].notna() & c.loc[d].notna()).to_numpy()
        if ok.sum() < 30:
            continue
        x = np.column_stack([np.log(med.loc[d, ok]), two.loc[d, ok], np.log(vol.loc[d, ok])]).astype(float)
        u = (x - np.median(x, axis=0)) / (x.std(axis=0) + 1e-9)
        bad = np.flatnonzero((x[:, 1] - np.median(x[:, 1]) < -0.10) & (np.log(med.loc[d, ok]).to_numpy() < np.median(x[:, 0])))
        for i in rng.permutation(bad)[:4]:
            dist = ((u - u[i]) ** 2).sum(axis=1)
            dist[bad] = np.inf if len(bad) > 6 else dist[bad]
            dist[i] = np.inf
            near = np.argsort(dist)[:5]
            rows.append({"day": d, **{k: float(out[k].loc[d, ok].iloc[i] - out[k].loc[d, ok].iloc[near].mean()) for k in out}, "gap": x[i, 1] - x[near, 1].mean()})
    r = pd.DataFrame(rows).dropna()
    e = pd.read_csv(HERE / "delisting_events.csv")
    e = e[e["in"] & (e.notice >= "2025-01-01")]
    n, held = e.groupby("batch").size().to_numpy(), e.groupby("batch").days.first().to_numpy()
    print("pseudo-events", len(r), "on", r.day.nunique(), "days; two-day fall not matched, mean", round(r.gap.mean(), 3))
    for name, w in (("as they are", lambda v: v), ("moves cut at 60%", lambda v: v.clip(-0.6, 0.6))):
        sd, icc = {}, {}
        for k in out:
            v = w(r[k]) - w(r[k]).mean()
            sd[k] = float(v.std())
            g = [a.to_numpy() for _, a in v.groupby(r.day) if len(a) > 1]
            icc[k] = float(np.mean([np.mean([a[i] * a[j] for i in range(len(a)) for j in range(i)]) for a in g]) / v.var())
        print(name, "| deviation by days held", {k: round(x, 3) for k, x in sd.items()}, "| correlation on the same day", {k: round(x, 2) for k, x in icc.items()})
        for more in (1.0, 1.5):
            rho = max(0.2, max(icc.values()))
            s = np.interp(held, [2, 4, 6], [sd[2], sd[4], sd[6]]) * more
            se = np.sqrt((s**2 * (rho + (1 - rho) / n)).sum()) / len(n)
            crit = student.ppf(0.95, len(n) - 1)
            power = {m: round(float(1 - nct.cdf(crit, len(n) - 1, m / se)), 2) for m in (0.03, 0.05, 0.07, 0.10, 0.13)}
            see = next(m for m in np.arange(0.01, 0.6, 0.001) if 1 - nct.cdf(crit, len(n) - 1, m / se) >= 0.8)
            print(f"   spread of a dying coin {more} times this, correlation {rho:.2f}: error of the mean over notices {se:.3f}, seen at 80% power {see:.3f}, power by true lead {power}")


if __name__ == "__main__":
    main()
