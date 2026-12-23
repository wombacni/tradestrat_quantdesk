# intraday_band: the noise-band intraday trend passes its three checks, but misses the bar (Tier C)

**From 2022 the rule beat the funds held for the same time after 1 bp a side. The lead is within chance, was gone from May 2024, was not there in 2016 to 2021 and did not appear on the German index.**

## The rule

SPY and QQQ, half each. Every 30 minutes from 10:00 to 15:30 New York a fund is held if its price is above its usual move by that time (14 earlier days) and above the day's average traded price; otherwise not. Orders fill at the next minute's open and everything is sold at the close. Size follows the fund's volatility, at most 1.5. The published claim: Sharpe 1.33 for 2007 to 2024. Expected here: about 0.35 that the locked excess return is above zero, 0.15 that it beats the held funds.

## Figures

Excess return a year and Sharpe, after 1 bp a side. "Held" is the same funds at the rule's average amount (about 0.2 of the account).

| Book | Development 2016-21 | Locked 2022 to 11 Dec 2026 | German index 2013-26 |
|---|---|---|---|
| Rule | 2.9%, **0.59** (-0.14 to 1.27) | 5.0%, **0.83** (-0.06 to 1.61) | 0.2%, **0.03** |
| Rule at 2 bp | -0.5%, -0.09 | 1.8%, 0.30 | -4.2%, -0.62 |
| Before cost | 6.2%, 1.28 | 8.2%, 1.36 | 4.6%, 0.69 |
| Held | 4.3%, 1.11 | 1.6%, 0.39 | 1.5%, 0.41 |
| Buy and hold | 21.3%, 1.11 | 7.9%, 0.39 | 7.7%, 0.41 |
| Long and short | 6.1%, 0.74 | 8.6%, 0.93 | -2.7%, -0.26 |

Locked: return a year 9.3% (held 5.7%, buy and hold 10.4%), largest loss -5% (-6%, -30%). Rule minus held: +3.4% a year (-1.3 to 8.5). QQQ alone 1.10, SPY alone 0.36. Alpha against SPY t 1.85, beta 0.12. From May 2024: Sharpe **-0.24** (buy and hold 0.67).

## Costs

The rule trades about 320 times the account a year, so 1 bp a side costs 3.2% a year. Break-even is 2.6 bp locked (1.9 in development, 1.1 on the German index). Cheaper labelled models show more, but there are no quotes to support them.

## Falsifiers (locked)

1. Not above the held funds at 1 bp: **not fired** (5.0% against 1.6%).
2. Negative at 2 bp: **not fired** (+1.8%).
3. Break-even below 1 bp: **not fired** (2.6 bp).

In development the first two would have fired.

## The nine criteria

Passed 1 and 5. Failed 2 (development interval includes zero, negative at double cost), 3 (alpha t 0.96), 4 (deflated Sharpe 0.59), 6 (German index t 0.11) and 7 (one year gives 56% of the development gain; without the best 10 days it is -2.7%). 8 not shown (no whole-share run), 9 not claimed. **Tier C** (cap B).

## The check before reading

The reader's own simulator, a plain loop over minute bars, gave the same decision and fill at every one of 17,892 half hours per fund in development (1,497 sessions) for the rule, the long-short, constant-size and larger-size forms. Daily returns, the held-funds row and break-even agreed to rounding. After the read it also matched the locked rule trade by trade. No look-ahead and no missing cost were found. Unadjusted previous close and a cost-free held row follow the registration.

## What the test does not show

- Whether the fills are obtainable: no quotes, no delay beyond one minute, no closing auction.
- It is not blind: the bars were read to 2026 by other rules and the paper covers the data to April 2024.
- Five years cannot separate a Sharpe of 0.8 from zero. The locked gain came mainly from 2022 and 2023.
- The short leg needs a margin account that was not verified.
- The German set is a bid-price CFD, not the same market.

No second version is suggested: the development years, the recent years and the other market give no single repairable cause.

Files: `result.json`, `result_locked.json`, `replication_dax_cfd_2013_2026.json`, `result_tier.json`. Code `scripts/nl/tests_intraday_band` (`finish_reader.py` added after the reads). Daily paths in `data/store/nl_results/intraday_band/`, not in git.
