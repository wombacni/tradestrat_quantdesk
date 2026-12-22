# Technical momentum and risk rules: what the evidence says

Design phase, 22 December 2026. **No backtest and no forward return was computed for this file.** Literature: `notes/L1_indicators.md` and `notes/L2_risk.md` (links and read levels there), older notes W1, W2, X3, X4 in
`../next-level/ideas/notes/`. The lead checked the figures marked ✓ against the text of the source. Grades: A = replicated or corrected for multiple testing, B = one good study, C = weak design or interested author, D = books, blogs, hobby tests. "J" = our judgement.

## Answer first

1. **Most indicators are one indicator.** 34 candidates on S&P 500 stocks hold about 5 independent pieces of information. RSI, MACD, Bollinger, short averages and distance to the 50-day average are one axis; golden cross, 200-day average, 10-month average and 6-month return another.
2. **A weekly and a monthly signal are not automatically two time frames.** The usual weekly 10/30 average and the 10-month average correlate at 0.95. Three separate horizons need month 10, week 4/13 and day 5/20.
3. **No serious source shows that MACD, RSI, ADX or aligned time frames earn money in large US stocks after costs.** Moving-average rules on the index stopped working in the mid-1980s once the search for the best rule is counted. The idea is untested rather than refuted; the prior is low.
4. **What has some support in large caps:** 12-1 month momentum (weak after 2000), distance between short and long average, smooth price paths among winners.
5. **"Overbought" is not a sell signal.** Far above the average and accelerating stocks did better over the next months, not worse.
6. **Cutting losses sooner does not raise profit.** Tight stops cost return in every serious test on large stocks. Wide stops lower risk and return a little. The famous stop-loss gain under momentum comes mostly from the short side, which we do not trade.
7. **The best supported risk rule is to hold less when volatility is in its highest fifth.** For a long-only stock book that is an expectation, not a finding.

## A. Trend signals

| Signal | Best sources | Result, costs | After publication, data snooping | Grade | Net value for us (J) |
|---|---|---|---|---|---|
| Moving-average crossings, index | Brock et al. 1992; Sullivan, Timmermann, White 1999 ✓; Bajgrowicz, Scaillet 2012; Fang et al. 2014 | Best of 7,846 Dow rules 17.2% a year, **7.8% when acted on a day later** (Sharpe then not significant) ✓; S&P futures 1984 to 1996 adjusted p 0.91 ✓ | No edge 1987 to 2011; with false-discovery control none from 1962 on even without costs | A, negative | 0 return, smaller drawdown |
| Moving averages, stocks | Han, Yang, Zhou 2013; Han, Zhou, Zhu 2016; Avramov et al. 2021 (21/200 distance) | Distance: 10.0% a year long-short, value weighted, t 2.15 ✓, gross. Trend factor 1.63% a month, gross | Trend factor on the 500 largest, 2001 to 2019, weekly hold: Sharpe -0.02. No independent test of the distance after 2018 | B- | 0 to +3% a year |
| Time-series momentum | Moskowitz et al. 2012; Hurst et al. 2017; Kim et al. 2016 | Works across futures, long and short | Weaker after 2009; much of it is volatility sizing. Our `xa_trend` and `ind_trend`: smaller losses, no gain over the same mix or over one market signal | B | drawdown only |
| Channel breakout | same rule sets as above | as moving averages | gone on large indices | B, negative | as averages |
| MACD, RSI | none on large US stocks with a multiple-testing correction. Thesis CBS 2025 (survivors, no costs): RSI, SMA, EMA, MACD none beat the market; combining them reduced swings, not raised return (our review: `../pairs/THESIS_REVIEW.md`) | | | D | 0 |
| ADX | small foreign index papers | | | D | unknown |
| Volume confirmation | Lee, Swaminathan 2000; Gervais et al. 2001 | High volume strengthens momentum **through the losers**; winners do not gain. Volume shock: 0.5 to 0.9% over 20 days in large firms, gross, to 1996 | not retested | B, against | 0 |
| Volatility contraction (NR7, squeeze) | none | predicts the size of the next move, not its direction (J) | | D | 0 |
| 52-week high | George, Hwang 2004 | positive to 2001 | negative once the average distance is in the regression | C | 0 |
| 12-1 momentum, large caps | W1 part B, X3 | about +0.5% a year over the market, not distinguishable from zero. Our `mom_div`: Sharpe 0.50 and 0.37, SPY 0.55 and 0.39 | live funds level with their index | B | 0 to +2% |
| Trend quality (R² of the path) | Cai, Li, Keasey 2026; frog in the pan (Da et al. 2014) | Winners with a clear path 8.8% per six months, all winners 7.75%, ragged ones 6.0% ✓; all US stocks 1926 to 2023, gross | one paper, weaker in large firms | B- | 0 to +2% |
| Several time frames in line | **no test found.** Nearest: blends of fast and slow signals help for the market (Goulding et al. 2023) | | | none | unknown |
| Machine learning on prices | Gu et al. 2020; Jiang et al. 2023 | 500 largest: long-short Sharpe about 1, weekly, gross, turnover 700% a month | no figure with a day's delay | B | not reachable with a few indicators |

