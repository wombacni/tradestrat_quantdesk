# Following traders who won before on GMX: against, it lost a third of the account a year

**Each month the 50 accounts with the best record on GMX were followed at Binance, a few minutes behind them, with a small fixed stake each. In 2025 and 2026, the years nobody had looked at, this lost 33% of 25,000 dollars a year after costs and stood 75% below its top. The word fixed beforehand is AGAINST.**

**The 23% a year of 2023 and 2024 was the rise of the coins, not the choice of traders.** The same coins held in the usual proportions made 24% then, bitcoin with the same money at work 38%.

**A good record said nothing about what came next.** In 2023 and 2024 the chosen accounts did far better than accounts dealt at random; in 2025 and 2026 they did worse than 93 of 100 such deals. Over all 38 months no advantage of the choice can be seen.

**For somebody who thinks of copying traders:** a list of past winners was no reason to follow them here. Copying cost about 15% of the account a year before the first dollar was earned, and what looks like skill in a rising market is mostly the market.

## The rule

On the first of each month take the accounts of GMX that were busy the month before and usually hold for 12 hours or more. Score each by what a follower would have earned beyond its usual positions in the two, four and six months before; accounts with few days count less. Follow the best 50 with 1,250 dollars each, fully paid: in at the first 5-minute price at Binance at least 60 seconds after the account, out when it has halved its position, one net position a coin.
Plan [`ma_gmx_follow`](../../prereg/ma_gmx_follow.md), frozen at `7e7e3604` before past and later gain were linked. Each step ran once, on 29 December 2026.

## Both periods side by side

| 25,000 dollars, after all costs | October 2023 to December 2024 (could only stop the rule) | **2025 to November 2026 (the judge)** |
|---|---|---|
| **Money a year, fully paid** | +23.3% | **-33.0%** |
| **Largest loss** | -22.9% | **-74.7%** |
| With a loan, stakes doubled: money a year; largest loss | +46.7%; -45.9% | -51.0%; closed by force on 5 June 2026, 98% of the money gone |
| **Lead a year over the book's usual positions** | +2.8% (error 10, t 0.28; whole weeks from 30 October 2023) | **-28.6%** (error 8.6, t -3.32; 95% interval -46 to -12%) |
| the same before costs | +16.6% | -13.0% (-30 to +4%) |
| Costs a year; orders a day; money at work | 14.3%; 17; 46% | 15.6%; 22; 52% |
| Usual positions alone, no costs: money; largest loss | +24.3%; -17.6% | -6.1%; -29.5% |
| Bitcoin, same money at work, no costs | +38.3%; -20.7% | -7.2%; -40.7% |
| Simple trend book, no costs | +29.1%; -23.6% | +16.9%; -27.5% |
| One hour later: money; lead | +21.7%; -1.4% | -30.6%; -26.3% |
| Costs twice: money; lead | +9.0%; -11.1% | -48.6%; -44.2% |
| Without the best account: money; lead | +16.8%; -2.6% | -35.5%; -31.6% |

The stakes are fixed and not adjusted to gains and losses. The largest loss is counted from the top of the account as a share of the first 25,000 dollars; with the loan it is 119% by that count, because the account stood higher before.

| Sum of the days | Money | Largest loss | Lead | Usual positions | Bitcoin, same money at work |
|---|---|---|---|---|---|
| 2023, October to December | +7.8% | -4.8% | +0.8% | +10.9% | +14.5% |
| 2024 | +21.5% | -22.9% | +1.9% | +19.6% | +33.6% |
| **2025** | **-28.4%** | **-40.2%** | **-12.8%** | -15.6% | +1.7% |
| **2026, to November** | **-34.7%** | **-41.8%** | **-38.7%** | +3.9% | -15.5% |

The lead of 2023 counts from 29 October, when the usual positions were known. With October 2023 the lead of the first period is -1.0% a year.

## Do winners go on winning?

Points of the stake a month, each account counted alike, after costs:

| | The fifty best | The other eligible accounts | Gap (95% interval) | Months above zero |
|---|---|---|---|---|
| October 2023 to December 2024 (gate A asked for +0.50) | -0.51 | -1.06 | **+0.55** (-0.39 to +1.48) | 7 of 15 |
| January 2025 to November 2026 (described only) | -1.44 | -0.46 | **-0.98** (-1.64 to -0.32) | 4 of 23 |
| All 38 months | | | **-0.38** (-0.95 to +0.20) | 11 of 38 |

The rank correlation of record and later result was +0.001 in the first period and -0.015 in the second.

## What it says

- **Following does not pay.** A true lead of 10% a year is ruled out, and so is zero. That only the costs are lost (-15.6%) is not ruled out.
- **The loss is spread out:** 62 of 99 weeks were below zero, 58 of 90 coins, 58 of 100 of the 560 accounts followed. ETH, BTC and FARTCOIN cost most, together 16 of the 28.6 points.
- **Why the gates let it pass:** both were passed by a hair, the first only because the other accounts were still worse. The plan said beforehand that such a pass is no evidence and comes in 4 to 14 of 100 cases without any skill.

## What must not be read into it

- **"Earlier winners lose afterwards" is not shown.** Before costs the lead of the read cannot be told from zero, and over all 38 months the fifty stand at -0.53 points a month before costs (-1.09 to +0.04).
- **No trade against them.** That side pays costs too: about -3% a year even in the years that suggest it, about -31% in the years before. It would also be a rule made from the read.
- **The trend book beside it** has no costs, its error is about 20 points a year, and it was not tested. 25 accounts lost less because less money was at work.
- **Not tested:** other exchanges, accounts that usually hold under 12 hours, copying on GMX itself, copying the size of positions. It is not shown that no account there has skill; this was one way of finding it.

## How it was checked

- **Checker,** own program from the plan alone: every day of the book equal, in step B and in the read. In step A one reading of his own had to be mended first; his first figure would have passed as well.
- **Skeptic:** no error that makes the loss. A second, slow program of the quant agrees on every day; no position was held across missing prices; the fills lie 15 basis points from the accounts' own prices in the middle and were slightly better.
- **Limits of the data:** the rows of GMX have no second source; Binance confirms prices, times and coins. 1 in 32 accounts was left out because it had been looked at before. 0.5% (2025) and 3% (2026) of the traded money was in markets outside the frozen list and stayed cash. The half-spreads are assumptions.
- **Gate A was changed twice, before the freeze and before any figure;** the reasons stand in the plan.
- **Further looks at the locked years,** after the word and without a verdict: the gap by month (checker) and the comparison with accounts dealt at random (skeptic). They are logged in `trials.csv` of the department.
- The account rows to November 2026 are used up for every rule that chooses accounts by their past gain.

Tables of each step: [`step_a.md`](step_a.md), [`step_b.md`](step_b.md), [`read.md`](read.md). Notes: [skeptic on the read](../../../center/departments/masters/notes/masters-r02_skeptic_read.md), [checker on the read](../../../center/departments/masters/notes/masters-r02_check_read.md). Data: [`ma_gmx_accounts`](../../data/ma_gmx_accounts.md); nothing by single account leaves the store.
