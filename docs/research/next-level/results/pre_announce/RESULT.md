# pre_announce: expected reporters did a little better, but the book did not beat holding the same stocks (Tier C)

**No: a monthly book of mid-sized US stocks due to report, chosen where trading bunches around reports, earned about 3.5 points a year less than the equal weight of the same stocks at the same exposure from 2019 on. The plain difference between expected reporters and other stocks was positive but weak.**

Rule: at each month end, take stocks with four releases in the past year whose date a year earlier falls in the coming month (and no release in the past 30 days), trading USD 5M to 100M a day; of those in the top fifth by the share of volume in reporting months, at most 40 at 1/40, held one month; 15 bp a side; two window lengths (12 and 48 months), averaged.

Expected: a difference of 0.1% to 0.2% a month, the book 0 to 2 points behind.

## Figures

Return a year / excess Sharpe / largest loss.

| | Development 2012-18 (survivors only) | Locked 2019 to Oct 2026 | Replication: USD 100M and more, same years, 5 bp |
|---|---|---|---|
| **Book** | **3.9% / 0.32 / -20%** | **6.1% / 0.25 / -43%** | **12.4% / 0.70 / -23%** |
| Equal weight, same exposure | 8.1% / 0.69 / -17% | 10.5% / 0.44 / -37% | 10.5% / 0.69 / -16% |
| SPY | 12.1% / 0.91 / -19% | 16.9% / 0.76 / -34% | 16.9% / 0.76 / -34% |

Book minus equal weight, mean a year:

| Cost a side | Development | Locked | Replication |
|---|---|---|---|
| 5 bp | -2.1 | -1.4 | +2.1 (t 0.9) |
| 15 bp | -3.8 (t -1.9) | -3.5 (t -1.1) | +0.9 (t 0.4) |
| 30 bp | -6.3 | -6.5 (t -2.1) | -0.9 |

Expected reporters minus the month's other stocks, % a month (t):

| | Development | Locked | Replication |
|---|---|---|---|
| All regular reporters | 0.11 (0.7) | 0.29 (1.6) | 0.42 (1.5) |
| Top fifth by volume bunching | -0.05 | 0.06 | 0.35 |
| Bottom fifth | 0.33 | 0.58 | 0.93 |

The paper's main claim, the volume condition, came out reversed.

The month was predicted correctly for 88%, 87% and 87% of expected reporters (others: 6%, 7%, 5% reported).

## Falsifiers fixed in advance

1. Expected reporters not above the others, locked: **not met** (+0.29%, t 1.6).
2. Book not above the equal weight at 15 bp, locked: **met** (-3.5 points).
3. Top fifth not above all regular reporters, locked: **met** (0.06% against 0.29%).
4. Large companies, difference not positive: **not met** (+0.42%, t 1.5).

## Nine criteria

Passed 1 (reader's judgement), 5 (locked Sharpe 0.25 against 0.32), 6 (large band, t 1.51, barely above 1.5) and 8. **Failed 2** (development Sharpe 0.32, -0.29 to 0.95), **3** (alpha t -2.06), **4** (deflated Sharpe 0.38), **7** (one year is 69% of the gain; -7.5% without the best 10 days). 9 not run. **Tier C.** Confirmatory p 0.98.

## A fault found after the read

In the 12-month book, three stocks (NANO, PLT, DICE) stopped trading and their ticker was later reused. The code reads this as a gap, not a delisting: the positions stayed frozen (up to 43 names and 110% exposure) and booked the price jump when the ticker came back. Roughly 0.5 points a year on the average at most: no verdict changes. Nothing was rerun. The 48-month book, without this fault, was 0.8 points a year behind. The series code is shared with `earn_reaction`.

## Limits

- Not blind: `earn_reaction` had read these prices and the calendar.
- Before 2019 only survivors have prices; development counts neither way.
- Delisted-stock set of doubtful origin, no delisting returns; third-party release calendar without dates confirmed in advance.
- The replication uses other stocks, not other years.

## A second version

None recommended. Large companies, the only hint, have now been read (t 0.4).

Numbers: `result_*.json`; daily paths in `data/store/nl_results/pre_announce/`, not in git.