## B. Exhaustion and reversal

- **Overextension:** larger distance above the average predicts higher returns for up to 12 months (Avramov, B-). Accelerating winners do better (Chen et al. 2018, C+). Selling because a chart looks stretched works against the evidence.
- **Short horizon:** one week to one month tends to reverse in most stocks (W1). This supports waiting with a *purchase* while a stock is stretched. It does not support selling one.
- **Industry run-ups** do not lower the average return but raise the odds of a crash (Greenwood et al. 2019, B): a reason for smaller size.
- **RSI divergence:** only vendor and hobby tests (D). **MAX effect:** real in all stocks, small in large ones (B, C).
- **What is left as a reversal signal is the change of trend itself** (Clare et al. on the S&P 500, C: "change of trend is the best stop"). The design uses that: the middle trend turning down is the exit.

## C. Risk rules

| Rule | Where it helps | Where it hurts | Evidence | Grade |
|---|---|---|---|---|
| Stop-loss, theory | returns with positive serial correlation | random walk: always lowers the expected return; **mean reversion: hurts** | Kaminski, Lo 2014 | A |
| Tight stops (under 10%) | almost nowhere | stocks: a 0% daily stop loses over 20% a year where holding earns 15.2% ✓ | Lo, Remorov 2017, 1964 to 2014, net of half the spread | A |
| Wide stops (12 to 16%, two weeks) | lower volatility; per unit of risk about as good as holding | raw return below holding ✓. The paper is unclear on the risk-adjusted size: its text says "as well or a little better", the certainty equivalents printed next to it (14.9 to 16.3% against 18.3%) say worse ✓ | same | A for return, open for risk-adjusted |
| Stop under momentum | crash months, mostly of the **short** side | | Han, Zhou, Zhu: long-short 0.99 to 1.93% a month ✓. Winners alone 1.24 to 1.53% (15%, intraday limit fills) ✓, but at a 10% stop only +0.03 with their 2014 fill rule. We cannot get those fills. Working paper | B crash, D long-only |
| Trailing stop 10 to 20% | downside risk in falling markets | lowers return | Dai et al. 2021, 1926 to 2016 (abstract) | B |
| ATR or chandelier stop | unproven | | books; one simulation; 10 ATR in a stock trend paper by a fund seller (X3) | D |
| Time stop, profit target | mean reversion, as part of the signal | targets cut off the winners that pay for a trend book (J) | theory only | C |
| Volatility target | long-short momentum (Barroso, Santa-Clara 2015; Daniel, Moskowitz 2016) | after costs no gain for factors other than the market (Barroso, Detzel 2021); real-time market Sharpe 0.42 against 0.46 (Cederburg et al. 2020) | A long-short gross, D long-only net |
| **Cut only in the top volatility fifth** | equity markets +0.07 Sharpe, drawdown 6.6 points smaller on average ✓ (with leverage in calm months); momentum factors also without leverage | value and investment factors, hence probably reversal | Bongaerts, Kang, van Dijk 2020, net of 3 to 5 bp | B |
| Inverse-volatility sizing | mixed asset classes | may shrink the best stock winners | Moskowitz et al.; Kim et al. 2016 | B futures, D stocks |
| Less exposure in drawdown | detects a broken strategy | return falls; the rebound is missed | Van Hemert et al. 2020 (simulation) | B |
| "Portfolio heat" | trader-book idea, no test found. With equal slots and a wide stop it is a fixed number | | | none |

**Fair comparison.** Holding 60% of any strategy and 40% T-bills has the same Sharpe ratio and about 60% of the drawdown. So a rule must be compared at equal volatility and against a twin that simply holds less.

## D. Measurement: which indicators are the same?

