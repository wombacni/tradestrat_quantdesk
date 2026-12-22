# risk_layer: Tier C, falsified. Smaller losses, paid for with return

**One fixed set of risk rules on seven strategies: size by volatility, a trailing stop, less money in turbulent markets. It made most largest losses smaller. But holding a little less of the same strategy did that about as well, and the return was lower in nearly all books. It is not recommended for any live book.**
Falsifier 2 is met: on momentum books abroad the average change of the Sharpe ratio was negative.

## The owner's question: does cutting losses sooner pay?

**No. Cutting losses sooner cost money here.** Average of the six trend and momentum books, each over its own period. Returns in this file are above T-bills:

| | Return a year, 2005 to 2018 | from 2019 | Sharpe, 2005 to 2018 | from 2019 | Largest loss at equal volatility, 2005 to 2018 | from 2019 |
|---|---|---|---|---|---|---|
| No rules | 9.1% | 12.8% | | | 42% | 33% |
| Tight stop, 5 daily standard deviations (about 8% for a large stock) | -3.9 points | -4.6 | -0.16 | -0.04 | 47% | 42% |
| Wide stop, 10 (about 15%) | -1.8 | -2.2 | -0.05 | 0.00 | 43% | 37% |
| Layer without a stop | +0.5 | -2.2 | +0.04 | -0.01 | 38% | 35% |

Why: after most stops the price stood higher a month later (56% to 64% of the stops in the four stock and sector books in development). A stop often sold after the fall and missed the recovery. At equal volatility the largest loss was not even smaller with a stop alone.
The traders' standard, three average daily ranges, was the worst version: -0.25 (-0.42 to -0.09) in development, -0.08 from 2019.
This does not mean that stops never work. It means: not on these books, at daily closes, with costs.
**The exception:** the index reversal book did better with the tight stop from 2019 (+0.20), after doing worse before (-0.09). Few stops, opposite signs: no basis for a rule.

## Numbers

D = average change of the Sharpe ratio over the six trend and momentum books.

| | Development 2008 to 2018 | Locked 2019 to 11 Dec 2026 | Abroad 2009 to 2026 (two momentum books) |
|---|---|---|---|
| **Layer** | **+0.02** (-0.10 to 0.14) | **-0.04** (-0.24 to 0.19) | **-0.05** (-0.18 to 0.07), falsifier |
| at double cost | +0.01 | -0.05 | |

Over each book's full development period (from 2005 where it exists) D is -0.02 instead of +0.02. The sign depends on the window.

| Book | Sharpe without and with the layer: development | from 2019 | Largest loss from 2019: without, with, **same book held smaller** |
|---|---|---|---|
| tech_momentum | 0.40, 0.46 | 0.29, 0.33 | 33%, 24%, **26%** |
| Nasdaq-100 momentum, 5 names | 0.75, 0.80 | 0.87, **0.57** | 46%, 53%, **38%** |
| S&P 500 momentum, 5 names | 0.51, 0.49 | 0.70, 0.61 | 42%, 39%, **36%** |
| Sector rotation | 0.43, 0.40 | 0.55, 0.56 | 39%, 40%, **30%** |
| Dual momentum | 0.68, 0.54 | 0.36, 0.44 | 34%, 21%, **26%** |
| Cross-asset trend | 0.56, 0.55 | 0.45, 0.47 | 5.6%, 4.3%, **4.7%** |
| Index reversal (control) | 0.19, 0.19 | 0.71, 0.78 | 19%, 12%, **15%** |

"Held smaller" is the book without rules at the constant share that gives it the volatility of the layered book. The share is known only afterwards: a yardstick, not a strategy.
Over both periods together no book has a loss gain over this yardstick with an interval above zero. The Nasdaq book is the clearest warning: from 2019 the layer cut its return from 33% to 15% a year and its largest loss grew.

Abroad: `tech_momentum` 0.62 and 0.63 (no change), plain momentum 0.78 and 0.68.

## The parts

