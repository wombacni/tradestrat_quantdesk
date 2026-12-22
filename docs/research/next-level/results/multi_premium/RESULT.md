# multi_premium: Tier B by the criteria, unproven, not for trading

**Six frozen sleeves in one book gave a steadier ride than each benchmark in all three periods, but no proof that the book adds anything to a plain 60/40 portfolio.** Neither falsifier was met. Criterion 3 ("adds something") failed, so Tier A is out.
The frozen text allows a live book only with sleeves that reached Tier A or B themselves. None did, so its live version is T-bills alone.

Excess Sharpe ratios (return above T-bills per unit of volatility), net of costs, signal on yesterday's close, average of all four cells, 95% intervals:

| Period | multi_premium | 60/40 | rb_core alone | SPY |
|---|---|---|---|---|
| Development, 2009 to 2018 | **1.09** (0.52 to 1.71) | 0.98 (0.42 to 1.59) | 0.79 (0.24 to 1.39) | 0.79 (0.29 to 1.33) |
| Locked, 2019 to 11 Dec 2026, **not blind** | **0.78** (0.19 to 1.42) | 0.64 (0.00 to 1.28) | 0.65 (0.05 to 1.28) | 0.70 (0.17 to 1.37) |
| Futures, July 1985 to 2006 (core and trend only) | **0.83** (0.40 to 1.28) | 0.64 (0.23 to 1.06) | 0.64 (0.21 to 1.05) | |

| Total return, volatility, largest loss | multi_premium | 60/40 | rb_core alone | SPY |
|---|---|---|---|---|
| Development | 5.2%, 4.4%, -5.5% | 9.2%, 9.0%, -17.6% | 5.0%, 5.9%, -8.2% | 12.7%, 16.4%, -27.1% |
| Locked | 7.2%, 5.5%, -9.6% | 9.9%, 11.5%, -21.2% | 7.7%, 7.5%, -16.1% | 15.6%, 19.3%, -33.7% |
| Futures (above T-bills) | 3.2%, 3.9%, -7.7% | 6.1%, 10.1%, -29.7% | 3.6%, 5.8%, -16.0% | |

| Paired difference of the Sharpe ratio | against 60/40 | against rb_core | against SPY |
|---|---|---|---|
| Development | +0.12 (-0.36 to 0.51) | **+0.30 (0.06 to 0.56)** | +0.29 (-0.26 to 0.74) |
| Locked | +0.15 (-0.20 to 0.48) | +0.13 (-0.18 to 0.47) | +0.08 (-0.36 to 0.47) |
| Futures | +0.19 (-0.15 to 0.54) | **+0.20 (0.06 to 0.34)** | |

It **earned less money** than 60/40 and SPY in every period. The gain is a smaller loss, not a higher return. At double cost, the crypto sleeve's own cost included, the Sharpe is 1.01, 0.70 and 0.79.

## Read this before using the tier

1. **The B rests on criterion 6 alone.** The futures set was pre-registered for it (t 3.71, needed 1.5), but the frozen text itself says "not independent": the tests of rb_core and xa_trend had read the same futures before. It holds only those two sleeves, without stocks, crypto, overlays and netting.
   Read strictly ("data nobody in this project had used") the criterion is not met and the tier is **C**.
2. **The locked period is not blind.** It holds development years of mom_div (to 2021) and crypto_trend (to 2022), and public results of several sleeves were known when the rule was written. It is a check, not a test.
3. **Gold carries the lead after 2019.** Without gold the locked Sharpe is 0.60 (-0.03 to 1.29), below 60/40. In development gold cost something (1.16 without it).
4. **The alpha is small and mostly known premia.** Against market, size, value, momentum, profitability, investment and credit: 2.0% a year in development (t 1.9) and 1.4% in the locked period (t 1.1). Nothing here may be called skill (A11).
5. The smallest Sharpe the samples could detect is 0.85 (development) and 0.89 (locked). A lead of 0.1 to 0.2 over 60/40 cannot be settled with them.

## The nine criteria (same verdict with and without the overfitting gate: 4 cells, it does not apply)

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.52 to 1.71; 1.01 at double cost |
| 3 | Adds something, against SPY **and** 60/40 (C17.8) | **no**: alpha t 2.41 against SPY, 1.75 against 60/40 (needed 2.0); mixed with 60/40 +0.07 (-0.19 to 0.31), with SPY and T-bills +0.22 (-0.11 to 0.49) |
| 4 | Trial count | yes: deflated Sharpe 0.99 on 50 own trials, most of them near copies of the book. With all 1,334 trials of the programme it is 0.02 |
| 5 | Locked period | yes: 0.78 against 1.09 |
| 6 | Replication | yes as pre-registered (0.83, t 3.71); see point 1 |
| 7 | Plateau, concentration | yes: all 4 cells positive; largest year 23%; without the best 10 days 43% instead of 60% in total |
| 8 | Tradable | yes: whole shares at 100,000 USD give 1.10 |
| 9 | Blind re-implementation | identical: correlation 1.0000, largest daily difference 2e-16 |

Confirmatory p-value (A9, alpha against SPY): **0.0081**.

- **Falsifier 1** (Sharpe not above rb_core alone in development or locked period): not met. The interval of the lead is above zero in development and in the futures set, not in the locked period.
- **Falsifier 2** (not above 60/40 in the futures replication): not met.

## Cells

