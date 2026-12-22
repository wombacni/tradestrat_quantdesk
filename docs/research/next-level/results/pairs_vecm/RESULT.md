# pairs_vecm: Tier C, falsified three times. The pairs do not stay together

**The repaired pairs strategy earned a little more than T-bills in 2005 to 2016 and clearly less in 2017 to 2026, and it also lost against T-bills in 60 funds since 2006. It is not worth a paper test.** All three falsification rules of the
pre-registration are met. Costs are not the main reason: from 2017 on the pairs earned nothing even before costs.

Average of all 12 variants, net of 5 bp a side and borrow, decided on yesterday's close, Sharpe on the return above T-bills, 95% intervals.

| | Development 2005 to 2016 | Locked 2017 to 11 Dec 2026 | 60 funds 2006 to 18 Dec 2026 |
|---|---|---|---|
| **Excess Sharpe** | **0.30** (-0.32 to 0.91) | **-0.66** (-1.23 to -0.11) | **-0.48** (-0.86 to -0.08) |
| At double cost / at 2 bp | 0.09 / 0.43 | -0.87 / -0.53 | -0.66 / -0.37 |
| Excess return a year | +0.53% | -1.15% | -0.26% |
| Volatility a year | 1.8% | 1.7% | 0.5% |
| Alpha against SPY a year (t) | +0.38% (0.7, needed 2.0) | -1.29% (-2.4) | -0.31% (-2.8) |
| Variants with a positive Sharpe | 9 of 12 | 0 of 12 | 0 of 12 |

## Why it does not work

**1. The test finds chance, not ties.** Among pairs of stocks whose prices both wander, 6.4% pass the cointegration test. Among pairs of made-up prices that have nothing to do with each other it is 6.3%. The test is also too generous:
at a nominal 5% it sees a tie in 11% of the unrelated pairs.

**2. The ties do not last.** In the six months of trading only 7 to 9% of the selected pairs still pass the unit-root test on their spread (5% would pass by accident), and 8 to 12% the cointegration test, across the three samples.

**3. Many small gains, as many large losses.** About half of the trades return to the mean and earn 3 to 4% of the money in them (stocks). The other half ends at the stop or at the end of the six months and loses 3 to 4%.

| Percent of the account a year | Development | Locked | Funds |
|---|---|---|---|
| Price gains of the pairs | +1.32 | -0.06 | -0.01 |
| Trading cost | -0.37 | -0.37 | -0.10 |
| Borrowing the shorts | -0.13 | -0.13 | -0.04 |
| T-bill interest lost on the long side | -0.29 | -0.59 | -0.11 |
| **Result above T-bills** | **+0.53** | **-1.15** | **-0.26** |

**4. The good years are one crisis.** 2009 supplies 97% of the excess growth of the development period; without its ten best days, all between July 2008 and May 2009, the total is negative (-1.3%). Financials supply almost two thirds of the trading result.

## The ladder from the thesis to our rule

Mean over their six thresholds, 102 half-year periods with trading from 2016 to 2024 (about 400 to 790 pairs a period). "Accumulated" is the sum of the period returns in logs, as in the thesis. "Sharpe" is theirs: per period, not annualised.

| Step | Accumulated, per unit of the first stock | Sharpe | Accumulated, per dollar in the trade | Sharpe | Forced exits |
|---|---|---|---|---|---|
| (a) their printed code | +2% | -0.48 | | | 17% |
| (b) sign error corrected | 0% | -0.52 | | | 17% |
| (c) both legs, weighted with beta | +24% | -0.35 | +12% | -0.86 | 17% |
| (d) index members of the time | +14% | -0.36 | +8% | -0.83 | 17% |
| (e) order filled one day later | +8% | -0.40 | +5% | -0.87 | 17% |
| (f) costs and borrow | **-79%** | -0.78 | **-38%** | -1.27 | 17% |
| (g) exit at the mean | -56% | -0.57 | -27% | -0.97 | 65% |

- **Costs decide.** They take 87 points in nine years, because entry and exit at the same threshold trade about 2,000 times a period for tiny moves. Exit at the mean trades less than half as often and helps, but not enough.
- **The sign error changes little:** the wrongly chosen pairs did about as well as the right ones. That fits point 1 above: neither group is really tied.
- No step beats T-bills in 2016 to 2024: every Sharpe is negative.

January to April 2025, four one-month periods, which is too short to conclude anything:

