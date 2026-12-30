# masters-r06: check of the look at `ma_coin_trend_step`

**Agrees: not passed (30 December 2026).** Own code from the plan and sections 2 and 3 of `coin_neutral`: `scripts/research/center/masters/recheck_ma_coin_trend_step.py`. My figures were saved before the quant's note, code or series were opened. No row after 30 December 2024 was loaded.

## Side by side

| | Checker, first run | Checker, last close read as written | Quant |
|---|---|---|---|
| Whole book | 0.9216 | 0.9216 | 0.9216 |
| Large half, small half | 1.039, 0.684 | 1.037, 0.686 | 1.037, 0.686 |
| Lead (bar) | 0.355 (0.581) | 0.351 (0.581) | 0.351 (0.581) |
| Lead, changes of half charged | 0.358 | 0.355 | 0.355 |
| Lead, more and less traded | 0.198, 0.555 | 0.192, 0.554 | 0.192, 0.554 |
| Error, link of the halves | 0.353, 0.85 | 0.353, 0.85 | 0.353, 0.85 |
| Part of the gain, large and small | 67%, 33% | 67%, 33% | 67%, 33% |
| Swing: whole, large, small | 13.5, 8.0, 6.0% | same | same |
| Largest loss: whole, large, small | -15.3, -9.2, -8.3% | same | same |
| Whole, 2021, 2022, 2023, 2024 | 0.03, 1.36, 1.60, 0.45 | same | same |
| Large, by year | 0.11, 1.61, 1.52, 0.70 | 0.11, 1.60, 1.52, 0.70 | 0.11, 1.60, 1.52, 0.70 |
| Small, by year | -0.07, 0.98, 1.52, 0.04 | same | -0.07, 0.98, 1.52, 0.04 |
| Link with the past 112 days | -0.362 | -0.362 | -0.361 |
| Check B, largest gap a day | 1e-17 | 1e-17 | 3e-17 |

The task has no count of trades: the split books no trades of its own.

## Against his daily series (after the correction)

| | |
|---|---|
| Daily correlation: whole, both halves, charged halves, four volume cells | 1.000000 each |
| Largest daily gap | 7e-9 |
| Coin-days with the same half | 336,000 of 336,000 (first run: 63 differ) |
| Price steps, all symbol-days of the judged span | 0 differ |
| Coins the rule may hold | 0 cells differ |

## Every gap and its cause

| Gap | Cause | Who is right |
|---|---|---|
| Halves in the first run (lead 0.355 against 0.351) | I took "last close before D 00:00" from the panel, which carries a close at most 24 hours. In the holes of February and April 2022 that left 123 coin-days without a measure (sent to small); 63 of them are large with the close from before the hole. | Quant: the plan sets no age limit. Corrected in my script |
| Daily 7e-9, 56 days, March to May 2021 | Days in 2020 with eligible coins and every score zero: his volatility skips them, mine counted a gain of 0. With his rule the gap is 2e-17 | Neither: the text is silent |
| Link -0.362 against -0.361 | I took the past 112 days from the 00:00 close, he from each part's own close | Neither: the text is silent |

## Raw values and the split

| Symbol, day | Raw text of the seven days before (168 hours, 672 prices) | Step |
|---|---|---|
| BTCUSDT, 2022-06-15 | at most one decimal, last digits spread over 0 to 9 | 0.1, as his |
| DOGEUSDT, 2023-03-10 | five decimals, last digits spread | 0.00001, as his |
| 1000SHIBUSDT, 2024-03-20 | six decimals, last digits spread | 0.000001, as his |

- **Data of day D in his split:** none found. Steps sum days D-7 to D-1, the last close and the deviation end at D 00:00, volume and a leaver's half use the past only.
- **Rows of 2025:** none found. His loader filters on the date, his raw reader asserts stamps before 2025, his series end on 29 December 2024 and his step table on 30 December.
- Both runs read the same panel, so a fault in the panel itself would be in both.

## Unclear in the plan or the rule

| Point | My choice | Weight |
|---|---|---|
| Trend score of a coin with fewer than 112 days: a missing sign as zero, or the mean of those there are, or all five needed | zero, chosen on check A before any half was formed | whole book 0.922, 0.915, 0.946: the third fails check A |
| "Last close before D": any age, or the panel's 24 hours | see above | lead 0.004 |
| "Under 48 prices": prices or hours | prices | no coin-day differs |
| "Largest loss": compounded or summed | compounded | whole -15.3% or -16.5% |
| Coins without a measure: counted in the middle or not | not counted | none have no measure |
| A leaver's volume half for the cost of closing | kept, as the price-step half | not measured |

Not recomputed (not in my task): money in the market, costs by half, double cost, error from the real days, length of stay, link with volume and deviation.
