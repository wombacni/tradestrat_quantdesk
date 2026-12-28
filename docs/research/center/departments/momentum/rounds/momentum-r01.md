# Round momentum-r01

28 December 2026. Stage: `testing`; the plan below waits for the head. No return of any rule was computed so far.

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

## Results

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

## The recomputation

## What the next round should do

## Feedback of the head