| Step | a | b | c | d | e | f | g |
|---|---|---|---|---|---|---|---|
| 0.5 standard deviations (their choice) | +1.5% | +1.9% | +3.6% | +3.6% | +3.8% | +2.4% | +3.1% |
| Mean of six thresholds | +2.6% | +2.7% | +5.1% | +5.1% | +4.1% | +2.8% | +3.7% |

### Does step (a) reproduce the thesis?

| | Thesis | Ours |
|---|---|---|
| January to April 2025, 0.5 standard deviations | +1.46%, Sharpe 0.02 | **+1.47%, Sharpe 0.04** |
| Sharpe 2016 to 2024 at 0.5 / 1 / 1.5 / 2 / 2.5 / 3 | -0.63 / -0.58 / -0.50 / -0.42 / -0.30 / -0.24 | **-0.62 / -0.62 / -0.53 / -0.47 / -0.36 / -0.28** |
| Forced exits | 15 to 25% | **17%** |
| Pair and threshold combinations traded | 190,652 | **181,403** |
| Accumulated return 2016 to 2024 | 100 to 125% (chart: up to 130%) | **-37 to +47%** |

Everything agrees except the accumulated return. With our T-bill rate (1.0% per half-year) and our spread of returns (about 2%), 100 to 125% would mean a Sharpe ratio slightly **above** zero, not the negative ones they print. So their accumulated return and their
Sharpe table do not fit each other under the formula they describe. One possible explanation is a T-bill rate that was not converted to half-years; we cannot tell from the text, and we do not have their data.

Differences that remain in (a): our price file was downloaded later (later dividends move their beta, because their model has no constant); members of 30 April 2025 from our table (503, of which 9 lack a price file and 11 a sector label); today's sector labels; alphabetical order of
the two stocks; how a period is averaged is taken from the text, since the listing does not show it; statsmodels 0.15. With the member list of December 2026 step (a) gives +15% and Sharpe -0.43.

## What the thesis got right and wrong

**Right:** the idea to test for a tie instead of a correlation; finding pairs on older data than it trades; the finding that pairs which break cause the losses; the honest remarks on costs, survivors and the short test; and its conclusion that plain pairs trading does not beat the market.

**Wrong, by weight:** no trading costs; entry and exit at the same threshold; no control for accidental pairs among 13,505; accumulated returns that do not match its own Sharpe ratios; a model without a constant, so beta depends on dividends paid later; one-legged "pairs"; the sign error
(real, but almost without effect); four months as proof.

## Falsifiers and the nine criteria

