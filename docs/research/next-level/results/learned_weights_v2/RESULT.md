# learned_weights_v2: falsified in the locked period and abroad (Tier C)

**No: free to learn the signs itself, the model did not rank S&P 500 stocks better than the plain equal-weight mix of the same five metrics in 2019 to 2026 (both had no ranking power at all), and on five foreign indices its US weights ranked stocks worse than the mix.**

Read once on 23 Dec 2026 by `reader-learned-v2`; frozen hash `61a1a3c05bd3...`.

## What it learned

A ridge regression, refitted each year on all months so far, on 12-1 return (MOM), nearness to the 52-week high (HIGH), distance to the 200-day average (MA200), 126-session own move against SPY (RES) and volatility. A negative number means the data turned the published sign round. Least-shrunk version, absolute weights summing to 1:

| Fit | MOM | HIGH | MA200 | RES | low vol |
|---|---|---|---|---|---|
| 2005 | .29 | -.21 | -.19 | .10 | -.20 |
| 2008 | .43 | .03 | -.24 | .09 | .21 |
| 2009 | .06 | -.35 | -.38 | .17 | -.03 |
| 2012 | .18 | -.18 | -.49 | .11 | -.04 |
| 2015 | .28 | -.10 | -.43 | -.05 | -.14 |
| 2018 | .25 | -.15 | -.47 | -.04 | -.09 |
| 2019 | .23 | -.14 | -.53 | -.02 | .09 |
| 2021 | -.02 | -.33 | -.37 | .12 | -.16 |
| 2023 | -.02 | -.34 | -.47 | .12 | -.06 |
| 2025 | .12 | -.21 | -.37 | .16 | -.14 |
| Fits reversed, of 21 | 2 | 20 | 21 | 7 | 17 |

MA200 was reversed in every fit, HIGH in all but one, low volatility in most; momentum mostly kept its sign. The books therefore held stocks far below their high and their average, volatile and weak: they sat at position 0.05 to 0.25 on each metric (0.5 is the average stock, the mix's books 0.79 to 0.90).

**Stop check:** correlation of the learned forecast with the mix in development -0.64, -0.72, -0.75 (three shrinkage strengths; stop above +0.9). No stop.

## Ranking power (mean monthly rank correlation with the next month's return, t in brackets)

| Months | Learned | Equal-weight mix | 12-1 alone | Learned minus mix |
|---|---|---|---|---|
| Development before 2011 (59) | -0.069 (-2.4) | -0.014 (-0.4) | -0.012 (-0.4) | -0.055 (-1.3) |
| Development from 2011 (96) | -0.002 (-0.1) | 0.002 (0.1) | 0.007 (0.4) | -0.005 (-0.1) |
| **Locked, 2019 to 2026 (96)** | **-0.005 (-0.3)** | **-0.003 (-0.2)** | **-0.001 (-0.1)** | **-0.001 (-0.0)** |
| Abroad, 2009 to 2026 (215) | -0.021 (-2.0) | 0.013 (1.1) | 0.021 (1.7) | -0.034 (-1.6) |
| Abroad from 2019 (96) | -0.023 (-1.6) | 0.022 (1.3) | 0.026 (1.4) | -0.045 (-1.5) |

**After momentum is taken out,** the learned forecast has -0.005 (t -0.4) in the locked period, -0.003 abroad and -0.008 abroad from 2019: nothing is left.

**Falsifiers.** 1 (stop): not met. 2 (locked difference or own correlation not positive): met. 3 (nothing after momentum): met. 4 (abroad, whole and from 2019): met in both. Abroad the learned forecast was negative in all five countries, and each of the five metrics kept its published sign there, weakly. The development period, which was expected to flatter the learner, did not.

## Books (30 names, 5 bp, fill next close). Return rows cannot be decided by samples this short.

| | Return a year, dev / locked | Excess Sharpe | Largest loss |
|---|---|---|---|
| Learned | -0.1% / 8.2% | 0.10 / 0.32 | -77% / -50% |
| Equal-weight mix | 6.5% / 7.9% | 0.39 / 0.35 | -48% / -37% |
| Plain 12-1 momentum | 3.7% / 13.2% | 0.23 / 0.47 | -63% / -41% |
| Equal weight of all | 8.7% / 12.9% | 0.45 / 0.57 | -58% / -40% |
| SPY | 7.5% / 15.6% | 0.42 / 0.70 | -55% / -34% |

Names replaced per month (locked): learned 16 to 20%, mix 20%, momentum 14%; one-way turnover about 2.5 times a year. Other delisting returns (0%, -100%) give a locked Sharpe of 0.32 and 0.30.

## Was it the missing failed companies?

Published long sides on the complete US history (best tenth minus the average tenth, % a month, t):

| | 2006 to 2018 | 2019 to 2025 |
|---|---|---|
| 12-month momentum | 0.14 (0.4) | 0.63 (1.2) |
| 52-week high | -0.25 (-1.0) | 0.00 (0.0) |
| Residual momentum | 0.03 (0.2) | 0.25 (1.0) |
| Low volatility | -0.01 (-0.0) | -0.81 (-1.9) |

No clear answer. In 2006 to 2018 the published signs barely worked even with every failed company included, and no reversal is significant. Survivorship may have produced part of the learned signs; this cannot separate it from weak signals. These are all-stock portfolios, gross, at the formation close.

**Correction.** The frozen constants took the wrong end of the volatility sort (high instead of low) for this table. I found it after the read, recomputed from the same portfolios, and marked the two registry rows invalid. No criterion uses it.

## Data rules

R1 carried 709 of 773 short price holes. R2 rescaled nine "unrecorded splits". The five before 2019 (CERN twice, COG, DISCA, DISCK) were intended. It also rescaled MRO and WPX on 9 March 2020, CHK on 13 March 2020 and SBNY on 29 March 2023, which are very probably real moves (the oil crash, a bank failure; from memory, not checked against a second source). One learned book held MRO that day at 3% and so shows about 1.6% too little loss once. Too small to change an answer; the rule needs repair before reuse.

## Verdict and limits

Tier C: criteria 1, 2, 3, 4 and 7 fail, 5 holds, 6, 8 and 9 are not shown. Confirmatory p 0.83; deflated Sharpe 0.19 on the line's 32 trials.

Not blind. The delisted-stock set is of doubtful origin and has no delisting returns (-30% assumed). The foreign set holds survivors only and fills all countries on one common day. No independent re-implementation; I recomputed the development rank correlations and two fits outside the code (they agree) and found no look-ahead.

## Third version

The pre-registration named one: add the 5- and 21-session own moves, relative volume and volatility ratio with free signs, if this one did not stop. It did not stop, so it is allowed. **I advise against it on the present data.** In 2019 to 2026 none of the learned mix, the fixed mix or momentum ranked anything, and more free signs fitted on a biased panel add more ways to chase the last pattern. The training signs did not hold in the months added after 2018 either: two of the five (MA200, RES) flipped back.

What would have to change:
- **Complete training data**, with failed companies from well before 2011. This is the main repair.
- **Signs fixed where long complete history supports them** (momentum, residual momentum), free or dropped elsewhere. Note that the parent's constrained version fell back to the plain mix.
- **Not simply more shrinkage towards zero:** all three strengths gave the same answer, because shrinking changes size, not sign. **Not a rolling window**, which would follow each flip faster.

This says nothing against learned models with many inputs on complete data. It says these five metrics, learned on this panel, do not carry.
