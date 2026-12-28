# Eight signals on futures held together: good to 2012, faded since

28 December 2026, screening, no locked data (cut at 2021-12-31). 57 markets, returns within one contract, lag 1, costs by `config/research/neutral.yaml`. Signs and windows from publications, fixed before the first look
(new to the desk: basis momentum, skewness, value, seasonality and hedging pressure on futures). Code: `scripts/research/neutral/futures_*.py`.

Net Sharpe ratio (before costs in brackets):

| Book | 1980-99 | 2000-12 (built on) | **2013-21 (looked at once)** |
|---|---|---|---|
| Seven market-neutral signals, equal weight, trading band | 0.40 (0.60) | 0.71 (0.93) | **0.00** (0.28) |
| Trend of 1, 3, 12 months | 1.01 (1.12) | 0.94 (1.04) | **0.45** (0.61) |
| Half and half | 0.80 (0.97) | 1.10 (1.26) | **0.42** (0.65), t 1.2, loss -26% |

Alone in 2013-21: carry -0.29, momentum 0.23, basis momentum 0.22, skewness 0.08, value -0.52, season -0.26, hedging pressure -0.14, trend 0.46.
**Verdict:** dropped. The premia between markets faded and cost 2% to 4% a year to hold; what is left is trend. 2022 to September 2025 were not opened.

Newly listed perpetuals sold short (2021-24): 0.31 net, new coins 0.48 (t 0.9), loss -34%. Dropped.
