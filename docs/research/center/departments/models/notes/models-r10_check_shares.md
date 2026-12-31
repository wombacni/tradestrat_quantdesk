# models-r10 check: mo_industry_companies and ma_cheap_winners_fund

Own code: `scripts/research/center/models/check/r10_check_shares.py`. US data to 31 December 2021.

## Own figures, written blind, 2026-12-31 22:51 CET

| | industry | cheap winners |
|---|---|---|
| Tested lead a year | +6.86% | -7.25% |
| Ratio; t; point | 0.49; 2.35; 1.650 | -0.53; -0.94; 1.895 |
| Slope on SPY | 0.90 | 1.39 |
| Second line a year | +4.68% | +1.49% |
| Periods; cases | 276 months; 276 renewals of 15 | 9 years; 427 places, 27 endings |
| First line; pass | yes; YES | no; NO |
| Largest fall, money, month ends / daily | 48.9% / 59.8% | 47.6% / 58.3% |
| Plain lead: book, rival, SPY | 13.55, 8.87, 7.43% | 15.23, 13.74, 16.13% |
| Cost a year; mean bp a side | 1.12%; 8.31 | 0.27%; 13.68 |
| Double cost: lead, t | 5.72%, 1.96 | -7.52%, -0.98 |
| Without best year: lead, t | 6.07%, 2.06 (2020) | -5.80%, -0.95 (2021) |

Lead by year, industry 1999-2021, %: 21.8 1.8 13.5 13.8 18.0 -8.7 11.8 -9.4 20.9 10.8 14.3 14.5 -10.3 0.7 2.8 -1.2 -0.0 12.5 -0.7 -5.5 -5.3 34.7 6.8
Lead by year, cheap 2013-2021, %: -2.2 -11.5 -10.7 3.0 -17.9 -6.3 -30.7 -3.3 14.3
Blind JSON kept in the session scratchpad. Small choices of mine: rf DGS3MO of the day before by
calendar days; SPY reset at each fill; ties by one lot stream, seed 20261231; price rise = total return.

## After opening the builder (final code holds two mends of my own, figures below)

| | industry mine | builder | cheap mine, mended | builder |
|---|---|---|---|---|
| Lead a year | 6.86% | 6.32% | -6.72% | -6.72% |
| Ratio; t | 0.49; 2.35 | 0.45; 2.14 | -0.48; -0.87 | -0.51; -0.87 |
| Slope; second line a year | 0.90; 4.68% | 0.92; 4.75% | 1.36; 1.51% | 1.36; 1.50% |
| First line; pass | yes; yes | yes; yes | no; no | no; no |

**Agrees, both cards; no gap changes pass or no pass.** Given the builder's names, my account returns
his monthly series with correlation 1.00000 (book and rival, both cards). Gaps, each named:
- Industry, +0.56 points: the yardstick. He sums daily SPY less bill (a stake reset every day, free);
  I hold SPY as the book is held (reset at the monthly fill). SPY lead 7.93% against 7.43%. The sheet
  is silent; his card 9 holds SPY like the book, so card 5 is not treated alike. His is the harsher here.
- Industry, -0.03 points: the lot. 24 of 276 months tie at fifth place; the reading names a seed, not
  the draw. Ten other draws of his: lead 6.21 to 6.76%, t 2.08 to 2.26. Monthly correlation 0.999.
- Cheap, mine at fault (mended): the latest 10-K must be the latest one, not the latest with a full
  year; and a year is a holding year (reading 7), not a calendar year. Then: the 50 are then his names every year.
- Ratio on card 9: he divides by the scatter with 1 degree taken off, I by the regression's (7 df).
- His fault, without effect: `share_figures` lets `understated_1e6` through (139 rows, 29 companies),
  against reading 7. The 50 are unchanged; a few names of the large rival differ (mean 13.741/13.743%).
- Without best year (decides nothing): 5.1 and -9.3% his (slope kept), 6.1 and -5.1% mine (refit).
- **Largest fall is a reporting trap.** His 25.3 and 33.3% are shares of the money at the top, gains
  included. In units of the fixed stake the same series fall 60 and 58% (daily; month ends 49 and
  47%); SPY 70% (his way 46%). Say which, or show the stake figure.

## Industry card: does later knowledge come in?

- Three most traded shares: **no.** 63 sessions to the day of decision, main line fixed at a month end
  from data to then, fill at t+1.
- Today's code (`tickers.famaindustry`): **in principle yes, in the result hardly, as far as it can be seen.**
  2010-21: the SIC filed by then differs from today's for 2.8% of book share-months (rival 3.2%), the
  48-industry would change for 2.0% (2.4%); where it would, the picks did *worse* than their industry.
  Without any code: 0.4% of the ended among the 500 most traded, 0.06% of the living (small).
- The picks against their own published industry (month, gross, rough): +1.0% a year, t 0.6; 1999-2009
  +4.7%, t 0.8; rival -0.8%, t -1.2. 1999-2009 has **no SIC of the day on file: unproven there.**
- Second line: the published five best less all 48 (no code of today in it) is +4.2% a year, t 1.6,
  before cost, against the book's 4.7% over its rival. The second line does not rest on the code.

Source check: panel against `stocks.parquet` 25 rows (gap under 1e-7); French against raw zip, 240 equal.
Left open by the sheets: how SPY is held (card 5); how the lot is drawn; "largest fall" (share of top
or of stake); price rise or total return (card 9); what a "year" is (only the reading says).
