# Panel round 1: red-team statistician (23 Dec 2026)

Nothing was run. "(mine)" marks my arithmetic or assumption. Years needed = (2.8 / Sharpe of the difference)².

## 1. Votes

| Id | Vote | Reason | Power |
|---|---|---|---|
| A1 | TEST | Turnover and beta are decidable; the return edge is not. | 2 points of edge: 125 years |
| A2 | TEST, once | The data can show whether learning changes the equal-weight composite at all. Published long-side gain: nil (0.81 against 0.79). | Book: 87 to 350 years. Targets overlap: 108 months hold 36 quarters, so t 2 to 3 is nearer 1.2 to 1.7 (mine) |
| A3 | TEST, step 1 only | Free, with dead firms; can end the idea. Step 2 has 34% power: a miss says nothing. | 13 years detect about 4.7 points a year (mine, 6% tracking error assumed) |
| A4 | REJECT | No claim; published effect zero. A pass would be chance. | Detects 1.5% per event; expected 0 |
| A5 | TEST, step 1 only | Published portfolios after 2011 are survivor-free. The own book lacks dead-name prices and a paper path. | 15.4 years detect about 4.3 points (mine); published 5 to 6 gross |
| A6 | REJECT | One survivor of four: the four momentum funds average -0.4 points against SPY (mine). `mom_div` is Tier C. Keep as comparator. | After beta 1.14 about 1.4 points; t about 0.7 (mine) |
| B1 | BOOK | A measurement of exposure, not an edge. | See section 2 |
| B2 | TEST | Loss shape is decidable on indices before 1995, which are unread. | Growth: 30 to 41 years; 125 to 160 at half size |
| B3 | PARK | Saving against the 2x fund: at most 0.5 points before option spread (mine); tax on yearly rolls about 0.6. Access and spread unverified. | Paired cost; no power problem |
| B4 | PARK | No live stack beat its index. After tax 0 to 1.3 points (mine); not buyable from Germany as tested. | Lead 0.15: about 350 years |
| C1 | BOOK | History is spent; the locked interval (-0.52 to 1.45) includes zero. A labelled bet. | Sharpe 0.5: 31 years |
| C2 | PARK | A real payer; access unverified; nothing to test. BOOK once a fund is buyable. | None |
| D1 | BOOK | Only with the weight rule of section 3. | None |

## 2. What I advance

- **A1.** Claim: lower turnover and steadier beta than plain 12-month momentum with ten names. Falsifier: turnover
  not lower, or a return gap with an interval below zero at double cost. Data: 2018 to 2026 with delisted names,
  not blind. 4 rows. Return: QQQ at beta 1.31; momentum 0 to 1.5 points; skill 0.
- **A2 (L1).** Claim: the ridge forecast ranks returns better than the equal-weight composite of the same 15
  metrics. First falsifier, read before any return: the two forecasts' rank correlation exceeds 0.9; then stop.
  Second: paired monthly rank correlation not above the composite's. Training data is survivor-biased;
  nothing is unseen. 8 rows. L2 only if L1 passes. Return: market; premium 0 to 1.5 points; skill 0.
- **A3, step 1.** Claim: the top decile of `EarningsSurprise` beats the mean of all deciles, gross, 2013 to 2025.
  Falsifier: gap below the cost, 2.4 to 4.8 points a year; then closed. Unseen: 2022 to 2025. 4 rows. Return:
  small-cap market; premium 0 to 3 points; skill 0. Small caps fall with the Nasdaq.
- **A5, step 1.** Claim: European mid-size winners (French size rows 3 and 4) beat their size rows after June 2011.
  Falsifier: gap not positive. `mom_div` read the big-stock row. 3 rows. Return: market; premium 0 to 3; skill 0.
- **B1.** Measurement, 4 rows. Break-even (mine): 1.3 times outgrows 1 times only if the index's excess return
  exceeds 1.15 times its variance plus cost: 5.6% plus 1.1% = 6.7% a year at 22% volatility (assumed). Range:
  -0.8 points at an excess of 4%, +0.4 at 8%, +1.6 at 12%. All exposure.
- **B2.** As round one: smaller losses than constant leverage at equal exposure; "growth undecided" is
  registered. 12 rows.
- **C1.** Frozen rule on Alpaca paper. Decidable: weekday-only against seven-day fills, 1 row. Return: T-bills
  plus 1 to 11 points on the sleeve (Sharpe 0.1 to 0.9 at 12% volatility); mostly the coins' drift; skill 0.

Trial cap for the package: 36 rows.

## 3. Best single book

Rule, fixed in advance: equity beta about 1.25 (cap 1.5); stock sleeve 30%; each unproven non-equity sleeve
sized so that its worst plausible loss costs the account 2.5 points.

| Part | Weight | Beta |
|---|---|---|
| Nasdaq-100 fund | 45% | 0.45 |
| 2x UCITS fund | 20% | 0.40 |
| Leaders board | 30% | 0.39 |
| Crypto trend (gap loss -50%) | 5% | about 0 |

Expected over QQQ, points a year (mine), x = index excess return:

- Exposure: 0.24x - 1.3 (variance drag) - 0.2 (financing): -0.5 at x = 4%, +0.4 at 8%, +1.4 at 12%.
  Break-even x: 6.3%.
- Momentum, counted once: 30% of 0 to 1.5 = 0 to 0.5.
- Crypto trend: 5% of 1 to 11 = 0 to 0.5.
- Skill: 0.
- **Sum: -0.5 to +2.4.**

Worst loss, by addition:

- 2022-type year: 45% x -35 + 20% x -64 + 30% x -45 + 5% x -50 = -15.8 - 12.8 - 13.5 - 2.5 = **-45%**.
- Repeat of 2000 to 2002: 45% x -83 + 20% x -99 + 30% x -90 (my judgement) - 2.5 = **about -87%**.
- One day, index -20%: -9 - 8 - 7.9 - 1.5 = **-26%**.

Unproven: everything above exposure, and that exposure pays. Comparator: the same book without the 2x slice.

## 4. Count

No engine other than more exposure has evidence of a high return. The evidence carries two labelled bets (A1
without a return claim, C1), a third once access is verified (C2), and three tests (A2, A3, A5). Four exist only
if tests count as proposals.

## Where I expect to disagree with the portfolio manager

He will add the parts' expected returns to a double-digit excess and read a paper year as evidence. My sum is
-0.5 to +2.4 points; twelve months detect only a Sharpe of 2.5.
