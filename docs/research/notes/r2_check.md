# Rule R2 checked against the new US panel (24 Dec 2026)

Open point 18 of `docs/WORKPLAN.md`. Code: `scripts/nl/tests_r2_check/`. No strategy or backtest was run; the tests'
own data functions were called with and without R2 (end 11 Dec 2026) and their saved results were read.

## Answer

- R2 changed **9 days** in the joined S&P 500 panel (8 where second share classes are dropped, without DISCK).
- From 2016 there are four: **MRO and WPX on 9 March 2020 and CHK on 13 March 2020 are wrong** (`us_panel` keeps the
  moves). **SBNY on 29 March 2023 is very likely wrong too**, and was not on the known list (judgement, see below).
  Only MRO was an S&P 500 member on its day.
- The five days before 2016 are real splits. But for **DISCA and DISCK** (August 2014) R2 makes the series worse: the
  delisted set already books the split, one day early (6 August), so the series shows +97% / +96% that day. Without R2
  the next day's -51% nearly cancels it; with R2 it does not, and the level stays doubled.
- **No verdict of the six tests can be expected to change.** The direct effect on any headline is at most 0.08 points
  of return a year, against shortfalls of several points or falsifiers that fired on data R2 does not touch.

## The days

Day returns in percent. "Factor" is what R2 did to the level.

| Ticker (`.dl`) | Day | Factor | Without R2 | With R2 | `us_panel` | Member | Finding |
|---|---|---|---|---|---|---|---|
| CERN | 2011-06-27 | 2 | -49.2 | +1.7 | before 2016 | yes | right (SEC share count x2.0) |
| COG | 2012-01-26 | 2 | -51.3 | -2.6 | before 2016 | yes | right (SEC share count x2.0) |
| CERN | 2013-07-01 | 2 | -49.3 | +1.5 | before 2016 | yes | right (SEC share count x2.0) |
| DISCA | 2014-08-07 | 2 | -50.6 | -1.3 | before 2016 | yes | right about the day, split counted twice (6 Aug: +97.1) |
| DISCK | 2014-08-07 | 2 | -51.0 | -2.0 | before 2016 | yes | the same (6 Aug: +96.2) |
| MRO | 2020-03-09 | 2 | -46.9 | +6.3 | -46.9 | yes | **wrong** |
| WPX | 2020-03-09 | 2 | -45.8 | +8.3 | -45.8 (marked suspect) | no | **wrong** |
| CHK | 2020-03-13 | 1/2 | +96.0 | -2.0 | +96.0 | no | **wrong** |
| SBNY | 2023-03-29 | 1/2 | +84.6 | -7.7 | no bar that day | no | very likely wrong |

By year: 2011: 1, 2012: 1, 2013: 1, 2014: 2, 2020: 3, 2023: 1 (on member days: 1, 1, 1, 2, 1, 0).

SBNY: the bank was in receivership, the stock had just begun to trade over the counter (-99.8% the day before) and
the set has no split row. A reverse split there is not plausible, but no second source in the store confirms it.

## Exposure of the six tests

All positions are long. "On the day" is weight times (R2 return minus true return), summed; positive means the test
was credited too much. "Later" is what the headline earned in the affected names **after** the wrong day: the repair
stays in the price history, so it can have changed later selection. It is not an error amount; removing those
positions would replace them by other names. Locked = 2019 to 2026 (7.9 years). Every test had 1 wrong day from 2016
on with the name a member (MRO) and 3 without (WPX, CHK, SBNY).

| Test | On the day, locked headline | Later, locked headline (points) | Development (DISC) later | Shortfall its RESULT.md states |
|---|---|---|---|---|
| learned_weights_v2 | MRO 1.0% weight: +0.54 points; SBNY 0.004%: -0.004. Total return 86.6% to 85.4%, 0.08 a year | -0.20 | +1.25 | 4.7 a year behind equal weight; falsifier 4 (abroad) |
| ath_trend | not held: 0 | -0.12 (MRO bought in March 2022) | not held | 8.0 a year behind SPY; 0 of 30 random-entry draws beaten |
| path_shape | SBNY 0.002%: -0.002 | +0.65 | -0.93 (books start 2015) | falsifier 4 (abroad) |
| reversal_lowturn | 0 (holdings not stored, see below) | 0 | 0 | book minus baseline -0.003 points a month |
| slope_rank | not held: 0 | +1.39 | -0.32 | 1.8 a year behind SPY at equal exposure |
| trend_factor | MRO 0.9%: +0.49; SBNY: -0.001. Total return 121.9% to 120.6%, 0.07 a year | +0.92 | +0.95 | rank correlation -0.011; 3.3 a year behind momentum |

- **Equal-weight comparisons** held MRO at about 0.17%: +0.09 points over the locked years.
- **DISC on the day:** no headline book held it across 6 or 7 August 2014. The equal-weight book of
  learned_weights_v2 did (0.25% weight, +0.24 points). Momentum comparison books held DISC afterwards (learned_weights_v2
  -2.7, trend_factor -1.8, slope_rank -1.4, path_shape -1.3 points, both classes).
- **ath_trend:** the three MRO trades of 2022 exist only because of R2. With it the March 2022 close was a new all-time
  high (1.02 times the earlier one), without it about half of it (0.51 to 0.54).
- **reversal_lowturn** stores no holdings. Instead of the position-size bound (1 name in 180, which could not have
  settled its hair-thin falsifier), the turnover of the names was looked up at the month ends around each day, with
  the test's own universe code. No signal selection and no return was computed. MRO had more turnover than 93% to 99%
  of the universe (the book draws only from the lowest 20% and 40%); WPX, CHK, SBNY and DISC were not in the universe.

## Could a verdict change?

- learned_weights_v2: no. Its locked margins are small (rank correlation difference -0.001), but falsifier 4 fired on
  the foreign set, which R2 does not touch.
- ath_trend: no. 0.12 points against 8 a year.
- path_shape: no. The falsifier that fired is abroad.
- reversal_lowturn: no. No exposure.
- slope_rank: no. Taking out the later MRO gains widens the shortfall against SPY. Falsifier 2 (not fired) lost more
  on the plain momentum side (2.4 points) than on the rule's side, so it stays not fired.
- trend_factor: not expected. Falsifier 1 would need the mean rank correlation to rise by 0.011 through one name in
  about 450, and development criteria 2 to 4 fail as well (alpha t 1.38 against 2.0). Not recomputed.

## Limits

- DISC positions from 2019 on are not counted: every look-back of these rules has left August 2014 by then (fitted
  weights have not).
- Rank correlations, fitted weights and training targets also saw the changed days. Their effect was not recomputed;
  no saved result allows it. The bound above for them is judgement.
- "Points" are sums of daily weight times return, not compounded, except where total return is given.
- `us_panel` starts in 2016. The earlier days rest on SEC share counts (CERN, COG) and the set's own split row (DISC).
- ath_trend's later figure rebuilds each weight from the stored trade (1/40 at entry, grown with the price over the
  account).
- Only days R2 changed were checked. The DISC case shows that a split row booked on the wrong day can pass both the
  join and R2; delisted-set series were not scanned for more of these.
