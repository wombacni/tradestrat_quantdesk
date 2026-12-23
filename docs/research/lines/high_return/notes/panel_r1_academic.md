# Panel round 1: the academic, 23 Dec 2026

Nothing was run. (mine) marks my arithmetic on published figures.

## 1. Votes

| Id | Vote | Reason |
|---|---|---|
| A1 leaders board | TEST | A risk claim (turnover, beta) the data can decide. No return claim. |
| A2 learned weights | TEST, re-specified | One nested test of the forecast, not of the book. Expected gain of learning over equal weights: zero. |
| A3 earnings book | PARK | Surviving drift: smallest stocks, five days; the desk lacks a same-day earnings figure. The price-only version lost (`qm_episodic_pivot`). |
| A4 earnings gate | REJECT | Published drift in large stocks is zero or negative since 2006. |
| A5 German momentum | TEST, step 1 only | Published Europe portfolios can decide whether the mid-size premium outlived 2011. The own book lacks dead names. |
| A6 index momentum rule | PARK | One winning fund among weaker siblings; A1's comparator. |
| A7 Europe momentum fund (mine) | BOOK | The only momentum premium with a net live record after publication that a German account can hold. |
| B1 constant 1.3 times | BOOK | The yardstick: exposure, named as such. |
| B2 turning-point leverage | TEST | Published rule; the loss shape is decidable. |
| B3 index calls | PARK | Fair pricing shown at mid quotes to 2010 only; spreads, access, tax unverified. |
| B4 stacked book | PARK | No live stack beat its index. |
| C1 crypto trend | PARK | No payer I can name; the result faded. |
| C2 catastrophe bonds | BOOK, once access is confirmed | The cleanest payer: insurers buying cover. |
| D1 combined book | BOOK | Section 3. |

## 2. Candidates I advance

**A2. Is the sign-constrained ridge the best-founded design? Half.**
- Right: a linear model (Gu, Kelly, Xiu, value-weighted top decile: Sharpe 0.79 with three signals, 0.81 with the best network) and a 63-session target with a buy and hold buffer (Blitz et al.; Novy-Marx and Velikov).
- Change three things. (1) Ridge shrinks to zero. Shrink to equal weights: the baseline is then nested and only the penalty is learned. (2) Fifteen signs cannot be fixed for large stocks. Weekly and monthly reversal show nothing or the wrong sign in the largest 500 (Jiang, Kelly, Xiu, Table IV); volume has two published signs (round one). Keep five: 12-1 return, nearness to the 52-week high, distance to the 200-day average, 126-session residual move, volatility (negative). (3) Judge the rank correlation on non-overlapping months. With overlapping 63-session targets the note's t of 3 is about 1.8 (mine).
- Alternatives. Chart images: no. Large-stock evidence is weekly only, at 640% to 720% monthly turnover; quarterly, one of three image models is significant, all stocks, equal-weighted. Longer horizons: published models then draw on value and quality, not price. Price-only learning at a bearable horizon is then momentum plus low volatility. Risk (beta, volatility) is the better-founded target: predictable, and the board needs it. A frozen published model (Murray, Xia, Xiao; code public) would cost one trial; unread.
- Expected, long side, liquid stocks: 0 over the equal-weight composite (-0.5 to +0.5 points a year); 0 to 1.5 net over the index at equal beta. Nearly all market exposure; known premium (momentum, low risk) 0 to 1.5; skill 0.

**A5, step 1.** Europe winner quintile (prior 2 to 12 months) of size rows 3 and 4 against the row mean, and JKP Germany, after 2011. Published: 5 to 6 points a year gross to 2011 (Fama and French 2012). Fifteen years at 6.5% tracking error (assumed) detect 4.8 points (mine): the published size, not half of it. Not blind: `mom_div` read the big rows.

**A7 (added).** MSCI Europe Momentum by UCITS fund (IE00BQN1K786, 0.25%). Mechanism: slow reaction to news; sellers of winners pay. It lives on the long side in European large and mid caps: winner-third alpha 6.0% a year (t 4.2) to 2011, gross (Asness, Moskowitz, Pedersen 2013). Live: +2.9 points a year 2014 to 2025, -6.8 in 2026 to November; t about 1.0 (mine). Expect the European market plus 1 to 2 points: exposure at beta 0.88, a known premium, no skill. Worst loss -60.5%. Baseline: an MSCI Europe fund.

**A1, B1, B2:** as round one. A1 expected: the current book (beta 1.31, worst loss -45%), skill 0. **C2:** index 7.7% a year since 2002, gross; plan T-bills plus 3 to 5 (judgement); worst week about -10%.

## 3. Best single book

Rule, fixed in advance: equity exposure 1.3; 30% stock sleeve without proven edge; 20% and 10% for the two premium sleeves; the rest in the 2x fund.

| Part | Weight | Exposure |
|---|---|---|
| Leaders board, ten names, no loan | 30% | 0.3 |
| Europe momentum fund | 20% | 0.2 |
| Catastrophe-bond fund (cash until access) | 10% | 0 |
| Nasdaq-100 2x UCITS fund | 40% | 0.8 |

Expected over the Nasdaq-100 (mine; equity premium 5% assumed everywhere): +1.5 points from exposure, +0.5 to +0.9 from the two premia, 0 from skill, -0.4 fee and financing: **about +1.5 to +2 points a year** before variance drag. Worst loss by simple addition (2x fund -79% and -97%, board -52% and -85%, Europe -60%, bonds -10%): **about -60%** in a 2008-type fall, **-77%** in a repeat of 2000 to 2002 (B1 alone: -90%). No margin call. Unproven: all stock selection, the Europe premium from here, catastrophe-bond access, joint falls.

## 4. Proposals without a leveraged ETF

Four: A1, A2, A5 with A7, C2. Only two have a published payer and a holdable instrument (Europe momentum, catastrophe bonds). A1 and A2 are measurements with zero expected skill. No high-return engine is carried; the high return is exposure.

## 5. Corrections to the notes

- **Dossier, A2.** The 0% to 1.5% is over the index, not the composite: the sources measure against factor models.
- **Gu, Kelly, Xiu** (Tables 7 and 8 read in full). Top decile: network 1.75% a month at 7.51% volatility, linear model 1.34% at 5.88%. Equal Sharpe; more return through more volatile stocks.
- **Jiang, Kelly, Xiu** (published section III, Tables II to IV read). Largest 500: weekly only. Quarterly, all stocks: top decile 13% to 16%, mid-deciles 11% to 13%.
- **Martineau** (deciding passages read). Microcap drift "does not last more than five days" and fails for microcaps with analysts. A3's 60-session hold does not match it; a five-session hold lifts the test's power from 34% to about 90% (mine, 10% to 12% event noise assumed).
- **Cakici et al.** (one summary). The -3.66% to -0.36% are six-factor alphas, not returns.
- **Abstracts only, sites refused:** Blitz et al., Murray et al., Franz and Regele. From memory, not re-read: the sources of the five signs.

## 6. Where I expect to disagree most with the statistician

A7. Twelve live years give t about 1; the desk can never prove it. I hold that independent samples (t 4.2 before publication, a net live record after) justify holding it, labelled unproven.