| D | Development | Locked | |
|---|---|---|---|
| R1 size by volatility alone | -0.01 | -0.02 | nothing |
| R2 wide stop alone | -0.03 | 0.00 | nothing to small harm |
| R3 less exposure in turbulent markets alone | +0.07 (0.00 to 0.15) | +0.01 | see below |
| R4 layer without the stop | +0.06 | -0.01 | see below |
| R5 tight stop | **-0.16** (-0.32 to -0.01) | -0.04 | harm |
| R7 fixed 15% | +0.01 | -0.03 | nothing |
| R8 three average ranges | **-0.25** (-0.42 to -0.09) | -0.08 | harm |
| R9 with time stop | +0.02 | -0.03 | nothing |
| R10 conventional volatility target | -0.01 | -0.02 | nothing |
| R11 half exposure in drawdown | -0.05 | -0.07 | harm likely |

**R3 by year** (points of return a year against no rules, average of the six books): 2007 -2.3, **2008 +4.7, 2009 +1.1, 2010 +0.9, 2011 +2.2**, 2012 to 2018 between -0.4 and +0.1, 2019 -1.6, **2020 -10.2**, 2021 to 2024 between 0 and +0.5, 2025 -4.2, 2026 +0.2.
The rule helped in one long crisis and hurt in the short one, because it cut exposure when the rebound came. It is not promoted (rulings M3 and M6). It could be an idea of its own with its own pre-registration on unused data.

## May it be used in a live paper book?

| Condition | Result |
|---|---|
| 1. Group: no falsifier, D not negative from 2019 | **failed** (falsifier 2; D -0.04) |
| 2. Book: Sharpe not lower in both periods, also at double cost | only tech_momentum |
| 3. Book: smaller losses than the book held smaller, in both periods, interval above zero | **no book** |
| 4. Whole shares change nothing | all but tech_momentum (-0.07, about 56 orders a month on 16,667 USD) |
| 5. Re-implementation agrees | yes |

**Not recommended for any live book: Nasdaq-100 momentum, S&P 500 momentum, sector rotation, dual momentum, index reversal.** Condition 1 fails for all. Who wants less risk holds a smaller share of the book: about as effective, cheaper, simpler. Nothing was changed in the live books.

## The control

The index reversal book was included because the layer should fail there. From 2019 it did better there (+0.07, -0.15 to 0.22) than in the trend group (-0.04). The pre-registration said that this would speak against the theory behind the layer, and that is said here. The interval includes zero, and the wide stop never fired in that book from 2019 (4 times before), so it says nothing about stops.

## Checks

- Blind re-implementation: the same orders on every day in all seven books (headline, R2, R4, R5, R8) and the same daily returns to 1e-15 in development.
- The reader's run reproduces the development days to 2e-16. The lead recomputed D for every variant from the saved paths.
- Bare books match the earlier lag-1 records through 2018 (correlation 1.000).
- Turnover: the layer adds 0.3 to 1.4 a year in five trend books and lowers it slightly in the S&P 500 book. In `tech_momentum` more than the whole addition comes from resizing names that had no order of their own (1.0 a year, 0.05% cost).
- Confirmatory p-value 0.42; nothing in the second table (`tech_momentum`, `risk_layer`, `pairs_vecm`) passes Benjamini-Hochberg at 10%.

## Prior against outcome

Expected D +0.02 (found +0.02 and -0.04), smaller largest loss 0.85 (true for five of seven books from 2019), return 0.5 to 1.5% a year lower (found 1.4 before 2019 for the average of the six, 4.3 after), recommendation for at least one book 0.12 (none).

## Limits

- Survivors only, at home and abroad: companies that went to zero are missing, so stops look somewhat less useful than they are. The size is unknown.
- Not blind: volatility targets and VIX overlays had been tried on these books. The locked years were known.
- Small effects cannot be seen: the interval of D is about ±0.12 in development and ±0.2 from 2019.
- Stops act at the next close. A real stop order in the market fills earlier in some falls and worse in others; daily data cannot tell.
- The live reversal book trades at 15:40; its test here uses the close a day later.
- The layer's developer had seen old published figures of bare books after 2018, no layered figure (ruling M3).

Files: `result.json` (verdict), `dev_stats.json`, `locked_stats.json`, `foreign_stats.json`, `reimplementation.json`. Code `quantdesk/risk_layer.py`, `scripts/tech/tests_risk_layer` (frozen at 34b81ea). Daily paths in `data/store/nl_results/risk_layer/`, not in git.

---
Published: this summary and small result files. The full figures (over 100 KB each), the code and all daily series stay in the local research store.
