# trend_restart: Tier C, stopped after development

**Buying an uptrend again when price closes above the last swing high after a correction made money from 1984 to 2012, but not because of the pattern. The days after such a signal were no better than any other day of the same long uptrends, and a level drawn at random did better than the swing high.
Simply staying in the trend was the better rule.** All three falsifiers are met, so the test ended there. The unread data stay unread.

## The owner's questions

1. **Does a market do better after such a signal than on other days of the same uptrend?** No. Per day it earned 0.027 daily standard deviations after a signal and 0.030 on the other trend days: difference **-0.003, 95% interval -0.016 to +0.009**. At best the pattern would be about a third better than an ordinary trend day; twice as good is ruled out.
2. **What does the strong day add?** Nothing visible. With a day of at least 1.4 usual days as the trigger instead of the average, the difference is -0.004 (-0.016 to +0.007). Seven of eight versions are below zero.
3. **Does the level matter?** Not as hoped. With a level drawn at random between the low and the high, all 200 runs did better than the swing high (median +0.001). The gap is small against the overall uncertainty, so it does not show that swing highs are harmful, only that there is nothing special about them.
4. **Is it worth adapting the rule to single markets?** No sign of it. Choosing the best version each year from earlier years only gave a lower Sharpe ratio than using all versions equally, 1995 to 2012:

| Yearly choice | Sharpe | Against the equal mix (0.88) |
|---|---|---|
| one version for all markets | 0.77 | -0.11 (-0.25 to 0.06) |
| one per asset class | 0.83 | -0.05 (-0.18 to 0.07) |
| one per market | 0.82 | -0.05 (-0.19 to 0.09) |
| one per market, looser rule | 0.82 | -0.05 (-0.20 to 0.10) |

None of these gaps is distinguishable from zero. A market could seldom choose for itself: none of 48 in 1995, 10 in 2005, 30 in 2012, because it had too few finished cases.

5. **Oil, an illustration and no evidence.** About 16 trades per version in WTI and 19 in Brent up to 2012. A little over half ended positive; the median result was below +1%, the mean +5 to +6.5%, from a few long rises (1996, 1999 to 2005, 2008). From 2010 to 2012 most trades lost. Results are price changes of the contracts held, before costs.

## Numbers, development, 48 futures, 2 July 1984 to 31 December 2012

| Net of costs | Pattern (mean of 8 versions) | Plain trend rule | Strong day (X1) |
|---|---|---|---|
| Sharpe ratio | 0.85 (0.46 to 1.26) | 1.09 (0.67 to 1.47) | 0.81 (0.42 to 1.24) |
| at double cost | 0.77 | 0.96 | 0.73 |
| Return a year, volatility | 3.5%, 4.1% | 11.2%, 10.3% | 3.2%, 3.9% |
| Largest loss | -15% | -31% | -15% |
| Alpha against the plain trend rule | **-0.2% a year, t -0.4** | | -0.3%, t -0.7 |

The good Sharpe ratio is the trend itself. Return and loss are smaller because the pattern holds fewer positions, not because it is safer per unit of return: it moves about a third as much as the trend book (beta 0.33).

| Falsifier | Result | |
|---|---|---|
| 1. pattern days not better than other trend days | -0.0028 | **met** |
| 2. net alpha against the plain trend rule not positive | -0.18% a year | **met** |
| 3. not better than the median random level | -0.0028 against +0.0014, below all 200 | **met** |

- Versions: difference between -0.0074 and +0.0020, seven of eight negative; Sharpe 0.64 to 0.91. Trades 818 per version, 65 sessions held on average. Ends: low broken 36%, time limit 35%, trend off 28%.
- Descriptions without a verdict: swing high before the low -0.006, after the low -0.001, deepest third of corrections +0.001. Equity +0.007, metals +0.004, bonds +0.002, energy -0.004, currencies -0.008, agriculture -0.010; every interval contains zero.
- Overfitting probability 0.39. Deflated Sharpe on 51 trials above 0.99, which only says that the trend return is not luck. Confirmatory p-value (A9, one-sided): 0.65.

## What was not looked at (ruling S1)

The locked period 2013 to March 2024, the 20 markets before July 1984, the 43 fresh markets, the 31 funds and the extras X2, X3, X4, X7 and X8. No return from them was computed. They remain usable for another idea. The oil cases therefore end in 2012, and nothing here speaks about oil in 2026.

## How far can this be trusted?

- **Look-ahead probe** passed before the first figure, for two versions, the strong-day variant and the benchmark. Its first run failed: decisions made on the last day of the data were not shown. That was corrected; no future price had been used.
- **Method check:** on 24 sets of random prices the difference is -0.0005 on average (error of the mean 0.0008), as it should be.
- **Account** equal to the futures engine of the bench to 1e-12 on made-up contracts with rolls and costs.
- **Blind second version**, from the frozen text alone: daily correlation 0.998 (needed 0.99), Sharpe 0.853 against 0.852 (needed within 0.05), the benchmark 1.098 against 1.086. Its difference is -0.0033 and its alpha -0.2% a year, so it meets falsifiers 1 and 2 as well. The placebo, X1 and X6 were not rebuilt.
  In the version compared market by market, 36 of 48 markets agree exactly. The others differ through weekend rows around rolls (ruling C2.7 supports the reading used here) and positions carried in from before July 1984. The lead first suspected the weekend rows alone; a registered check showed that this was not enough.
- **Order of events:** the lead saw the blind figures before running the first version. Its code and readings were finished before that; only three lines were reformatted afterwards.

## Limits

- **The power table in the frozen file was too kind.** It counted 984 signals per version, but 818 were bought, because signals during a holding are ignored, and the error of the difference is 0.0063 instead of 0.0055. The smallest difference seen with 80% power is 0.018, about 60% of a normal trend day. A small advantage of the pattern cannot be excluded; it would not matter in practice next to the plain trend rule.
- Today's liquid markets, prices sampled once a day, today's costs for the whole period.
- Long only, one definition of the trend, closes only. A chart reader may see other levels.
- The trend return of these years was already known from `xa_trend`, which also showed that it nearly vanished after mid-2013.

Files: `dev.json`, `result.json`, `probes.json`, `reimplementation.json`. Code: `scripts/restart/`, `scripts/nl/reimpl_trend_restart/`. Readings: `docs/research/restart/AMBIGUITIES.md`. Daily series and the list of oil trades are in the store, not in git.

---
Published: this summary and small result files. The full figures (over 100 KB each), the code and all daily series stay in the local research store.
