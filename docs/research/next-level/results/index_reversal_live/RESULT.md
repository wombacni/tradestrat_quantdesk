# index_reversal_live: Tier C

**Buying SPY and QQQ after a weak day, with a price seen before 15:40: positive in both US periods, but not more than its share of the market explains, carried by a handful of days, and wrong on the
German market, which was the decisive test.** No falsifier was met, four of the nine criteria fail. It does not earn a slot in the paper account on its merits.

Sharpe ratios on excess returns, net of 2 bp a side, average of all eight cells, 95% bootstrap intervals:

| Set | Price seen before the close | Own lag-1 form (tomorrow's close) | Difference |
|---|---|---|---|
| Development, 2016 to 2021 | 0.75 (0.15 to 1.32) | 0.28 (-0.49 to 1.13) | 0.47 (-0.64 to 1.27) |
| Locked, 2022 to 11 Dec 2026 | 0.59 (0.14 to 1.09) | 0.57 (-0.24 to 1.34) | 0.02 (-0.78 to 0.84) |
| **DAX minute bars, Oct 2013 to Dec 2026** | **-0.27 (-0.75 to 0.25)** | 0.10 (-0.44 to 0.61) | -0.37 (-0.92 to 0.21) |
| MDY, IJR, RSP, VTI, 2003 to 2026 | not possible (no minute data) | 0.38 (0.08 to 0.76); at 5 bp 0.21 (-0.10 to 0.55) | |

For comparison, simply holding SPY and QQQ half and half had 1.03 in development.

| Alpha a year (t) | against SPY | against 50/50 SPY and QQQ | against SPY at double cost |
|---|---|---|---|
| Development | 1.6% (0.69) | 1.3% (0.57) | 0.9% (0.39) |
| Locked | 3.4% (1.30) | 3.5% (1.29) | 2.5% (0.95) |

## What decided it

- **DAX, the decisive replication: wrong sign.** Seven of eight cells lose. Both required statistics are negative: plain net excess t -0.93, after subtracting the index at the same average exposure t -1.68
  (needed +1.5). It loses even before costs. No reversal rule had ever been run on these bars in this project.
- **A few days carry the result.** Without the ten best days the total goes from +31% to -5% in development and from +29% to -12% in the locked period. 9 April 2025 alone is 40% of the locked sum. 2020 supplies 62% of development.
- **No proven alpha.** The largest alpha t of any cell is 1.33 in development and 1.93 in the locked period; needed 2.0 on the average.
- **The early price is not proven to help.** The lead of 0.47 over the lag-1 form in development shrank to 0.02 in the locked years and is negative on the DAX. Falsifier 2 (must beat the lag-1 form in both periods) was avoided by a margin of 0.02.
- **The four funds** pass at 2 bp (t 1.94) and fail at the protocol's 5 bp (t 1.05); both were required.

## The nine criteria

Tier C under both verdicts of amendment A4. The pre-registration capped this repeated family at Tier B in any case.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Interval above zero, double cost | yes: 0.15 to 1.32; 0.64 at double cost; look-ahead probe on the minute bars passed |
| 3 | Adds something | **no**: alpha t 0.57 |
| 4 | Trial count | **no**: deflated Sharpe 0.65 on 25 own trials; overfitting probability 0.08 (reported) |
| 5 | Locked period | yes: 0.59 against 0.75; but this family's locked years had been read before |
| 6 | Replication | **no**: 0 of 2 |
| 7 | Plateau, concentration | **no**: all 8 cells positive, but 2020 is 62% and the best ten days are more than everything |
| 8 | Tradable | yes: 100,000 USD in whole shares gives 0.74, tracking error 0.02% a year |
| 9 | Re-implementation | yes: daily correlation 0.999998, Sharpe gap 0.001 |

Confirmatory p-value (A9): 0.28. Smallest Sharpe the development sample could detect: 0.85 to 1.14, so the US sample alone cannot settle the question; that is why the DAX carried the weight.

Cells, 15:40 form, development / locked Sharpe:

| | no VIX filter | VIX above its median |
|---|---|---|
| entry 0.10, one day | 0.18 / 0.66 | 0.12 / 0.29 |
| entry 0.10, until above half | 0.47 / 0.79 | 0.31 / 0.30 |
| entry 0.20, one day | 0.83 / 0.69 | 0.76 / 0.41 |
| entry 0.20, until above half | 0.99 / 0.77 | 0.80 / 0.34 |

The VIX filter lowers the Sharpe in all eight comparisons, as the pre-registration expected ("gain 0.00"). No cell is picked.

Correlation with the paper books, development / locked: `meanrev_etf_opt` 0.40 / 0.31 (its lag-1 record), `portfolio_core` 0.45 / 0.40, momentum books 0.37 to 0.41 / 0.33 to 0.36; SPY 0.53 / 0.60, IEF -0.18 / 0.02.
Average exposure 9% and 14%, invested on 23% and 31% of days, largest loss -8.3% and -6.8%.

## What this means for the paper book `meanrev_etf_opt` (a proposal, nothing was changed)

The live book buys SPY, QQQ, IWM and DIA at an internal bar strength below 0.15 and sells above 0.5; it gets a sixth of the account and also sits inside `portfolio_core`.

1. **On the evidence it should not hold a full sixth.** Proposal: keep it as an observation book without weight in the portfolio decision, take it out of `portfolio_core` at the next version, and give its sixth to
   T-bills or to a candidate that passes.
2. **If it stays, one fixed form:** the one tested here. SPY and QQQ, half of the sleeve each, average of the eight pre-registered cells, price at 15:40 ET (12:40 on early closes), market-on-close order the same day. The reason is only that this form was fixed before
   its test. The 0.15 entry was tuned, and IWM and DIA have no minute-bar test.
3. **Do not swap in the best-looking cell** (entry 0.20, exit above half, no filter). That would be a choice made after seeing the results.
4. **Practical limits.** The current sleeve is about 16,700 USD. One of the eight cells in one ETF is then about 1,040 USD, a single share of SPY or QQQ: too coarse. The averaged form needs the 100,000 USD tested here, or fractional tracking in the
   model book only. The live job decides 12 to 25 minutes before the close, so its price can be later than the 15:40 tested here, and it reads highs and lows from the IEX feed, which no test covers.

## Data errors and bugs found on the way

- **Xetra closes at 14:00 on the last trading day of each year, but the stored DAX bars run to 17:29.** With the usual 17:10 cutoff the signal would have used prices from after the fill. Fixed by calendar, checked on all 13 days.
- The store's VIX close of 6 Feb 2026 is wrong (20.37, correct 17.76): corrected by ruling C12. A run with FRED's VIX throughout gives identical results in both US periods.
- The raw SPY minute files hold bars after 13:00 on three early closes of 2025; only `store.read_intraday_1min` removes them.
- Found in review before any number existed: an undefined benchmark return on RSP's first day would have stopped the one-time read of the four funds.

## Limits

- The locked US years were not untouched: this family has been read many times here. The DAX bars are quotes of a CFD, close to the index but not the same (daily correlation 0.99).
- DAX check after the read (rulings C18, C20): the blind re-implementation gives the same DAX result, Sharpe -0.265, daily correlation 0.999996. Its first run stopped in the file loader before any number; two loader lines were
  changed and it was run once more. Both runs are logged; the check has no influence on the tier.
- The minute store ends on 11 Dec 2026, a week before the date in the frozen file.

Files: `dev.json`, `locked.json`, `rep_dax.json`, `rep_mid_small.json`, `probe*.json`, `result.json`. Code: `scripts/nl/tests_index_reversal_live`, `scripts/nl/reimpl_index_reversal_live`, `scripts/nl/finish_t5`.
Daily paths: `data/store/nl_results/index_reversal_live/`.
