---
id: mom_fill
title: When the Nasdaq-100 momentum book is filled, a measurement
team: "wave 4, owner's order of 23 Dec 2026; measurement under amendment A13, parent mom_rot_ndx100"
published_evidence: []
role: alpha
universe: "Nasdaq-100 members as of each decision day with a daily price in the store (the parent's universe)"
dataset: "data/store daily bars (ranking and returns) with Nasdaq opening and closing crosses and 1-minute bars through quantdesk/minute_store.py"
dev_start: 2018-05-01
dev_end: 2022-12-30
locked_start: 2023-01-03
locked_end: 2026-12-22
replication: []
benchmark: QQQ
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: five names at 20% each, reset at each month-end rebalance, no leverage
lag: 1
max_tier: B
falsified_if:
  - "'fill timing does not matter for this book' is rejected if b minus a or c minus a is at least 1 point a year in size and its 95% interval excludes zero"
---
# mom_fill: three fills of the same book on the same rebalance dates

**Question.** `mom_rot_ndx100` (config/paper.yaml, version 1: return from t-126 to t-21, top five, equal weight,
month end, no buffer, no overlay) is reported with a one-day signal lag. Does the yearly result change if it is
filled as a person could fill it that day, or at the next open? No new rule, nothing chosen.

**One fact that shapes the test.** The score skips the last 21 sessions: no price of day t enters it. Selection
"with day t" is known in advance and can be filled at t's closing cross. The paper job already ranks this way, so
the "15:40 signal" is that selection.

**Forms.** All on the last session t of each month, 31 May 2018 to 30 November 2026 (103 rebalances), each starting
from cash with its own first fill; returns to 22 December 2026.
- **a** (research headline): score and membership as of t-1, filled at the closing cross of t.
- **b**: score and membership as of t (the row for t holds the 15:40 price), filled at the closing cross of t.
- **c**: the names of b, filled at the opening cross of t+1; the old names are held overnight.

So b minus a is a one-session shift of the ranking window at the same fill, c minus b a pure fill effect.

**Deciding reading.** Difference in compound net return a year, b minus a and c minus a, May 2018 to December 2026,
with a 95% interval from a paired stationary block bootstrap of the daily returns (10,000 draws, mean block 21
sessions, fixed seed). Three outcomes for each:
- **Difference:** at least 1.0 point a year and the interval excludes zero.
- **No difference:** the whole interval lies within -1.0 to +1.0 point.
- **Not decided:** anything else; the point and interval are printed and nothing changes.

One point a year is about 9 bp on every dollar traded (turnover about 11 a year).

**What would change the paper account.** It ranks as b and sends day market orders at about 15:38.
- Opening orders (form c) only if c minus a is a positive difference and c is also not behind b.
- A difference of b minus a changes no order. Positive: the research headline understates this book. Negative: the
  lead asks whether the paper signal should use t-1. A large size either way shows that the
  record is sensitive to one day of the ranking window; there is no economic reason for a gain from it.
Any change needs the change gate and the owner's yes.

**Secondary readings.**
1. Share of rebalances where the 15:40 (b) names differ from the day-before (a) names, and names changed.
2. Median and 95th percentile of the gap |daily-store close / closing cross - 1| in bp, over member-days and over the
   traded names on rebalance days; the same for store open against opening cross.
3. c minus b, and the same three differences by calendar year and before and after January 2023.
4. **d** minus b: the names of b filled at the close of the 15:41 bar (19 minutes before an early close), the nearest
   to the paper job's market order.
5. Noise band: a with the ranking taken t-2, t-3, t-4 and t-5, to see how much one session of shift moves the result.
6. Each form's level beside QQQ, without a verdict.

**Data granularity.**
- *Decided:* daily adjusted closes through t-21 and the membership list. The 15:40 price only confirms that b's
  names match the paper job's computation.
- *Filled:* closing and opening crosses; the 15:41 bar for d. Each price enters as a ratio to the same day's daily
  close (split basis of the loader), times the store's adjusted close, so splits and dividends stay as in the record.
- *Missing cross:* at the close, the store's official close (ratio 1), also where the cross is more than 2% from it;
  at the open, the open of the first 1-minute bar from 9:30, else the store's open. Replaced fills are counted for
  each form; above 5% of fills the reading is marked weak.
- *Coarser:* crosses fill at any size; no quotes, so d has no spread beyond the cost.

**Costs.** 5 bp a side as in the parent record, the same for every fill; 10 bp as the second headline row.

**No locked period.** The history is spent: the holdout has been read twice, and lag 0 against lag 1 at the daily
close is on file (lag 0 ahead by about 4.7 points a year in 2010-2021, 2.6 from 2022). The period keys are a
formality of the bench: one run over the whole span, read once. Not blind, cap B, no claim of an edge.

**Data warnings.** Almost no delisted stocks in the daily store: levels are too good, differences much less so.
Members without minute data stay eligible.

**Replication.** None: no other set of single stocks here has crosses, and the rule does not apply to the four funds.

**Power** (assumed volatilities, not measured). Standard error of a yearly difference near 1 to 1.5 points: only
about 2 to 3 points can be told from zero, and "No difference" is unlikely.

**Prior.** b minus a positive (seen, not a prediction); c minus b unknown.

**Trials.** At most 20 registry rows. Nothing is tuned afterwards.
