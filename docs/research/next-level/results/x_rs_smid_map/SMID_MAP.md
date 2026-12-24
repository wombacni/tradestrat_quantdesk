# The third map: the same questions on smaller companies, with those that disappeared

Exploratory, no tier. Members of the S&P MidCap 400 and SmallCap 600, signals 2017 to 2021, nothing after 31 December 2021 was
read. Plan with every definition: `../../prereg/x_rs_smid_map.md`. Five tests were written down before any return was computed.
Returns are in points over 126 sessions (about six months), before costs, bought at the next close.

## The answer

**All five tests are open. None is confirmed, refuted or contradicted.**

- **The owner's claim is not shown.** Stocks that have just begun to beat their sector and the market over three months did
  3.4 points better than a random member, but the range is -2.6 to 9.4. All of it comes from one year, 2020.
- **One figure is steady, and still not confirmed.** Stocks strong over six months against sector and market did 2.1 points
  better than stocks with the same 12-1 momentum, above zero in each of the five years as the plan
  defines it.
- **The plan expected this.** It said before the run that five years give poor power and that "open" was the likely outcome.

## The five tests

- **e1** is the return against the average of all eligible members on the same day, that is, against a random pick.
- **e2** is the return against members of the same 12-1 momentum fifth, so it shows what is left beyond plain momentum.
- The **placebo p** is the share of 2,000 runs with stocks swapped at random that did as well; the plan takes the larger of it
  and a p from resampling blocks of months.

| Test | What is measured | Estimate | Wide 95% range | p | 2017 | 2018 | 2019 | 2020 | 2021 | Without best year | Same volatility | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 6-month strength: rising sales growth against not (e2) | -0.2 | -6.2 to 5.8 | 1.00 | 3.5 | -1.7 | 0.1 | -3.9 | 2.1 | -1.3 | 0.2 | open |
| S2 | month after an onset: 10-day slope rising against not (e2) | 0.7 | -6.8 to 8.2 | 0.47 | -0.7 | 0.6 | 0.9 | -4.6 | 11.1 | -1.0 | 0.7 | open |
| S3 | strong over 6 months (e2) | 2.1 | -0.5 to 4.8 | 0.052 | 3.2 | 2.3 | 1.3 | 1.2 | 3.3 | 1.8 | 1.2 | open |
| S4 | 3-month onset against a random member (e1). The owner's claim | 3.4 | -2.6 to 9.4 | 0.19 | 0.7 | -0.6 | -0.5 | 15.2 | -0.4 | -0.2 | 0.7 | open |
| S5 | 3-month onset against same momentum (e2) | 3.8 | -2.5 to 10.1 | 0.18 | 1.0 | -0.8 | -0.1 | 16.5 | -0.7 | -0.1 | 1.0 | open |

An estimate below zero has p = 1 by the plan's rule. The family of five is corrected with Benjamini-Hochberg at 10%; no test passes.

## The owner's claim: S4 and S5

- **One year.** 2020 gave 15.2 points. The other four years lie between -0.6 and 0.7. Without 2020 the figure is -0.2.
- **The two p-values disagree.** The placebo p is 0.004, the month-block p is 0.19. The plan takes the larger, because the
  placebo alone was too easy on made-up data where winners move together.
- **Only the smaller index.** S&P 600: 7.1. S&P 400: -1.3.
- **Only the most volatile fifth.** There it is 19.7 points; the four calmer fifths lie between -2.1 and -0.8. Against stocks of
  the same volatility the whole figure is 0.7.
- **S5 reads the same** (600: 7.5, 400: -1.1, without 2020: -0.1).
- So on smaller companies too there is no onset edge outside the rebound of 2020.

The owner's sentence filled in, for onsets over 1, 3, 6 and 12 months, next six months (description, months weighted equally):

| Began to beat sector and market over | Against the market | Against a random member |
|---|---|---|
| 1 month | 1.1 | 0.3 |
| 3 months | 4.2 | 3.4 |
| 6 months | 1.9 | 1.1 |
| 12 months | 1.2 | 0.4 |

None of the figures against a random member lies beyond noise.

## The six-month level: S3

- 2.1 points, above zero in each of the five years (1.2 to 3.3), 1.8 without its best year, 1.2 against stocks of the same
  momentum and volatility.
- p is 0.052 (placebo p 0.022). It does not pass the correction for five tests. It is not confirmed.
- **It is the third time about this size shows.** First map: 1.3 from 2011, picked with hindsight (0.5 over the whole 2005 to 2018).
  Second map: 2.1 on 2019 to 2021. Here: 2.1 on other companies, but in market years the second map had partly read.
