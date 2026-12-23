# High-beta line: proposals for the owner

**DRAFT for the owner's approval, 23 Dec 2026. Nothing here has been run and nothing runs before approval.**
Evidence and sources: `EVIDENCE.md`. Candidates: `notes/00_candidates.md`. The panel's ten position papers:
`notes/panel_r1_*.md` and `notes/panel_r2_*.md`.

## 1. The result in short

The owner asked for several sophisticated strategies with a market beta above 1, momentum or similar, and a model
portfolio of Nasdaq-100 leaders. Nine candidates were researched and argued over by a panel of five. The panel
puts **three proposals** forward, parks three candidates and rejects three.

1. **P0, the yardstick:** the Nasdaq-100 held at a constant 1.3 times. The only proposal that delivers a beta
   above 1 for certain. Not an edge: more exposure, named as such.
2. **P1, turning-point leverage on the index:** twice the index only after months in which both the 12-month and
   the 1-month return were positive, less otherwise. A published rule (Goulding, Harvey and Mazzoleni 2023) that
   has not been tested at more than 1 times exposure. The desk's data can decide whether it loses less than
   constant leverage; it cannot decide whether it earns more.
3. **P2, the Nasdaq-100 leaders board:** the model portfolio the owner asked for, ten names from a watch list of
   25, held without a loan, with an index sleeve that brings the whole book to a stated exposure. Claimed: lower
   turnover and a steadier beta than plain momentum. Not claimed: more return.

What the panel did not find: a stock-selection rule with published evidence in large stocks, after 2010, net of
costs. Every extra point of return in this package is payment for extra market risk.

## 2. How the panel worked

