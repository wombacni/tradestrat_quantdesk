# Panel round 1: the red-team statistician (23 Dec 2026)

Nothing was run. Years needed = (2.8 / Sharpe of the difference) squared. "Assumed" marks my assumption.

## Votes

| | Vote | Reason and power line | Change required |
|---|---|---|---|
| C1 | ADVANCE-IF | Against 6-1 it is the sixth test of its kind; residual momentum was one of the eight signals. 16 years (9 complete), 8% tracking error (assumed): standard error 2 points a year. A true 2-point edge needs 125 years. | A construction with a stated beta, not an edge. One frozen specification, long horizons only. |
| C2 | ADVANCE-IF | The benefit rests on rebounds: two in our sample, four or five in 90 years. Real-time beta hedging did not help the long-short book. Whether a forecast predicts the book's realised beta is decidable (190 months). | Keep only the beta reading, inside C1. |
| C3 | ADVANCE | The only candidate with long data: 98 years S&P 500, 46 other indices. A Sharpe gain is not decidable (published 0.02 to 0.05: over 3,000 years). Loss shape and variance drag are. | Comparators at the same beta and the same average exposure. Financing and lag 1. |
| C4 | REJECT | The state effect is in the losers; winners differ by 2.0% a year, not significant. At 10% tracking (assumed): 196 years. | None. |
| C5 | PARK | No large-cap effect size, nothing after 2019, nothing net. Opens usable from 2008: 19 years detect a difference Sharpe of 0.64. | Wait for Bloomberg; broad universe. |
| C6 | PARK | Largest-decile low-beta Sharpe 0.25, gross, long-short, cheap money: 125 years. The last decade favoured high beta, so any choice now is hindsight. | None. |
| C7 | REJECT | Must beat C3 by an increment on about five drawdowns since 2007. Missing members (40 of 98 in 2007) inflate breadth in 2008. Neighbouring measures failed retests. | Dashboard display only. |
| C8 | PARK | Large-cap announcement spread: t 2.12 over 38 years, Sharpe 0.34, 66 years needed, 16 available. Drift reported gone in large stocks since 2006. | Keep the unread `sec_fundamentals` for a broad test. |
| C9 | REJECT | Two published readings with opposite signs: any outcome confirms one. The older paper excluded Nasdaq. | None. |

## Ranking

1. **A. Same beta, two ways of holding it** (C3).
2. **B. Leaders board as a stated-beta model portfolio** (C1 with C2's reading).

No third: it would be a test of a mean on 16 years.

## Proposal A

- **Claim.** At the same full-sample beta, exposure that is high in calm uptrends and low in downtrends has a
  thinner loss distribution and less variance drag than constant leverage. Not claimed: a higher Sharpe ratio.
- **Comparators.** Constant daily-reset leverage (i) at the rule's realised beta, (ii) at its average exposure;
  the 1x index. T-bill plus 2.5%, fees, switching cost, lag 1. Both are needed: the published 3x rule has beta
  1.30 and a drawdown of -92%, so beta alone does not describe its risk.
- **Decidable readings.**
  1. Volatility by state (about 24,800 days).
  2. Worst month, mean of the worst 5% of months, largest drawdown: paired block-bootstrap differences.
  3. Sign test over every 1x drawdown of 20% or more, listed mechanically before the run. With 11 episodes, 9
     must show the smaller loss (p 3.3%; power 78% if the true rate is 85%).
  4. Log-growth difference, split into variance drag and mean; also without 1929 to 1934. Rough arithmetic on
     the published table: gap about 10 points after financing, tracking 28%, difference Sharpe near 0.35, about
     65 years. Borderline on the S&P 500; not decidable on the Nasdaq-100 alone.
  5. Realised beta. Below 1 with a 2x cap means the rule misses the owner's brief, and the result says so.
- **Falsifier.** Readings 2 and 3 fail on the held-back set; or the growth difference has an interval below zero
  net of financing. Then it is insurance at a stated price, not a strategy.
- **Data.** Design: S&P 500 1928 to 2015, the published sample, so a replication. Held back: 46 non-US indices,
  Nasdaq Composite 1971 to 1998, US from November 2015 (a check, not blind). 46 indices are a few independent bets.
- **Trials.** 6 cells (3 trend lengths, 2 volatility windows), grid average as headline; 12 register rows in all.

## Proposal B

- **Claim.** One frozen board (own moves over 63, 126 and 252 sessions in residual-volatility units, hysteresis)
  delivers Nasdaq-100 exposure at a stated beta with lower turnover than plain 6-1. Not claimed: selection skill.
- **Comparators.** Plain 6-1, same number of names; QQQ levered to the book's beta.
- **Decidable.** Turnover and cost; forecast against realised beta; return share of the top five names. The
  return difference is reported with its interval and labelled undecidable.
- **Falsifier.** Return difference to plain 6-1 with an interval below zero at double cost; or turnover not lower.
- **Data.** 2018 to 2026 complete; 2011 to 2017 with the delisted set as an upper bound. "Not blind".
- **Trials.** 4 rows: board, board with QQQ top-up to a target beta, plain, levered QQQ.

## Where I expect to disagree with the portfolio manager

He will want the board as the flagship, with variants, judged on backtested return. The standard error is 2
points a year. The best of eight variants with no edge shows about +2.8 points a year by chance (expected
maximum of eight draws: 1.42 standard errors). The desk has seen this: 0.50 with frozen settings, 0.17 when the
design is redone each year. The owner accepts beta. Then the board is named beta, and the leverage decision
rests on A's 98 years, not on nine complete years of 100 stocks without 2000 to 2002.