- **Do not lean on "every year".** The lead ran a simplified check outside the registered run, with strength defined across
  stocks instead of the plan's definition: 2.7 points over 54 months and 3,618 events, but by year 2.9, 0.6, 1.0, 8.5 and -1.3.
  The sign of each year depends on the exact definition. This check is not in the result files.

## The other two hints: S1 and S2

The hint of rising sales growth did not return: -0.2, against 2.6 in the second map. A 10-day line still rising a month after an
onset shows nothing: 0.7.

## Early recognition of the winners

- **Six months:** after a three-month onset 5.3% of events end among the best 5% of the day and 4.0% among the worst 5%
  (`both_ends.csv`).
- **Twelve months, the view the fourth falsifier uses:** 5.7% of flagged stocks are later among the best 5%, against 5.1% of all
  stocks, and 5.0% among the worst 5%. The gap of 0.9 points (0.1 to 1.8) is not beyond the noise range.
- **So the fourth falsifier is met:** the onset does not help to find the later winners.
- **Looking backward looks better than it is.** Two thirds of the yearly winners showed the onset before half their run, against
  one fifth of the others. That view picks the winners after the fact.

## How much, and how long it goes on (description)

- **After a three-month onset** (both lines at least one standard unit up over 63 sessions) a stock gained on average 2.1 points
  on the market in the next 126 sessions and 3.5 in 252; a random member gained 0.4 and 1.0. The median was -1.4 and -3.0, and
  fewer than half beat the market. The few large winners carry the mean.
- **Length:** the median episode was 66 to 76 sessions by start year, 2017 to 2020 (the mean of two exit rules: the 100-day average
  of the relative line, and a fall of two units).
- **Sectors:** under the fall of two units the median runs from 67 sessions in Utilities to 100 in Health Care (all: 90; Energy 71).
  Shuffled sector names differ as much one time in four (p 0.26), so this is no usable difference.
- **Against random starts:** under the fall of two units 90 sessions against 87; under the 100-day average 55 against 42.

## Must the settings be estimated again?

- No yearly, quarterly or monthly re-estimation beats the fixed setting with a range above zero, for any of the four settings.
- The chosen value almost never changed: not once in the yearly and quarterly forms, and at most twice in a monthly form.
- Yearly against fixed, in points: slope window 1.7 (-2.4 to 8.2), frame 2.9 (-0.4 to 7.9), threshold 3.6 (-2.9 to 11.7),
  exit fall -1.0 (12 months only, too few for a range).
- **Five years cannot answer how often to re-estimate.** The comparison has about 30 months, for the exit 12.

## The rest of the description

Beyond noise: 17 of 316 cells (about what chance gives), 0 of 44 contrasts, 8 of 79 winner shares. In the made-up panels without
any effect chance gave 5 to 7%. 18 of the 22 contrasts (rising line, acceleration) are above zero, none beyond noise.

## The companies that disappeared

- 250 series end by 2021: 38 cash and 18 stock mergers, 105 quiet ends, 50 in good standing, 32 in distress, 7 unknown. The
  action feed gives reasons only from July 2020, so before that they are mostly inferred from the last prices.
- Events of companies gone by 2021: S1 439 of 4,313, S2 271 of 2,628, S3 469 of 4,516, S4 and S5 285 of 2,718. The series
  ended inside the six-month window for 171, 75, 188 and 69.
- **The delisting table does not move the results.** Under the two other tables no estimate shifts by more than about 0.6 points
  (S3: 1.6 and 2.1; S4: 3.1 and 3.4).

## Limits

- **Power is poor.** An effect had to be about 4.5 to 6 points for S1, 3.5 to 5 for S2, 2.5 to 3.5 for S3 and 1.7 to 2.6 for S4
  and S5 to be found in 8 of 10 cases (the plan's judgement, before the run).
- **Noise check on made-up panels:** 2.4% of p-values below 0.05 in the usual panels, 4.3% where winners move strongly together
  (highest single test 6.0%; limit 8%). At least one false confirmation in 4% and 6% of panels. The wide range covered zero
  in 96% and 93%.
- Five years, one crash. March 2020 has many marked days, on which nothing is signalled or filled.
- Not blind: the hints were picked on S&P 500 stocks in the same market years.
- The floor (5 USD, 5 million USD a day) drops about a fifth of the members. Nothing here speaks for them.
- All figures are before costs. A round trip costs about 0.3 to 0.4 points, double that at double cost.

## What follows

Advice; the owner decides.

- **No strategy and no locked read from this map.** The years 2022 to 2026 stay unopened on both universes.
- **Only one thing is left standing over the three maps:** strength over six months against sector and market, beyond plain
  momentum, about 2 points per half-year before costs. It is not confirmed.
- **If one more step is wanted**, it is a single pre-registered test of exactly that, on the locked years of both universes, read
  once. Not a strategy with onsets, slopes or filters.