| | Development | Locked |
|---|---|---|
| volatility over 252 days, with overlays | 1.22 | 0.80 |
| 252 days, without overlays | 0.95 | 0.71 |
| 756 days, with overlays | 1.20 | 0.84 |
| 756 days, without overlays | 0.93 | 0.75 |

## What each sleeve brings (report only)

| Left out | Development | Locked |
|---|---|---|
| nothing | 1.09 | 0.78 |
| rb_core (K1) | 1.06 | 0.68 |
| xa_trend (K2) | 1.01, loss -7.1% | 0.75, loss -15.0% |
| mom_div (K3) | 1.00 | **0.80** |
| crypto_trend (K4) | 1.01 | 0.68 |
| tsy_eom (O1) | 1.02 | 0.77 |
| muni_cef_january (O2) | 1.03 | 0.76 |
| gold | 1.16 | 0.60 |

- Average share and part of the risk, locked period: core 41% and 52%, trend 47% and 19%, stocks 7% and 22%, crypto 5% and 4%; both overlays together 4% of the risk.
- Correlations: core and trend 0.71 in both periods, stocks with either 0.40 to 0.52, the others -0.12 to 0.22. **Effective number of independent bets: 4.5 of 6 in development (from 2015), 4.3 in the locked period**, with equal weight on each. Most of the risk sits in the two that move together.
- `passed only` (chosen after the sleeve tests): T-bills alone, no Sharpe. With the core kept as remainder it is rb_core: 0.79 and 0.65.
- Crypto share changes charged with 27.5 bp instead of nothing: no visible change.

## Against the six live paper books

Equal weights, their lag-1 records, common days. The books' parameters were chosen after looking at data to 2021, and their stock tests miss delisted companies: that flatters **them**.

| | multi_premium | six books | half and half | SPY |
|---|---|---|---|---|
| 2011 to 2026: Sharpe | 0.83 (0.40 to 1.29) | 0.78 (0.38 to 1.21) | 0.84 | 0.73 |
| Return, volatility | 5.7%, 4.8% | **15.6%**, 18.7% | 10.9%, 11.1% | 13.4%, 17.1% |
| Largest loss | **-9.6%** | -31.2% | -20.4% | -33.7% |
| 2011 to 2018: Sharpe, return, loss | 0.92, 4.1%, -5.5% | 0.76, 11.3%, -22.6% | 0.84, 7.9%, -11.3% | 0.78, 11.2%, -19.3% |
| 2019 to 2026: Sharpe, return, loss | 0.78, 7.2%, -9.6% | 0.82, 20.1%, -31.2% | 0.86, 13.9%, -20.4% | 0.70, 15.6%, -33.7% |

Daily correlation 0.68 (0.62 before 2019, 0.71 after). Difference of the Sharpe +0.05 (-0.34 to 0.48): none visible. Half and half: +0.06 (-0.02 to 0.15). The book lowers the risk of the paper account roughly as holding more cash would, with a slightly better ratio that is not significant.

## Years (total return, %)

| | 2009 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| multi_premium | 7.8 | 11.8 | 6.4 | 6.0 | 1.2 | 5.2 | -1.6 | 7.2 | 10.1 | -0.9 | 13.1 | 8.2 | 6.4 | -5.2 | 8.9 | 10.3 | 12.5 | 4.2 |
| 60/40 | 11.7 | 13.5 | 7.9 | 11.3 | 15.6 | 11.9 | 1.7 | 7.7 | 13.7 | -2.0 | 21.8 | 16.6 | 15.1 | -16.6 | 16.8 | 14.2 | 13.9 | 2.3 |

It was ahead of 60/40 in 3 of 18 years: 2018, 2022 and 2026 to date.

## Can it be traded at Alpaca with 100,000 USD?

Technically yes, with effort. Whole shares: Sharpe 1.10, but only 79% instead of 83% invested, because small stock positions round to zero; 238 orders a month (248 with the 30-stock version; the text had guessed 150), 1,675 with fractional orders.
It needs a margin account (the cells with overlays borrow on about 560 of 2,516 days, largest gross 1.3; the average book in whole shares on 22 days), a short position in MUB every January (15% of the account) and crypto. The 1.3 cap bound on 5% of the order rows with overlays.
Not modelled: rejected short orders, thin municipal funds, fills away from the close.

## Data, code, corrections

- Rulings C17 and C21, all made before a number existed. Trials: 4 cells and 46 valid extra runs in development; one locked and one replication read (`locked_reads.csv`).
- Every cell of all six sleeves was rebuilt with its frozen code and equals the saved paths: largest gap 2e-16 in development, 4e-12 in the locked read. For rb_core the futures years 2005 and 2006 (503 days) had no saved path to compare with.
- Three bench functions were replaced in our code, the bench is unchanged: `sleeve_shares` has no start date, `_month_ends` is wrong before a holiday, `drifted` ignores interest, costs and delistings.
- The double-cost path also doubles the 27.5 bp inside the crypto sleeve, which the engine's does not.
- **Bug found in the development run:** the order count for fractional shares scaled prices but not dividends and stopped. Fixed with a test, the row is marked invalid. No other run used that path.
- No stock that the book held was delisted in development (the store has none before 2026), so the stock sleeve is biased upwards.
- Code: `scripts/nl/tests_multi_premium/`, `scripts/nl/reimpl_multi_premium/`, `scripts/nl/finish_t6/`; all numbers: `result.json`; daily files: `data/store/nl_results/multi_premium/` (not in git).
