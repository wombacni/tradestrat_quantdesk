# Orders in the opening auction against an overnight move: no gain, the cost is lost

**The rule lost in every year from 2017 to 2021: 12.2% a year in the plan's form, with a largest loss of 50%. Before costs its lead over like stocks is about zero.** The test ends here; 2022 to 2026 stay closed.

**How far this "no" reaches.** At the size we hoped for (13.5 hundredths of a per cent, "bp", a day before cost) the test was planned as a coin toss. In truth it was weaker, about 29 in 100 for the first condition alone, because gap stocks swing more than the plan assumed. It decides all the same: the 95% range before cost runs from -17.4 to +5.2 bp. **A lead above about 5 bp is excluded, and the cost alone is 7.3.**

Plan [`ef_gap_auction`](../../prereg/ef_gap_auction.md), frozen and pushed before the run (commit `ffd6b09d`), run once on 28 December 2026.

## The rule

A stock of the S&P 500, 400, 600 or the Nasdaq-100 has moved far overnight without results. At 9:27 a program places orders that take part only in the opening auction: a purchase 0.75 to 1.5 usual daily ranges under the last close, a short sale as far over it. What fills is closed in the closing auction of the same day.

## The answer

| Account of 25,000 dollars, 2017 to 2021 | Return a year | Largest loss | Worst day |
|---|---|---|---|
| **The plan's form:** ten places a side of a tenth each | **-12.2%** | **-50%** | -6.4% |
| **Fully paid:** half of every place | **-6.1%** | **-29%** | -3.2% |
| The plan's form at twice the cost | -17.8% | -64% | -6.4% |
| The plan's form without any cost | -6.2% | -33% | -6.3% |
| SPY, held | +18.2% | -34% | -11.2% |

All positions end the same day, so no interest is due. The plan's form held up to 1.7 times the account for some hours; by its broker's rule of today (since June 2026) an account needs 2,000 dollars for that and enough margin during the day, before then it needed 25,000.

| Lead over like stocks, bp a day | Before cost | After cost (95% range) |
|---|---|---|
| **Both legs** | -6.1 | **-13.4** (-24.7 to -2.2) |
| Purchases | -29.0 | -36.3 (-54.9 to -17.8) |
| Short sales | +10.7 | +3.4 (-10.7 to +17.4), not shown |

**Cost at which the lead is zero: there is none.** The lead is not above zero even without cost.

| Condition for going on | | Figure |
|---|---|---|
| 1 Net lead above zero, p at most 0.05 | **no** | -13.4, p 0.99 |
| 2 Without 2020; without the ten best days | **no** | -12.3; -19.3 |
| 3 Without days on which the whole list gaps | **no** | -13.3 |
| 4 Before cost, NYSE; Nasdaq | **no** | -1.3; -4.2 |
| 5 Account above its start | **no** | 25,000 became 13,200 |

| Net lead by year | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| bp a day | -8 | -25 | -10 | -18 | -6 |

Based on 43,953 filled orders on 1,210 days.

## What is behind it

- **No quick rebound.** From the auction to the second minute after it the orders gained 0.6 bp (error 2.3). An overshoot of more than about 5 bp that a program could have seen at 9:27 is excluded there too.
- **Zero, with a tail of large losses.** The median day before cost is +9. Without its ten worst days the lead is +0.8, with single cases capped at 10% it is -0.1. The minus comes from a few moves that simply went on. None of these figures reaches the cost.
- **Small companies carry most of the minus:** S&P 600 -58 bp before cost, S&P 500 and Nasdaq-100 +7, S&P 400 +16. Ten names make 40 of the 58.
- **The price is not to blame.** On Nasdaq-100 names the result is identical with the exchange's own auction price from a second source.

## What must not be read into it

- *"Openings do not overshoot."* Orders placed blind the evening before in every stock would have gained 15 bp by the second minute and lost half of it again; after cost 0.3 bp. Nobody can place them, and results are in it. It says at most that what comes back cannot be recognised at 9:27.
- *"The paper is refuted."* Its 31 bp a day belong to purchases and short sales together, in the S&P 500, 2011 to 2014. Our S&P 500 names stand at +7.0 (error 5.1), below it but not far enough to refute it.
- *"Do the opposite in small companies", "only the short sales", "only the S&P 400", "follow gaps with a filing".* Four of about 60 rows seen afterwards, and among so many one of this size is normal. The first cannot even be ordered: no auction order buys only above a price. None gets the unread years.
- *"Without days on which more was traded later it is only -1."* That sorts by what happened after the entry. The first draft of the plan would have done it and flattered the lead by 5 bp; it was taken out before the freeze.

## Checks

- **Recomputed** by `rc-checker` with own code from the plan: net lead -13.1 instead of -13.4, account -12.2% a year, all five conditions missed, daily correlation 0.992. Of 43,990 cases 43,942 are the same. The rest comes from how results are matched to companies; with the same table the two agree to the last digit.
- **Faults found in the program, none worth 1 bp:** two S&P 500 companies missing for want of a price series, some dividends and splits of companies whose name spans end early, results missed after a change of company number. The table `account_fully_paid.csv` computes the smaller places anew (-4.9% a year, because small places often buy no whole share); the figures above are the half of the plan's form, as the plan words it.
- **The skeptic** found no fault that made the loss. One hole: 7% of the stock-days had results filed after 9:20 or in the next days. Without them the lead before cost is -1, still far under the cost.
- **A label in `result.json`:** the figure called "sharpe above T-bills" (-0.98) is the ratio without taking off the T-bill rate; with it off it is -1.06 (head, from the daily series).
- **Not blind:** the desk had seen these years from 9:31 on, and some figures of the first minute on gap days ([plan](../../prereg/ef_gap_auction.md), first box).

Tables: [`cuts.csv`](cuts.csv), [`account.csv`](account.csv), [`account_fully_paid.csv`](account_fully_paid.csv), [`counts.csv`](counts.csv), [`result.json`](result.json). Notes: [checker](../../../center/departments/events_flow/notes/events_flow-r01_gap_checker.md), [skeptic](../../../center/departments/events_flow/notes/events_flow-r01_skeptic_gap_result.md).
