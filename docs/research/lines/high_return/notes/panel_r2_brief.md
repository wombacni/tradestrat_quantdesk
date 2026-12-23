# Panel round 2: tally of round 1 and the points to settle (lead, 23 Dec 2026)

Round 1 positions in this folder: `panel_r1_return_seeker.md`, `panel_r1_statistician.md`,
`panel_r1_risk_execution.md`, `panel_r1_academic.md`, `panel_r1_steward.md`, `panel_r1_structuring.md`.
Read the five that are not yours.

## Tally

| | Return seeker | Statistician | Risk, execution | Academic | Steward | Structuring | Outcome |
|---|---|---|---|---|---|---|---|
| A1 leaders board | BOOK | TEST | BOOK | TEST | TEST (measurement) | BOOK | advances, 6 of 6 |
| A2 learned weights | TEST | TEST, once | TEST, tilt only | TEST, re-specified | TEST, L1 first | TEST | advances; design open (point 2) |
| A3 earnings book | TEST | TEST, step 1 | TEST, step 1 | PARK | TEST step 1, book PARK | TEST, step 1 | step 1 advances 5 to 1 (point 3) |
| A4 earnings gate | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT | rejected |
| A5 German momentum | TEST, step 1 | TEST, step 1 | PARK | TEST, step 1 | PARK | PARK | 3 to 3 (point 4) |
| A6 index momentum rule | PARK | REJECT | REJECT | PARK | REJECT | PARK | comparator only |
| A7 Europe momentum fund (added by the academic) | | | | BOOK | | | point 4 |
| B1 constant 1.3 times | BOOK | BOOK | BOOK | BOOK | BOOK | BOOK | advances |
| B2 turning-point leverage | TEST | TEST | TEST | TEST | TEST | TEST, never through options | advances |
| B3 index calls | TEST | PARK | PARK | PARK | PARK | TEST, as an overlay | 2 to 4 (point 5) |
| B4 stacked book | PARK | PARK | PARK, futures form REJECT | PARK | PARK | PARK | parked |
| C1 crypto trend | BOOK, 15% | BOOK, 5% | BOOK, 5% | PARK | BOOK, 5% | BOOK, 5% | advances 5 to 1; size open |
| C2 catastrophe bonds | PARK | PARK | PARK | BOOK once access is confirmed | PARK | PARK | point 1 |
| D1 combined book | BOOK | BOOK | BOOK | BOOK | BOOK (measurement) | BOOK | advances; composition open (point 1) |

## Corrections accepted by the lead (from the steward and the academic)

- `multi_premium` is recorded as "unproven, not for trading" and already holds `mom_div` and `crypto_trend`; it is
  not a part of the combined book. The steward's calm part uses `rb_core` instead.
- The momentum book's -45% is from a record that starts in 2010; in 2008 the unprotected book lost 52% (first
  results, same-close timing). Use -52% as the bear-market figure.
- The hold on the delisted price set is lifted for local research; it has faults (symbols not identity-checked, no
  delisting returns, later splits missing); complete from 2019.
- The free check on published European portfolios is not unread: `mom_div` read the 25 size by momentum portfolios
  for Europe. It read the big-stock row; rows 3 and 4 were in the same file.
- A2's 0% to 1.5% is over the index at equal beta, not over the equal-weight composite; the expected gain of
  learning over the composite is zero.
- Drift in the smallest stocks lasts no more than five days (Martineau); a 60-session hold does not match it.
- The risk practitioner found one catastrophe-bond UCITS ETF on Xetra (fee 1.28%, EUR 24m to 35m, listed December
  2025) and that ESMA advised against catastrophe bonds in UCITS funds (search summaries only).

## The six books proposed in round 1

