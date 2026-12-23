# Panel round 1: the academic position (momentum and asset pricing)

23 Dec 2026. Nothing was run. Figures are quoted from the sources. Sums of published figures are marked "my arithmetic".

## Votes

| | Vote | Reason | Change required |
|---|---|---|---|
| C1 | ADVANCE-IF | The owner asked for it. On the long leg the published residual ranking ties plain momentum (Sharpe 0.79 both), with lower beta and lower return. The 5- and 21-day moves reverse. | Long horizons only. Promise a steadier beta and lower turnover, not more return. |
| C2 | ADVANCE-IF | Winner beta does move with the market's past. But beta is the least predictable part of momentum risk. Volatility management is the one fix that holds for momentum in real time. | Scale the tilt by its own volatility; freed capital goes to QQQ, not cash. Run on the C1 book. |
| C3 | ADVANCE-IF | Longest unread history, fewest parameters, published with t above 3 over 92 years. | Use the published two-signal form below, not a 200-day rule plus a volatility state. |
| C4 | REJECT | The state effects sit in losers; the winners' difference is not significant (checked). Its valid kernel, winners lagging rebounds, is inside C2. | None. |
| C5 | PARK | No extra parameter, fresh mechanism. But nothing read gives a large-cap long-leg number; I could not get the full paper. | Read the full text first; then a shadow column only. |
| C6 | PARK | Large-cap evidence is weak. The residual score in C1 already tilts to calm names. | None. |
| C7 | REJECT | No published out-of-sample support; two neighbouring measures failed retests. | Display only. |
| C8 | PARK | Strongest mechanism. But drift is reported gone in large stocks since 2006 (abstract only), and dates start in 2009. | Wait for Bloomberg history. |
| C9 | REJECT | The source excludes Nasdaq. In large stocks the spread is wider in high-volume names, the opposite of the candidate. | None. |

## Ranking and rules

**1. Index plus turning-point overlay (C3 reshaped; my one added source: Goulding, Harvey, Mazzoleni, JFE 2023).**
Rule: exposure = 1 + ½ [sign(12-month return) + sign(1-month return)] on QQQ or SPY, monthly. So 2x after "Bull" months (both up), 1x after "Correction" and "Rebound" (signals disagree), T-bills after "Bear". Fixed: 12 and 1 months.
Published, US market, 1969 to 2018, gross. Next-month return a year and volatility by state: Bull 9.5% and 11.3% (48% of months), Correction 6.5% and 17.8%, Bear -7.7% and 20.8%, Rebound 9.6% and 17.3%. The 50/50 long-short blend earned 5.88% at 11.6% volatility, beta -0.04, alpha t 3.71. Since 1927: 6.40%, t 4.18. In 2004 to 2018: 5.30%, t 1.73.
Expect (my arithmetic, market plus blend): average exposure 1.32; excess return 11.8% against 7.8% for constant 1.32x; volatility about 19% against 20.6%. Most of the gain is the mean effect, the weak part (Bear mean about t -1.1, my arithmetic). Expect half or less, before a financing spread in 48% of months.
Baselines: constant leverage at the same average exposure; the 200-day rule.

**2. Leaders book at a stated beta (C1 with C6).** Rank point-in-time members on the 12-1 return (incumbent). One challenger, the published residual score: the sum of residuals over months t-12 to t-2 divided by their standard deviation, from a 36-month regression on the three Fama-French factors. Hold band: the desk's 2N buffer. QQQ is added to hold an ex-ante beta of 1.3.
Expect: large-cap long-side momentum alpha of 3.9% a year (t 3.83; Israel and Moskowitz, gross, to 2011; taken from the note). After publication perhaps half; near zero in 1994 to 2012 (Novy-Marx). Residual against plain: no Sharpe difference, a beta nearer 1.

**3. Volatility-managed tilt (C2 reshaped).** Book = QQQ at 1.3x plus w × (winners minus QQQ). w = target divided by the realised volatility of that spread over 126 days (Barroso and Santa-Clara), capped at 1. The target is the spread's median volatility to date. Published: momentum factor Sharpe 0.48 unmanaged, 0.99 managed, long-short. The long-only effect is unpublished: a new variant, to be labelled so.

**4. Day-return ranking (C5),** only after the full paper is read.

## Corrections to the notes

- **Residual momentum.** "About double the Sharpe" holds for long-short only. Winner decile: 19.85% at 25.0% volatility, Sharpe 0.79, beta 1.05, against 23.26%, 29.5%, 0.79 and 1.12 for plain momentum. Blitz thesis, chapter 2, Table 2.4 (equal weights, 1930 to 2007, gross). I read the method section, 2.3.4, 2.3.5 and the table.
- **Volatility management.** The lead's "0.42 against 0.46" is an estimated mix of managed and unmanaged market, not the managed market. Direct comparison: market 0.51 against 0.42 (p 0.30); momentum 0.99 against 0.48 (p 0.00). All nine momentum strategies improve. The real-time mix helps momentum at the 1% level. Cederburg et al., Table 1 and sections 3 and 4.3.2, those parts read.
- **Beta.** A rule that levers calm states has a regression beta below its average exposure (blend: position 0.32, beta -0.04). "Beta above 1" must say which is meant. Goulding et al., 2020 draft, pages 1 to 8, 15, 16, 44, 45.
- **C4.** Confirmed: winners -10.92%, not significant. Goyal et al., the passage on winners and losers.
- **C5.** The slides and the discussant's slides (read in full) hold no numbers as text. "Survives value weights" is not a large-cap long-leg result.
- **Desk record.** `resid_12_1` is a one-factor daily variant, not the published form.

## Where I expect to disagree with the statistician

He will say that no stock-level proposal passes the power line, so none should advance. I agree the sample cannot detect an alpha of 2% a year. But the owner will hold a momentum book either way. The choice of construction then rests on 80 years of published data, not on 19 years of 100 names. The desk's test should decide what it can: realised beta, its stability, turnover and the shortfall in rebounds. Those have high power. Refusing to choose is also a choice: it keeps the 6-1 top-5 book that was itself picked on the sample.