`scripts/tech/design/redundancy.py`, tables in `data/`. S&P 500 members as of each date (354 names with full data on average) and 40 ETFs, last session of 731 weeks, 2005 to 2018. The program cuts the data at 31 Dec 2018 on loading. Rank correlation across names, averaged over weeks. Correlations over time within one stock, and the ETFs, give the same picture.

**34 indicators, effective number of independent ones: 4.9 for stocks, 5.4 for ETFs.**

| Axis | Members, correlation with the first | Kept |
|---|---|---|
| Slow trend (6 to 12 months) | month close to 10-month average; week EMA 10/30 0.95; SMA 50/200 0.92; close to SMA200 0.91; 6-month return 0.87; 12-1 return 0.68 | month 10; 12-1 return as ranking |
| Middle trend (about 3 months) | day EMA 20/50; **week EMA 4/13 0.99**; 3-month return 0.90; MACD line 0.87 | week EMA 4/13 |
| Short move (days to a month) | distance to SMA50 in ATR; RSI(14) 0.93; MACD line 0.92; EMA 10/20 0.91; 1-month return 0.82 | distance (upper limit) and day EMA 5/20 (lower limit) |
| Path quality | R² of the path: 0.83 with the 12-1 return over all stocks, but **0.42 inside the top third** | R², only among winners |
| Volatility | 60-day volatility; ATR in percent 0.93; largest day 0.67 | in the risk layer |
| Volatility change | 21 to 252 days; explained by the rest to 5% | no evidence for direction: not used |
| Participation | 5 to 63-day volume, 1% explained by the rest: really new | evidence against: extra run only |
| ADX | 3% explained: really new | no evidence: extra run only |
| Up and down volume, OBV | 0.66 and 0.65 with day EMA 20/50: mostly price again | no |

"New" and "useful" are different things: ADX and volume are independent of price trends, but nothing shows that they predict.

**Which bar lengths are separate horizons?** Cut-off used: neighbours correlate at most 0.75 across names, and their signs at most 0.60. It was chosen by the lead **after** seeing this table (no return was involved), so it describes the choice and does not prove it.

| Set | Month and week | Week and day | Month and day | |
|---|---|---|---|---|
| month 10, week 4/13, day 5/20 | 0.73, sign 0.55 | 0.68, sign 0.51 | 0.28, sign 0.20 | kept ("wide") |
| month 12, week 5/15, day 10/20 | 0.75, sign 0.58 | 0.69, sign 0.52 | 0.33, sign 0.23 | kept ("slow") |
| month 10, week 10/30, day 20/50 (textbook) | 0.95, sign 0.83 | 0.73, sign 0.54 | 0.70, sign 0.52 | dropped |
| month 6, week 4/13, day 5/10 | 0.84, sign 0.67 | 0.49, sign 0.36 | 0.19, sign 0.13 | dropped |

**Switches per name and year:** month average 1.9, week EMA 10/30 1.7, day EMA 20/50 4.8, day EMA 10/20 11, MACD against its signal 21, RSI at 50 29. Fast signals are therefore used to time a purchase, never as an exit.

**Rule counts** (`slots.py`, no returns): with the draft rule 48 to 53 stocks a week qualify in the median (5% of weeks: 7 to 9). 20 slots are 97% full on average and about 80% in 2008 and 2009; 2.7 to 3.4 purchases per slot and year, 10 to 14 weeks held in the median. Cost at 5 bp a side: about 0.3 to 0.4% a year.

## E. The five kept, and why

1. **Trend direction on three horizons** (month 10, week EMA 4/13, day EMA 5/20): the owner's core idea, with horizons that really differ.
2. **12-1 month return** as the ranking: the momentum signal with the longest record.
3. **Path quality (R²)** among winners only: the only refinement with published support for the long side that is not the return again.
4. **Overextension** (distance to the 50-day average in ATR), as a brake on purchases only: same axis as the day trend, used as its upper limit.
5. **Volatility**, for size and exposure: in the risk layer, so that one definition serves every strategy.

Left out on purpose: MACD, RSI, Bollinger, stochastic, golden cross, 52-week high (repeats); ADX, volume, squeeze (new, without evidence).

## Limits

Many sources were read only as abstract or summary (marked in the notes). Correlation shows sameness of information, not value. A pair that correlates at 0.5 can still differ exactly where it matters. The stock panel lacks delisted names, which hardly changes correlations but thins the early years.
