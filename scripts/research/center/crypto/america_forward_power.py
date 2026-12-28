# ruff: noqa: E501
"""What can new days show about `America` and about the volume share alone? Errors and deviations only, on both periods already read; no mean is printed."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import read as r  # noqa: E402
from crypto_signals import load, signals  # noqa: E402
from what_faded import ic, mean_se  # noqa: E402


def main() -> None:
    P = load(r.PANEL, "2026-12-24")
    _, ok, vol, beta, _ = signals(P)
    _, Z = r.reg.four(P, ok, "daily_full")
    both, share = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna()), Z["us_share"]
    p0 = P["fill_last"].where(P["close"].notna())
    f = (p0.shift(-5) / p0 - 1).where(ok & both.notna())
    y = f.sub(beta.mul(f.mean(axis=1), axis=0)) / vol
    R = {"unchanged": ic(both, y), "share alone": ic(share, y)}
    R["difference"] = R["share alone"] - R["unchanged"]
    B = pd.concat([pd.read_parquet(r.STORE / f"nl_results/coin_premia/{p}/books.parquet")[["America", "us_share"]] for p in ("dev", "full")]).dropna()
    B = {"unchanged": B.America, "share alone": B.us_share, "difference": B.us_share - B.America}
    for span, (a, b) in {"2021-24": ("2021-04-01", "2024-12-20"), "2025-26": ("2025-01-01", "2026-12-15")}.items():
        yrs = (pd.Timestamp(b) - pd.Timestamp(a)).days / 365
        for k in R:
            one = mean_se(R[k].loc[a:b], 10)[1] * yrs**0.5
            x = B[k].loc[a:b]
            m = mean_se(x, 10)[1] * 365 * yrs**0.5
            print(f"{span} {k}: rank correlation, error over one year {one:.4f}, seen at 80% power in 1, 2, 3 years {[round(2.49 * one / t**.5, 3) for t in (1, 2, 3)]} | money: deviation {x.std() * 365**.5:.1%}, error over one year {m:.1%}, "
                  f"seen in 1, 2, 3, 5 years {[f'{2.49 * m / t**.5:.0%}' for t in (1, 2, 3, 5)]}")
        print("   correlation of the two books", round(B["unchanged"].loc[a:b].corr(B["share alone"].loc[a:b]), 2), "of the two daily rank correlations", round(R["unchanged"].loc[a:b].corr(R["share alone"].loc[a:b]), 2))
    for eff in (0.005, 0.01, 0.012, 0.015, 0.02, 0.03, 0.039):
        se = mean_se(R["unchanged"].loc["2025-01-01":"2026-12-15"], 10)[1] * 1.96**0.5
        print("years to see a true rank correlation of", eff, "at 80% power:", round((2.49 * se / eff) ** 2, 1))
    assert np.isfinite(p0.to_numpy()).any()


if __name__ == "__main__":
    main()
