# Panel round 2: tally of round 1 and the points to settle (lead, 23 Dec 2026)

Round 1 positions: `panel_r1_return_seeker.md`, `panel_r1_statistician.md`, `panel_r1_risk_execution.md`,
`panel_r1_academic.md`, `panel_r1_steward.md` in this folder. Read the four that are not yours.

## Tally

| | Return seeker | Statistician | Risk and execution | Academic | Steward | Outcome |
|---|---|---|---|---|---|---|
| C1 leaders board | advance-if | advance-if | advance-if | advance-if | advance-if | advances, reshaped |
| C2 beta target | advance-if | advance-if (reading only) | park (measurement inside C1) | advance-if (as volatility-managed tilt) | advance-if | open: point 3 |
| C3 index leverage | advance-if | advance | advance-if | advance-if | advance-if | advances; form open: point 1 |
| C4 state-conditional | reject | reject | reject | reject | reject | rejected |
| C5 day and night | advance-if | park | park | park | advance-if | open: point 4 |
| C6 calm winners | park | park | park | park | park | parked |
| C7 breadth dial | park | reject | reject | reject | reject | rejected as a rule; dashboard display |
| C8 earnings-backed | park | park | park | park | park | parked |
| C9 volume | reject | reject | reject | reject | park | rejected |
| New: constant 1.3x Nasdaq-100 as yardstick | proposed | comparator | proposed | comparator | proposed | advances |

## Draft package (the lead's synthesis, to be voted on)

- **P0. Yardstick: Nasdaq-100 at a constant 1.3 times.** About 70% plain index fund and 30% UCITS 2x daily fund,
  rebalanced in bands. Not a test of an edge. Its loss distribution is written down first, from index history
  with financing and fund costs. Every other proposal is shown next to it, and the owner holds it if they fail.
- **P1. Trend-conditioned index leverage.** One pre-registered test: does exposure that is high in uptrends and
  lower otherwise have a better loss distribution and less variance drag than constant leverage with the same
  average exposure and with the same regression beta? No Sharpe claim. Design on the S&P 500 1928 to 2015 (the
  published sample, so a replication); held back: 46 non-US indices, Nasdaq Composite 1971 to 1998, Nasdaq-100
  1985 to 1998, US from November 2015. Lag 1, T-bill plus 2.5% on borrowed money, fund fee, switching cost.
- **P2. Nasdaq-100 leaders board.** A model portfolio and a dashboard board, held at 1x in stocks. Score: the
  stock's own move against the index over long horizons only, in units of its residual volatility; watch list of
  about 25, held list of 10 to 15, hysteresis, 15% cap a name. Claimed: lower turnover and a steadier beta than
  plain momentum. Not claimed: more return. The return difference is reported with its interval and labelled
  undecidable.
- **P3. The book at a stated beta.** P2 (or the frozen `mom_rot_ndx100` book) plus an index sleeve, so that the
  whole book has a stated beta of about 1.3, with a look-through exposure cap of 1.5 times and no margin loan
  against single stocks. Readings: realised against target beta, shortfall in rebounds.
- Parked: C5, C6, C8. Rejected: C4, C7 (display only), C9.

## Points to settle

1. **Form of P1 and the meaning of "beta above 1".** (a) Which single rule is the test: 2x above the 200-day
   average and 1x below (return seeker: beta about 1.43 by his arithmetic, takes the index drawdown in full);
   2x, 1x or T-bills by trend and volatility state (the original C3; the steward says the volatility state
   repeats the rejected `idea_w2_05`); or the published two-signal form of Goulding, Harvey and Mazzoleni
   (academic: 2x when the 12-month and the 1-month return are both positive, 1x when they disagree, T-bills when
   both are negative; average exposure 1.32 but a regression beta of about 0.96 to 1.03)? (b) Does the owner's
   "beta above 1" mean average exposure or regression beta, and what follows for the rule? (c) Is a cash state
   allowed, given that it means selling a fund and realising taxable gains?
2. **Status of P2.** A dashboard display plus one arm inside the open-point-1 rerun (steward), or a
   pre-registered model portfolio of its own with decidable readings and a paper shadow book (return seeker,
   statistician)? Baseline: plain 12-month momentum (knowledge base rule) or 6-1? Score against the index or the
   published three-factor residual form (academic)? Horizons 126 and 252, or 63 as well? Number of names?
3. **How the stock book reaches its beta (P3).** Index sleeve only, sized once (risk and execution); a beta
   top-up that adds index exposure when the winners are low-beta (return seeker, steward); or the academic's
   volatility-managed tilt, QQQ at 1.3x plus w times (winners minus QQQ) with w shrinking when the spread is
   volatile? The statistician notes that a beta top-up adds leverage after falls, the opposite of P1. Is P3 a
   proposal of its own, a reading inside P2, or dropped?
4. **C5.** Parked until the full paper is read and a large-cap figure exists, or one fixed shadow column on the
   board now?
5. **Structural limits and order.** Look-through exposure cap (1.5 times?), no 3x products, no margin loan on
   single stocks, sleeve at most half the account: agreed as part of the definitions? Order of work: P0, then
   P1, then P2 and P3 inside or after open point 1?
