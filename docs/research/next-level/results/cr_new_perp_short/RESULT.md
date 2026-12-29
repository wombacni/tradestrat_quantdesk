# Shorting new perpetuals in their first week: not shown, nothing was left in 2025 and 2026

**Selling a coin short from the second to the ninth day of its first perpetual at Binance, with the ten most traded coins held against it, brought +0.14% a case after costs in 2025 and 2026 (270 cases). That is zero within a wide error of 2.7 points. The word fixed beforehand is NOT SHOWN.**

**In plain words.** The typical new coin did fall: the bet won 64 times in 100, by 9.8% in the median. But one coin in ten nearly doubled within the week and took the whole stake. The lost stakes and the many small gains cancelled out.

**What it cost to find out.** An account of 25,000 dollars would have earned 2.4% a year in the read and stood 59% below its top on the way. With a loan of the same size again: 5.9% a year and 84%.

## The rule

After the first full day of a coin's first perpetual (at least 10 million dollars traded) sell it short an hour later for a fixed stake, buy the ten perpetuals with the largest trading of the 30 days before for the same money, close both after seven days. Every stake is fully paid; when a coin nears 1.9 times its price at entry, the exchange closes the short and the stake is gone.
Plan [`cr_new_perp_short`](../../prereg/cr_new_perp_short.md), frozen before the first figure of the rule (`f7fe5370`). Each step ran once, on 29 December 2026.

## Both steps side by side

| After all costs and funding | 2021 to 2024 (chose the idea, could only stop it) | **2025 and 2026 (the judge)** |
|---|---|---|
| Cases; weeks | 282; 119 | **270; 74** |
| **Mean a case** | +1.37% (error 2.08) | **+0.14%** (error 2.71, p 0.48; 95% interval -5.3 to +5.5%) |
| Won; median | 69%; +8.2% | 64%; +9.8% |
| Closed by force, whole stake lost | 17 (6.0%) | **28 (10.4%)** |
| Price of the short; price of the ten | -0.12; +2.20 points | +2.15; -1.14 |
| Funding; costs | -0.38; -0.32 | -0.56; -0.31 |
| Over the same coins four weeks later, before costs | +1.31% (error 2.73) | +0.72% (3.18) |
| Over old coins on a like day, before costs | +1.03% (2.17) | -1.59% (3.12) |
| Without the three best cases | +0.78% | -0.68% |
| Without the week that adds most | +0.39% | -0.65% |
| Without the cases open on 10 October 2025 | | -0.06% |
| Costs twice; filled a day later | +1.05%; +1.30% | -0.17%; -1.32% |

| Year | Cases | Mean a case | Account, share of 25,000 dollars | Largest distance from the top |
|---|---|---|---|---|
| 2021 | 49 | +0.1% | -1.1% | -23% |
| 2022 | 20 | +3.4% | +8.0% | -11% |
| 2023 | 92 | -1.3% | -20.9% | -29% |
| 2024 | 121 | +3.6% | +53.9% | -37% |
| **2025** | **228** | **-1.0%** | **-22.5%** | **-59%** |
| **2026** (to November) | **42** | **+6.4%** | **+27.1%** | **-53%** |

| Money a year | Share of the first 25,000 dollars | Share of what really had to be there | Largest loss |
|---|---|---|---|
| 2021 to 2024, fully paid | +10.0% | +7.8% (7,182 dollars paid in on top) | -37% |
| the same with a loan, twice the stake | +22.9% | +16.9% (8,994) | -51% |
| **2025 and 2026, fully paid** | **+2.4%** | **+1.8% (9,055)** | **-59%** |
| **the same with a loan** | **+5.9%** | **+3.6% (16,428)** | **-84%** |

2,500 dollars a leg, at most five cases at once, no growth of the stakes. The account took 260 of 282 and 224 of 270 cases; the verdict rests on all.

## What it says

- **More than 5.0% a case before costs is excluded** (one-sided 95%). The 3.9% assumed from older figures is unlikely: a result this low would come in 10 of 100. Half of it stays open. "There is no effect" is not shown either.
- **New perpetuals were not seen to differ from other coins.** No lead could be told from zero: +0.7 points over the same coins four weeks later, -1.6 over old coins on days with as much trading, each with an error of about 3.
- **The two legs changed places.** To 2024 the ten rose and the shorts brought nothing; in 2025 and 2026 the shorts gained and the ten fell. What looked like skill on one side was mostly the market.
- **A median is not money.** A vendor's "-9.3% in the week after the notice" is the same median as here. The gain of a short is bounded, the loss is the stake.

## What must not be read into it

- **2026 alone (+6.4%)** rests on 42 cases, its error is about 7 points, and part of its list of names was drawn from memory. The 218 names free of that stand at -0.68%.
- "New coins double more often than before": 10.4 against 6.0% has a chance of 8 in 100 to come by luck, and was asked after seeing it.
- Old coins on like days are no new idea: the lead of 1.6 points has an error of 3.1.
- The loan line looks better than twice the plain one because its forced closing cuts losses earlier. It is no argument for leverage.

## How it was checked

- **Step 1** held both conditions by less than one error. A rule without any effect passes it in 35 of 100, and one week of November 2024 carried three quarters of the gain. It was no evidence, and the page of the round said so before the read.
- **A second person** built the rule again from the plan with own code: [step 1](../../../center/departments/crypto/notes/crypto-r02_newperp_check.md) and [the read](../../../center/departments/crypto/notes/crypto-r02_newperp_check_read.md). The same cases, the same word, the same account.
- **The skeptic** computed all cases a third time from the raw files: [step 1](../../../center/departments/crypto/notes/crypto-r02_skeptic_result.md), [the read](../../../center/departments/crypto/notes/crypto-r02_skeptic_read.md). No error. Three forced closings of the read hang on a short spike; even if all three had been spared, the word would be the same.
- The chance of the plan to confirm a true effect was 42 of 100 at the full size and 13 at half. The head went on because the money would have mattered, the data were there and nobody had read these cases.

## Limits

One exchange; traded prices stand in for the exchange's mark price; for 24 of the 28 forced closings of the read there is no second price to compare; a maintenance margin of 5% (at 10% the read gives -0.30%); orders of 2,500 dollars. The list of names loses a few new coins under an old ticker.

## What follows

**Closed.** By the plan no other version is tried on these years, and the rule does not run on. Pages of the program: [step 1](../../../center/departments/crypto/notes/crypto-r02_newperp_step1.txt), [the read](../../../center/departments/crypto/notes/crypto-r02_newperp_step2.txt). Code `scripts/research/center/crypto/newperp/`. Case tables and daily series only in the store.
