# Round momentum-r01

28 December 2026. Stage: `testing` finished, handed in for `result_review`.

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

**Decision of the head, gate 1.** `mo_narrow_or_wide` approved in changed form only, the other four rejected; the reasons stand in the cards. The table above is the proposal as it was made. Three faults of mine,
kept here so that they are not repeated:

1. With 9 to 16 countries the best third is 4 or 5 names, so three against a third is hardly a contrast, and just that place carried 53% of the joined figure because its two books are nearly one book.
2. The expected effect (3.0, half 1.5) belonged to another contrast, tenth 10 against tenths 8 to 10. For the real shares it is 1.8 joined, half 0.9, below what could be seen.
   An expected effect is computed for the contrast that is tested.
3. `mo_country_year` halved two estimates indistinct from zero and named no decision that hung on it.

**Searched** (`research_center.py search`): concentration; industry momentum; country momentum; momentum crash; skewness lottery; idiosyncratic volatility; winners; crowding; momentum gap; dispersion; country; jst; number of names;
equal weight breadth names; annual rebalance country; beta winners bull; narrow; sector momentum abroad; constant beta.

**Dropped as repeats or hopeless:** best three US industries (known, `best_stock`); country funds monthly (EA25); residual and sector-relative strength; path shape; fast against slow momentum (`state_switch`, `turning_point_lev`);
stops, VIX and volatility sizing (`risk_layer`, overlays); smaller European winners (`europe_momentum_oos`); narrow books of S&P 400 and 600 stocks (power).

## Plan of each screen (before the figures)

### `mo_narrow_or_wide`: what does it cost, and what does it risk, to hold only a few of the winners?

Second version, after the skeptic's attack (his 14 points and what was done with each stand below, "The skeptic"). Screen, exploratory, not blind, to 31 December 2021.
Settings: `config/research/mo_narrow_or_wide.yaml`. No figure in it proposes a change of the paper book.

**1. Three places (the three variants)**

| | Stocks | Industries | Countries |
|---|---|---|---|
| Universe | S&P 500 members of the day with a price, loader of `best_stock` | French 49 US industries, value weighted | 24 developed markets, JKP, dollars, at least 10 shares on the signal date |
| Years | 2001 to 2015 and **2016 to 2021 apart**, and together | 1927 to 2021; 1963 to 2021 beside it (before, up to a third of the baskets hold fewer than five firms) | 1987 to 2021 |
| Ranking | return of the past 6 months | months 12 to 2 | months 12 to 2 |
| Slice | strongest tenth (25 names in 2001, 50 in 2019) | strongest third (13 to 16) | strongest third (7 or 8) |
| Hold | 6 months untouched, six starts | 1 month | 1 month |
| Fill | close after the signal day | month end; the ranking ends a month earlier | as industries |
| Names | 1, 3, 5, 10, 20 (20 with the slice size beside it) | 1, 3, 5 | 1, 3 |
| Cost a side | 5 bp, once and twice | 10 bp, notional | 10 bp, notional |

**2. Two stock books, never mixed.** *One start*: the money sits in one book of N names, chosen anew every half year; results over the six possible starts. *Six parts*: a sixth of the money in each start, each part left alone.
Six parts of three are what the paper account runs (`config/desk_account.yaml`), up to 18 names. **The six parts are the headline,** one start stands beside it. Six parts are compared with the slice bought in six parts.

**3. The random books.** 5,000 for each number of names. A name draws a random number when it enters the monthly slice and keeps it until it leaves; a book holds the N highest. On every date each book is an even draw. The six starts share the numbers.
Real, random and slice pay the same rate on what they trade; turnover is shown for all three, because random books trade somewhat more than the slice (newcomers with a high number push a name out). The cost of narrowness is therefore stated **before** trading costs first.

**4. The real book** is the best three of the slice, same dates, same costs, one start and six parts.

**5. Figures,** each as median and 5th to 95th percentile of the random books, the real three beside them:

