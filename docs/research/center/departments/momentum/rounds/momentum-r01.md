# Round momentum-r01

28 December 2026. Stage: `scouting` finished, waiting for the head's decision on the ideas. No return of any rule was computed in this stage.

## What I change after the last feedback

First round, so there is no feedback. How I read the charter:

- "Why does a book of three to ten leaders do better than a tenth of the market" is a claim to be tested, not a fact. In `best_stock` the best 3 and the best 5 of the S&P 500 are nearly alike
  (27.8% and 26.5% a year, 2015 to 2026, half a year watched and held), and no lead over the index has a t above 2.
- The desk always set the narrow book against the market. That mixes two things: pay for strength, and pay for holding few. The clean question compares the narrow book with the wider slice it is cut from.
- For losses the yardstick is the same book held smaller. Fixed against re-estimated settings belongs to `models` and is not proposed.

## Sources read

Notes of the scouts: [`concentration`](../notes/momentum-r01_concentration.md), [`crashes`](../notes/momentum-r01_crashes.md). Opened by the lead: Geczy and Samonov (slides, in full); tables 1 to 6 of Andreu, Swinkels
and Tjong-A-Tjoe; table 1 and table 4 panel A of Daniel and Moskowitz (2014 version); table 1 B of Asness, Moskowitz and Pedersen; the passages on price dates in Jorda and others; Huang (2013 version) in excerpts.
Of the authors named in the charter, Jegadeesh and Titman, Moskowitz and Grinblatt, Barroso and Santa-Clara, Novy-Marx and Blitz were **not** read and are not cited.

What they say, in short:

1. **Stocks: the end of the ranking was paid.** US 1927 to 2013, excess return of tenths 8, 9 and 10: 10.4, 11.3, 15.3% a year, with more volatility (19, 20, 24%). That is from a tenth, still 50 or more companies.
2. **Countries: no sign of it.** Best one against worst one 0.73% a month, three against three 0.74%.
3. **Strength among countries was large and has faded.** Best third 4.6 points a year over the average, 1978 to 2011; weighted by size about nothing from 2005 to 2018 (scout, excerpt).
4. **Crashes belong to the losers.** March to May 2009: market +26%, losers +163%, winners +8%. For a long-only book little of the literature is left: its market exposure is higher after a rise (beta 1.31) than
   after a fall (0.87), and one signal, the momentum gap, that was never shown for winners alone outside the US or after 2012.

**Correction to a note.** The scout gives the winners' beta after a rise as 1.42 in falling and 1.17 in rising months, his own sums from panel B. I checked panel A only: 1.31 for both together.

## What nobody here has read

| Data | Concentration or crash question | State |
|---|---|---|
| Country returns 1872 to 2020, yearly (`long_history`, JST) | none | **unread by any test.** US part is built from monthly averages, some other old series are unproven |
| Country markets 1987 to 2021, monthly, dead companies (`jkp`) | never ranked; used for market filters | 1987 to 1995 and markets without a fund fresh; 18 funds were ranked for 1996 to 2021 |
| The same, 2022 to 2025 | none | closed, and too short to decide anything (smallest effect about 7 points a year) |
| US industries 1927 to 2014 | best 1 to 5 against the market known | against the best third unread; not blind |
| Momentum gap from French prior returns | none | signal unread, the returns under it read |
| Sectors inside foreign countries | none | not in the store |
| S&P 400 and 600 stocks 2022 to 2026 | none | closed; five years of three-name books decide nothing, no card |

**So no unseen stock data exists for the owner's question.** What the unseen country data can say about stocks is indirect: whether narrowness as such is paid, not whether the best three of 500 companies are.

## Ideas and decisions

In my order. Power is for a one-sided 5% test at 80%; noise from baskets drawn at random, `scripts/research/center/momentum/power_r01.py`.

| | Card | Smallest effect, a year | Expected, a year | My advice |
|---|---|---|---|---|
| 1 | [`mo_narrow_or_wide`](../../../ideas/mo_narrow_or_wide.yaml) | 1.2 to 1.7 points, three places joined | 0 to 3, about 1.5 if half of the old US slope is left | screen |
| 2 | [`mo_country_year`](../../../ideas/mo_country_year.yaml) | 1.4 to 2.0 | 1.4 to 2.0 | screen in the same run |
| 3 | [`mo_gap_dial`](../../../ideas/mo_gap_dial.yaml) | 0.27% a month a standard deviation, 0.70 in fresh years | 0.4 in the years it was found on | no, unless the head wants a description |
| 4 | [`mo_even_beta`](../../../ideas/mo_even_beta.yaml) | eight of nine falls | unknown | no |
| 5 | [`mo_sectors_abroad`](../../../ideas/mo_sectors_abroad.yaml) | about 2 (judgement) | 1 to 2 | no loading now |

**Searched** (`research_center.py search`): concentration; industry momentum; country momentum; momentum crash; skewness lottery; idiosyncratic volatility; winners; crowding; momentum gap; dispersion; country; jst; number of names;
equal weight breadth names; annual rebalance country; beta winners bull; narrow; sector momentum abroad; constant beta.

**Dropped as repeats or hopeless:** best three US industries (known, `best_stock`); country funds monthly (EA25); residual and sector-relative strength; path shape; fast against slow momentum (`state_switch`, `turning_point_lev`);
stops, VIX and volatility sizing (`risk_layer`, overlays); smaller European winners (`europe_momentum_oos`); narrow books of S&P 400 and 600 stocks (power).

## Plan of each screen (before the figures)

Written after the head's decision.

## Results

## The skeptic

## The recomputation

## What the next round should do

## Feedback of the head
