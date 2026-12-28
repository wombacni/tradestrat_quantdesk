# Selling volatility on coins at the price sellers got: nothing left in 2025 and 2026, small coins included

28 December 2026. Plan: [`coin_options.md`](../../prereg/coin_options.md), frozen and pushed before the read (commit `0e758622`). Straddles of 30 days on Deribit's trades, hedged daily, after costs.

| Book | Sharpe, January 2025 to 24 December 2026 | Before costs | At double costs | 95% interval | p | Verdict |
|---|---|---|---|---|---|---|
| `small`: SOL, XRP, BNB | **0.02** | 0.32 | -0.28 | -1.39 to 2.19 | 0.49 | **NOT SHOWN** |
| `large`: Bitcoin, Ether | **-0.06** | 0.27 | -0.39 | -1.27 to 1.49 | 0.54 | **AGAINST** |

Single coins: SOL -0.18, XRP 0.00, BNB 0.54, Bitcoin 0.29 (2025 0.92, 2026 -0.34), Ether -0.54. Worst day 9 to 11 standard deviations, largest loss 20% at 15% volatility. Correlation with the coin trend -0.08.

**The same by plain arithmetic** (`options_after.py`): volatility sold against volatility of the 30 days that followed, points a year.

| | Sold | Came | Gap, mean | Gap, median |
|---|---|---|---|---|
| SOL | 72.7 | 74.5 | -1.8 | 1.5 |
| XRP | 72.0 | 72.0 | 0.0 | 0.8 |
| BNB (92 days) | 48.2 | 45.3 | 2.9 | 5.7 |
| Bitcoin | 42.7 | 42.7 | -0.1 | 3.9 |
| Ether | 63.3 | 68.2 | -4.8 | -1.1 |

- **The premium of 2021 to 2024 (10 points on Bitcoin, 7 on Ether, at the index) was gone.** On most days the seller of Bitcoin volatility still won a little and lost it on a few.
- **Fewer professionals did not mean better pay.** Small coins paid no more than Bitcoin. The spread was not the obstacle: trades started by sellers stood within half a point of the middle.
- Without its worst day `small` has 0.36, `large` 0.20: not one accident.

**Limits.** Nothing was sold on days with fewer than two trades started by a seller (sold on 13% of days for BNB, 43% to 72% for the others); these may have been the better or the worse days. One volatility for all strikes, sizes unknown, no margin calls. Two years confirm only a strong effect. Not recomputed by a second person; the arithmetic above uses only the volatility sold and the price path.

Reopen only if implied stands clearly above realised volatility again over several months.