| | Figure |
|---|---|
| Spread | how far single names of the slice drift apart in a holding time, by half-year, 2001 to 2015 against 2016 to 2021; number of names whose series ended while held |
| Cost | growth a year less that of the slice, before and after trading costs; the same from arithmetic: S2/2 x (1/N - 1/M) / (1 + R)^2 for a holding time (S2 the usual variance of single returns, M names, R the slice's return) |
| Chance | share of books behind the slice after **1, 3, 5 and 10 years**, over all windows, with lowest and highest window and the number of separate ones (stocks 20, 6, 4, 2; industries 94, 31, 18, 9; countries 35, 11, 7, 3); arithmetic beside it |
| Bad and good luck | money against the slice for the unlucky and the lucky tenth after 1, 3, 5, 10 years |
| Swing | volatility, largest loss, skew of monthly returns |
| Equal risk | growth of the narrow book mixed with T-bills so that its volatility is that of the slice; share set with hindsight, a yardstick and not a rule |
| Named risk | beta to the index, part of the variance not from the index, loss in the five worst falls of the index, share of months in which all three names are in one sector (stocks: today's sector list and how many names it knows; industries: groups in the settings) |
| What is really held | six parts: number of different companies, weight of the largest, months with two share classes of one company |
| Index | growth against the index as context: industries, and stocks for 2016 to 2021 only. Before 2016 the pool lacks most later leavers, and the country index is mostly the US, so "behind the index" would measure that and not narrowness |

For the real three two percentiles, one for each question: **mean return** ("better picks?") and **growth** ("more money?"). They differ because the strongest names swing most; a growth percentile of 30 to 50 does not mean that the order is worthless.
Beside them the mean lead over the slice with a 95% interval (Newey-West, 12 months), the smallest lead visible at 80% power, and the years needed to show a lead of 5 points with the volatility found.

**6. Reading, fixed now**

- **"Narrowness costs nothing worth naming"** for a number of names in a place: growth cost before trading costs below 0.5 points a year. This is open: by section 7 I expect it to hold for three industries and three countries and to fail for three stocks.
- **"It risks nothing worth naming":** the unlucky tenth has less than 20% less money than the slice after ten years, and the median largest loss is less than 5 points deeper. This is no open question. By arithmetic it fails in every cell; it stands here
  so that a surprise would be seen, and the text will present the size, not the failure, as the finding.
- **"The arithmetic explains the cost"** if the simulated cost lies within a quarter of the formula. A real question only where the expected cost is above 0.3 points (stocks 1, 3, 5, 10; one industry, three industries; one country): there fat tails and names that move together could break it. Elsewhere a check of the code.
  If it holds, the finding is a number, not a discovery, and the text says so.
- **"The order inside the slice is worth more than luck"** only if the joined score reaches 1.645. Score of a place: mean yearly return of the real three less the median of the random threes, over their standard deviation times k; k is the active volatility
  of the real three over the median one of the random threes, at least 1. Stocks enter with the six parts, k from the six-part series. Joined: sum over root 3. One place alone counts from 2.13 on (three tries), read after the joined score. If the mean score passes and the
  growth percentile is below 50, the text says: better picks, no more money.
- **For the paper book** (a question to the owner, never a change): if the real six parts lie below the 20th percentile in mean return over 2001 to 2021 *and* in 2016 to 2021, the head is told that three of the tenth added risk and no sign of pay. Any other place changes nothing. What the owner gets in every case is the range in which
  one and three years of his book are plain luck.
- No number of names is recommended.

**7. What I expect, written before the figures.** Assumed: own volatility of a winner stock 35% a year; industries and countries from random baskets of the first stage; six parts from the skeptic's made-up market.

| Random books of three | Growth cost a year | Behind the slice after 1 / 10 years | Unlucky and lucky tenth after 1 year | Unlucky tenth after 10 years |
|---|---|---|---|---|
| **Stocks, six parts** | 0.8 points | 53% / 58% | -16% / +17% | -45% |
| Stocks, one start | 1.9 | 54% / 62% | -23% / +26% | -62% |
| Industries | 0.4 | 52% / 56% | -11% / +12% | -34% |
| Countries | 0.2 | 51% / 54% | -7% / +8% | -22% |

Order inside the slice, lead a year needed for 80% power: stocks, six parts 6.9 points (9.7 with k = 1.4), industries 2.3 (3.3), countries 2.4 (3.4). Published tenths of US stocks, applied to the real shares, give 3.1 and 2.2 for the last two, half of that after publication; for stocks I know no figure.
Joined power 0.87 at the full slope, 0.30 at half (skeptic's simulation, with the growth score of the first version). **So a miss is likely even if the order is worth something, and on stocks alone it says nothing.** Showing a lead of 5 points of the six parts over their slice would take about 39 years, 77 with k = 1.4.

**8. Checks before the figures.** The loader ends at 31 December 2021 before anything is computed. No stock counted twice (`best_stock`, Faults). The new book function gives the same path as `book` of `best_stock` for the real three with one start, and the mean of starts gives its 12.2% for 2001 to 2014. Mean return of independently redrawn books equals the slice before costs.
Made-up market, one start, equal volatility, no order: percentiles even. Made-up market with unequal volatility, no order: mean score near zero (the skeptic found -0.7 for the growth score). Made-up market with a planted lead of 15 points: found.
Rules for gaps: a name is ranked only with a return in every month of its watch time (stocks: a price at both ends); a held name without a return earns zero until its next one; a stock without a price on the fill day is filled at its last close and counted.

**9. Checks after the figures,** each a row in `trials.csv` marked as a check, none can replace a main figure: books redrawn at every date (three places); slice of a fifth in stocks; real three without their single most helpful name against random threes without theirs; double cost in stocks.
Main rows: 23 (stocks 14, industries 5, countries 4).

**10. Limits known now.** No rankable stock ends while held for any signal up to December 2015 (skeptic's count), in 2016 to 2021 16 to 48 cases a year: **the ten-year stock risk is a lower bound.** 2016 to 2021 holds one separate five-year window. The spread is the luck of names within the history that happened, not the luck of history itself.
Industries and countries are baskets that cannot be bought in this form. `best_stock` had drawn one random stock out of the ten best of each January (median 57,000 from 10,000, 5% above 370,000); this is the full curve of that thought.

### Additions of 28 December 2026, after the head's reading and before the run

The plan above is the text of commit `9f330b5` and stays unchanged. The head accepted it with these additions; nothing was computed on returns in between.

**a. What a stock earns after its series ends.** Rule of `best_stock`, quoted from `config/research/best_stock.yaml`: "A stock whose series ends is paid its last price less the loss of the table by_reason_v1 (0 where unknown and not in distress)"; in the code
(`Market.__init__`) the price then stays unchanged until the holding time is over, so the money lies idle without interest and is placed anew at the next choice. Real three, random books and slice use this one rule, from the same price table. Counted for signals of 2016 to 2021:
names of the slice, and of the real three, whose series ended while held, by the reason in `ext/us_panel/ends.parquet` (cash merger, stock merger, renamed, distress, good standing, unknown), and the loss charged. A change of ticker that ends one series and starts another is listed by name.

**b. Two kinds of range.** The 5,000 books share one history. Their percentiles are called **spread of the books** and say what luck of names did in this history. They are never called an interval, and no standard error is divided by the root of the number of books.
A **confidence interval** stands only at the mean lead of the real three over the slice and comes from months (Newey-West). Where both occur in one table, each column carries its word.

**c. Headline table in money.** 10,000 in the six-part book of random threes after 1, 3, 5 and 10 years: unlucky tenth, middle, lucky tenth, and the slice beside it, after costs once. A window starts at every month. The three figures are the 10th, 50th and 90th percentile of book over slice, pooled over
all books and windows, times the middle window of the slice; so the table shows luck of names and not luck of the starting year. The number of separate windows stands beside it, and the slice's worst and best window. Years 2001 to 2021, and 2016 to 2021 apart for 1, 3 and 5 years.
The real six parts stand in a line of their own.

**d. Against section 7, cell by cell.** All twelve cells and the tenth cells of the lucky side are set beside the simulation. A cell is named when it leaves the expectation by more than a third: growth cost on the cost, chances on their distance from 50%, tenths on the logarithm of the money ratio.
For each named cell the cause is looked for in this order: own volatility differs from the assumption, names move together, fat tails, fault in the code.

**e. The whole path once without an effect.** Before any real figure a made-up market without order runs through the complete path to the finished tables, then the checks of section 8, then the lead reads them, then the real run.

**f.** Struck, see the next heading.

### Changes of 28 December 2026, second set: after the checks on made-up data, before any real figure

At this point no return, ranking or result of the three places had been computed: `trials.csv` held its header only and the result folder only `made_up` and `checks`. Reason for 1 to 3: the owner's word of today, passed on by the head. He looks for strategies with a high return,
accepts more swing for it, and his paper book is no subject of this department.

1. **Struck:** in section 6 the reading "For the paper book" (20th percentile, question to the head), and addition f with it. The setting `tell_head_below_percentile` is set aside. Where the plan says "paper account" or "paper book", the form is meant in which `best_stock` was tested; it is called **six parts**.
2. **Order of the result.** First the return: did the best three earn more than the slice, and more than the index, in money and in points a year, with a confidence interval from months and the smallest lead that could have been seen. Then cost and spread of few names, as the yardstick any concentrated rule has to beat.
   A larger swing is stated and not held against the rule.
3. The index therefore stands beside the real three in all places and years, with its limit in the same line (stocks before 2016: later leavers are missing, which flatters book and slice against the index; countries: equal weights against a region that is mostly the US). Chances of the random books against the index stay as planned.
4. **Dead series: the rule as it is written, not as the code of `best_stock` runs it.** Its loader reads the table of losses for one index and to January 2020 only, eight names, all with a loss of 0 (found by the quant, repeated by the lead). So nothing was ever charged there. Here the whole table `by_reason_v1` is charged, matched by ticker *and* date (within
   ten days), to real, random and slice alike; no entry means 0. Cases and losses are counted. The check against `book` of `best_stock` uses that code's own table.
5. **Six parts left alone drift apart** (in a made-up market one part held 69% at the end). That is the plan and stays. Every period and window begins with equal sixths; the figure for 2001 to 2021 says how much the largest part held.
6. The formula of the arithmetic holds for one start and for the monthly places; beside the six parts stands half of the squared active volatility, without a reading of its own.
7. **Power, corrected.** With names of unequal volatility, which is closer to the truth, the leads named in section 7 are found less often than 80%: stocks 6.9 points 48%, industries 2.3 points 68%, countries 2.4 points 69%. With equal volatility 83, 81 and 74%. A miss says even less than section 7 claims.

What the checks showed (made-up markets, tables in [`notes/momentum-r01_quant.md`](../notes/momentum-r01_quant.md)): the whole path runs to finished tables; places of the real three are even without order (industries failed at first, passed on 2,000 fresh markets); mean score near zero with unequal volatility
(-0.01, 0.00, -0.06), joined score passes in 5.0%; a planted lead of 15 points is found in 97 to 100%; no choice depends on later prices; the path equals `book` of `best_stock` to 3e-15.

## Results

### `mo_narrow_or_wide`

Run on 28 December 2026, to 31 December 2021, after trading costs once unless said. Real three = the best three of the slice. A mean lead is twelve times the mean monthly difference; its confidence interval comes from months (Newey-West, 12).
Tables: [`notes/momentum-r01_quant.md`](../notes/momentum-r01_quant.md), "Phase 2"; looks: `scripts/research/center/momentum/trials.csv`.

**Answer.** The best three earned more than their slice and more than the index in all three places. **In stocks the lead holds over nearly every span and is proven in none:** 15.1% a year against 8.7% for SPY from June 2001 to 2021 (t 1.82), with a loss of up to 71% on the way. In industries it is proven over 94 years (t 2.75 over the slice, 4.38 over the market)
and mixed since 2000: ahead over nearly every span, but since 2006 only because of the one year 2020. Among countries it is gone since about 2003. No candidate yet: the stock lead cannot be told from luck with twenty years, half of them on half a universe, and the industry baskets cannot be bought.

*Corrected at the result review.* The first version said the stock lead "was made by 2005" and rested on one cut, at 2006. That cut was found after the yearly table had been seen and is the least favourable of all; the head showed it with the table of all first years below. A late cut against a rule deserves the same distrust as one for it.

**1. The return**

| | Real three, % a year | Slice | Index | 10,000 became: three / slice / index | Largest loss: three / slice / index |
|---|---|---|---|---|---|
| **S&P 500 stocks, six parts**, June 2001 to 2021 | **15.1** | 11.3 | 8.7 (SPY) | 181,775 / 89,911 / 55,542 | -71 / -59 / -55% |
| of that 2016 to 2021, dead companies included | 22.9 | 16.0 | 17.5 | 34,496 / 24,326 / 26,370 | -37 / -35 / -34% |
| **49 US industries** 1927 to 2021 | **16.8** | 14.5 | 10.2 (US market) | 23.7 / 3.6 / 0.1 billion | -73 / -77 / -84% |
| **24 country markets** 1987 to 2021, dollars | **11.7** | 10.7 | 8.8 (world with the US) | 482,331 / 347,817 / 194,154 | -68 / -65 / -57% |

| Lead of the real three, points a year | Over the slice (95% interval; t) | Smallest visible | Over the index (95% interval; t) | Smallest visible |
|---|---|---|---|---|
| Stocks, six parts | 5.2 (-0.5 to 10.9; 1.79) | 7.2 | 8.0 (-0.6 to 16.7; 1.82) | 11.0 |
| **Industries** | **3.1 (0.9 to 5.3; 2.75)** | 2.8 | **7.2 (4.0 to 10.5; 4.38)** | 4.1 |
| Countries | 1.6 (-1.1 to 4.4; 1.16) | 3.5 | 3.6 (-1.5 to 8.7; 1.39) | 6.4 |

**Every first year instead of one cut.** Compound % a year from the start of that year to the end of 2021 (stocks: the head's table, repeated by the lead). All spans end in 2021 and share their last years, so sixteen spans are not sixteen proofs; they describe, they do not test.

| **Stocks**, from | 2002 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Real three | 14.9 | 17.5 | 14.6 | 12.7 | 10.8 | 11.8 | 11.2 | 19.3 | 20.5 | 19.7 | 24.7 | 22.0 | 18.1 | 21.6 | 24.1 | 23.7 |
| Slice | 11.5 | 13.1 | 11.7 | 11.0 | 10.0 | 10.1 | 9.9 | 15.5 | 15.4 | 14.7 | 17.1 | 16.4 | 13.2 | 13.5 | 15.9 | 16.5 |
| SPY | 9.4 | 11.2 | 10.5 | 10.6 | 10.8 | 10.6 | 11.0 | 15.6 | 14.9 | 14.9 | 16.3 | 16.2 | 14.8 | 14.8 | 17.5 | 18.2 |

| **Industries**, from | 2000 | 02 | 04 | 06 | 08 | 10 | 12 | 14 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|
| Real three | 14.8 | 15.3 | 13.3 | 13.1 | 11.2 | 17.1 | 19.7 | 16.9 | 20.0 | 19.3 |
| Slice | 11.1 | 12.1 | 11.7 | 11.6 | 11.2 | 15.7 | 16.7 | 14.3 | 17.2 | 18.1 |
| US market | 7.9 | 10.0 | 11.0 | 11.2 | 11.3 | 15.3 | 16.7 | 14.6 | 17.6 | 18.5 |
| Lead over the market | 7.0 | 5.3 | 2.4 | 1.9 | -0.1 | 1.8 | 3.1 | 2.3 | 2.3 | 0.9 |
| **the same without 2020** | 5.3 | 3.3 | 0.1 | -0.7 | -3.2 | -1.8 | -1.3 | -3.3 | -5.6 | -9.2 |

| **Countries**, from | 1988 | 91 | 94 | 97 | 2000 | 02 | 03 | 05 | 08 | 10 | 13 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Real three | 12.5 | 10.7 | 9.6 | 9.2 | 7.5 | 9.7 | 9.5 | 5.9 | 2.0 | 6.7 | 6.5 | 9.9 |
| Slice | 10.8 | 10.0 | 9.6 | 9.0 | 7.3 | 9.3 | 9.9 | 6.8 | 3.0 | 7.1 | 7.7 | 11.1 |
| World with the US | 8.5 | 9.0 | 8.5 | 8.4 | 7.6 | 9.5 | 10.9 | 8.5 | 6.4 | 9.5 | 10.2 | 11.8 |

- **Stocks: a lead in nearly every span, proven in none.** Ahead of the slice from all sixteen first years (0.8 to 8.2 points a year) and of SPY from fourteen of them by 1.2 to 8.5; from 2006 and 2008 the two are level. From 2010 it is 20.5 against 14.9%. One bad stretch, 2006 to 2009, takes the lead away for those who begin just before it.
  What speaks against trusting it: to 2005 only 247 to 285 of 500 members have a price, and from 2003 to 2015 the priced members together ran 1.5 points a year ahead of the fund that holds all 500 equally, so the early lead is flattered by at least about that much. The setting (half a year watched and held) was picked in `best_stock` with its result in view,
  2015 to 2026 included, so the later lead is no independent evidence either. The slice with borrowed money comes close (point 2). And t is 1.79 over the slice, 1.82 over SPY: luck is not excluded.
  NVIDIA, ATI, Micron, Pulte and Corning account for the lead over the slice; taking the best name out of the real and the random books alike leaves the place of the real three unchanged, so this is how a skewed book works and not a fault. With one start instead of six parts: 13.6% a year, between 8.3 and 20.2 by starting month.
- **Industries: proven over the whole time, mixed since 2000.** Ahead of slice and market from 89 of 90 first years between 1928 and 2017, not from 2008. The later leads are not proven (from 2000 4.9 points of mean return over the slice, t 1.85; from 2010 2.0, t 0.65) and **hang on 2020**, when the three led the slice by 35 points: without that year they
  trail the market from every first year from 2006 on. Leaving out the best year always lowers a figure, so this does not show that the effect is dead; it shows that since 2006 one year carried it. It was not blind (`best_stock` had shown the best three against the market). Four of ten picks are baskets with fewer than ten companies, the lead over the market
  would be gone at 104 basis points a side, and nobody can buy these baskets; the desk's rotation of sector funds (`mom_rot_sectors`) did not beat SPY from 2005 to 2021.
- **Countries: faded.** Ahead of the slice, or level with it, from every first year to 2002; behind both slice and world from every first year from 2003 on.

**2. The rival for somebody who wants the return: the slice with borrowed money.** Borrowed at the T-bill rate plus 2.5% until it swings like the real three (size set with hindsight, computed by the skeptic), the slice makes 13.2% in stocks, 15.9% in industries and 11.2% among countries.
The real three are ahead by 1.6, 0.7 and 0.5 points of mean return (t 0.69, 0.61, 0.34). They reach their return without a loan; a better choice than the average winner is not shown beyond that.

**3. The order inside the slice**

| | Place in mean return ("better picks?") | Place in growth ("more money?") | Score |
|---|---|---|---|
| Stocks, six parts | 98 of 100 | 95 | 1.75 |
| Industries | above 99 | above 99 | 2.75 |
| Countries | 94 | 87 | 1.30 |
| **Joined** (needed 1.645) | | | **3.34** |

By the rule fixed beforehand the order is worth more than luck **for the three places joined and for industries alone (needed 2.13), not for stocks alone or countries alone.** About half of it is more market exposure of the strongest names; with that taken out the joined score is 1.87 and without industries 1.10 (the skeptic's reading, not the plan's rule).

**4. What few names cost: the yardstick for every concentrated rule**

Random books of three from the same slice. The ranges are the **spread of the books**, luck of names within the history that happened, not confidence intervals.

| Random threes against their slice | Growth cost a year, before trading costs | Arithmetic | Behind the slice after 1 / 10 years | Unlucky / lucky tenth after 1 year | Unlucky tenth after 10 years |
|---|---|---|---|---|---|
| Stocks, six parts | 0.6 points | 0.55 | 53 / 58% | -12 / +13% | -36% |
| Stocks, one start | 1.2 | 1.13 | 53 / 60% | -18 / +19% | -51% |
| Industries | 0.4 | 0.36 | 52 / 56% | -10 / +11% | -31% |
| Countries | 0.2 | 0.21 | 51 / 54% | -8 / +8% | -24% |

Chances and tenths before trading costs; after them the unlucky tenth after ten years is -36, -51, -32 and -26%.

| Six parts of random stock threes, after costs: 10,000 became after | 1 year | 3 years | 5 years | 10 years |
|---|---|---|---|---|
| Unlucky tenth | 10,153 | 11,470 | 13,910 | 16,462 |
| Middle | 11,423 | 14,081 | 18,197 | 24,251 |
| Lucky tenth | 12,970 | 17,579 | 24,274 | 36,388 |
| Slice, middle window (worst, best) | 11,514 (4,961 to 17,185) | 14,393 (5,106 to 26,382) | 18,823 (7,845 to 32,749) | 25,771 (17,494 to 53,985) |
| Real three, middle window | 11,926 | 15,983 | 22,304 | 33,273 |
| Separate windows | 20 | 6 | 4 | 2 |
| *2016 to 2021:* unlucky, middle, lucky; slice | 10,229, 11,441, 12,976; 11,556 | 11,406, 13,893, 17,281; 14,205 | 15,407, 20,098, 27,304; 20,887 | no window |

- **"Costs nothing worth naming"** (below 0.5 points): yes for three industries and three countries, no for three stocks with one start. For three stocks in six parts the figure of 0.6 is **not settled**: with other random numbers it lies between 0.45 and 0.61 (checker). One stock costs 3.6 points with one start, 1.7 in six parts; five 0.7 and 0.35; ten 0.3 and 0.2.
- **"The arithmetic explains the cost":** yes, within a quarter in every open cell. The cost of narrowness is a number that follows from how far the names drift apart, not a discovery.
- **"Risks nothing worth naming":** no, for three names in every place, as foretold.
- So a rule that picks three stocks and holds them in six parts has to choose better than its slice by a good half point a year to break even, and by about 7 points for twenty years of data to show it.

**5. Against section 7.** Of 24 cells one is off by more than a third: three stocks with one start cost 1.2 points instead of 1.9. The names of the slice drifted apart by 28.6% a year, not by the assumed 35%, and dividing by the slice's own return takes a little more; fat tails add 0.03. Nothing is broken.

**6. Faults on the way**

| Fault | Found by | Effect |
|---|---|---|
| Seven false days in the delisted set behind `stock_join` (splits and spin-offs without a row) | quant, after the first run | Mended with a zero return on the day. **It raised the result:** stocks 14.4 to 15.1% a year, lead over the slice 4.65 (t 1.58) to 5.21 (t 1.79), joined score 3.20 to 3.34. The verdict is the same. The skeptic found the search even-handed and one more such day (TGNA 2015) without effect |
| The country index was empty in the first run | quant | figures against the index only |
| **JKP "developed" does not contain the US.** Plan, code and two reports called it "mostly the US" | skeptic | replaced by the world with the US: lead over the index 4.6 (t 1.75) to 3.6 (t 1.39) |
| The loss table for dead stocks in the code of `best_stock` is all but empty | quant | none here: 37 cases in the slice, one known payment of +0.2%, no loss |

87 rows: 80 of quant and skeptic, 30 of them superseded, 6 of the lead and 1 of the head (cuts of the yearly tables): 57 looks count. Limits: section 10 of the plan.

## The skeptic

### On the plan of `mo_narrow_or_wide`

28 December 2026, before any run. No return, ranking or result of the three places was computed. **C** = computed by me (made-up markets or counts of names), **R** = read, **S** = suspected.
Made-up stocks: 380 names, 21 years, slice of 38, own volatility 35%, six starts; "unequal" means that own volatility differs between names (log spread 0.4, an assumption); 350 markets a case, 300 books each.

**1. The table of expectations is not the owner's book.** (C, R) Section 6 gives stocks -1.9 points a year and -63% for the unlucky tenth. That is one start with three names. The paper book has six parts
(`config/desk_account.yaml`, `best_three`). In the made-up market six parts of random threes swing 12.6% a year against their slice instead of 19.5%, cost 0.8 points instead of 1.9, and by the plan's own arithmetic trail after
5 / 10 years in 56% / 58% of cases, unlucky tenth -45%. Section 4 does not say whether the random stock books are shown as one start or as six parts; section 3 says it only for the real book.
*Changes:* the headline would more than double the owner's cost of narrowness and overstate his bad case (-63% against -45%). *Settle:* every stock line twice, one start and six parts, random and real; the six parts against the six-part slice.

**2. "Costs nothing worth naming" is decided before the run.** (C) The tenth condition (less than 20% less money after ten years) needs active volatility below 5.2%, which is a growth cost below 0.13 points. The 0.5-point condition can
therefore never decide. With the plan's own assumptions the tenth is:

| Names | 1 | 3 | 5 | 10 | 20 |
|---|---|---|---|---|---|
| Stocks, slice of 25 / 38 / 50 | -87% | -62 / -63 / -63% | -49 / -51 / -51% | -32 / -35 / -37% | -14 / -21 / -23% |
| Industries, 16 | -56% | -33% | -24% | **-13%** | |
| Countries, 8 | -46% | -24% | **-15%** | | |

Only 10 of 16 industries and 5 of 8 countries pass, and they pass because they are nearly the slice. *Changes:* it is a description, not a test with an open end. *Settle:* drop the verdict and show the three figures; or keep it and say beforehand which cells it will fail.

**3. "Arithmetic explains it" cannot fail where it matters least.** (C) The tolerance of 0.3 points is larger than the whole expected cost for countries with 3 and 5 names (0.20, 0.07) and industries with 5 and 10 (0.20, 0.06).
As every random book is an even draw at each date, its mean log growth follows from the spread of single returns by construction; only skew and the slice's own return remain. *Settle:* the relative tolerance alone, or call it a check of the code.

**4. The stock score is centred wrongly, and k does not repair it.** (C) k widens the yardstick; it does not move the middle. The strongest names swing most, so at the same mean return they grow less. Made-up markets, no order in mean returns:

| Stocks, six starts | Mean percentile | Below the 5th | Above the 95th | Mean score |
|---|---|---|---|---|
| all names equally volatile | 0.49 | 2% | 1% | 0.0 |
| unequal, no order | **0.30** | **26%** | 3% | **-0.7** |
| unequal, real three given 3 points a year more | **0.49** | 9% | 10% | 0.0 |

A true lead of 3 points a year looks like an average draw. Industries (mean score -0.1) and countries (-0.1) are hardly touched. *Changes:* a stock percentile of 30 to 50 must not be read as "the order is worth nothing"; the raw percentile, which the plan shows,
invites exactly that. The error is against the claim, not for it. *Settle:* beside growth show the percentile of the plain mean return, and say that the first answers "more money?" and the second "better picks?".

**5. The score measures another book than the headline.** (C, R) Stocks enter with the mean growth of the six starts. The 12.2% and 27.8% come from `mean_book`, `run.py`: mean of daily returns, equal money each day, without cost.
The account lets each part run by itself (`quantdesk/desk_account/engine.py`, lines 211 to 217). Section 3 calls these the same ("as in `best_stock` and in the paper account"). Spreading over six parts adds growth that the mean of starts leaves out: 1.2 to 1.7 points for random
threes, up to 3.2 for the strongest three, because they swing more. Equal money against parts left alone differs little (about 0.1 point). *Settle:* name one book as the main one (parts left alone) and score that; the 12.2% stays a check of the loader.

**6. Fifteen of 21 stock years contain no death at all.** (C, counts) Loader run to 31 December 2021: of all rankable members at month ends from December 2000 to December 2015, **none** has a series that ends within the six-month hold; for
signals of 2016 to 2021 it is 16 to 48 cases a year (one stock can count six times). Rankable: 247 to 253 in 2001, 325 to 336 in 2009, 418 to 432 in 2015. "Too small" in section 8 is too mild: no random three can meet a ruin or a takeover before 2016.
2016 to 2021 holds one separate five-year window and no ten-year one, so **the ten-year stock figures rest on the flattered years**. *Settle:* spread within the slice per half-year, 2001 to 2015 against 2016 to 2021, in the first table; ten-year figures for stocks labelled a lower bound of risk.

**7. "Share of books behind the index" will be misread.** (R, S) It is the share within one history. In stocks that history is a pool of survivors set against SPY; in countries equal weights against a region weighted by size, mostly the US; so the figure
measures survivorship and weighting before narrowness. *Settle:* only the slice as yardstick for chances; the index for stocks for 2016 to 2021 alone, elsewhere as context without the word chance.

**8. The random books trade more than the slice; the plan says they do not.** (C) A new name with a high number pushes out a held one. With a fifth of the slice replaced each month:

| Replaced a month, slice 20 to 21% | 1 name | 3 | 5 | 10 |
|---|---|---|---|---|
| 16 industries | 33% | 30% | 27% | 23% |
| 8 countries | 31% | 27% | 25% | |

At 10 bp a side three names pay about 0.2 points a year more than the slice, at double cost 0.4: as much as the whole growth cost of narrowness among countries. In stocks (half-yearly, 5 bp) it is nearly nothing. *Settle:* strike the sentence; cost of narrowness
before costs as the headline, turnover of slice, random and real book beside it.

**9. The overlap rule looks the wrong way, and one check will fail as written.** (C) Without any order the real threes of neighbouring starts shared 38% (unequal: 46%) of names, the random ones 48% (51%). The rule reacts only when the real ones share more. With equal
volatility the percentiles of the six-start mean are therefore bunched in the middle (3% instead of 10% in the outer tenth), so "gives percentiles that are even" (section 7) fails with correct code; with unequal volatility it fails by point 4.
*Settle:* ask evenness of one start with equal volatility; for the six-part score use k from the six-part series (the plan does not say which k), which already holds the overlap, and drop the 10-point rule.

**10. Contrasts that vanish.** (C, counts) Countries: 20 to 24 rankable, slice 8 in 389 of 420 months, else 7. Three of 8 keep 71% of the variance of a free draw and are a contrast. **Five of 8 are not** (43%), nor ten of 13 to 16 industries. The stock tenth grows from 25 (2001)
to 50 (2019), so "20 names" is four fifths of the slice at the start and two fifths at the end: one label, two books. *Settle:* cut countries 5 and industries 10; give the slice size beside stocks 20 or cut it.

**11. Error rate of the single-place rule.** (C) 2.05 for three tries gives 5.9%, not 5% (that is 2.13); a claim by any place or by the joined score 8.7%. In unequal markets the real rate is lower (joined 2%). *Settle:* 2.13, joined score first.

**12. Small, but to be fixed before the code.**
- Five companies are members with two share classes at once (GOOG/GOOGL 2014 to 2021, NWS/NWSA, FOX/FOXA, UA/UAA, DISCA/DISCK; C, counts). The twin check (`TWIN` = 0.9995) finds none of them. Three names can be two companies.
- `book(choose=...)` hands over only the past returns, no date, start or draw. The number rule cannot be built on it; a new book function is needed and must be compared with `book` on the real three. (R)
- 24 rankable stock-months have no price on the fill day; `Market.px` then fills at the signal close. No series ended there. Harmless, count it. (C, counts)
- Greece has no return in July and August 2015 (exchange closed), Portugal none from February 1987 to January 1988. One held month without a return can occur; the plan does not say what it earns. A name listed for less than the watch time needs a rule as well. (C, counts)
- "Industries are baskets, not few companies" is wrong for the early years: 37%, 31%, 27% and 22% of industry-months in the 1920s to 1950s have fewer than five firms. (C, counts) Show 1963 on beside it.
- Separate five-year windows of industries: 18, not 19 (94.5 years).
- The formula needs the squared spread divided by M; with the usual M-1 the factor M/(M-1) counts twice (17% too much for 7 names). Say which.
- "Without the single most helpful name" lowers every book. It says something only if the random threes lose their best name too.

**13. Padding.** Can go without loss: both books at the volatility of the index (same content as a Sharpe ratio, and it may need a loan); skew of ten-year money; double cost for industries and countries, which cannot be bought; slice of a fifth in industries (10 names, so "10 names" is the slice);
regions of countries (Europe is 17 of 24).

**14. Missing for the owner of the paper book.**
- One and three years, not only 5 and 10: that is when he will judge it. By the arithmetic a random six-part book ends a year between about 16% behind and 17% ahead of its slice in 8 of 10 cases, and trails it in 52%.
- How long until his book can show anything: a true lead of 5 points a year over the slice needs about **39 years** at 12.6% active volatility (one-sided 5%, power 80%), more if the real three swing more. (C)
- How many different companies the six parts really hold, and the weight of the largest: a stock in four parts is about 22% of the money. On 28 December 2026 MRNA is in four of six first picks (R).
- What the whole is for: no outcome changes anything by the plan's own words. Say at least which place of the real six parts would put the book under review.

**Attacks that failed.** (C unless marked)
- *Uneven draw:* on each date every name of the slice is held equally often (ratio 1.000 to 1.001, 400 dates, 1,500 books). Six starts sharing numbers do no harm. State only that numbers follow the monthly slice, also between the dates of one start.
- *Formula for the cost:* right for draws without return and for half-year holds left alone. Exact 1.78 against 1.93 points with a half-year slice return of 5%; 1.42 against 1.91 at +20%, 4.23 against 1.91 at -30%. Dividing by (1 + slice return) squared brings it to 1.75, 1.33 and 3.91.
- *Chance to trail:* normal curve at half of active volatility times root of years is right, also in sign; the table follows from it (countries -24% instead of -22%, rounding).
- *Stated power:* joined 0.87 at the full slope, 0.30 at half in the made-up markets; the plan says 0.7 to 0.85 and one third. Stocks alone 5%: blind, as the plan says.
- *Joined score of dependent places:* a correlation of 0.2 between stocks and industries raises 5% to 6%; without any effect the joined score reached 1.645 in 2 to 3%.
- *Higher market exposure of the real three passing as skill:* no visible gain in the made-up markets. Real winners after long rises may differ (S); the plan reports beta, so it can be seen.
- *Data end and look-ahead:* the loader runs to 31 December 2021 and counts December as a full month; members, slice size and ranking use the signal day; ranks end a month before the fill in the two monthly places. The twin check looks at whole years but only removes duplicates. All 49 industries and 24 countries are found, the groups are complete.

Scripts of this check, not in the repository: `counts.py`, `stockcounts.py`, `sim.py`, `score.py`, `extra.py` in the scratch folder `mo_skeptic`.

**Stands with these limits:** points 1, 4, 5 and 6 have to be settled in the plan before the run, and points 2 and 3 may not be sold as tests; what is left is a sound measurement of name luck and a weak look at the order inside the slice.

### What the lead changed after it

| Point | Done |
|---|---|
| 1, 5 Wrong and mixed books | Two stock books, named apart; six parts left alone are the headline and enter the score; the mean of starts stays a check of the loader |
| 2, 3 Readings decided beforehand | Growth cost and risk are read apart. The cost rule is open, the risk rule is declared a foregone failure. Arithmetic: a quarter, relative only, and named where it is no more than a check of the code |
| 4 Off-centre score | Judged on mean return, growth percentile beside it with its meaning |
| 6 No deaths before 2016 | Spread by half-year in the first table, ten-year stock risk called a lower bound |
| 7 Index | Only as context, for industries and for stocks from 2016. This departs from the head's wish (chance to trail the index in every place); he decides |
| 8 Turnover | Sentence struck, cost before trading first, turnover shown |
| 9, 11 Overlap rule, 2.05 | Rule dropped, k from the six-part series, evenness asked of one start; 2.13 |
| 10, 13 Thin contrasts, padding | Countries 5, industries 10, both books at index volatility, skew of ten-year money, fifth of industries, regions and double cost outside stocks are cut. Stocks 20 stays (the head asked for it), with the slice size |
| 12 Small faults | Share classes counted, gaps ruled, formula settled, 18 windows, 1963 on beside 1927 on, best name taken from both sides |
| 14 The owner's needs | One and three years, companies really held, years to proof, and one place at which the head is told |

### On the result of `mo_narrow_or_wide`

In full: [`notes/momentum-r01_skeptic_result.md`](../notes/momentum-r01_skeptic_result.md). He rebuilt real three and slice with his own loops (same returns and t values in all three places), followed one trade in Cabot Oil by hand from the raw price to the money (-13.4% true, -11.1% in the engine, because the split day counts as zero), and logged 19 looks.

1. The slice with borrowed money was missing as a rival; against it the three are 0.5 to 1.6 points ahead, t below 0.7. Only industries over the borrowed *index* survive (5.3 points, t 2.91), and most of that lead belongs to the slice.
2. Industries stop after 2009, except for 2020. 3. The country index did not contain the US. 4. Countries: nothing since 2000.
5. Stocks from 2006 on equal SPY; the early years stand on half a universe. 6. The stock setting was chosen with its result in view. 7. "More than luck" only for the three places joined.
8. The chosen industries are small corners. 9. The seven days: honest. 10. "The other names added nothing" is true of any skewed book.

Attacks that failed: drift of the six parts, dependence of the places, look-ahead, stock costs, text against tables. **His verdict: stands with these limits.** The country index was repeated, the other points stand in the results above, **except the reading of points 2 and 5:** "stocks from 2006 on equal SPY" rests on the least favourable of sixteen first years, chosen after the yearly table had been seen. The lead had taken it over into the answer; the head sent it back.

## The recomputation

[`notes/momentum-r01_checker.md`](../notes/momentum-r01_checker.md), own code (`recheck_mo_narrow_or_wide.py`) from plan and settings alone, first table saved before anything of the quant's was opened. **Agrees.**

| After costs, checker / quant | Stocks, six parts | Industries | Countries |
|---|---|---|---|
| Real three, % a year | 15.14 / 15.13 | 16.80 / 16.80 | 11.71 / 11.71 |
| Slice | 11.27 / 11.26 | 14.49 / 14.49 | 10.67 / 10.67 |
| Largest loss of the three | -70.9 / -71.0% | -73.4 / -73.5% | -68.3 / -68.3% |
| Growth cost of random threes, points | 0.55 / 0.61 | 0.38 / 0.37 | 0.24 / 0.23 |
| Unlucky tenth after 10 years, before costs | -35.8 / -36.0% | -30.4 / -30.6% | -23.8 / -24.2% |
| Lead over the slice (t) | 5.22 (1.79) / 5.21 (1.79) | 3.09 (2.75) / 3.09 (2.75) | 1.63 (1.16) / 1.64 (1.16) |
| Score; joined 3.38 / 3.34 | 1.74 / 1.75 | 2.82 / 2.75 | 1.30 / 1.30 |

Monthly returns of the real three correlate 1.0000 on the same days. Gaps: other random numbers; the quant's periods run between fill days (2016 to 2021: 22.9% against 22.2% by calendar months). The checker used the same region without the US as index; the repeat with the world was made after his check and is **not** recomputed,
but the skeptic had found 8.8% for it on his own. The plan left open: compound or logarithmic growth, the day of valuation, costs inside the chances, the first purchase.

## What the next round should do

A rule that seeks a high return comes first. Where to look, by this round and the record: in the **published baskets** the lead of long-only winners has been small or carried by single years since about 2006 (industries above; largest winners +0.5 points from 2010, `portfolio`). In the **three strongest stocks** it is large in most spans up to 2021 and undecided.
Borrowing for winners or for a two-part book was looked at and dropped (`RB02`, `RB05`), country and sector funds as well (`EA25`, `mom_rot_sectors`). Not again.

| | Rule | Expected return a year | What the data can judge |
|---|---|---|---|
| 1 | **The strongest US industries without leaving out the last month, held through their largest companies.** Single stocks turn back after a strong month, industries go on (Moskowitz and Grinblatt, from memory, to be read first); the 12-2 ranking used here throws that month away. Nearest: `EA14` ranked on one month alone, weekly, and was dropped | 12 to 14% against 10 to 11% for the market: 2 to 3 points, half or less of the 7.5 points since 1963, because of the fading. Largest loss as the market's or worse, about -50 to -65% | The ranking on French baskets, daily since 1926, one day later: the gain of the last month to about 2 to 3 points. 2006 to 2021 is shown for every first year, with and without 2020; if it stands only on 2020, the rule is dropped. The version with real companies only whether it follows the baskets, not whether it wins |
| 2 | **Winners among mid-sized US companies** (fourth size fifth, months 12 to 2, all of them, monthly), to be bought as shares of the S&P 400 | 12 to 14%: 2 to 3 points over the market; I found no figure of ours for this fifth | Published portfolios 1927 to 2021, to about 3 points. The second fifth was read and faded (`smid_weekly`), so the years since 2006 decide first, all first years shown |

The expected returns are my judgement from the figures named, not measurements. These two rules lean on an effect that has been weak in published baskets since about 2006; if the first look at those years is empty, the round should say so and stop. **That sentence does not hold for the three strongest stocks.**

**3. What could decide the stock lead** (expected, if it is real: 5 to 8 points a year over SPY before the flattery is taken off, at a loss of up to 71%)

| Way | What it is | What it would show |
|---|---|---|
| **Prices of the companies that left the index before 2016** | No free file was found (`DATA_US_HISTORY.md`, 27 December 2026). Bought: Sharadar, stock prices with delisted companies from December 1997, USD 299 a year, with fundamentals 499; its bundle page names S&P 500 additions and removals from 1998. Free but behind an account and without export: QuantConnect's cloud, from 1998. **Both are the owner's decision** | Whether the lead of 2001 to 2015 survives with the missing half of the members; this can remove or confirm the flattery. Three new years, 1998 to 2000, that nobody here has read. **Not a proof:** with 24 years the smallest visible lead is still about 10 points over SPY and 7 over the slice. The same file would allow the frozen rule on other US companies outside the index, which would be new evidence |
| **Months to come** | The rule runs on, unchanged | Little for a long time: five new years alone show a lead over SPY of 22 points a year. Together with the twenty years at hand a true lead of 8 points over SPY needs about 18 more years, and 5 points over the slice about 22 |

So the purchase would answer the sharper question first, whether the lead is an artefact of missing companies; time alone will not decide it soon. The visible leads here come from the volatility and t values of this round.

## Feedback of the head

28 December 2026. **Outcome: `not_decidable`.** The question that matters to the owner, whether the three strongest stocks earn more than the index, stays open: 15.1% against 8.7% a year from June 2001 to 2021, ahead over nearly every span, t 1.82, with a loss of up to 71% on the way.

- **Good.** The team contradicted the charter's premise with the desk's own figures, said at once that no unseen stock data exists, and found that the tested form is six parts and not one book of three. The skeptic's first attack saved the score from a fault that would have made a true lead of 3 points look like chance.
  The checks before the figures, the seven false days reported although mending them raised the result, and the wrong country index found by our own side: that is how a result earns trust. I recomputed the industries with my own code: the same to the digit.
- **Weak, twice in the same way.** At gate 1 the expected effect was taken from another contrast than the one tested. At the result the verdict on stocks rested on one late cut, the least favourable of sixteen, although lead and skeptic had both written that such cuts "describe, do not test".
  Strictness is not the same as pessimism: a cut that kills a rule needs the same proof as one that saves it. Before a sentence says "since year X", all first years are shown.
- **Where next.** A rule that seeks a high return comes first (owner's word). Of the two proposals I prefer the industries ranked with the last month in, because 95 years can judge the ranking; the step to companies one can buy has to be in the plan from the start, not at the end.
  The spans without 2020 are part of the first look, all of them.
- **Where not.** No further look at the best three S&P 500 stocks on 2001 to 2021: 57 looks here and 100 cells before are enough. No country rotation: ahead of nothing since 2003. No measurement of name luck again; the yardstick stands (three stocks in six parts cost about half a point of growth a year, with one start 1.2).