| Falsifier | Found | Met |
|---|---|---|
| 1. Development: Sharpe above zero and alpha t of 2 | 0.30, t 0.74 | **yes** |
| 2. Locked period above zero | -0.66 | **yes** |
| 3. Funds above zero, net | -0.48 | **yes** |

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero | **no** |
| 3 | Adds something | **no**, alpha t 0.7 |
| 4 | Trial count | **no**, deflated Sharpe 0.14 on 16 own trials (0.24 before the reader's extra figure was registered), 0.00 on all of the programme; overfitting probability 0.06 (reported, amendment A4) |
| 5 | Locked period | **no**, other sign |
| 6 | Replication | **no**, funds -0.48 (t -2.3) |
| 7 | Plateau, concentration | **no**: 75% of the variants positive, but 97% from one year and negative without the ten best days |
| 8 | Whole shares on 100,000 USD | yes, but coarse, see below |
| 9 | Re-implementation | yes: daily correlation 0.9998, Sharpe 0.297 against 0.301 |

Both verdicts of amendment A4 are Tier C. Confirmatory p-value (A9): 0.23. Smallest Sharpe the samples could detect with 80% power: 0.9, 0.8 and 0.6. The development result alone could therefore not have shown a small effect; the two later samples are significantly negative.

## Further registered figures

| Excess Sharpe | Development | Locked | Funds |
|---|---|---|---|
| Entry 1.5, exit zero, no stop / stop at 4 | 0.34 / -0.19 | -0.68 / -0.94 | -0.41 / -0.61 |
| Entry 1.5, exit half, no stop / stop at 4 | 0.36 / -0.14 | -0.66 / -0.93 | -0.38 / -0.57 |
| Entry 2.0, exit zero, no stop / stop at 4 | 0.48 / 0.08 | -0.53 / -0.81 | -0.36 / -0.57 |
| Entry 2.0, exit half, no stop / stop at 4 | 0.47 / 0.03 | -0.49 / -0.73 | -0.31 / -0.50 |
| Entry 2.5, exit zero, no stop / stop at 4 | 0.52 / 0.01 | -0.41 / -0.61 | -0.35 / -0.66 |
| Entry 2.5, exit half, no stop / stop at 4 | 0.48 / -0.09 | -0.41 / -0.65 | -0.34 / -0.64 |
| Distance method (Gatev et al.) | -0.36 (-0.88 to 0.08) | -0.82 (-1.61 to -0.21) | not run |
| Whole shares, 100,000 USD | 0.33 | -0.55 | not run |

- **The stop at 4 standard deviations made every variant worse, in all three samples.** It sells at the widest point and pays more costs. For the planned common risk layer: a stop is not automatically better. But the data flatter the variants without a stop, because companies that failed are missing.
- **Excess return by year, %.** 2005 to 2016: +0.9, -2.2, -1.8, +2.6, +6.2, -0.1, +0.2, +0.8, -1.2, -0.5, +0.6, +1.1. 2017 to 2026: -0.5, -3.0, -1.9, -2.1, -1.5, +2.7, -0.1, -2.8, -1.4, -0.7.
- **Pairs:** always 20 of 20 for stocks; funds 6 on average (0 to 18). Counts per selection step: `checks/selection_dev.json`.
- **Whole shares:** about 88 to 91 net lines of 310 to 370 USD (median) and 11 to 13 orders a day of about 180 USD. In development 3% of the targets round to zero (correlation with the exact book 0.998), in the locked period 17% (0.974). It is a little better than the exact book because an
  account nets opposite positions of different pairs.
- **Daily correlation, development and locked:** SPY 0.22 and 0.12, IEF -0.06 and -0.07; paper books: Nasdaq-100 momentum 0.06 and -0.11, S&P momentum 0.06 and -0.12, sector momentum 0.05 and -0.01, dual momentum -0.13 and -0.01, ETF mean reversion 0.04 and 0.03, core portfolio 0.09 and -0.09.
  It would diversify, but there is no return to add.

## How it was checked

- **Statistics:** own fast code (10,000 pairs in 0.06 s) against statsmodels on 2,290 real and made-up pairs: 133,556 decisions, none differs; largest difference of a test statistic 6e-10.
- **Look-ahead probe** passed before any performance number. The team's own ledger and the test bench agree to 1e-15 a day.
- **Blind re-implementation:** the pair lists were compared before any result. 147 of 149 cohorts are identical, in two cohorts one pair of twenty differs.
- **Ladder:** the lead typed the printed code once more, literally with statsmodels, and ran two periods that end in 2016: same pairs, trades and returns to six digits.
- One read by a third agent with frozen code (`2b16d32`), no rerun.

## Bugs, limits and notes

- **No bug was found in the rule.** No registry row is invalid.
- **Vendor volumes** contain split factors for some spin-offs that are not labelled. The two loaders recover them differently for 41 names; 10 of about 45,000 eligibility decisions change. For MTW our loader is probably wrong. Left as it was, decided before any result.
- `coint_johansen` of statsmodels compares with the price of the same day when there are no lagged differences. We used the textbook form (Q1); the two forms agree on how often, not on which pairs.
- **The fund set is less fresh than the pre-registration says.** It speaks of "a few curated funds" in the older pairs study; in fact 59 of the 60 funds (all but KIE) were in that study's list, under another rule. As the result is negative, nothing depends on it.
- **Survivors.** In 2004 only about 287 of 500 members have a price file; 112 of the 719 members of 2017 to 2026 have none. No held stock ever stops trading, so the -30% rule never acted. Pairs that broke because a company failed are missing: the true result is probably worse.
- The largest single losses are short positions in DELL, March to May 2026. Without the price result of DELL the locked Sharpe is -0.63 (computed once by the reader, registered).
- The literal reading of the exit "half" would change 4 to 9% of the trades in those variants (count only, ruling P1).

## Judgement

Do not trade it and do not refine it. The three samples agree on the mechanism: a one-year window cannot tell a real tie between two large stocks from an accidental one, so a better entry, exit or stop has nothing to work with. More filters on the same prices, such as the regression filters of the thesis,
would be fitted to noise. If pairs are ever tried again, the tie should come from outside the price history (two share classes, a fund and its holdings, a merger offer), not from a test over thousands of pairs.

Files: `result.json`, `checks/`; daily paths, pair lists, trades and weights in `data/store/nl_results/pairs_vecm/` (not in git). Code: `scripts/nl/tests_pairs_vecm`, `scripts/nl/reimpl_pairs_vecm`, `scripts/nl/finish_t7`. Rulings: `docs/research/pairs/QUESTIONS.md`.