Five agents with fixed standpoints: a return-seeking portfolio manager (the owner's goal), a red-team
statistician (power, trials, unseen data), a risk and execution practitioner (instruments, financing, losses), an
academic for momentum and asset pricing (who re-read the deciding passages of the papers), and a desk steward
(the knowledge base and the protocol). Round 1: independent votes. Round 2: each read the other four and answered
five open points.

| Candidate | Round 1 | Final |
|---|---|---|
| C1 leaders board | 5 advance with changes | **P2** |
| C2 beta-targeted momentum | 4 advance with changes, 1 park | Withdrawn as a rule by all five; a fixed index sleeve and a beta reading inside P2 |
| C3 conditional index leverage | 5 advance | **P1**, in the published two-signal form; the volatility state dropped |
| C4 momentum when it is paid | 5 reject | Rejected |
| C5 day and night momentum | 2 advance with changes, 3 park | Parked by all five |
| C6 levered calm winners | 5 park | Parked |
| C7 breadth as the exposure dial | 4 reject, 1 park | Rejected as a rule; breadth may be shown on the dashboard |
| C8 earnings-backed momentum | 5 park | Parked |
| C9 volume-conditioned momentum | 4 reject, 1 park | Rejected |
| New: constant 1.3 times as yardstick | proposed by 3 | **P0**, 5 yes |

Minds changed in round 2: the portfolio manager gave up his own 200-day rule, the beta top-up and the day-and-night
signal; the academic gave up the cash state as headline, the three-factor score and his volatility-managed tilt;
the statistician gave up his six-cell grid for the one published rule; the steward accepted a pre-registration of
its own for the board; the practitioner accepted the monthly rule in place of trend plus volatility.

## 3. Limits that are part of every definition (5 of 5)

- Exposure of the whole account at most 1.5 times, looked through the funds.
- No fund with three times leverage. No margin loan against single stocks.
- The levered sleeve is at most half the account.
- Leverage through a UCITS fund with twice the daily index move, where the loss is limited to the stake. US
  leveraged funds cannot be bought by EU retail clients.
- At these limits the account can lose about 30% in one day (half at 2x, half at 1x, the index down 20%, where
  US trading stops) and more than half in a bear market (1.5 times a 35% fall) before any rule helps. The
  Nasdaq-100 fell about 83% from March 2000 to October 2002 (public figure, not recomputed); at a constant 1.3
  times that is a loss of about 90% (the lead's arithmetic, before financing and variance drag). The size is
  chosen on these losses, not on a backtest.

## 4. P0: the yardstick, Nasdaq-100 at a constant 1.3 times

- **What the owner would hold.** About 70% plain Nasdaq-100 fund and 30% Amundi Nasdaq-100 Daily 2x
  (FR0010342592), rebalanced when the mix leaves a band.
- **What it is.** A measurement, not a test of an edge; it can reach no tier. It answers what 1.3 times cost
  and risked in the past: growth, variance drag, financing at T-bill plus 2.5%, fund fee, worst day, month and
  drawdown. Computed on the Nasdaq-100 from 1985 and, beside it, on the S&P 500 from 1928, because the
  Nasdaq-100 holds only one 2000 to 2002.
- **Use.** Every other proposal is shown next to it. If they fail, this is what the owner holds.
- **Check.** A computed daily-reset series is compared with QLD and SSO from June 2006 before it is used.
- **Trials.** 4 rows (two indices, 1.3 and 1.5 times).

## 5. P1: turning-point leverage on the index

- **Rule, fixed from the paper, no grid.** At each month end take the signs of the index's 12-month and 1-month
  return. Published form: 2x when both are positive, 1x when they disagree, T-bills when both are negative.
  Floor form: 2x when both are positive, 1x otherwise. Orders on the first session of the month with signals from
  the day before.
- **Reason.** Months after two positive signals were the calmest (volatility 11.3% against 17% to 21%) with no
  lower return, US market 1969 to 2018. Leverage is placed where it costs least variance.
- **What it does to beta** (panel arithmetic on the published table, to be measured). Published form: average
  exposure 1.32, regression beta about 1.0. Floor form: about 1.48 and 1.25. With the sleeve at half the account:
  1.16 and about 0.98; floor form 1.24 and about 1.13. So under the agreed limits P1 reaches a beta of about 1.1
  to 1.2, and only in the floor form.
- **Claim.** Smaller losses and less variance drag than constant leverage with the same average exposure. A
  growth gain would be a timing claim and is named so.
- **Comparators.** Constant daily-reset leverage at the rule's average exposure and at its regression beta; the
  1x index; the 200-day rule (2x above, 1x below). All at lag 1 with T-bill plus 2.5% on borrowed money, fund
  fee and switching cost; tax per exit as a costed scenario.
- **Readings the data can decide.** Volatility by state; worst day, worst month, mean of the worst 5% of
  months and largest drawdown as paired differences; a sign test over every 1x drawdown of 20% or more, listed
  mechanically before the run; realised beta and average exposure; switches a year.
- **What it cannot decide.** The growth difference. At the published size it needs 30 to 41 years, at half that
  size 125 to 160. "Undecided" is a pre-registered outcome. The mechanical part nets to about nothing: 0.3% a
  year less variance drag against 0.4% more financing (the statistician's arithmetic).
- **Falsifier.** The loss readings and the sign test fail on the held-back set, or the growth difference has an
  interval below zero after financing. Then it is insurance at a stated price, not a strategy.
- **Data.** Design on the US market to 2018, the published sample: a replication. Held back: indices before
  1995 (S&P 500 from 1928, Nasdaq Composite from 1971, Nasdaq-100 1985 to 1994, non-US indices), which no test
  of the desk has read. Checks that are not blind: US from 2019; 24 country indices from 1995, which `ind_trend`
  read with return-sign rules.
- **Closest earlier entries.** `ind_trend` (return signs over four lookbacks, never above 1x), the filtered
  index in `tech_momentum`, `idea_w2_05` (volatility-managed market, rejected: not repeated here),
  `x_core_leverage_drawdown`. New: exposure above 1x, the two-signal form, comparators at equal exposure.
- **Tier.** B at most. **Trials:** 12 rows at most (two forms, whole account and half account, comparators).
- **Before the pre-registration.** Open point 8: broker, fund and tax class for a German account.

## 6. P2: the Nasdaq-100 leaders board

- **What it is.** A model portfolio and a board on the dashboard. Score: the stock's own move against the
  Nasdaq-100 over 126 and 252 sessions, each divided by the stock's residual volatility (the radar's measure,
  with the index in place of the sector). Watch list: the 25 best. Held: 10, bought when they enter the best 10,
  sold when they leave the best 25. Equal weights, checked weekly, changed monthly. Moves over 5, 21 and 63
  sessions, relative volume, volatility state and distance to the averages are shown on the board and not scored.
- **The book at a stated exposure.** The ten stocks are held without a loan. An index sleeve, sized once and
  rebalanced in bands, brings the whole book to the stated exposure (P0's mix, or P1's rule if it holds up). No
  rule adds exposure after a fall.
- **Claim.** Lower turnover than plain momentum and a beta that stays closer to its forecast. No return claim:
  on the winners the published residual ranking ties plain momentum (Sharpe 0.79 both, 1930 to 2007), and the
  score used here is not the published three-factor form.
- **Record.** A measurement that can reach no tier, as the futures line's `trend_fund_overlay` was drafted.
- **Readings the data can decide.** Turnover and cost; forecast against realised beta; share of the return from
  the five largest contributors. The return difference to plain momentum is reported with its interval and
  labelled undecidable: a true edge of 2 points a year would need about 125 years.
- **Comparators.** Plain 12-month momentum with ten names (the knowledge-base rule), the frozen 6-1 five-name
  book, QQQ at the book's beta.
- **Falsifier.** Turnover not lower; or the return difference to plain 12-month momentum has an interval below
  zero at double cost. Then the board stays as a display and the book is plain momentum.
- **Data.** Runs as one frozen arm inside open point 1, the rerun with delisted stocks: members are complete
  from 2018 and 79 of 100 in 2011. Not blind. **Trials:** 4 rows.
- **Closest earlier entries.** `mom_rot_ndx100` (eight signals, `resid_12_1` among them), `tech_momentum`,
  `mom_div`, `sector_rel_resid_mom`. New: the hysteresis, the stated beta, the readings.

## 7. Parked and rejected

| Candidate | Verdict | Reason | Reopens if |
|---|---|---|---|
| C5 day and night momentum | Parked | No figure for large stocks on the long side could be read; without an effect size no power line | The full paper (SSRN 4069509) gives one, and a wider stock panel exists |
| C6 levered calm winners | Parked | Modest premium in large stocks, measured with cheap financing; needs a loan on single stocks | Prices that include failed companies |
| C8 earnings-backed momentum | Parked | Drift after earnings is reported gone in large stocks since 2006; dates from 2009 | Earnings history from Bloomberg |
| C2 beta top-up rule | Withdrawn | It adds exposure after falls, when volatility is high and betas are least reliable; no published test | n/a: kept as a reading in P2 |
| C4 momentum when it is paid | Rejected | The state effects sit in the losers; for winners the difference is small and not significant | Published evidence for the long side |
| C7 breadth as the exposure dial | Rejected as a rule | Anecdote; neighbouring measures failed retests; members before 2011 are missing | Display only |
| C9 volume-conditioned momentum | Rejected | Two published readings with opposite signs; the classic study excluded Nasdaq stocks | n/a |

## 8. Where the panel did not agree

1. **Which form of P1 is the headline.** Four members: the published form with the cash state (it is the paper's
   rule and the source of the smaller losses), the floor form as a second labelled row. The academic: the floor
   form, because the published form has a beta near 1 and misses the owner's brief. Both rows are registered; the
   owner chooses what to hold.
2. **What "beta above 1" means.** Portfolio manager and practitioner: average exposure. Academic, statistician,
   steward: regression beta, as in the desk's records. Both are reported everywhere.
3. **The score of P2.** Three members: the one-factor score against the index (factor data is published weeks
   late). Two: the published three-factor form. One 12-1 window (two members) or 126 and 252 sessions (three).
4. **A paper shadow book for P2.** Three members want one at 1x: forward months are the only unseen data and
   they measure beta and turnover. The steward: that is the owner's decision (open point 7), not part of this
   package.

## 9. Decisions for the owner

1. Approve P0 as a measurement? It needs index data only and can run first.
2. Approve the drafting of a pre-registration for P1? If yes: which form would you hold, with or without the
   cash state?
3. Approve P2, which means starting open point 1 (the momentum rerun with delisted stocks) with the board as one
   added arm? Should the board be built on the dashboard now, as a display?
4. A paper shadow book for the board at 1x? This changes the paper account and needs your explicit yes.
5. Accept the limits of section 3, or name others?
6. Open point 8 before P1: which broker and which fund would be used live?
7. Is "beta above 1" for you the average exposure or the measured beta?
