# band_stocks: the noise band on Nasdaq-100 stocks loses after costs (Tier C)

**The book trades about 975 times the account a year for a move that is close to zero before cost. At 2 bp a side it lost about 17% a year against T-bills from 2023, and about 18% a year before that.**

## The rule

Every 30 minutes from 10:00 to 15:30 New York, a Nasdaq-100 member whose price is above its usual move for that time (14 earlier days) and above the day's average traded price is bought into one of 5, 10, 20 or 40 places, the largest moves first. It is sold when the signal ends, and everything goes out in the closing auction. Fills are the next minute's close. The result is the average of the four. Expected: 0.30 that the locked excess return is above zero, 0.20 that it beats holding all members.

## Figures

Excess return a year over T-bills and excess Sharpe, net. "Members" is all members at the book's average exposure (about two thirds).

| Book | Development 05/2018-2022 | Locked 2023 to 22 Dec 2026 |
|---|---|---|
| Rule, 2 bp | -18.1%, -1.59 | **-17.3%** (-28.2 to -6.5), **-1.61** |
| Rule, 4 bp | -37.6% | -36.9% |
| Rule, 1 bp | -8.4% | -7.4% |
| Rule, before cost | +1.4% | +2.4% (-8.3 to 12.8) |
| Whole shares, 100,000 USD | -30.6% | -22.8% |
| Members | 7.3% | 8.3% |
| Every signal, scaled to the same exposure | -15.6% | -17.8% |
| Long and short | -25.2% | -21.8% |
| Parent rule on QQQ, 1 bp | 5.9% | 7.0% |
| QQQ buy and hold | 12.9% | 21.5% |

Locked: largest loss -49% (members -15%, QQQ -23%), alpha against QQQ t -4.85, beta 0.24. Rule minus members: -25.6 points a year (-35.2 to -16.0). Net return by year: 2023 +1.9%, 2024 -14.1%, 2025 -13.6%, 2026 -21.7%. From May 2024 the excess return was -24.5% (Sharpe -2.38). More places lost less because less money was at work.

**Replication** (IWM and DIA, half each, no selection, 1 bp, 2018 to 2026): -3.4% a year (-6.9 to 0.2), Sharpe -0.61; before cost -0.1%; the funds at the same exposure +1.5%.

## Costs

Cost takes about 20 points a year. Break-even is 0.24 bp a side locked (0.14 in development), far below the 2 bp assumed and the 1 bp case. No quotes exist, so the true cost is not measured.

## Falsifiers (locked)

1. Mean excess before cost not above zero: **not fired** (+2.4%, but the interval includes zero).
2. Break-even below 2 bp: **fired** (0.24 bp).
3. Below the members at base cost (deciding): **fired** (-17.3% against +8.3%).

## The nine criteria

Passed 1. Failed 2 (Sharpe -1.59, -3.28 at double cost), 3 (alpha t -4.91), 4 (deflated Sharpe 0.00 on 31 trials of the line), 5, 6 (IWM and DIA t -1.99), 7 and 8 (whole shares). 9 not claimed. **Tier C** (cap B).

## Check before reading

The reader's own loop, written from the frozen text, reproduced the daily gross and net path of all four cells, the headline, the members row and break-even in development (1,161 days) to machine precision. No look-ahead, wrong lag or double-charged cost was found: cost is once per side on traded value. Two departures from the frozen text, both immaterial:

- The code takes the closing auction price as "previous close"; the text says the last regular bar. With the text's form the development headline is -18.0% instead of -18.1%.
- "Gross never above 1.5": a sale frees its place before it fills, so exposure briefly reached 2.0 (5 places; 1.8 locked). The average excess above 1.5 was under 0.1% of the account in development.

## What the test does not show

- Whether fills are obtainable: no quotes.
- Not blind: the parent read these years on SPY and QQQ and the paper covers data to April 2024.
- Members rows are price returns without dividends.

No second version is suggested: before cost the book is already below holding the members.

Code `scripts/nl/tests_band_stocks` (`finish_reader.py` added after the reads).
