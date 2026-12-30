# ruff: noqa: E501
"""events_flow-r05: chances and money of a weekly book, best against worst fifth, half on each side, fully paid. Arithmetic on assumed sizes; no return read.
Swing 17% a year: books by lot on these coins swung 14.5 to 16.3% in 2022 to 2024 (r05_count.py), books ranked by a lasting measure 16 to 20% on 63 coins (crypto-r05). Four years, one-sided 5%."""
import numpy as np
from scipy.stats import norm

rng = np.random.default_rng(20261230)
SWING, YEARS = 17.0, 4


def line(name: str, spread: float, cost: float) -> None:
    net = spread * 26 - cost
    sr = net / SWING
    w = np.cumsum(rng.normal(net / 52, SWING / np.sqrt(52), (6000, 52 * YEARS)) / 100, axis=1)
    dd = 1 - np.exp((w - np.maximum(np.maximum.accumulate(w, axis=1), 0)).min(axis=1))
    print(f"{name:58s} {spread:5.2f} {cost:5.1f} {net:6.1f} {sr:6.2f} {100 * norm.sf(1.645 - sr * np.sqrt(YEARS)):6.0f} {100 * norm.sf((.75 - sr) * np.sqrt(YEARS)):6.0f} {100 * np.median(dd):6.0f} {100 * np.quantile(dd, .9):6.0f}")


print(f"{'':58s} spread % a week, cost % a year, net % a year, Sharpe, seen in 100, shows 0.75 in 100, largest loss middle and 1 in 10 (normal law: fat tails and a doubling short come on top)")
line("holders: largest fifth of tokens, as published (t 1.3)", .90, 3)
line("holders: the same less 40% after publication", .54, 3)
line("holders: half of the published", .45, 3)
line("holders: half after the 40%", .27, 3)
line("holders: top 30 coins of all kinds to mid-2021, less 40%", .90, 3)
line("deposits ranked: ceiling, everything sold, nothing before us", 1.06, 6.9)
line("deposits ranked: half sold before we come", .31, 6.9)
line("deposits ranked: scout's guess", .20, 6.9)