| Member | Parts and weights | Equity exposure | Expected over the Nasdaq-100 | Worst loss stated |
|---|---|---|---|---|
| Risk, execution | board 40, index fund 30, 2x fund 25, crypto trend 5 | 1.25 | not stated; cost 1.3% to 1.4% a year | -29% in a day, -45% in a bad year (-51% in euros), -84% in a repeat of 2000 to 2002 |
| Statistician | board 30, index fund 45, 2x fund 20, crypto trend 5 | beta about 1.25 | -0.5 to +2.4 points a year | -26% in a day, -45%, -87% |
| Return seeker | board 40, 2x fund 30, earnings book 15 (index fund until step 1 passes), crypto trend 15 | 1.30, beta 1.27 | 0.27 times the index excess plus 0.6 to 1.6 points | -45% to -48%, -80% to -85% |
| Structuring | board 80, index calls 11 (0.40 notional), crypto trend 5, cash 4 | 1.20, beta about 1.39 | about +2 points, all exposure | -30% in a day, -48%, -78% (premium replaced only at a roll date and only if the 12-month return is positive) |
| Academic | board 30, Europe momentum fund 20, catastrophe-bond fund 10, 2x fund 40 | 1.30 | +1.5 to +2 points | -60% in a 2008-type fall, -77% |
| Steward | return part (board plus index funds to the stated exposure) and calm part (`rb_core` through UCITS funds, crypto trend 5%), at equal risk and at equal capital | owner's choice, at most 1.5 | not stated; "calm, not high-return" at equal risk | half and half with the paper books 2019 to 2026: -20.4% against -31.2% |

## Points to settle

1. **The combined book.** One composition, with weights from a rule fixed in advance. Decide: the share of the
   leaders board (30, 40 or 80); the instrument of the exposure layer by account size (2x fund, index calls,
   futures); which sleeves outside the Nasdaq enter and at what size: crypto trend (5 or 15), the Europe momentum
   fund (0 or 20), a catastrophe-bond fund (0 or 10), an earnings sleeve (0, or 15 once its check passes), a calm
   part (`rb_core`). Say which sleeves count inside the equity exposure cap. State the book's expected return over
   the Nasdaq-100 as one range the panel can sign, and its worst day, worst year and loss in a repeat of 2000 to
   2002.
2. **The learned-weights test (A2).** The note's design (ridge on 15 radar metrics with fixed signs, shrinking to
   zero) or the academic's (five metrics, shrinkage towards equal weights so the baseline is nested, the rank
   correlation judged on non-overlapping periods)? The statistician adds a first falsifier: stop if the learned and
   the equal-weight forecasts correlate above 0.9. Should risk (beta, volatility) be a second target, since it is
   predictable and the board needs it? Does the tilt of the board's weights (L2) run only if L1 passes, or as the
   risk practitioner says, is the tilt the only form worth running? Is the frozen published model of Murray, Xia
   and Xiao (code public, unread) worth one trial?
3. **Earnings (A3).** Step 1 on the published surprise deciles is agreed by five. If it passes: a five-session
   hold (the academic, from Martineau) or 60 sessions; and is the book operable without a same-day source of the
   earnings figure? If it is not operable, does step 1 still earn its trials?
4. **Europe.** Is the step-1 check worth running given that the file was partly read? And the academic's A7: a
   Europe momentum UCITS fund held as a labelled, unproven premium (t 4.2 before publication, +2.9 points a year
   live from 2014 to 2025, -6.8 in 2026): a part of the book, a separate allocation choice for the owner, or
   nothing?
5. **Index calls (B3).** A cost measurement and an overlay capped at 0.45 times with at most 15% premium at risk
   (structuring), or parked until access, spreads and tax are verified (four members)? Which limits enter the
   definitions: equity exposure at most 1.5 times with options at notional, gross at most 1.6 times, premium at
   risk at most 15% per option life and 25% in 24 months, futures only from EUR 150,000 or 250,000?
6. **What the owner is told.** One sentence on the expected return of the package and one on how many proposals
   with an engine other than a leveraged fund the evidence carries. Round 1 gave: two holdings and two tests
   (risk); two labelled bets and three tests (statistician); four, none proven (return seeker, structuring,
   steward, academic). And: should the combined book go on paper now, given that a paper year checks execution and
   not edge, and that Alpaca holds neither UCITS funds nor Xetra products?
